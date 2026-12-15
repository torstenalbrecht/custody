# Custody

*[English version](README.en.md)*

Selbst gehostete Beweissicherung für öffentliche X-/Twitter-Posts: Links einfügen (auch als Batch), Rohantworten mehrerer unabhängiger Quellen sichern, gegeneinander abgleichen, Medien herunterladen und alles in einem SHA-256-gehashten Evidence-Paket (ZIP + PDF + HTML-Record) ablegen. Funktional angelehnt an XWhisperer (`searchwhisperer.ai/xarchive`).

Der Name kommt von der **Chain of Custody**, der lückenlos dokumentierten Beweiskette, die ein Beweisstück belastbar macht.

Es braucht keinen X-Login, keinen API-Key und keine Datenbank: Jeder Capture ist ein Ordner.

## Schnellstart

```bash
docker compose up -d --build
# → http://127.0.0.1:8077
```

Ohne Docker:

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt          # für PDF: Pango; für OCR: tesseract + tesseract-ocr-deu
uvicorn app.main:app --reload --port 8077
CUSTODY_DEMO=1 uvicorn app.main:app        # simulierte Quellen, ganz ohne Netz
pytest -q
```

## Funktionen

| Bereich | Was passiert |
|---|---|
| **Neuer Capture** | Mehrere Links oder nackte IDs, eine pro Zeile (x.com, twitter.com, fxtwitter, vxtwitter, `i/web/status`). Doppelte Einträge werden entfernt, ungültige Zeilen gemeldet. Die Einträge laufen nacheinander in einem Hintergrund-Job mit Fortschrittsseite. |
| **Quellen** | `syndication` (Embed-Endpunkt cdn.syndication.twimg.com), `fxtwitter`, `vxtwitter` und `x_page` (die HTML-Antwort von x.com). Jede Antwort wird byte-genau in `sources/` gespeichert, dazu URL, HTTP-Status, Zeitpunkt und relevante Header. |
| **Abgleich / Flags** | `text_differs_between_sources` (URLs, führende @-Mentions und Leerraum werden ignoriert), `count_differs:<likes|replies|retweets|quotes|views>` (mit Toleranz), `author_differs`, `created_at_differs`, `media_count_differs`, `post_unavailable_everywhere`, `source_error:<quelle>` |
| **Medien** | Fotos in Originalgröße (`?name=orig`), Videos und GIFs als MP4 mit der höchsten Bitrate, dazu das Vorschaubild. Ein Größenlimit ist konfigurierbar. |
| **OCR** | Tesseract (deu+eng) auf Fotos und Video-Postern, damit sich Text in Bildern durchsuchen lässt. Er wird als abgeleitet gekennzeichnet. |
| **Community Notes** | Werden aus syndication bzw. fxtwitter übernommen, wenn vorhanden. |
| **Evidence-Paket** | `manifest.json` enthält den SHA-256 jeder Datei, `manifest.sha256` den Hash des Manifests. `SHA256SUMS` lässt sich mit `sha256sum -c` prüfen. Dazu kommen ein eigenständiger `record.html` und `capture.pdf` (WeasyPrint). |
| **Integrität prüfen** | Rechnet alle Hashes neu und meldet fehlende, veränderte oder nicht gelistete Dateien. |
| **Tags & Notiz** | z. B. „Matryoshka“. Sie liegen in `annotations.json` außerhalb des Manifests, ändern also keine Hashes, und sind nicht im ZIP. |
| **Versionen** | „Erneut sichern“ legt einen neuen Capture an. Die Detailseite listet alle Captures desselben Posts (praktisch bei Edits und Löschungen). |
| **Suche** | Drei Felder: Volltext (Text, Name, ID, Tags, Flags, Notiz, OCR – alle Wörter müssen vorkommen), `@handle` (Teiltreffer) und Datum als `JJJJ`, `JJJJ-MM` oder `JJJJ-MM-TT`, das Sicherungs- oder Postdatum trifft. Dazu Filter nach Status, Flags und Tag. Die Felder sind kombinierbar und auch über `/api/captures?q=…&handle=…&date=…` nutzbar. |
| **Export** | `/export/json` und `/export/csv` mit denselben Feldern wie im Original (folder, capture_time_utc, tweet_id, screen_name, name, text, created_at_utc, available_sources, media_count, flags, status, tags, note, ocr_text, manifest_sha256, versions). |
| **Sprache** | DE/EN über `?lang=`, wird als Cookie gespeichert. |

## Ordnerstruktur eines Captures

```
data/captures/20261211T071618Z_handle_2131165522297561368/
├── sources/syndication.json  fxtwitter.json  vxtwitter.json  x_page.html   ← Rohantworten
├── media/photo_01.jpg  video_02.mp4  video_02_poster.jpg
├── ocr.txt               (optional)
├── capture.json          normalisierter Datensatz + Abgleich + Quellen-Metadaten
├── record.html           lesbarer Evidence-Record (offline, relative Medienpfade)
├── capture.pdf
├── manifest.json         SHA-256 + Größe aller obigen Dateien
├── manifest.sha256       Hash von manifest.json  ← diesen einen Wert extern festhalten
├── SHA256SUMS
└── annotations.json      Tags/Notiz (nicht Teil des Beweises)
```

Geschrieben wird zuerst in `.tmp_…` und danach atomar umbenannt, sodass halbe Captures nie im Index landen.

## API

Mit gesetztem `CUSTODY_API_TOKEN` muss jeder Aufruf `Authorization: Bearer <token>` mitschicken. Die interaktive Doku liegt unter `/api/docs`.

```bash
curl -X POST localhost:8077/api/captures -H 'content-type: application/json' \
     -d '{"urls":["https://x.com/user/status/123…"]}'            # → {id, items, finished}
