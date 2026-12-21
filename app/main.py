"""Web-Oberfläche und JSON-API."""
from __future__ import annotations

import logging
import os

from fastapi import Depends, FastAPI, Form, Header, HTTPException, Request
from fastapi.responses import (FileResponse, HTMLResponse, JSONResponse, RedirectResponse, Response)
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from starlette.background import BackgroundTask
from starlette.exceptions import HTTPException as StarletteHTTPException

from . import config, ephemeral, jobs, ratelimit, storage
from .capture import parse_lines
from .render import TEMPLATES, env

logging.basicConfig(level=os.getenv("CUSTODY_LOGLEVEL", "INFO"),
                    format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logging.getLogger("fontTools").setLevel(logging.WARNING)
logging.getLogger("weasyprint").setLevel(logging.WARNING)

app = FastAPI(title=config.TOOL_NAME, version=config.VERSION, docs_url="/api/docs", redoc_url=None)
app.mount("/static", StaticFiles(directory=TEMPLATES.parent / "static"), name="static")



if config.EPHEMERAL:
    ephemeral.quiet_logs()      # keine URLs/Handles/Post-IDs in Logs
    ephemeral.wipe()            # Reste eines früheren Laufs entfernen
    ephemeral.start_janitor()


@app.middleware("http")
async def privacy_headers(request: Request, call_next):
    resp = await call_next(request)
    resp.headers.setdefault("Referrer-Policy", "no-referrer")
    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    if request.url.path.startswith(("/jobs/", "/dl/")):
        resp.headers["X-Robots-Tag"] = "noindex, nofollow"
    if config.EPHEMERAL:
        resp.headers["Cache-Control"] = "no-store"
    return resp


if os.getenv("CUSTODY_DEMO") == "1":  # simulierte Quellen, z. B. für UI-Entwicklung ohne Netz
    from tests.mocks import transport as _demo_transport
    jobs.transport_factory = _demo_transport


# ---------------------------------------------------------------- Helfer

def lang_of(request: Request) -> str:
    q = request.query_params.get("lang")
    if q in ("de", "en"):
        return q
    c = request.cookies.get("lang")
    return c if c in ("de", "en") else config.DEFAULT_LANG


def page(request: Request, name: str, default_lang: str | None = None, **ctx) -> HTMLResponse:
    lang = lang_of(request)
    if default_lang and "lang" not in request.query_params and "lang" not in request.cookies:
        lang = default_lang     # z. B. /privacy → Englisch, ohne ein Cookie zu setzen
    html = env.get_template(name).render(request=request, lang=lang, ephemeral=config.EPHEMERAL,
                                         ttl_min=max(1, config.EPHEMERAL_TTL // 60),
                                         legal=config.LEGAL_PAGES, **ctx)
    resp = HTMLResponse(html)
    if request.query_params.get("lang") in ("de", "en"):
        resp.set_cookie("lang", lang, max_age=60 * 60 * 24 * 365, samesite="lax")
    return resp


def operator() -> dict:
    return {"name": config.OPERATOR_NAME.strip(), "email": config.OPERATOR_EMAIL.strip(),
            "address": [l.strip() for l in config.OPERATOR_ADDRESS.split("|") if l.strip()]}


@app.exception_handler(StarletteHTTPException)
async def http_error(request: Request, exc: StarletteHTTPException):
    """API bekommt JSON, Browser eine lesbare Fehlerseite."""
    if request.url.path.startswith("/api/") or "text/html" not in request.headers.get("accept", ""):
        return JSONResponse({"detail": exc.detail}, status_code=exc.status_code,
                            headers=getattr(exc, "headers", None))
    resp = page(request, "error.html", code=exc.status_code, detail=exc.detail)
    resp.status_code = exc.status_code
    for k, v in (getattr(exc, "headers", None) or {}).items():
        resp.headers[k] = v
    return resp


def need_folder(folder: str):
    p = storage.folder_path(folder)
    if not p:
        raise HTTPException(404, "Capture nicht gefunden")
    return p


def persistent_only():
    """Im Ephemeral Mode gibt es keinen Bestand – Index, Detail, Suche, Export: 404."""
    if config.EPHEMERAL:
        raise HTTPException(404, "Im Ephemeral Mode nicht verfügbar")


def api_auth(authorization: str | None = Header(default=None)):
    if config.API_TOKEN and authorization != f"Bearer {config.API_TOKEN}":
        raise HTTPException(401, "Bearer-Token fehlt oder ist falsch")


# ---------------------------------------------------------------- Seiten

@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    items = [] if config.EPHEMERAL else storage.all_captures()
    return page(request, "index.html", recent=items[:8], total=len(items), active=jobs.active())


def guard_capture(request: Request, n: int) -> None:
    """Batch-Obergrenze und Rate-Limit prüfen (429/413 mit verständlicher Meldung)."""
    if config.MAX_BATCH and n > config.MAX_BATCH:
        raise HTTPException(413, f"Höchstens {config.MAX_BATCH} Links pro Auftrag "
                                 f"(max. {config.MAX_BATCH} links per job).")
    ok, wait = ratelimit.allow(ratelimit.client_key(request), n)
    if not ok:
        raise HTTPException(429, f"Zu viele Captures – bitte in {max(1, wait // 60)} min erneut versuchen "
                                 f"(too many captures, retry in {max(1, wait // 60)} min).",
                            headers={"Retry-After": str(wait)})


@app.post("/capture")
def capture_submit(request: Request, urls: str = Form(...)):
    entries, errors = parse_lines(urls)
    if not entries:
        raise HTTPException(400, "Keine gültigen Links/IDs. " + " · ".join(errors[:5]))
    guard_capture(request, len(entries))
    job = jobs.submit(entries, errors)
    return RedirectResponse(f"/jobs/{job.id}", status_code=303)


@app.get("/jobs/{job_id}", response_class=HTMLResponse)
def job_page(request: Request, job_id: str):
    job = jobs.get(job_id)
    if not job:
        raise HTTPException(404, "Auftrag unbekannt (nach Neustart verloren?)")
    if (not config.EPHEMERAL and job.finished and len(job.items) == 1 and job.items[0].folder
            and not job.input_errors):
        return RedirectResponse(f"/capture/{job.items[0].folder}", status_code=303)
    return page(request, "job.html", job=job, dl_available=ephemeral.is_available,
                dl_remaining=ephemeral.remaining)


@app.get("/dl/{token}")
def download(token: str):
    """Ephemeral Mode: ZIP genau einmal ausliefern, danach löschen."""
    res = ephemeral.take(token) if config.EPHEMERAL else None
    if not res or not res.zip_path.exists():
        raise HTTPException(410, "Download abgelaufen oder bereits abgerufen – bitte neu sichern.")
    return FileResponse(res.zip_path, media_type="application/zip", filename=res.filename,
                        background=BackgroundTask(ephemeral.discard, res))


@app.get("/captures", response_class=HTMLResponse, dependencies=[Depends(persistent_only)])
def captures(request: Request, q: str = "", status: str = "", flagged: str = "", tag: str = "",
             handle: str = "", date: str = ""):
    items = storage.all_captures()
    hits = storage.search(items, q, status, flagged, tag, handle, date)
    bad_date = bool(date.strip()) and not storage.DATE_RE.match(date.strip())
    return page(request, "captures.html", items=hits, total=len(items), q=q, status=status,
                handle=handle, date=date, bad_date=bad_date,
                flagged=flagged, tag=tag, tags=storage.all_tags(items))


@app.get("/capture/{folder}", response_class=HTMLResponse, dependencies=[Depends(persistent_only)])
def capture_detail(request: Request, folder: str, verify: int = 0):
    need_folder(folder)
    rec = storage.load_record(folder)
    others = [s for s in storage.all_captures() if s["tweet_id"] == rec["tweet_id"] and s["folder"] != folder]
    check = storage.verify(folder) if verify else None
    return page(request, "capture.html", r=rec, others=others, check=check)


@app.post("/capture/{folder}/annotate", dependencies=[Depends(persistent_only)])
def annotate(folder: str, tags: str = Form(""), note: str = Form("")):
    need_folder(folder)
    storage.write_annotations(folder, tags.split(","), note)
    return RedirectResponse(f"/capture/{folder}", status_code=303)


@app.post("/capture/{folder}/recapture", dependencies=[Depends(persistent_only)])
def recapture(folder: str):
    need_folder(folder)
    rec = storage.load_record(folder)
    job = jobs.submit([(rec["tweet_id"], rec["post"].get("screen_name"), rec["canonical_url"])], [])
    return RedirectResponse(f"/jobs/{job.id}", status_code=303)


@app.get("/capture/{folder}/view", dependencies=[Depends(persistent_only)])
def view(folder: str):
    need_folder(folder)
    return RedirectResponse(f"/capture/{folder}/f/record.html")


@app.get("/capture/{folder}/f/{path:path}", dependencies=[Depends(persistent_only)])
def capture_file(folder: str, path: str):
    root = need_folder(folder).resolve()
    target = (root / path).resolve()
    if root not in target.parents or not target.is_file():
        raise HTTPException(404)
    headers = {"Content-Security-Policy": "default-src 'none'; img-src 'self'; media-src 'self'; style-src 'unsafe-inline'",
               "X-Content-Type-Options": "nosniff"}
    # Rohantworten nie als HTML ausliefern (x_page.html könnte Skripte enthalten)
    media_type = "text/plain; charset=utf-8" if path.startswith("sources/") and path.endswith(".html") else None
    return FileResponse(target, media_type=media_type, headers=headers)


@app.get("/capture/{folder}/zip", dependencies=[Depends(persistent_only)])
def capture_zip(folder: str):
    need_folder(folder)
    return Response(storage.zip_bytes(folder), media_type="application/zip",
                    headers={"Content-Disposition": f'attachment; filename="{folder}.zip"'})


@app.get("/capture/{folder}/pdf", dependencies=[Depends(persistent_only)])
def capture_pdf(folder: str):
    p = need_folder(folder) / "capture.pdf"
    if not p.exists():
        raise HTTPException(404, "Kein PDF (WeasyPrint nicht installiert?)")
    return FileResponse(p, media_type="application/pdf", filename=f"{folder}.pdf")


@app.get("/export/json", dependencies=[Depends(persistent_only)])
def export_json():
    return Response(storage.export_json(storage.all_captures()), media_type="application/json",
                    headers={"Content-Disposition": 'attachment; filename="captures.json"'})


@app.get("/export/csv", dependencies=[Depends(persistent_only)])
def export_csv():
    return Response(storage.export_csv(storage.all_captures()), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": 'attachment; filename="captures.csv"'})


# ---------------------------------------------------------------- API

class CaptureRequest(BaseModel):
    urls: list[str]


@app.post("/api/captures", dependencies=[Depends(api_auth)])
def api_capture(request: Request, body: CaptureRequest):
    entries, errors = parse_lines("\n".join(body.urls))
    if not entries:
        raise HTTPException(400, {"errors": errors})
    guard_capture(request, len(entries))
    return _job_json(jobs.submit(entries, errors))


@app.get("/api/jobs/{job_id}", dependencies=[Depends(api_auth)])
def api_job(job_id: str):
    job = jobs.get(job_id)
    if not job:
        raise HTTPException(404)
    return _job_json(job)


def _job_json(job) -> dict:
    d = job.to_dict()
    for item in d["items"]:
        tok = item.pop("token", None)
        if config.EPHEMERAL:
            ok = ephemeral.is_available(tok)
            item["download_url"] = f"/dl/{tok}" if ok else None
            item["expires_in"] = ephemeral.remaining(tok) if ok else 0
        else:
            item.pop("summary", None)
    return d


@app.get("/api/captures", dependencies=[Depends(api_auth), Depends(persistent_only)])
def api_list(q: str = "", status: str = "", flagged: str = "", tag: str = "", handle: str = "",
             date: str = "", limit: int = 500):
    items = storage.search(storage.all_captures(), q, status, flagged, tag, handle, date)[:limit]
    return JSONResponse([{k: s.get(k) for k in storage.EXPORT_FIELDS} for s in items])


@app.get("/api/captures/{folder}", dependencies=[Depends(api_auth), Depends(persistent_only)])
def api_detail(folder: str):
    need_folder(folder)
    return storage.load_record(folder)


@app.get("/api/captures/{folder}/verify", dependencies=[Depends(api_auth), Depends(persistent_only)])
def api_verify(folder: str):
    need_folder(folder)
    return storage.verify(folder)


@app.get("/datenschutz", response_class=HTMLResponse)
@app.get("/privacy", response_class=HTMLResponse)
def privacy(request: Request):
    if not config.LEGAL_PAGES:
        raise HTTPException(404)
    return page(request, "legal_privacy.html", default_lang="en" if request.url.path == "/privacy" else "de",
                op=operator(), hosting=config.HOSTING,
                authority=config.SUPERVISORY_AUTHORITY, rate_limit=config.RATE_LIMIT,
                rate_window_min=max(1, config.RATE_WINDOW // 60))


@app.get("/impressum", response_class=HTMLResponse)
@app.get("/imprint", response_class=HTMLResponse)
def imprint(request: Request):
    if not config.LEGAL_PAGES:
        raise HTTPException(404)
    return page(request, "legal_imprint.html", default_lang="en" if request.url.path == "/imprint" else "de",
                op=operator())


@app.get("/robots.txt", response_class=Response)
def robots():
    # Auftrags- und Download-Seiten sind privat und kurzlebig – nicht indexieren
    return Response("User-agent: *\nDisallow: /jobs/\nDisallow: /dl/\nDisallow: /api/\n"
                    "Disallow: /capture\n", media_type="text/plain")


@app.get("/healthz")
def healthz():
    return {"ok": True, "version": config.VERSION, "ephemeral": config.EPHEMERAL}
