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
    tok = syndication_token("2131165522297561368")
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
