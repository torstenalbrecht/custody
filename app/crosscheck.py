"""Quellenabgleich: findet Abweichungen zwischen den unabhängig abgerufenen Antworten."""
from __future__ import annotations

import html as htmllib
import re
from datetime import datetime

from . import config
from .sources import SourceResult

_URL = re.compile(r"https?://\S+")
_LEADING_MENTIONS = re.compile(r"^(?:@\w{1,15}\s+)+")


def norm_text(t: str | None) -> str:
    if not t:
        return ""
    t = htmllib.unescape(t)
    t = _URL.sub("", t)
    t = _LEADING_MENTIONS.sub("", t.strip())
    return re.sub(r"\s+", " ", t).strip()


def _differs(a: int, b: int) -> bool:
    diff = abs(a - b)
    return diff > config.COUNT_TOL_ABS and diff > config.COUNT_TOL_REL * max(a, b)


def crosscheck(results: list[SourceResult], posts: dict[str, dict | None]) -> tuple[list[str], list[dict]]:
    """Gibt (flags, checks) zurück. checks ist eine lesbare Liste für den Record."""
    flags: list[str] = []
    checks: list[dict] = []
    live = {n: p for n, p in posts.items() if p}
    with_text = {n: p for n, p in live.items() if p.get("text")}

    for r in results:
        if r.error and (r.status_code is None or r.status_code >= 500):
            flags.append(f"source_error:{r.name}")

    if not with_text:
        flags.append("post_unavailable_everywhere")
        checks.append({"check": "availability", "ok": False,
                       "detail": "Keine Quelle lieferte den Post-Text.", "data": {"sources": [], "failed": []}})
        return flags, checks

    failed = [r.name for r in results if not r.ok]
    checks.append({"check": "availability", "ok": True,
                   "detail": "Verfügbar: " + ", ".join(with_text) + ("; Fehler: " + ", ".join(failed) if failed else ""),
                   "data": {"sources": list(with_text), "failed": failed}})

    # Text
    normed = {n: norm_text(p["text"]) for n, p in with_text.items()}
    distinct = set(normed.values())
    if len(with_text) > 1:
        if len(distinct) > 1:
            flags.append("text_differs_between_sources")
            checks.append({"check": "text", "ok": False,
                           "detail": "Text weicht ab zwischen: " + ", ".join(normed), "data": {"sources": list(normed)}})
        else:
            checks.append({"check": "text", "ok": True,
                           "detail": "Text stimmt überein (" + ", ".join(normed) + ")", "data": {"sources": list(normed)}})

    # Autor
    authors = {n: (p.get("screen_name") or "").lower() for n, p in live.items() if p.get("screen_name")}
    if len(set(authors.values())) > 1:
        flags.append("author_differs")
        checks.append({"check": "author", "ok": False, "detail": f"Autor weicht ab: {authors}",
                       "data": {"values": authors}})

    # Zeitstempel
    times = {n: p["created_at_utc"] for n, p in live.items() if p.get("created_at_utc")}
    if len(set(times.values())) > 1:
        parsed = [datetime.strptime(v, "%Y-%m-%dT%H:%M:%SZ") for v in times.values()]
        if (max(parsed) - min(parsed)).total_seconds() > 1:
            flags.append("created_at_differs")
            checks.append({"check": "created_at", "ok": False, "detail": f"Zeitpunkt weicht ab: {times}",
                           "data": {"values": times}})

    # Zähler
    for metric in ("likes", "replies", "retweets", "quotes", "views"):
        vals = {n: p[metric] for n, p in live.items() if p.get(metric) is not None}
        if len(vals) < 2:
            continue
        nums = list(vals.values())
        if _differs(min(nums), max(nums)):
            flags.append(f"count_differs:{metric}")
            checks.append({"check": metric, "ok": False, "detail": f"{metric} weichen ab: {vals}",
                           "data": {"values": vals}})
        else:
            checks.append({"check": metric, "ok": True, "detail": f"{metric} stimmen überein: {vals}",
                           "data": {"values": vals}})

    # Medienanzahl
    mcounts = {n: len(p["media"]) for n, p in live.items() if n != "x_page"}
    if len(set(mcounts.values())) > 1:
        flags.append("media_count_differs")
        checks.append({"check": "media", "ok": False, "detail": f"Medienanzahl weicht ab: {mcounts}",
                       "data": {"values": mcounts}})

    return flags, checks
