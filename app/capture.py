"""Ein Capture = ein Ordner mit Rohantworten, Medien, Record, PDF und SHA-256-Manifest."""
from __future__ import annotations

import hashlib
import json
import logging
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path

import httpx

from . import config
from .crosscheck import crosscheck
from .normalize import merge, parse
from .sources import SourceResult, fetch, make_client

log = logging.getLogger("custody.capture")

_STATUS_RE = re.compile(
    r"(?:twitter|x|fxtwitter|vxtwitter|fixupx|fixvx|nitter\.[a-z.]+)\.com/"
    r"(?P<user>[A-Za-z0-9_]{1,15})/(?:web/)?status(?:es)?/(?P<id>\d{5,25})", re.I)
_BARE_ID = re.compile(r"^\d{5,25}$")


class InputError(ValueError):
    pass


def parse_input(line: str) -> tuple[str, str | None]:
    """Link oder nackte ID → (tweet_id, screen_name|None)."""
    s = line.strip()
    if _BARE_ID.match(s):
        return s, None
    m = _STATUS_RE.search(s)
    if not m:
        raise InputError(f"Kein X-/Twitter-Statuslink und keine Post-ID: {s[:80]}")
    user = m.group("user")
    return m.group("id"), (None if user.lower() == "i" else user)


def parse_lines(text: str) -> tuple[list[tuple[str, str | None, str]], list[str]]:
    """Mehrzeilige Eingabe → (gültige Einträge, Fehlermeldungen). Duplikate werden entfernt."""
    ok, errors, seen = [], [], set()
    for raw in text.splitlines():
        if not raw.strip() or raw.strip().startswith("#"):
            continue
        try:
            tid, user = parse_input(raw)
        except InputError as e:
            errors.append(str(e))
            continue
        if tid not in seen:
            seen.add(tid)
            ok.append((tid, user, raw.strip()))
    return ok, errors


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _ext_for(url: str, ctype: str, mtype: str) -> str:
    if mtype in ("video", "gif"):
        return ".mp4"
    for e in (".png", ".webp", ".gif", ".jpg", ".jpeg"):
        if e[1:] in ctype or url.lower().split("?")[0].endswith(e):
            return ".jpg" if e == ".jpeg" else e
    return ".jpg"


def _orig_photo_url(url: str) -> str:
    if "pbs.twimg.com/media/" in url and "name=" not in url:
        return url + ("&" if "?" in url else "?") + "name=orig"
    return url


def _download(client: httpx.Client, url: str, dest_base: Path, mtype: str) -> dict:
    info = {"source_url": url, "ok": False}
    try:
        with client.stream("GET", url) as r:
            info["status_code"] = r.status_code
            if r.status_code != 200:
                info["error"] = f"HTTP {r.status_code}"
                return info
            dest = dest_base.with_suffix(_ext_for(url, r.headers.get("content-type", ""), mtype))
            size = 0
            with dest.open("wb") as f:
                for chunk in r.iter_bytes(1 << 16):
                    size += len(chunk)
                    if size > config.MAX_MEDIA_BYTES:
                        f.close()
                        dest.unlink(missing_ok=True)
                        info["error"] = "zu groß (CUSTODY_MAX_MEDIA_MB)"
                        return info
                    f.write(chunk)
            info.update(ok=True, file=f"media/{dest.name}", bytes=size,
                        content_type=r.headers.get("content-type", ""))
    except httpx.HTTPError as e:
        info["error"] = f"{type(e).__name__}: {e}"[:300]
    return info


def _ocr(paths: list[Path]) -> str:
    if not config.OCR_ENABLED or not paths:
        return ""
    try:
        import pytesseract
        from PIL import Image
    except ImportError:
        return ""
    out = []
    for p in paths:
        try:
            txt = pytesseract.image_to_string(Image.open(p), lang=config.OCR_LANGS).strip()
            if txt:
                out.append(f"[{p.name}]\n{txt}")
        except Exception as e:  # OCR ist Komfort, kein Beweis – Fehler nicht fatal
            log.warning("OCR fehlgeschlagen für %s: %s", p.name, type(e).__name__)
    return "\n\n".join(out)


