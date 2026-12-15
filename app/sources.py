"""Abruf der öffentlichen Quellen. Jede Antwort wird byte-genau als Rohbeleg gespeichert."""
from __future__ import annotations

import math
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone

import httpx

from . import config

FILE_NAMES = {
    "syndication": "syndication.json",
    "fxtwitter": "fxtwitter.json",
    "vxtwitter": "vxtwitter.json",
    "x_page": "x_page.html",
}


def utcnow() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


@dataclass
class SourceResult:
    name: str
    url: str
    file: str
    fetched_at: str = ""
    status_code: int | None = None
    ok: bool = False
    error: str | None = None
    content_type: str = ""
    headers: dict = field(default_factory=dict)
    body: bytes = b""

    def meta(self) -> dict:
        d = asdict(self)
        d.pop("body")
        d["bytes"] = len(self.body)
        return d


def _to_base36(x: float, frac_digits: int = 12) -> str:
    """Nachbildung von JavaScripts Number.prototype.toString(36) für positive Floats."""
    digits = "0123456789abcdefghijklmnopqrstuvwxyz"
    ip = int(x)
    fp = x - ip
    s = ""
    while True:
        ip, r = divmod(ip, 36)
        s = digits[r] + s
        if ip == 0:
            break
    if fp > 0:
        s += "."
        for _ in range(frac_digits):
            fp *= 36
            d = int(fp)
            s += digits[d]
            fp -= d
            if fp <= 0:
                break
    return s


def syndication_token(tweet_id: str) -> str:
    """Token wie im öffentlichen Embed-Widget: ((id / 1e15) * π).toString(36) ohne '0' und '.'."""
    raw = _to_base36((int(tweet_id) / 1e15) * math.pi)
    return raw.replace("0", "").replace(".", "")


def source_url(name: str, tweet_id: str, screen_name: str | None) -> str:
    user = screen_name or "i"
    if name == "syndication":
        return (f"https://cdn.syndication.twimg.com/tweet-result?id={tweet_id}"
                f"&lang=en&token={syndication_token(tweet_id)}")
    if name == "fxtwitter":
        return f"https://api.fxtwitter.com/{user}/status/{tweet_id}"
    if name == "vxtwitter":
        return f"https://api.vxtwitter.com/{user}/status/{tweet_id}"
    if name == "x_page":
        return f"https://x.com/{user}/status/{tweet_id}"
    raise ValueError(name)


def _looks_like_challenge(resp: httpx.Response) -> bool:
    server = resp.headers.get("server", "").lower()
    head = resp.content[:4000].lower()
    return "cloudflare" in server or b"just a moment" in head or b"cf-chl" in head


def fetch(client: httpx.Client, name: str, tweet_id: str, screen_name: str | None) -> SourceResult:
    url = source_url(name, tweet_id, screen_name)
    res = SourceResult(name=name, url=url, file=FILE_NAMES[name], fetched_at=utcnow())
    try:
        accept = "text/html" if name == "x_page" else "application/json"
        resp = client.get(url, headers={"Accept": accept})
    except httpx.HTTPError as e:
        res.error = f"network: {type(e).__name__}: {e}"[:300]
        return res
    res.status_code = resp.status_code
    res.content_type = resp.headers.get("content-type", "")
    res.headers = {k: v for k, v in resp.headers.items()
                   if k.lower() in ("date", "content-type", "server", "cf-ray", "x-response-time",
                                    "last-modified", "etag", "age", "x-cache")}
    res.body = resp.content
    if resp.status_code == 200:
        res.ok = True
    elif resp.status_code == 403 and _looks_like_challenge(resp):
        res.error = "403 (möglicherweise Cloudflare-Challenge)"
    elif resp.status_code == 404:
        res.error = "404 (nicht gefunden)"
    else:
        res.error = f"HTTP {resp.status_code}"
    return res


def make_client(transport: httpx.BaseTransport | None = None) -> httpx.Client:
    return httpx.Client(
        timeout=config.HTTP_TIMEOUT,
        follow_redirects=True,
        headers={"User-Agent": config.USER_AGENT, "Accept-Language": "en;q=0.9,de;q=0.8"},
        transport=transport,
    )
