# Custody

*[Deutsche Version](README.md)*

**Self-hosted evidence capture for public X/Twitter posts.** Paste links (batch is fine), and Custody fetches every post from several independent public sources and keeps each raw response untouched. It then cross-checks the sources against each other, downloads the media, and seals everything into a SHA-256-hashed evidence package (ZIP + PDF + HTML record). The feature set follows XWhisperer (`searchwhisperer.ai/xarchive`).

It needs no X login, no API key and no database: every capture is a plain folder.

*The name comes from the **chain of custody**: the documented, unbroken trail that makes a piece of evidence hold up.*

## Quick start

```bash
docker compose up -d --build
# → http://127.0.0.1:8077
```

Without Docker:

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt          # PDF needs Pango; OCR needs tesseract (+ language packs)
uvicorn app.main:app --reload --port 8077
CUSTODY_DEMO=1 uvicorn app.main:app        # simulated sources, no network required
pytest -q
```

## Features

| Area | What it does |
|---|---|
| **New capture** | Accepts several links or bare post IDs, one per line: x.com, twitter.com, fxtwitter, vxtwitter and `i/web/status`. Duplicates are removed and invalid lines are reported. Entries run one after another as a background job with a progress page. |
| **Sources** | Queries `syndication` (the embed endpoint cdn.syndication.twimg.com), `fxtwitter`, `vxtwitter` and `x_page` (the HTML x.com returns). Each response is stored byte-for-byte in `sources/` together with its URL, HTTP status, timestamp and relevant headers. |
| **Cross-check / flags** | `text_differs_between_sources` (ignores URLs, leading @mentions and whitespace), `count_differs:<likes|replies|retweets|quotes|views>` (with tolerance), `author_differs`, `created_at_differs`, `media_count_differs`, `post_unavailable_everywhere`, `source_error:<source>` |
| **Media** | Downloads photos at original size (`?name=orig`) and videos/GIFs as MP4 at the highest bitrate, plus their poster image. A per-file size limit is configurable. |
| **OCR** | Runs Tesseract (deu+eng by default) on photos and video posters so that text in images becomes searchable. The result is marked as derived. |
| **Community Notes** | Taken from syndication or fxtwitter when present. |
| **Evidence package** | `manifest.json` holds the SHA-256 of every file and `manifest.sha256` holds the hash of the manifest. `SHA256SUMS` can be checked with `sha256sum -c`. The package also contains a standalone `record.html` and a `capture.pdf` rendered with WeasyPrint. |
| **Verify integrity** | Recomputes every hash and reports missing, modified or unlisted files. |
| **Tags & note** | Free-form tags such as "Matryoshka" plus a note. They are stored in `annotations.json`, outside the manifest, so they never change a hash, and they are left out of the ZIP. |
| **Versions** | "Capture again" creates a new capture. The detail page lists every capture of the same post, which helps with edits and deletions. |
| **Search** | Three fields: full text (text, name, ID, tags, flags, note and OCR; every word must match), `@handle` (partial match) and date as `YYYY`, `YYYY-MM` or `YYYY-MM-DD`, which matches the capture or the post date. Filters for status, flags and tag sit next to the button. All fields combine and are also available through `/api/captures?q=…&handle=…&date=…`. |
| **Export** | `/export/json` and `/export/csv` with the same fields as the original: folder, capture_time_utc, tweet_id, screen_name, name, text, created_at_utc, available_sources, media_count, flags, status, tags, note, ocr_text, manifest_sha256, versions. |
| **Languages** | German and English through `?lang=`, remembered in a cookie. |

## Capture folder layout

```
data/captures/20261211T071618Z_handle_2131165522297561368/
├── sources/syndication.json  fxtwitter.json  vxtwitter.json  x_page.html   ← raw responses
├── media/photo_01.jpg  video_02.mp4  video_02_poster.jpg
├── ocr.txt               (optional)
├── capture.json          normalised record + cross-check + source metadata
├── record.html           human-readable evidence record (offline, relative media paths)
├── capture.pdf
├── manifest.json         SHA-256 + size of every file above
├── manifest.sha256       hash of manifest.json  ← keep this one value somewhere external
├── SHA256SUMS
└── annotations.json      tags/note (not part of the evidence)
```

Captures are written to `.tmp_…` first and then renamed atomically, so a half-finished capture never shows up in the index.

## API

When `CUSTODY_API_TOKEN` is set, every request must send `Authorization: Bearer <token>`. Interactive docs are at `/api/docs`.

```bash
curl -X POST localhost:8077/api/captures -H 'content-type: application/json' \
     -d '{"urls":["https://x.com/user/status/123…"]}'            # → {id, items, finished}
curl localhost:8077/api/jobs/<id>
curl 'localhost:8077/api/captures?q=election&handle=@user&date=2026-12&flagged=1'
curl localhost:8077/api/captures/<folder>            # full record incl. manifest
curl localhost:8077/api/captures/<folder>/verify
```

A monitoring pipeline can use this to have suspicious posts captured automatically.

## Configuration (environment variables)

| Variable | Default | |
|---|---|---|
| `CUSTODY_DATA` | `./data` | storage location |
| `CUSTODY_SOURCES` | `syndication,fxtwitter,vxtwitter,x_page` | order = priority for text and media |
| `CUSTODY_MAX_MEDIA_MB` | `300` | per file |
| `CUSTODY_OCR` / `CUSTODY_OCR_LANGS` | `1` / `deu+eng` | |
| `CUSTODY_PDF` | `1` | |
| `CUSTODY_COUNT_TOL_ABS` / `_REL` | `5` / `0.02` | tolerance for count comparison |
| `CUSTODY_WORKERS` | `1` | parallel captures |
| `CUSTODY_API_TOKEN` | empty | |
| `CUSTODY_LANG` | `de` | default UI language (`de`/`en`) |
| `CUSTODY_NAME` | `Custody` | display name |
| `CUSTODY_DEMO` | – | `1` = simulated sources |

## Design

The colour palette is taken from [crisisindata.org](https://crisisindata.org): paper `#EEF1F3`, ink `#1D2430`, rules `#C9D0D7` and accent `#2F6F8F`. Status colours are ok `#4E7F2F`, flags `#B3302A`, community notes `#A8742A` and tags `#6658A6`. Headings and UI use Archivo, post text uses Literata. Both fonts are self-hosted in `app/static/fonts` (Fontsource, SIL OFL), so no external font requests are made, and the PDF uses them too. All colours are CSS variables at the top of `app/static/style.css`. The icon (two interlocked chain links ending in a verification seal) lives in `docs/icon.svg`, with PNG versions next to it.

## Operations & limitations

- **Access control:** the web UI has no login of its own. Bind it to `127.0.0.1` and expose it only through Cloudflare Tunnel with Access, Keycloak or oauth2-proxy.
- **Endpoints:** syndication, fxtwitter and vxtwitter are unofficial and may change or block requests at any time (e.g. a 403 from Cloudflare). A failed source is documented in the record and the capture still completes. Logged out, `x_page` usually returns only a JavaScript shell; it is stored as evidence anyway.
- **Evidential value:** this is a private capture, not a third-party attestation. To make the capture time hold up, record `manifest.sha256` somewhere external, for example with an RFC 3161 timestamp (`openssl ts` against freetsa.org), an e-mail to yourself or a ticket.
- **Safe serving of raw data:** `sources/x_page.html` is served as `text/plain`, and every capture file is sent with a strict CSP.

## License

Code: choose a licence before publishing (e.g. AGPL-3.0 or MIT). Bundled fonts: SIL Open Font License 1.1 (`app/static/fonts/OFL-*.txt`).
