# Custody

*[English version](README.md)*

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
data/captures/20261211T071618Z_handle_1900000000000000099/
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

## Desktop-App

Für alle, die Custody mit Bestand, Suche und Tags auf dem eigenen Rechner nutzen wollen, ohne Docker oder Terminal: Doppelklick, und Custody öffnet sich im Browser. Es gibt Pakete für Windows, macOS und Linux, gebaut mit PyInstaller über `scripts/build_desktop.py` bzw. die GitLab-CI. Installation, Warnungen bei unsignierten Apps und Bauen: [`docs/DESKTOP.md`](docs/DESKTOP.md).

## Browser-Erweiterung für Firefox

Wer keinen Server betreiben will, nutzt die Firefox-Erweiterung in [`extension/`](extension/README.de.md). Damit hat jeder Post auf x.com einen Knopf „Sichern“, dazu gibt es ein Kontextmenü und ein Popup für mehrere Links. Das Evidence-Paket entsteht komplett im Browser und landet als ZIP im Download-Ordner. Es gibt keinen Server, beim Sichern geht nur der Link des Posts an die Quellen X, fxtwitter und vxtwitter. Das Paketformat ist identisch mit dem der Server-Version, Pakete aus der Erweiterung bestehen also auch deren Integritätsprüfung.

## Ephemeral Mode (öffentlicher Betrieb ohne Speicherung)

Mit `CUSTODY_EPHEMERAL=1` speichert Custody nichts dauerhaft. Das ist der Modus für einen öffentlich erreichbaren Dienst.

```bash
docker compose -f compose.ephemeral.yaml up -d --build
```

- **Ablauf:** Jeder Capture läuft in einen temporären Ordner. Daraus wird sofort das Evidence-ZIP gebaut, der Ordner wird gelöscht. Das ZIP liegt `CUSTODY_EPHEMERAL_TTL` Sekunden (Standard: 10 Minuten) zum **einmaligen** Download bereit. Nach dem Abruf oder nach Ablauf der Frist wird es gelöscht, ein zweiter Abruf ergibt `410 Gone`.
- **Abgeschaltet:** Capture-Liste, Detailseiten, Suche, Tags und Notizen, JSON/CSV-Export sowie `GET /api/captures*`. Diese Routen antworten mit 404. `POST /api/captures` und `GET /api/jobs/<id>` funktionieren weiter und liefern pro Eintrag eine einmalige `download_url`.
- **Logs:** Das Zugriffslog von uvicorn und die Anfrage-Logs von httpx sind aus, denn beide enthalten URLs mit Handles und Post-IDs. Die eigenen Logzeilen nennen nur Status und Anzahl der Flags.
- **Arbeitsspeicher:** Bis zum Download liegen nur das ZIP und eine kleine Zusammenfassung (Handle, Status, Flags, Hash) im Speicher. Abgeschlossene Aufträge samt eingegebener Links werden nach Ablauf der Frist vergessen. Beim Start wird das Temp-Verzeichnis geleert.
- **HTTP-Header:** Alle Antworten tragen `Cache-Control: no-store` und `Referrer-Policy: no-referrer`.
- **`compose.ephemeral.yaml`:** Das Container-Dateisystem ist schreibgeschützt, geschrieben wird nur in ein tmpfs im RAM (1 GB). Ein Neustart löscht damit garantiert alles. Videos sind auf 100 MB pro Datei begrenzt, damit der RAM reicht. *Diese Datei wurde syntaktisch geprüft, aber noch nicht als laufender Container getestet.*

**Öffentlich betreiben:** Eine Schritt-für-Schritt-Anleitung für Server, Cloudflare Tunnel und Cloudflare-Einstellungen steht in [`deploy/README.md`](deploy/README.md). Dazu gehören Impressum und Datenschutzerklärung als Seiten der App, Rate-Limit, Batch-Obergrenze und ein Smoke-Test (`deploy/smoketest.py`). Eine Vorlage für die Interessenabwägung liegt in [`docs/interessenabwaegung.md`](docs/interessenabwaegung.md).

**Was der Ephemeral Mode nicht abdeckt** (Aufgabe der Betreiber:innen):
- **Reverse Proxy / Cloudflare:** Deren Logs enthalten weiterhin die Pfade. Die sind aber unkritisch: `/dl/<token>` und `/jobs/<id>` sind Zufallswerte, und die Post-Links gehen per POST im Request-Body raus, nicht in der URL. Bei Cloudflare ist zusätzlich die IP-Adresse der Nutzer:innen zu beachten (Auftragsverarbeitung, USA-Transfer).
- Betreiberangaben für Impressum und Datenschutzerklärung (`deploy/custody.env`) eintragen und die Texte prüfen.
- Eine kurze, dokumentierte Interessenabwägung (Art. 6 Abs. 1 lit. f DSGVO).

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
| `CUSTODY_EPHEMERAL` | `0` | `1` = Ephemeral Mode, siehe oben |
| `CUSTODY_EPHEMERAL_TTL` | `600` | Sekunden bis zur Löschung nicht abgerufener Pakete |
| `CUSTODY_TMP` | System-Temp | Arbeitsverzeichnis im Ephemeral Mode (am besten tmpfs) |
| `CUSTODY_RATE_LIMIT` / `_WINDOW` | `0` / `3600` | höchstens N Posts pro Client und Zeitfenster (0 = aus); IP nur als HMAC im RAM |
| `CUSTODY_MAX_BATCH` | `0` | höchstens N Links pro Auftrag (0 = unbegrenzt) |
| `CUSTODY_LEGAL_PAGES` | `1` im Ephemeral Mode | Impressum und Datenschutzerklärung (`/impressum`, `/datenschutz`, `/imprint`, `/privacy`) |
| `CUSTODY_OPERATOR_NAME` / `_ADDRESS` / `_EMAIL` | – | Betreiberangaben für die Rechtstexte; Adresszeilen mit `\|` trennen |