def run_capture(tweet_id: str, screen_name: str | None = None,
                transport: httpx.BaseTransport | None = None,
                captures_dir: Path | None = None) -> str:
    """Führt einen kompletten Capture aus und gibt den Ordnernamen zurück."""
    captures_dir = captures_dir or config.CAPTURES_DIR
    captures_dir.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc)
    capture_time = now.strftime("%Y-%m-%dT%H:%M:%SZ")

    results: list[SourceResult] = []
    posts: dict[str, dict | None] = {}
    with make_client(transport) as client:
        for name in config.SOURCES:
            res = fetch(client, name, tweet_id, screen_name)
            results.append(res)
            posts[name] = parse(res)
            # Den echten Handle für die folgenden Quellen übernehmen
            if posts[name] and posts[name].get("screen_name") and not screen_name:
                screen_name = posts[name]["screen_name"]

        post = merge(posts, config.SOURCES)
        flags, checks = crosscheck(results, posts)
        handle = post.get("screen_name") or screen_name
        folder = f"{now.strftime('%Y%m%dT%H%M%SZ')}_{handle or 'unknown'}_{tweet_id}"
        tmp = captures_dir / f".tmp_{folder}"
        if tmp.exists():
            shutil.rmtree(tmp)
        (tmp / "sources").mkdir(parents=True)
        (tmp / "media").mkdir()

        for r in results:
            (tmp / "sources" / r.file).write_bytes(r.body)

        media_out, photo_paths = [], []
        for i, m in enumerate(post["media"], start=1):
            base = tmp / "media" / f"{m['type']}_{i:02d}"
            entry = {"index": i, "type": m["type"], "duration_ms": m.get("duration_ms")}
            if m.get("url"):
                url = _orig_photo_url(m["url"]) if m["type"] == "photo" else m["url"]
                entry.update(_download(client, url, base, m["type"]))
                if entry.get("ok") and m["type"] == "photo":
                    photo_paths.append(tmp / entry["file"])
            if m.get("poster") and m["type"] != "photo":
                pinfo = _download(client, _orig_photo_url(m["poster"]),
                                  tmp / "media" / f"{m['type']}_{i:02d}_poster", "photo")
                if pinfo.get("ok"):
                    entry["poster_file"] = pinfo["file"]
                    photo_paths.append(tmp / pinfo["file"])
            media_out.append(entry)

    ocr_text = _ocr(photo_paths)
    if ocr_text:
        (tmp / "ocr.txt").write_text(ocr_text, encoding="utf-8")

    status = "live" if post.get("text") else "unavailable"
    canonical = f"https://x.com/{handle or 'i'}/status/{tweet_id}"
    record = {
        "folder": folder,
        "tool": config.TOOL_NAME, "tool_version": config.VERSION,
        "capture_time_utc": capture_time,
        "tweet_id": tweet_id,
        "canonical_url": canonical,
        "status": status,
        "post": {k: v for k, v in post.items() if k != "media"},
        "media": media_out,
        "sources": [r.meta() for r in results],
        "available_sources": [r.name for r in results if posts.get(r.name) and posts[r.name].get("text")],
        "flags": flags,
        "checks": checks,
        "ocr_text": ocr_text,
    }
    (tmp / "capture.json").write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")

    # Hashes der Rohbelege für den Record (Record + PDF selbst kommen danach ins Manifest)
    evidence_hashes = _hash_tree(tmp)
    from .render import render_record_html, render_pdf  # lazy: vermeidet Zyklus
    html = render_record_html(record, evidence_hashes)
    (tmp / "record.html").write_text(html, encoding="utf-8")
    if config.PDF_ENABLED:
        try:
            render_pdf(tmp / "record.html", tmp / "capture.pdf")
        except Exception as e:
            log.warning("PDF-Erzeugung fehlgeschlagen: %s", e)

    write_manifest(tmp, record)
    final = captures_dir / folder
    tmp.rename(final)
    if config.EPHEMERAL:  # keine Handles/IDs in Logs
        log.info("Capture fertig (%s, %d Flags)", status, len(flags))
    else:
        log.info("Capture %s fertig (%s, Flags: %s)", folder, status, flags or "-")
    return folder


ANNOTATION_FILES = {"annotations.json"}
MANIFEST_EXCLUDE = {"manifest.json", "manifest.sha256", "SHA256SUMS", "VERIFY.txt"} | ANNOTATION_FILES


def _hash_tree(root: Path) -> list[dict]:
    files = []
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root).as_posix()
        if p.is_file() and rel not in MANIFEST_EXCLUDE:
            files.append({"path": rel, "bytes": p.stat().st_size, "sha256": sha256_file(p)})
    return files


def write_manifest(root: Path, record: dict) -> str:
    manifest = {
        "tool": record["tool"], "tool_version": record["tool_version"],
        "hash_algorithm": "SHA-256",
        "capture_time_utc": record["capture_time_utc"],
        "tweet_id": record["tweet_id"], "canonical_url": record["canonical_url"],
        "sources": [{k: s[k] for k in ("name", "url", "status_code", "ok", "error", "fetched_at", "file")}
                    for s in record["sources"]],
        "files": _hash_tree(root),
    }
    data = json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8")
    (root / "manifest.json").write_bytes(data)
    digest = hashlib.sha256(data).hexdigest()
    (root / "manifest.sha256").write_text(f"{digest}  manifest.json\n")
    sums = [f"{f['sha256']}  {f['path']}" for f in manifest["files"]] + [f"{digest}  manifest.json"]
    (root / "SHA256SUMS").write_text("\n".join(sums) + "\n")
    return digest
