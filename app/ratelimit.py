"""Einfaches Rate-Limit pro Client, nur im Arbeitsspeicher.

Die IP-Adresse wird nie gespeichert: Schlüssel ist ein HMAC der IP mit einem Zufallswert,
der bei jedem Prozessstart neu erzeugt wird. Einträge verschwinden nach Ablauf des Fensters.
"""
from __future__ import annotations

import hashlib
import hmac
import secrets
import threading
import time
from collections import deque

from fastapi import Request

from . import config

_SALT = secrets.token_bytes(32)
_hits: dict[str, deque] = {}
_lock = threading.Lock()


def client_key(request: Request) -> str:
    # Hinter Cloudflare Tunnel ist der direkte Client immer cloudflared; die echte Adresse
    # steht in CF-Connecting-IP. Der Container lauscht nur auf 127.0.0.1, der Header
    # lässt sich von außen also nicht am Tunnel vorbei fälschen.
    ip = (request.headers.get("cf-connecting-ip")
          or request.headers.get("x-forwarded-for", "").split(",")[0].strip()
          or (request.client.host if request.client else "unknown"))
    return hmac.new(_SALT, ip.encode(), hashlib.sha256).hexdigest()[:32]


def allow(key: str, cost: int = 1) -> tuple[bool, int]:
    """(erlaubt, Sekunden bis wieder frei). Limit 0 = aus."""
    limit, window = config.RATE_LIMIT, config.RATE_WINDOW
    if limit <= 0:
        return True, 0
    now = time.monotonic()
    with _lock:
        q = _hits.setdefault(key, deque())
        while q and now - q[0] > window:
            q.popleft()
        if len(q) + cost > limit:
            wait = int(window - (now - q[0])) + 1 if q else window
            return False, wait
        q.extend([now] * cost)
        # leere Einträge aufräumen, damit nichts liegen bleibt
        for k in [k for k, v in _hits.items() if not v]:
            _hits.pop(k, None)
    return True, 0


def reset() -> None:
    with _lock:
        _hits.clear()
