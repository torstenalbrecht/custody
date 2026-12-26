# Custody

*[Deutsche Version](README.de.md)*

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
data/captures/20261211T071618Z_handle_1900000000000000099/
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

## Desktop app

For anyone who wants Custody with an archive, search and tags on their own computer, without Docker or a terminal: double-click and Custody opens in the browser. Packages for Windows, macOS and Linux are built with PyInstaller via `scripts/build_desktop.py` or GitLab CI. Installation, warnings for unsigned apps and building: [`docs/DESKTOP.en.md`](docs/DESKTOP.en.md).

## Firefox browser extension

If you don't want to run a server, use the Firefox extension in [`extension/`](extension/README.md). It adds a "Capture" button to every post on x.com, plus a context menu and a popup for several links. The evidence package is built entirely in the browser and saved as a ZIP in your downloads folder. There is no server; only the post's link goes to the sources X, fxtwitter and vxtwitter when you capture it. The package format is identical to the server version's, so packages from the extension also pass its integrity check.

## Ephemeral mode (public service without storage)

With `CUSTODY_EPHEMERAL=1`, Custody stores nothing permanently. This is the mode for a publicly reachable service.

```bash
docker compose -f compose.ephemeral.yaml up -d --build
```

- **Flow:** each capture runs in a temporary folder. The evidence ZIP is built from it immediately and the folder is deleted. The ZIP stays available for a **single** download for `CUSTODY_EPHEMERAL_TTL` seconds (default: 10 minutes). It is deleted after the download or when the time is up, and a second request returns `410 Gone`.
- **Disabled:** capture list, detail pages, search, tags and notes, JSON/CSV export and `GET /api/captures*`. These routes return 404. `POST /api/captures` and `GET /api/jobs/<id>` keep working and return a single-use `download_url` per item.
- **Logs:** the uvicorn access log and httpx's request logs are switched off, because both contain URLs with handles and post IDs. Custody's own log lines only mention status and the number of flags.
- **Memory:** until the download, only the ZIP and a small summary (handle, status, flags, hash) are kept. Finished jobs, including the links that were entered, are forgotten once the time is up. The temp directory is wiped at startup.
- **HTTP headers:** every response carries `Cache-Control: no-store` and `Referrer-Policy: no-referrer`.
- **`compose.ephemeral.yaml`:** the container filesystem is read-only and writes go only to an in-RAM tmpfs (1 GB), so a restart is guaranteed to wipe everything. Videos are capped at 100 MB per file to keep RAM use in check. *This file has been syntax-checked but not yet tested as a running container.*

**Running it publicly:** a step-by-step guide for the server, Cloudflare Tunnel and Cloudflare settings is in [`deploy/README.md`](deploy/README.md) (German). It covers the legal notice and privacy policy as pages of the app, rate limit, batch cap and a smoke test (`deploy/smoketest.py`). A template for the balancing of interests (German) is in [`docs/interessenabwaegung.md`](docs/interessenabwaegung.md).

**What ephemeral mode does not cover** (the operator's job):
- **Reverse proxy / Cloudflare:** their logs still contain the paths. These are harmless, though: `/dl/<token>` and `/jobs/<id>` are random values, and the post links are sent by POST in the request body, not in the URL. With Cloudflare, also consider the users' IP addresses (processor agreement, transfer to the US).
- Fill in the operator details for the legal notice and privacy policy (`deploy/custody.env`) and review the texts.
- A short, documented balancing of interests (Art. 6(1)(f) GDPR).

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
| `CUSTODY_EPHEMERAL` | `0` | `1` = ephemeral mode, see above |
| `CUSTODY_EPHEMERAL_TTL` | `600` | seconds until undownloaded packages are deleted |
| `CUSTODY_TMP` | system temp | working directory in ephemeral mode (ideally tmpfs) |
| `CUSTODY_RATE_LIMIT` / `_WINDOW` | `0` / `3600` | at most N posts per client and window (0 = off); IP only as an HMAC in memory |
| `CUSTODY_MAX_BATCH` | `0` | at most N links per job (0 = unlimited) |
| `CUSTODY_LEGAL_PAGES` | `1` in ephemeral mode | legal notice and privacy policy (`/impressum`, `/datenschutz`, `/imprint`, `/privacy`) |
| `CUSTODY_OPERATOR_NAME` / `_ADDRESS` / `_EMAIL` | – | operator details for the legal pages; separate address lines with `\|` |

## Design

The colour palette is taken from [crisisindata.org](https://crisisindata.org): paper `#EEF1F3`, ink `#1D2430`, rules `#C9D0D7` and accent `#2F6F8F`. Status colours are ok `#4E7F2F`, flags `#B3302A`, community notes `#A8742A` and tags `#6658A6`. Headings and UI use Archivo, post text uses Literata. Both fonts are self-hosted in `app/static/fonts` (Fontsource, SIL OFL), so no external font requests are made, and the PDF uses them too. All colours are CSS variables at the top of `app/static/style.css`. The icon (two interlocked chain links ending in a verification seal) lives in `docs/icon.svg`, with PNG versions next to it.

## Responsible use

Custody is meant for **preserving evidence**: capturing disinformation, hate speech, threats and statements of public interest before they are edited or deleted. It is not a tool for monitoring or profiling individual private persons.

- **Data protection:** whoever runs Custody stores personal data of the posts' authors and is responsible for it under the GDPR (or the law that applies to them). That means a clear purpose (e.g. documentation for research, reporting or a criminal complaint), a legal basis, access control and a deletion policy.
- **Platform terms:** the endpoints used are unofficial. Whether using them is compatible with X's terms is the operator's responsibility.
- **Copyright:** captured media remain the works of their authors. Sharing evidence packages is subject to the usual limits, such as quotation rights and news reporting.
- **No legal advice:** these notes are not a substitute for legal advice.

## Operations & limitations

- **Access control:** the web UI has no login of its own. Bind it to `127.0.0.1` and expose it only through Cloudflare Tunnel with Access, Keycloak or oauth2-proxy.
- **Endpoints:** syndication, fxtwitter and vxtwitter are unofficial and may change or block requests at any time (e.g. a 403 from Cloudflare). A failed source is documented in the record and the capture still completes. Logged out, `x_page` usually returns only a JavaScript shell; it is stored as evidence anyway.
- **Evidential value:** this is a private capture, not a third-party attestation. To make the capture time hold up, record `manifest.sha256` somewhere external, for example with an RFC 3161 timestamp (`openssl ts` against freetsa.org), an e-mail to yourself or a ticket.
- **Safe serving of raw data:** `sources/x_page.html` is served as `text/plain`, and every capture file is sent with a strict CSP.

## Releases

Tests run on every push. A `v1.2.3` tag builds the desktop apps for Windows, macOS and Linux plus the Firefox extension (signed via addons.mozilla.org) and creates a GitLab release with checksums. See [`docs/RELEASE.md`](docs/RELEASE.md) (German).

## License

Copyright © 2026 Torsten Albrecht

Custody is free software under the **GNU Affero General Public License, version 3 or later** (see [`LICENSE`](LICENSE)). Anyone who offers a modified version as a service over a network must make that version's source code available to its users.

The bundled fonts Archivo and Literata are licensed under the SIL Open Font License 1.1 (`app/static/fonts/OFL-*.txt`).