## Design

Die Farben kommen von [crisisindata.org](https://crisisindata.org): Papier `#EEF1F3`, Tinte `#1D2430`, Linien `#C9D0D7` und Akzent `#2F6F8F`. Für ok steht `#4E7F2F`, für Flags `#B3302A`, für Community Notes `#A8742A` und für Tags `#6658A6`. Die Schriften sind Archivo (Überschriften und UI) und Literata (Post-Texte). Sie liegen lokal in `app/static/fonts` (Fontsource, SIL OFL), es gibt also keinen externen Font-Abruf. Auch das PDF nutzt sie. Alle Farben stehen als Variablen oben in `app/static/style.css`. Das Icon (zwei verschränkte Kettenglieder, die in ein Prüfsiegel münden) liegt in `docs/icon.svg`, PNG-Versionen daneben.

## Verantwortungsvolle Nutzung

Custody ist für die **Beweissicherung** gedacht: Desinformation, Hetze, Drohungen und Aussagen von öffentlicher Relevanz festhalten, bevor sie bearbeitet oder gelöscht werden. Es ist kein Werkzeug, um einzelne Privatpersonen zu überwachen oder Profile über sie anzulegen.

- **Datenschutz:** Wer Custody betreibt, speichert personenbezogene Daten der Post-Autor:innen und ist dafür nach DSGVO verantwortlich. Dazu gehören ein klarer Zweck (z. B. Dokumentation für Recherche, Meldung oder Anzeige), eine Rechtsgrundlage, Zugriffsschutz und ein Löschkonzept.
- **Plattformbedingungen:** Die genutzten Endpunkte sind inoffiziell. Ob ihre Nutzung mit den Bedingungen von X vereinbar ist, liegt in der Verantwortung der Betreiber:innen.
- **Urheberrecht:** Gesicherte Medien bleiben Werke ihrer Urheber:innen. Für die Weitergabe von Evidence-Paketen gelten die üblichen Grenzen, etwa Zitatrecht und Berichterstattung.
- **Kein Rechtsrat:** Diese Hinweise ersetzen keine rechtliche Beratung.

## Betrieb & Grenzen

- **Zugriffsschutz:** Die Weboberfläche hat keine eigene Anmeldung. Deshalb nur an `127.0.0.1` binden und von außen über Cloudflare Tunnel mit Access, Keycloak oder oauth2-proxy freigeben.
- **Endpunkte:** syndication, fxtwitter und vxtwitter sind inoffiziell und können sich ändern oder blockieren (z. B. 403 durch Cloudflare). Fällt eine Quelle aus, wird das im Record dokumentiert und der Capture läuft trotzdem durch. Ausgeloggt liefert `x_page` meist nur eine JS-Hülle; sie wird trotzdem als Beleg gespeichert.
- **Beweiswert:** Das ist ein privater Capture und keine Bestätigung durch Dritte. Damit der Zeitpunkt belastbar wird, `manifest.sha256` extern festhalten, etwa per RFC-3161-Zeitstempel (z. B. `openssl ts` gegen freetsa.org), per Mail oder in einem Ticket.
- **Rohdaten sicher ausliefern:** `sources/x_page.html` wird als `text/plain` ausgeliefert, und alle Capture-Dateien bekommen eine strikte CSP.

## Releases

Tests laufen bei jedem Push. Ein Tag `v1.2.3` baut Desktop-Apps für Windows, macOS und Linux sowie die Firefox-Erweiterung (signiert über addons.mozilla.org) und legt ein GitLab-Release mit Prüfsummen an. Siehe [`docs/RELEASE.md`](docs/RELEASE.md).

## Lizenz

Copyright © 2026 Torsten Albrecht

Custody ist freie Software unter der **GNU Affero General Public License, Version 3 oder später** (siehe [`LICENSE`](LICENSE)). Wer eine veränderte Fassung als Dienst über ein Netzwerk anbietet, muss den Nutzer:innen den Quellcode dieser Fassung zugänglich machen.

Die mitgelieferten Schriften Archivo und Literata stehen unter der SIL Open Font License 1.1 (`app/static/fonts/OFL-*.txt`).

