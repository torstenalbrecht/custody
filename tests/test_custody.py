import json

import pytest

from app import config


@pytest.fixture()
def data_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "CAPTURES_DIR", tmp_path / "captures")
    monkeypatch.setattr(config, "PDF_ENABLED", False)   # schneller; PDF wird separat getestet
    monkeypatch.setattr(config, "OCR_ENABLED", False)
    return tmp_path / "captures"


def test_parse_input():
    from app.capture import InputError, parse_input, parse_lines
    assert parse_input("https://x.com/foo_bar/status/1234567890123456789?s=20") == ("1234567890123456789", "foo_bar")
    assert parse_input("twitter.com/Foo/statuses/123456789") == ("123456789", "Foo")
    assert parse_input("https://x.com/i/web/status/123456789") == ("123456789", None)
    assert parse_input("https://fxtwitter.com/a/status/987654321") == ("987654321", "a")
    assert parse_input("  1234567890123  ") == ("1234567890123", None)
    with pytest.raises(InputError):
        parse_input("https://example.com/x")
    ok, err = parse_lines("123456789\n\n# Kommentar\nmüll\nhttps://x.com/a/status/123456789")
    assert [e[0] for e in ok] == ["123456789"] and len(err) == 1


def test_token_shape():
    from app.sources import syndication_token
    tok = syndication_token("1900000000000000099")
    assert tok and "0" not in tok and "." not in tok and tok.isalnum()


def test_crosscheck_tolerance():
    from app.crosscheck import crosscheck
    from app.normalize import empty_post
    a, b = empty_post(), empty_post()
    a.update(text="Hallo Welt https://t.co/x", likes=1000, replies=10)
    b.update(text="@someone Hallo   Welt", likes=1010, replies=40)
    flags, _ = crosscheck([], {"syndication": a, "fxtwitter": b})
    assert "text_differs_between_sources" not in flags      # URLs/Mentions/Whitespace ignoriert
    assert "count_differs:likes" not in flags               # 1 % → innerhalb Toleranz
    assert "count_differs:replies" in flags


def test_full_capture_and_tamper(data_dir):
    from app import storage
    from app.capture import run_capture
    from tests.mocks import transport
    folder = run_capture("1900000000000000002", transport=transport(), captures_dir=data_dir)
    rec = json.loads((data_dir / folder / "capture.json").read_text())
    assert rec["status"] == "live"
    assert "text_differs_between_sources" in rec["flags"] and "count_differs:likes" in rec["flags"]
    assert rec["post"]["community_note"]
    assert rec["media"][0]["file"] == "media/video_01.mp4"                     # beste Bitrate
    assert rec["available_sources"] == ["syndication", "fxtwitter"]
    vx = next(s for s in rec["sources"] if s["name"] == "vxtwitter")
    assert "Cloudflare" in vx["error"]
    assert storage.verify(folder)["ok"]
    # Annotationen ändern keine Hashes
    storage.write_annotations(folder, ["Matryoshka"], "Notiz")
    assert storage.verify(folder)["ok"]
    # Manipulation wird erkannt
    (data_dir / folder / "sources" / "syndication.json").write_text("{}")
    res = storage.verify(folder)
    assert not res["ok"] and res["problems"][0]["path"] == "sources/syndication.json"


def test_unavailable(data_dir):
    from app.capture import run_capture
    from tests.mocks import transport
    folder = run_capture("1234567890123", transport=transport(), captures_dir=data_dir)
    rec = json.loads((data_dir / folder / "capture.json").read_text())
    assert rec["status"] == "unavailable" and rec["flags"] == ["post_unavailable_everywhere"]


def test_pdf(data_dir, monkeypatch):
    pytest.importorskip("weasyprint")
    monkeypatch.setattr(config, "PDF_ENABLED", True)
    from app.capture import run_capture
    from tests.mocks import transport
    folder = run_capture("1900000000000000001", transport=transport(), captures_dir=data_dir)
    assert (data_dir / folder / "capture.pdf").read_bytes()[:4] == b"%PDF"
    manifest = json.loads((data_dir / folder / "manifest.json").read_text())
    assert "capture.pdf" in [f["path"] for f in manifest["files"]]


def test_web_and_api(data_dir):
    import time
    from fastapi.testclient import TestClient
    from app import jobs
    from app.main import app
    from tests.mocks import transport
    jobs.transport_factory = transport
    c = TestClient(app)
    r = c.post("/api/captures", json={"urls": ["https://x.com/beispiel_konto/status/1900000000000000001", "kaputt"]})
    assert r.status_code == 200 and len(r.json()["input_errors"]) == 1
    job_id = r.json()["id"]
    for _ in range(50):
        j = c.get(f"/api/jobs/{job_id}").json()
        if j["finished"]:
            break
        time.sleep(0.1)
    folder = j["items"][0]["folder"]
    assert folder
    assert c.get("/").status_code == 200
    assert "beispiel_konto" in c.get("/captures?q=Beispielpost").text
    assert c.get(f"/capture/{folder}").status_code == 200
    assert c.get(f"/capture/{folder}/zip").headers["content-type"] == "application/zip"
    assert c.get(f"/capture/{folder}/f/../../etc/passwd").status_code == 404
    assert c.get("/capture/..%2F..%2Fetc").status_code == 404
    assert c.get("/export/csv").text.startswith("﻿folder,")
    assert c.get(f"/api/captures/{folder}/verify").json()["ok"]


