"""Überführt die Rohantworten der Quellen in ein gemeinsames Schema."""
from __future__ import annotations

import html as htmllib
import json
import re
from datetime import datetime, timezone
from typing import Any

from .sources import SourceResult

METRICS = ("likes", "retweets", "replies", "quotes", "views", "bookmarks")


def empty_post() -> dict[str, Any]:
    return {
        "text": None, "screen_name": None, "name": None,
        "created_at_utc": None, "created_at_raw": None, "lang": None,
        "likes": None, "retweets": None, "replies": None, "quotes": None,
        "views": None, "bookmarks": None,
        "media": [],            # [{type: photo|video|gif, url, poster, duration_ms}]
        "quoted_id": None, "reply_to": None, "community_note": None,
    }


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _from_epoch(v) -> str | None:
    try:
        return _iso(datetime.fromtimestamp(int(v), tz=timezone.utc))
    except (TypeError, ValueError, OSError):
        return None


def _parse_date(s: str | None) -> str | None:
    if not s:
        return None
    for fmt in ("%Y-%m-%dT%H:%M:%S.%fZ", "%Y-%m-%dT%H:%M:%SZ", "%a %b %d %H:%M:%S %z %Y"):
        try:
            dt = datetime.strptime(s, fmt)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return _iso(dt)
        except ValueError:
            continue
    return None


def _int(v) -> int | None:
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


def _json(res: SourceResult) -> dict | None:
    try:
        d = json.loads(res.body.decode("utf-8"))
        return d if isinstance(d, dict) else None
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None


def parse_syndication(res: SourceResult) -> dict | None:
    d = _json(res)
    if not d or d.get("__typename") == "TweetTombstone" or not (d.get("text") or d.get("id_str")):
        return None
    p = empty_post()
    p["text"] = (d.get("note_tweet") or {}).get("text") or d.get("text")
    user = d.get("user") or {}
    p["screen_name"], p["name"] = user.get("screen_name"), user.get("name")
    p["created_at_raw"] = d.get("created_at")
    p["created_at_utc"] = _parse_date(d.get("created_at"))
    p["lang"] = d.get("lang")
    p["likes"] = _int(d.get("favorite_count"))
    p["replies"] = _int(d.get("conversation_count"))
    p["retweets"] = _int(d.get("retweet_count"))
    p["quoted_id"] = (d.get("quoted_tweet") or {}).get("id_str")
    p["reply_to"] = d.get("in_reply_to_screen_name")
    note = (d.get("birdwatch_pivot") or {}).get("subtitle") or {}
    p["community_note"] = note.get("text") if isinstance(note, dict) else None
    for m in d.get("mediaDetails") or []:
        mtype = m.get("type")
        if mtype == "photo":
            p["media"].append({"type": "photo", "url": m.get("media_url_https")})
        elif mtype in ("video", "animated_gif"):
            info = m.get("video_info") or {}
            mp4 = [v for v in info.get("variants") or [] if v.get("content_type") == "video/mp4"]
            mp4.sort(key=lambda v: v.get("bitrate") or 0, reverse=True)
            p["media"].append({
                "type": "gif" if mtype == "animated_gif" else "video",
                "url": mp4[0]["url"] if mp4 else None,
                "poster": m.get("media_url_https"),
                "duration_ms": info.get("duration_millis"),
            })
    return p


def parse_fxtwitter(res: SourceResult) -> dict | None:
    d = _json(res)
    t = (d or {}).get("tweet")
    if not t:
        return None
    p = empty_post()
    p["text"] = t.get("text")
    a = t.get("author") or {}
    p["screen_name"], p["name"] = a.get("screen_name"), a.get("name")
    p["created_at_raw"] = t.get("created_at")
    p["created_at_utc"] = _from_epoch(t.get("created_timestamp")) or _parse_date(t.get("created_at"))
    p["lang"] = t.get("lang")
    for k in METRICS:
        p[k] = _int(t.get(k))
    p["quoted_id"] = (t.get("quote") or {}).get("id")
    p["reply_to"] = t.get("replying_to")
    cn = t.get("community_note")
    p["community_note"] = cn.get("text") if isinstance(cn, dict) else None
    for m in ((t.get("media") or {}).get("all") or []):
        mtype = m.get("type")
        if mtype == "photo":
            p["media"].append({"type": "photo", "url": m.get("url")})
        elif mtype in ("video", "gif"):
            p["media"].append({"type": mtype, "url": m.get("url"),
                               "poster": m.get("thumbnail_url"),
                               "duration_ms": int(m["duration"] * 1000) if m.get("duration") else None})
    return p


def parse_vxtwitter(res: SourceResult) -> dict | None:
    d = _json(res)
    if not d or not (d.get("text") is not None and d.get("tweetID")):
        return None
    p = empty_post()
    p["text"] = d.get("text")
    p["screen_name"], p["name"] = d.get("user_screen_name"), d.get("user_name")
    p["created_at_raw"] = d.get("date")
    p["created_at_utc"] = _from_epoch(d.get("date_epoch")) or _parse_date(d.get("date"))
    p["lang"] = d.get("lang")
    p["likes"], p["retweets"], p["replies"] = (_int(d.get("likes")), _int(d.get("retweets")),
                                                _int(d.get("replies")))
    qrt = d.get("qrtURL") or ""
    m = re.search(r"/status/(\d+)", qrt)
    p["quoted_id"] = m.group(1) if m else None
    p["reply_to"] = d.get("replyingTo")
    for m in d.get("media_extended") or []:
        mtype = {"image": "photo", "video": "video", "gif": "gif"}.get(m.get("type"), m.get("type"))
        p["media"].append({"type": mtype, "url": m.get("url"),
                           "poster": m.get("thumbnail_url"), "duration_ms": m.get("duration_millis")})
    return p


_META_RE = re.compile(r'<meta\s+[^>]*(?:property|name)="(og:[a-z:]+)"[^>]*content="([^"]*)"', re.I)


def parse_x_page(res: SourceResult) -> dict | None:
    """x.com liefert ausgeloggt meist nur eine JS-Hülle. Gespeichert wird sie trotzdem als Beleg;
    falls OG-Tags vorhanden sind, fließt der Text in den Abgleich ein."""
    try:
        html = res.body.decode("utf-8", errors="replace")
    except Exception:
        return None
    meta = {k.lower(): htmllib.unescape(v) for k, v in _META_RE.findall(html)}
    p = empty_post()
    desc = meta.get("og:description")
    if desc:
        p["text"] = desc.strip().strip("“”\"")
    return p


PARSERS = {
    "syndication": parse_syndication,
    "fxtwitter": parse_fxtwitter,
    "vxtwitter": parse_vxtwitter,
    "x_page": parse_x_page,
}


def parse(res: SourceResult) -> dict | None:
    if not res.ok:
        return None
    return PARSERS[res.name](res)


def merge(posts: dict[str, dict | None], order: list[str]) -> dict:
    """Erster nicht-leerer Wert je Feld, in Quell-Priorität. Merkt sich die Herkunft."""
    out = empty_post()
    out["field_source"] = {}
    for key in out:
        if key == "field_source":
            continue
        for name in order:
            p = posts.get(name)
            if not p:
                continue
            v = p.get(key)
            if v not in (None, [], ""):
                out[key] = v
                out["field_source"][key] = name
                break
    return out