curl localhost:8077/api/jobs/<id>
curl 'localhost:8077/api/captures?q=AfD&flagged=1'
curl localhost:8077/api/captures/<folder>            # kompletter Datensatz inkl. Manifest
curl localhost:8077/api/captures/<folder>/verify
```

Darüber lässt sich z. B. ein Monitor anbinden, der auffällige Posts automatisch sichern lässt.

## Konfiguration (Umgebungsvariablen)

| Variable | Standard | |
|---|---|---|
| `CUSTODY_DATA` | `./data` | Ablage |
| `CUSTODY_SOURCES` | `syndication,fxtwitter,vxtwitter,x_page` | Reihenfolge = Priorität für Text und Medien |
| `CUSTODY_MAX_MEDIA_MB` | `300` | pro Datei |
| `CUSTODY_OCR` / `CUSTODY_OCR_LANGS` | `1` / `deu+eng` | |
| `CUSTODY_PDF` | `1` | |
| `CUSTODY_COUNT_TOL_ABS` / `_REL` | `5` / `0.02` | Toleranz beim Zahlenabgleich |
| `CUSTODY_WORKERS` | `1` | parallele Captures |
| `CUSTODY_API_TOKEN` | leer | |
| `CUSTODY_LANG` | `de` | |
| `CUSTODY_NAME` | `Custody` | Anzeigename |
| `CUSTODY_DEMO` | – | `1` = simulierte Quellen |

## Design

Die Farben kommen von [crisisindata.org](https://crisisindata.org): Papier `#EEF1F3`, Tinte `#1D2430`, Linien `#C9D0D7` und Akzent `#2F6F8F`. Für ok steht `#4E7F2F`, für Flags `#B3302A`, für Community Notes `#A8742A` und für Tags `#6658A6`. Die Schriften sind Archivo (Überschriften und UI) und Literata (Post-Texte). Sie liegen lokal in `app/static/fonts` (Fontsource, SIL OFL), es gibt also keinen externen Font-Abruf. Auch das PDF nutzt sie. Alle Farben stehen als Variablen oben in `app/static/style.css`. Das Icon (zwei verschränkte Kettenglieder, die in ein Prüfsiegel münden) liegt in `docs/icon.svg`, PNG-Versionen daneben.

## Betrieb & Grenzen

- **Zugriffsschutz:** Die Weboberfläche hat keine eigene Anmeldung. Deshalb nur an `127.0.0.1` binden und von außen über Cloudflare Tunnel mit Access, Keycloak oder oauth2-proxy freigeben.
- **Endpunkte:** syndication, fxtwitter und vxtwitter sind inoffiziell und können sich ändern oder blockieren (z. B. 403 durch Cloudflare). Fällt eine Quelle aus, wird das im Record dokumentiert und der Capture läuft trotzdem durch. Ausgeloggt liefert `x_page` meist nur eine JS-Hülle; sie wird trotzdem als Beleg gespeichert.
- **Beweiswert:** Das ist ein privater Capture und keine Bestätigung durch Dritte. Damit der Zeitpunkt belastbar wird, `manifest.sha256` extern festhalten, etwa per RFC-3161-Zeitstempel (z. B. `openssl ts` gegen freetsa.org), per Mail oder in einem Ticket.
- **Rohdaten sicher ausliefern:** `sources/x_page.html` wird als `text/plain` ausgeliefert, und alle Capture-Dateien bekommen eine strikte CSP.
