# Releases über die Pipeline

Die Pipeline (`.gitlab-ci.yml`) baut bei jedem Versions-Tag alle Pakete:

| Job | Runner | Ergebnis |
|---|---|---|
| `extension:build` | GitLab (Linux) | `custody-<v>.zip` – unsigniertes Paket für addons.mozilla.org |
| `extension:sign` | GitLab (Linux) | `custody-firefox-<v>.xpi` – von Mozilla signiert, direkt installierbar |
| `desktop:linux` | GitLab (Linux) | `Custody-<v>-linux-x64.tar.gz` |
| `desktop:windows` | GitLab (Windows, `saas-windows-medium-amd64`) | `Custody-<v>-windows-x64.zip` |
| `desktop:macos` | eigener Mac oder GitLab-macOS | `Custody-<v>-macos-arm64.zip` (per Klick) |
| `release` | GitLab (Linux) | GitLab-Release mit allen Download-Links (per Klick) |

Jede Datei landet mit einer `.sha256` in der **Package Registry** (Bereitstellen → Paket-Registry → `custody`). Dort läuft sie nicht ab, anders als Job-Artefakte (90 Tage).

## Einmalige Einrichtung

1. **CI/CD einschalten:** Einstellungen → Allgemein → Sichtbarkeit, Projektfunktionen → „CI/CD“ aktivieren. Dort auch prüfen, dass die „Paket-Registry“ an ist.
2. **Tags schützen:** Einstellungen → Repository → Geschützte Tags → `v*`, damit nur du Releases auslösen kannst und geschützte Variablen in Tag-Pipelines verfügbar sind.
3. **AMO-Zugang (für die signierte .xpi):**
   - Auf https://addons.mozilla.org/developers/addon/api/key/ einen API-Schlüssel erzeugen.
   - In GitLab unter Einstellungen → CI/CD → Variablen anlegen, jeweils **geschützt** und **maskiert**:
     - `WEB_EXT_API_KEY` = JWT-Aussteller (`user:…`)
     - `WEB_EXT_API_SECRET` = JWT-Geheimnis
   - Ohne diese Variablen wird `extension:sign` einfach übersprungen.
4. **Optional `AMO_CHANNEL`:**
   - `unlisted` (Standard): Mozilla signiert automatisch in wenigen Minuten. Die .xpi kommt ins Release, die Erweiterung ist aber nicht im Add-on-Katalog.
   - `listed`: Die Version wird bei addons.mozilla.org eingereicht und von Mozilla geprüft. Die Pipeline wartet nicht darauf, und es entsteht keine .xpi im Release, weil Firefox die Erweiterung selbst aus dem Katalog aktualisiert. Die **erste** gelistete Einreichung machst du am besten von Hand im Developer Hub (Beschreibung, Screenshots, Kategorie, siehe `docs/AMO_LISTING.md`). Danach kann die Pipeline übernehmen.
   - Eine Versionsnummer gibt es pro Add-on nur einmal, über beide Kanäle hinweg. Du entscheidest dich also pro Version für einen Kanal.

## macOS

GitLab stellt gehostete macOS-Runner nur in Premium/Ultimate oder über das Programm **GitLab for Open Source** bereit. Custody steht unter AGPL und ist öffentlich, kann sich also dafür bewerben: https://about.gitlab.com/solutions/open-source/join/

**Variante A – dein MacBook als Runner** (kostenlos, sofort):

```bash
brew install gitlab-runner python@3.12
# In GitLab: Einstellungen → CI/CD → Runner → „Neuer Projekt-Runner“
#   Plattform macOS, Tag: custody-macos, „Jobs ohne Tags ausführen“ AUS
gitlab-runner register --url https://gitlab.com --token <glrt-…>   # Executor: shell
gitlab-runner run        # nur laufen lassen, wenn du einen Build willst
```

Den Runner richtest du am besten im **normalen Benutzerkonto** ein, nicht im Admin-Konto. Er braucht keine Administratorrechte.

**Variante B – GitLab-macOS-Runner** (nach Freischaltung): CI/CD-Variable `MACOS_RUNNER_TAG` = `saas-macos-medium-m1` setzen.

Der Job `desktop:macos` startet in beiden Fällen nur per Klick, damit eine Tag-Pipeline nicht stehen bleibt, wenn gerade kein Mac bereitsteht.

## Ein Release machen

```bash
python scripts/version.py set 1.1.0       # setzt die Version in App, Erweiterung und Manifest
python scripts/version.py check v1.1.0    # Gegenprobe
git commit -am "chore: release 1.1.0"
git tag v1.1.0
git push && git push --tags
```

Dann in GitLab unter Build → Pipelines:

1. Warten, bis Tests und Builds grün sind. `version:check` bricht ab, wenn Tag und Dateien nicht zusammenpassen.
2. Optional `desktop:macos` per ▶ starten (Mac-Runner muss laufen).
3. `release` per ▶ starten. Der Job sammelt alle hochgeladenen Dateien dieser Version und legt das Release unter Bereitstellen → Releases an.

Pipelines ohne Tag (manuell über „Pipeline ausführen“) bauen die Pakete nur als Job-Artefakte, laden nichts in die Registry und erzeugen kein Release. Das eignet sich zum Testen.

## Hinweise

- Die Desktop-Apps sind nicht kommerziell signiert. Windows SmartScreen und macOS Gatekeeper warnen beim ersten Start (siehe `docs/DESKTOP.md`). Für eine Apple-Notarisierung bräuchtest du ein Apple-Developer-Konto (99 $/Jahr). Das lässt sich später in `desktop:macos` ergänzen.
- Der Windows-Runner von GitLab ist als Beta gekennzeichnet und verbraucht Compute-Minuten schneller als Linux (Faktor 2). Ein Build dauert etwa 5–10 Minuten.