def test_search_handle_and_date():
    from app.storage import search
    items = [
        {"text": "Hallo", "screen_name": "Beispiel_Konto", "name": "", "tweet_id": "1", "tags": [], "flags": [],
         "note": "", "ocr_text": "", "status": "live", "capture_time_utc": "2026-12-14T10:00:00Z",
         "created_at_utc": "2026-11-30T09:00:00Z"},
        {"text": "Welt", "screen_name": "andere", "name": "", "tweet_id": "2", "tags": ["Matryoshka"], "flags": [],
         "note": "", "ocr_text": "", "status": "live", "capture_time_utc": "2026-12-10T10:00:00Z",
         "created_at_utc": "2026-12-09T09:00:00Z"},
    ]
    assert [s["tweet_id"] for s in search(items, handle="@beispiel")] == ["1"]
    assert [s["tweet_id"] for s in search(items, date="2026-11-30")] == ["1"]     # Postdatum
    assert [s["tweet_id"] for s in search(items, date="2026-12-10")] == ["2"]     # Sicherungsdatum
    assert len(search(items, date="2026-12")) == 2
    assert len(search(items, date="kaputt")) == 2                                 # ungültig → ignoriert
    assert [s["tweet_id"] for s in search(items, q="matryoshka", handle="andere", date="2026-12")] == ["2"]


def test_ephemeral_mode(tmp_path, monkeypatch, caplog):
    import io
    import logging
    import time
    import zipfile
    from fastapi.testclient import TestClient
    from app import ephemeral, jobs
    from app.main import app
    from tests.mocks import transport

    monkeypatch.setattr(config, "EPHEMERAL", True)
    monkeypatch.setattr(config, "TMP_DIR", tmp_path / "tmp")
    monkeypatch.setattr(config, "CAPTURES_DIR", tmp_path / "captures")
    monkeypatch.setattr(config, "PDF_ENABLED", False)
    monkeypatch.setattr(config, "OCR_ENABLED", False)
    jobs.transport_factory = transport
    ephemeral.wipe()
    ephemeral.quiet_logs()
    c = TestClient(app)
    caplog.set_level(logging.INFO)

    tid = "1900000000000000002"
    r = c.post("/api/captures", json={"urls": [f"https://x.com/andere_stimme/status/{tid}"]})
    job_id = r.json()["id"]
    for _ in range(50):
        j = c.get(f"/api/jobs/{job_id}").json()
        if j["finished"]:
            break
        time.sleep(0.1)
    item = j["items"][0]
    assert item["state"] == "done" and item["folder"] is None and item["download_url"]
    assert item["summary"]["flags"] and item["expires_in"] > 0

    # Nichts im dauerhaften Speicher, Capture-Ordner im Temp-Verzeichnis schon gelöscht
    assert not (tmp_path / "captures").exists() or not any((tmp_path / "captures").iterdir())
    assert [p.suffix for p in (tmp_path / "tmp").iterdir()] == [".zip"]

    # Jobseite zeigt den Download, Startseite den Hinweis, Bestand ist weg
    assert "/dl/" in c.get(f"/jobs/{job_id}").text
    assert "Ephemeral" in c.get("/").text
    for url in ["/captures", "/export/csv", "/export/json", "/api/captures"]:
        assert c.get(url).status_code == 404, url
    assert c.get("/").headers["cache-control"] == "no-store"

    # Download: gültiges Evidence-ZIP, genau einmal
    d = c.get(item["download_url"])
    assert d.status_code == 200
    z = zipfile.ZipFile(io.BytesIO(d.content))
    assert any(n.endswith("manifest.json") for n in z.namelist())
    assert c.get(item["download_url"]).status_code == 410
    assert not list((tmp_path / "tmp").iterdir())          # Datei nach dem Senden gelöscht

    # Logs ohne Post-ID und Handle
    # (Anfragen des Test-Clients an "testserver" selbst zählen nicht – die gibt es im Betrieb nicht)
    logtext = "\n".join(rec.getMessage() for rec in caplog.records if "testserver" not in rec.getMessage())
    assert tid not in logtext and "andere_stimme" not in logtext

    # Fertige Aufträge werden vergessen
    assert jobs.purge_finished(0) >= 1 and jobs.get(job_id) is None


