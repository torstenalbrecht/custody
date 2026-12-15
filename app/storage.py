"""Index, Annotationen (Tags/Notiz), Integritätsprüfung, ZIP und Exporte."""
from __future__ import annotations

import csv
import hashlib
import io
import json
import re
import threading
import zipfile
from pathlib import Path

from . import config
from .capture import MANIFEST_EXCLUDE, sha256_file

FOLDER_RE = re.compile(r"^\d{8}T\d{6}Z_[A-Za-z0-9_]{1,30}_\d{5,25}$")
_lock = threading.Lock()
_cache: dict[str, tuple[float, dict]] = {}


def captures_dir() -> Path:
    config.CAPTURES_DIR.mkdir(parents=True, exist_ok=True)
    return config.CAPTURES_DIR


def folder_path(folder: str) -> Path | None:
    if not FOLDER_RE.match(folder):
        return None
    p = captures_dir() / folder
    return p if p.is_dir() else None


def read_annotations(p: Path) -> dict:
    f = p / "annotations.json"
    if f.exists():
        try:
            return json.loads(f.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            pass
    return {"tags": [], "note": ""}


def write_annotations(folder: str, tags: list[str], note: str) -> None:
    p = folder_path(folder)
    if not p:
        raise FileNotFoundError(folder)
    clean = sorted({t.strip()[:40] for t in tags if t.strip()}, key=str.lower)
    with _lock:
        (p / "annotations.json").write_text(
            json.dumps({"tags": clean, "note": note[:5000]}, ensure_ascii=False, indent=2), encoding="utf-8")


def _summary(p: Path) -> dict | None:
    cj = p / "capture.json"
    if not cj.exists():
        return None
    mtime = max(cj.stat().st_mtime, (p / "annotations.json").stat().st_mtime
                if (p / "annotations.json").exists() else 0)
    hit = _cache.get(p.name)
    if hit and hit[0] == mtime:
        return hit[1]
    rec = json.loads(cj.read_text(encoding="utf-8"))
    ann = read_annotations(p)
    post = rec.get("post", {})
    msha = (p / "manifest.sha256").read_text().split()[0] if (p / "manifest.sha256").exists() else ""
    s = {
        "folder": p.name,
        "capture_time_utc": rec["capture_time_utc"],
        "tweet_id": rec["tweet_id"],
        "screen_name": post.get("screen_name"),
        "name": post.get("name"),
        "text": post.get("text") or "",
        "created_at_utc": post.get("created_at_utc"),
        "available_sources": rec.get("available_sources", []),
        "media_count": sum(1 for m in rec.get("media", []) if m.get("ok")),
        "flags": rec.get("flags", []),
        "status": rec.get("status"),
        "tags": ann["tags"],
        "note": ann["note"],
        "ocr_text": rec.get("ocr_text", ""),
        "manifest_sha256": msha,
        "has_pdf": (p / "capture.pdf").exists(),
        "lang": post.get("lang"),
        "likes": post.get("likes"), "views": post.get("views"),
    }
    _cache[p.name] = (mtime, s)
    return s


def all_captures() -> list[dict]:
    items = []
    for p in captures_dir().iterdir():
        if p.is_dir() and FOLDER_RE.match(p.name):
            s = _summary(p)
            if s:
                items.append(dict(s))
    items.sort(key=lambda s: s["capture_time_utc"], reverse=True)
    # Versionen = wie viele frühere Captures desselben Posts existieren
    by_id: dict[str, list[dict]] = {}
    for s in sorted(items, key=lambda s: s["capture_time_utc"]):
        s["versions"] = len(by_id.setdefault(s["tweet_id"], []))
        by_id[s["tweet_id"]].append(s)
    return items


DATE_RE = re.compile(r"^\d{4}(-\d{2}(-\d{2})?)?$")


def search(items: list[dict], q: str = "", status: str = "", flagged: str = "", tag: str = "",
           handle: str = "", date: str = "") -> list[dict]:
    """q: Volltext (alle Wörter müssen vorkommen) · handle: @name, Teiltreffer ·
    date: YYYY, YYYY-MM oder YYYY-MM-DD – trifft Sicherungs- ODER Postdatum."""
    q = q.strip().lower()
    handle = handle.strip().lstrip("@").lower()
    date = date.strip()
    if date and not DATE_RE.match(date):
        date = ""
    out = []
    for s in items:
        if handle and handle not in (s["screen_name"] or "").lower():
            continue
        if date and not ((s["capture_time_utc"] or "").startswith(date)
                         or (s["created_at_utc"] or "").startswith(date)):
            continue
        if status and s["status"] != status:
            continue
        if flagged == "1" and not s["flags"]:
            continue
        if flagged == "0" and s["flags"]:
            continue
        if tag and tag.lower() not in (t.lower() for t in s["tags"]):
            continue
        if q:
            hay = " ".join([s["text"], s["screen_name"] or "", s["name"] or "", s["tweet_id"],
                            " ".join(s["tags"]), " ".join(s["flags"]), s["note"], s["ocr_text"]]).lower()
            if not all(word.lstrip("@") in hay for word in q.split()):
                continue
        out.append(s)
    return out


def all_tags(items: list[dict]) -> list[tuple[str, int]]:
    counts: dict[str, int] = {}
    for s in items:
        for t in s["tags"]:
            counts[t] = counts.get(t, 0) + 1
    return sorted(counts.items(), key=lambda kv: (-kv[1], kv[0].lower()))


def load_record(folder: str) -> dict | None:
    p = folder_path(folder)
    if not p:
        return None
    rec = json.loads((p / "capture.json").read_text(encoding="utf-8"))
    rec["annotations"] = read_annotations(p)
    rec["manifest_sha256"] = (p / "manifest.sha256").read_text().split()[0] \
        if (p / "manifest.sha256").exists() else ""
    rec["has_pdf"] = (p / "capture.pdf").exists()
    rec["manifest"] = json.loads((p / "manifest.json").read_text(encoding="utf-8"))
    return rec


def verify(folder: str) -> dict:
    """Rechnet alle Hashes neu und vergleicht sie mit manifest.json / manifest.sha256."""
    p = folder_path(folder)
    if not p:
        raise FileNotFoundError(folder)
    data = (p / "manifest.json").read_bytes()
    stored = (p / "manifest.sha256").read_text().split()[0]
    manifest_ok = hashlib.sha256(data).hexdigest() == stored
    manifest = json.loads(data)
    problems = []
    listed = set()
    for f in manifest["files"]:
        listed.add(f["path"])
        fp = p / f["path"]
        if not fp.exists():
            problems.append({"path": f["path"], "problem": "fehlt"})
        elif sha256_file(fp) != f["sha256"]:
            problems.append({"path": f["path"], "problem": "Hash stimmt nicht"})
    for fp in p.rglob("*"):
        rel = fp.relative_to(p).as_posix()
        if fp.is_file() and rel not in listed and rel not in MANIFEST_EXCLUDE:
            problems.append({"path": rel, "problem": "nicht im Manifest"})
    return {"ok": manifest_ok and not problems, "manifest_ok": manifest_ok,
            "files_checked": len(manifest["files"]), "problems": problems}


def write_zip(p: Path, target) -> None:
    """Evidence-ZIP eines Capture-Ordners in eine Datei oder einen Puffer schreiben
    (alles außer den veränderlichen Annotationen)."""
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
        for fp in sorted(p.rglob("*")):
            rel = fp.relative_to(p).as_posix()
            if fp.is_file() and rel != "annotations.json":
                z.write(fp, f"{p.name}/{rel}")
        z.writestr(f"{p.name}/VERIFY.txt", VERIFY_TXT)


def zip_bytes(folder: str) -> bytes:
    p = folder_path(folder)
    if not p:
        raise FileNotFoundError(folder)
    buf = io.BytesIO()
    write_zip(p, buf)
    return buf.getvalue()


VERIFY_TXT = """Prüfung dieses Evidence-Pakets
================================

1. Integrität aller Dateien (Linux/macOS):
     sha256sum -c SHA256SUMS          # macOS: shasum -a 256 -c SHA256SUMS

2. Der Hash von manifest.json steht in manifest.sha256. Er deckt per Manifest
   jede Datei des Pakets ab (Rohantworten in sources/, Medien, capture.json,
   record.html, capture.pdf). Diesen einen Hash separat notieren/hinterlegen
   (z. B. per Mail an sich selbst, in einem Ticket oder per RFC-3161-Zeitstempel)
   fixiert damit das gesamte Paket.

3. VERIFY.txt selbst ist nicht Teil des Manifests (wird beim Download erzeugt).

Hinweis: Privater Capture, keine Bestätigung durch Dritte. Der Beweiswert beruht
auf den Rohantworten der Quellen und den SHA-256-Hashes.
"""

EXPORT_FIELDS = ["folder", "capture_time_utc", "tweet_id", "screen_name", "name", "text",
                 "created_at_utc", "available_sources", "media_count", "flags", "status",
                 "tags", "note", "ocr_text", "manifest_sha256", "versions"]


def export_json(items: list[dict]) -> str:
    return json.dumps([{k: s.get(k) for k in EXPORT_FIELDS} for s in items], ensure_ascii=False, indent=2)


def export_csv(items: list[dict]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(EXPORT_FIELDS)
    for s in items:
        w.writerow(["|".join(v) if isinstance(v, list) else ("" if v is None else v)
                    for v in (s.get(k) for k in EXPORT_FIELDS)])
    return "﻿" + buf.getvalue()  # BOM, damit Excel UTF-8 erkennt
