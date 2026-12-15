"""Simulierte Quellen für Tests und für den Demo-Modus (CUSTODY_DEMO=1)."""
from __future__ import annotations

import io
import json
from datetime import datetime, timezone

import httpx


def _jpeg(color=(30, 110, 80)) -> bytes:
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (640, 360), color)
    d = ImageDraw.Draw(img)
    d.rectangle([40, 120, 600, 240], fill=(255, 255, 255))
    d.text((60, 160), "BEISPIELBILD 2026", fill=(0, 0, 0))
    buf = io.BytesIO()
    img.save(buf, "JPEG")
    return buf.getvalue()


POSTS = {
    # id: (screen_name, name, text_syn, text_fx, likes_syn, likes_fx, media, created)
    "1900000000000000001": ("beispiel_konto", "Beispiel Konto",
                            "Das ist ein öffentlicher Beispielpost mit Bild. https://t.co/abc",
                            "Das ist ein öffentlicher Beispielpost mit Bild.", 5162, 5164, "photo",
                            "2026-12-10T23:13:50.000Z"),
    "1900000000000000002": ("andere_stimme", "Andere Stimme",
                            "Ursprünglicher Wortlaut vor der Bearbeitung.",
                            "Bearbeiteter Wortlaut nach dem Edit.", 120, 480, "video",
                            "2026-12-09T08:00:00.000Z"),
}


def handler(request: httpx.Request) -> httpx.Response:
    url = str(request.url)
    host = request.url.host
    if host == "pbs.twimg.com":
        return httpx.Response(200, content=_jpeg(), headers={"content-type": "image/jpeg"})
    if host == "video.twimg.com":
        return httpx.Response(200, content=b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 2000,
                              headers={"content-type": "video/mp4"})
    tid = request.url.params.get("id") or url.rstrip("/").split("/")[-1]
    post = POSTS.get(tid)
    if host == "cdn.syndication.twimg.com":
        if not post:
            return httpx.Response(200, json={"__typename": "TweetTombstone"})
        sn, name, text, _, likes, _, media, created = post
        md = []
        if media == "photo":
            md = [{"type": "photo", "media_url_https": "https://pbs.twimg.com/media/ABC.jpg"}]
        else:
            md = [{"type": "video", "media_url_https": "https://pbs.twimg.com/ext_tw_video_thumb/1/pu/img/x.jpg",
                   "video_info": {"duration_millis": 6100, "variants": [
                       {"content_type": "video/mp4", "bitrate": 832000, "url": "https://video.twimg.com/a/lo.mp4"},
                       {"content_type": "video/mp4", "bitrate": 2176000, "url": "https://video.twimg.com/a/hi.mp4"},
                       {"content_type": "application/x-mpegURL", "url": "https://video.twimg.com/a/pl.m3u8"}]}}]
        return httpx.Response(200, json={
            "__typename": "Tweet", "id_str": tid, "text": text, "lang": "de",
            "created_at": created, "favorite_count": likes, "conversation_count": 757,
            "user": {"screen_name": sn, "name": name}, "mediaDetails": md,
            "birdwatch_pivot": {"subtitle": {"text": "Das Video ist KI-generiert (Beispiel-Note)."}}
            if media == "video" else None})
    if host == "api.fxtwitter.com":
        if not post:
            return httpx.Response(404, json={"code": 404, "message": "NOT_FOUND"})
        sn, name, _, text, _, likes, media, created = post
        mall = ([{"type": "photo", "url": "https://pbs.twimg.com/media/ABC.jpg"}] if media == "photo" else
                [{"type": "video", "url": "https://video.twimg.com/a/hi.mp4", "duration": 6.1,
                  "thumbnail_url": "https://pbs.twimg.com/ext_tw_video_thumb/1/pu/img/x.jpg"}])
        return httpx.Response(200, json={"code": 200, "message": "OK", "tweet": {
            "id": tid, "text": text,
            "created_timestamp": int(datetime.strptime(created, "%Y-%m-%dT%H:%M:%S.000Z").replace(tzinfo=timezone.utc).timestamp()),
            "author": {"screen_name": sn, "name": name}, "likes": likes, "retweets": 1777,
            "replies": 757, "quotes": 236, "views": 121904, "bookmarks": 368, "lang": "de",
            "media": {"all": mall}}})
    if host == "api.vxtwitter.com":
        return httpx.Response(403, content=b"<html><title>Just a moment...</title></html>",
                              headers={"server": "cloudflare", "content-type": "text/html"})
    if host == "x.com":
        return httpx.Response(200, content=b"<!DOCTYPE html><html><head><title>X</title></head>"
                                           b"<body><noscript>JavaScript is not available.</noscript></body></html>",
                              headers={"content-type": "text/html"})
    return httpx.Response(404)


def transport() -> httpx.MockTransport:
    return httpx.MockTransport(handler)


if __name__ == "__main__":
    print(json.dumps(list(POSTS)))