def test_ephemeral_expiry(tmp_path, monkeypatch):
    from app import ephemeral
    from tests.mocks import transport
    monkeypatch.setattr(config, "EPHEMERAL", True)
    monkeypatch.setattr(config, "TMP_DIR", tmp_path / "tmp")
    monkeypatch.setattr(config, "PDF_ENABLED", False)
    monkeypatch.setattr(config, "OCR_ENABLED", False)
    monkeypatch.setattr(config, "EPHEMERAL_TTL", 0)
    ephemeral.wipe()
    res = ephemeral.run("1900000000000000001", None, transport=transport())
    assert res.zip_path.exists()
    import time; time.sleep(0.01)
    assert ephemeral.purge() == 1 and not res.zip_path.exists()
    assert ephemeral.take(res.token) is None


def test_rate_limit_batch_and_legal(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient
    from app import jobs, ratelimit
    from app.main import app
    from tests.mocks import transport
    monkeypatch.setattr(config, "CAPTURES_DIR", tmp_path / "captures")
    monkeypatch.setattr(config, "PDF_ENABLED", False)
    monkeypatch.setattr(config, "OCR_ENABLED", False)
    monkeypatch.setattr(config, "RATE_LIMIT", 3)
    monkeypatch.setattr(config, "MAX_BATCH", 2)
    monkeypatch.setattr(config, "LEGAL_PAGES", True)
    monkeypatch.setattr(config, "OPERATOR_NAME", "Erika Musterfrau")
    monkeypatch.setattr(config, "OPERATOR_ADDRESS", "Musterweg 1|30159 Hannover")
    jobs.transport_factory = transport
    ratelimit.reset()
    c = TestClient(app)
    ip = {"CF-Connecting-IP": "203.0.113.7"}
    ids = ["1900000000000000001", "1900000000000000002", "1234567890123"]

    assert c.post("/api/captures", json={"urls": ids}, headers=ip).status_code == 413   # > MAX_BATCH
    assert c.post("/api/captures", json={"urls": ids[:2]}, headers=ip).status_code == 200
    r = c.post("/api/captures", json={"urls": ids[:2]}, headers=ip)                     # 2+2 > 3
    assert r.status_code == 429 and int(r.headers["retry-after"]) > 0
    assert c.post("/api/captures", json={"urls": ids[:1]}, headers=ip).status_code == 200  # 3 von 3
    other = {"CF-Connecting-IP": "198.51.100.9"}
    assert c.post("/api/captures", json={"urls": ids[:1]}, headers=other).status_code == 200
    # Formular bekommt eine HTML-Fehlerseite statt JSON
    r = c.post("/capture", data={"urls": ids[0]}, headers={**ip, "Accept": "text/html"})
    assert r.status_code == 429 and "<html" in r.text
    # Keine IP im Speicher, nur HMAC
    assert "203.0.113.7" not in repr(ratelimit._hits)

    # Rechtstexte: Betreiberdaten, fehlende Angaben sichtbar markiert, kein Cookie beim bloßen Aufruf
    r = c.get("/datenschutz")
    assert "Erika Musterfrau" in r.text and "Musterweg 1" in r.text and "CUSTODY_OPERATOR_EMAIL" in r.text
    assert "set-cookie" not in r.headers
    assert "Privacy policy" in c.get("/privacy").text and "Impressum" in c.get("/impressum").text
    assert "/robots.txt" and "Disallow: /dl/" in c.get("/robots.txt").text
    monkeypatch.setattr(config, "LEGAL_PAGES", False)
    assert c.get("/impressum").status_code == 404
    ratelimit.reset()


def test_desktop_helpers(tmp_path, monkeypatch):
    from app import desktop
    monkeypatch.setenv("CUSTODY_LANG", "de")
    assert desktop.system_lang() == "de"
    monkeypatch.setenv("CUSTODY_LANG", "en-GB")
    assert desktop.system_lang() == "en"
    monkeypatch.setenv("CUSTODY_DATA", str(tmp_path / "daten"))
    assert desktop.data_home() == tmp_path / "daten"
    lock = tmp_path / "lock.json"
    assert desktop.running_instance(lock) is None                       # keine Sperrdatei
    lock.write_text('{"url": "http://127.0.0.1:9/"}')
    assert desktop.running_instance(lock) is None                       # niemand antwortet
    assert 1024 < desktop.free_port() < 65536


def test_check_text_and_numbers_follow_record_language():
    from app.i18n import check_text, fmt_num
    c = {"check": "likes", "ok": True, "detail": "likes stimmen überein: …",
         "data": {"values": {"syndication": 2318, "fxtwitter": 2331}}}
    assert check_text("en", c) == "match: syndication 2,318 · fxtwitter 2,331"
    assert check_text("de", c) == "stimmen überein: syndication 2.318 · fxtwitter 2.331"
    a = {"check": "availability", "ok": True, "data": {"sources": ["syndication", "fxtwitter"], "failed": ["vxtwitter"]}}
    assert check_text("en", a) == "Available from: syndication, fxtwitter; failed: vxtwitter"
    # ältere Captures ohne strukturierte Daten behalten ihren Text
    assert check_text("en", {"check": "text", "ok": False, "detail": "alt"}) == "alt"
    assert fmt_num(184220, "en") == "184,220" and fmt_num(184220, "de") == "184.220"
