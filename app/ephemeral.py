"""Ephemeral Mode: Capture im Temp-Ordner, ZIP zum einmaligen Download, danach alles löschen.

Dauerhaft gespeichert wird nichts. Bis zum Download bzw. Ablauf der Frist liegen nur das
ZIP im Temp-Verzeichnis und eine kleine Zusammenfassung (Handle, Status, Flags, Hash) im
Arbeitsspeicher. Beim Start wird das Temp-Verzeichnis geleert, falls der Prozess vorher
abgestürzt ist.
"""
from __future__ import annotations

import json
import logging
import secrets
import shutil
import tempfile
import threading
import time
from dataclasses import dataclass
from pathlib import Path

import httpx

from . import config
from .capture import run_capture
from .storage import write_zip

log = logging.getLogger("custody.ephemeral")


@dataclass
class Result:
    token: str
    zip_path: Path
    filename: str
    expires: float          # time.monotonic()
    summary: dict


_results: dict[str, Result] = {}
_lock = threading.Lock()
_janitor: threading.Thread | None = None


class _DropAll(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        return False


def quiet_logs() -> None:
    """Logs, die URLs enthalten, abschalten: uvicorn-Zugriffslog (Pfade/Query-Strings) und
    httpx/httpcore (jede ausgehende Anfrage mit Handle und Post-ID)."""
    logging.getLogger("uvicorn.access").addFilter(_DropAll())
    for name in ("httpx", "httpcore"):
        logging.getLogger(name).setLevel(logging.WARNING)


def tmp_root() -> Path:
    root = config.TMP_DIR or Path(tempfile.gettempdir()) / "custody-ephemeral"
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    return root


def wipe() -> None:
    """Alles im Temp-Verzeichnis löschen (Start, Tests)."""
    root = tmp_root()
    for p in root.iterdir():
        shutil.rmtree(p, ignore_errors=True) if p.is_dir() else p.unlink(missing_ok=True)
    with _lock:
        _results.clear()


def run(tweet_id: str, screen_name: str | None, transport: httpx.BaseTransport | None = None) -> Result:
    work = Path(tempfile.mkdtemp(prefix="cap_", dir=tmp_root()))
    try:
        folder = run_capture(tweet_id, screen_name, transport=transport, captures_dir=work)
        cap = work / folder
        rec = json.loads((cap / "capture.json").read_text(encoding="utf-8"))
        token = secrets.token_urlsafe(24)
        zip_path = tmp_root() / f"{token}.zip"
        write_zip(cap, zip_path)
        summary = {
            "screen_name": rec["post"].get("screen_name"),
            "tweet_id": rec["tweet_id"],
            "status": rec["status"],
            "flags": rec["flags"],
            "media_count": sum(1 for m in rec["media"] if m.get("ok")),
            "available_sources": rec["available_sources"],
            "manifest_sha256": (cap / "manifest.sha256").read_text().split()[0],
            "bytes": zip_path.stat().st_size,
        }
        res = Result(token=token, zip_path=zip_path, filename=f"{folder}.zip",
                     expires=time.monotonic() + config.EPHEMERAL_TTL, summary=summary)
        with _lock:
            _results[token] = res
        return res
    finally:
        shutil.rmtree(work, ignore_errors=True)   # Capture-Ordner sofort weg, nur das ZIP bleibt


def take(token: str) -> Result | None:
    """Einmaliger Abruf: Eintrag wird entfernt, die Datei löscht der Aufrufer nach dem Senden."""
    with _lock:
        res = _results.pop(token, None)
    if res and res.expires < time.monotonic():
        discard(res)
        return None
    return res


def discard(res: Result) -> None:
    res.zip_path.unlink(missing_ok=True)


def is_available(token: str | None) -> bool:
    with _lock:
        res = _results.get(token or "")
    return bool(res and res.expires >= time.monotonic())


def remaining(token: str | None) -> int:
    with _lock:
        res = _results.get(token or "")
    return max(0, int(res.expires - time.monotonic())) if res else 0


def purge() -> int:
    now = time.monotonic()
    with _lock:
        expired = [t for t, r in _results.items() if r.expires < now]
        gone = [_results.pop(t) for t in expired]
    for r in gone:
        discard(r)
    # verwaiste Dateien (z. B. abgebrochener Download, Absturz) nach Ablauf der Frist entfernen;
    # jüngere nicht, sonst träfe es einen gerade laufenden Download
    with _lock:
        known = {r.zip_path.name for r in _results.values()}
    cutoff = time.time() - config.EPHEMERAL_TTL
    for p in tmp_root().iterdir():
        if p.name not in known and p.stat().st_mtime < cutoff:
            shutil.rmtree(p, ignore_errors=True) if p.is_dir() else p.unlink(missing_ok=True)
    return len(gone)


def start_janitor(interval: float = 30.0) -> None:
    global _janitor
    if _janitor and _janitor.is_alive():
        return

    def loop():
        while True:
            time.sleep(interval)
            try:
                from . import jobs
                purge()
                jobs.purge_finished(config.EPHEMERAL_TTL)
            except Exception as e:  # noqa: BLE001
                log.warning("Aufräumen fehlgeschlagen: %s", type(e).__name__)

    _janitor = threading.Thread(target=loop, name="ephemeral-janitor", daemon=True)
    _janitor.start()
