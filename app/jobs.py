"""Batch-Aufträge: werden nacheinander in einem Hintergrund-Thread abgearbeitet."""
from __future__ import annotations

import logging
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field, asdict

import httpx

from . import config
from .capture import run_capture
from .sources import utcnow

log = logging.getLogger("custody.jobs")


@dataclass
class Item:
    input: str
    tweet_id: str
    screen_name: str | None
    state: str = "pending"          # pending | running | done | error
    folder: str | None = None
    error: str | None = None
    token: str | None = None        # nur Ephemeral Mode: Download-Token
    summary: dict | None = None     # nur Ephemeral Mode


@dataclass
class Job:
    id: str
    created: str
    items: list[Item]
    input_errors: list[str] = field(default_factory=list)
    finished_at: float | None = None

    @property
    def finished(self) -> bool:
        return all(i.state in ("done", "error") for i in self.items)

    def to_dict(self) -> dict:
        d = asdict(self)
        d.pop("finished_at", None)
        d["finished"] = self.finished
        return d


_jobs: dict[str, Job] = {}
_lock = threading.Lock()
_pool = ThreadPoolExecutor(max_workers=config.WORKERS, thread_name_prefix="capture")
transport_factory: "callable | None" = None   # für Demo/Tests: liefert einen httpx-Transport


def submit(entries: list[tuple[str, str | None, str]], input_errors: list[str]) -> Job:
    job = Job(id=uuid.uuid4().hex[:12], created=utcnow(),
              items=[Item(input=raw, tweet_id=tid, screen_name=user) for tid, user, raw in entries],
              input_errors=input_errors)
    with _lock:
        _jobs[job.id] = job
        # alte Jobs begrenzen
        if len(_jobs) > 200:
            for k in list(_jobs)[:-200]:
                _jobs.pop(k, None)
    for item in job.items:
        _pool.submit(_run, job, item)
    return job


def _run(job: Job, item: Item) -> None:
    item.state = "running"
    try:
        transport: httpx.BaseTransport | None = transport_factory() if transport_factory else None
        if config.EPHEMERAL:
            from . import ephemeral
            res = ephemeral.run(item.tweet_id, item.screen_name, transport=transport)
            item.token, item.summary = res.token, res.summary
        else:
            item.folder = run_capture(item.tweet_id, item.screen_name, transport=transport)
        item.state = "done"
    except Exception as e:  # noqa: BLE001 – Fehler pro Eintrag anzeigen, Batch läuft weiter
        if config.EPHEMERAL:  # keine Post-IDs/URLs in Logs
            log.error("Capture fehlgeschlagen: %s", type(e).__name__)
        else:
            log.exception("Capture fehlgeschlagen: %s", item.tweet_id)
        item.state, item.error = "error", f"{type(e).__name__}: {e}"[:300]
    finally:
        if job.finished and job.finished_at is None:
            job.finished_at = time.monotonic()


def purge_finished(max_age: float) -> int:
    """Fertige Aufträge (enthalten die eingegebenen Links) nach max_age Sekunden vergessen."""
    now = time.monotonic()
    with _lock:
        old = [k for k, j in _jobs.items() if j.finished_at and now - j.finished_at > max_age]
        for k in old:
            _jobs.pop(k, None)
    return len(old)


def get(job_id: str) -> Job | None:
    return _jobs.get(job_id)


def active() -> list[Job]:
    return [j for j in _jobs.values() if not j.finished]
