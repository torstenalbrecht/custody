#!/usr/bin/env python3
"""Smoke-Test für eine laufende Custody-Instanz (nur Python-Standardbibliothek).

    python3 deploy/smoketest.py https://custody.torstenalbrecht.com
    python3 deploy/smoketest.py http://127.0.0.1:8077 https://x.com/jack/status/20

Sichert einen öffentlichen Post über die API, lädt das ZIP herunter (Ephemeral Mode) bzw.
liest den Datensatz (normaler Modus) und prüft alle SHA-256-Hashes gegen das Manifest.
Exit-Code 0 = alles in Ordnung.
"""
import hashlib
import io
import json
import os
import sys
import time
import urllib.error
import urllib.request
import zipfile

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8077").rstrip("/")
POST = sys.argv[2] if len(sys.argv) > 2 else "https://x.com/jack/status/20"
TOKEN = os.getenv("CUSTODY_API_TOKEN", "")


def call(method, path, body=None):
    req = urllib.request.Request(BASE + path, method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json", "Accept": "application/json",
                                          **({"Authorization": f"Bearer {TOKEN}"} if TOKEN else {})})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.status, r.read(), dict(r.headers)


def ok(msg):
    print(f"  ✓ {msg}")


def fail(msg):
    print(f"  ✗ {msg}")
    sys.exit(1)


print(f"Custody-Smoke-Test gegen {BASE}")
_, body, _ = call("GET", "/healthz")
health = json.loads(body)
ok(f"healthz: Version {health['version']}, Ephemeral Mode {'an' if health.get('ephemeral') else 'aus'}")

_, body, _ = call("POST", "/api/captures", {"urls": [POST]})
job = json.loads(body)
ok(f"Auftrag {job['id']} angelegt")
for _ in range(120):
    _, body, _ = call("GET", f"/api/jobs/{job['id']}")
    job = json.loads(body)
    if job["finished"]:
        break
    time.sleep(1)
else:
    fail("Auftrag nach 120 s nicht fertig")
item = job["items"][0]
if item["state"] != "done":
    fail(f"Capture fehlgeschlagen: {item.get('error')}")
ok("Capture fertig")

if health.get("ephemeral"):
    _, data, headers = call("GET", item["download_url"])
    z = zipfile.ZipFile(io.BytesIO(data))
    root = z.namelist()[0].split("/")[0]
    manifest_bytes = z.read(f"{root}/manifest.json")
    manifest = json.loads(manifest_bytes)
    stored = z.read(f"{root}/manifest.sha256").decode().split()[0]
    if hashlib.sha256(manifest_bytes).hexdigest() != stored:
        fail("manifest.sha256 passt nicht zu manifest.json")
    for f in manifest["files"]:
        if hashlib.sha256(z.read(f"{root}/{f['path']}")).hexdigest() != f["sha256"]:
            fail(f"Hash stimmt nicht: {f['path']}")
    ok(f"ZIP ({len(data) // 1024} KB, {len(manifest['files'])} Dateien) – alle Hashes stimmen")
    sources = {s["name"]: ("ok" if s["ok"] else (s.get("error") or s.get("status_code"))) for s in manifest["sources"]}
    ok(f"Quellen: {sources}")
    try:
        call("GET", item["download_url"])
        fail("zweiter Download war möglich – sollte 410 sein")
    except urllib.error.HTTPError as e:
        if e.code != 410:
            fail(f"zweiter Download: HTTP {e.code}, erwartet 410")
        ok("zweiter Download abgelehnt (410) – Paket gelöscht")
    if headers.get("Cache-Control", headers.get("cache-control")) != "no-store":
        fail("Cache-Control: no-store fehlt")
    ok("Cache-Control: no-store gesetzt")
else:
    _, body, _ = call("GET", f"/api/captures/{item['folder']}/verify")
    v = json.loads(body)
    if not v["ok"]:
        fail(f"Integritätsprüfung: {v['problems']}")
    ok(f"Integritätsprüfung: {v['files_checked']} Dateien in Ordnung")

print("Alles in Ordnung.")
