# Custody für Firefox

*[English version](README.en.md)*

Die Browser-Erweiterung von Custody ist für alle gedacht, die keinen Server betreiben wollen. Sie sichert öffentliche X-Posts direkt im eigenen Firefox als nachprüfbares Evidence-Paket. Es gibt keinen Server, kein Konto und keine Installation außer der Erweiterung selbst.

## Benutzung

- **Knopf am Post:** Auf x.com hat jeder Post in der Aktionsleiste einen Knopf **„Sichern“**.
- **Kontextmenü:** Rechtsklick auf einen Post-Link oder auf eine Post-Seite → **„Post mit Custody sichern“**.
- **Symbolleiste:** Klick auf das Custody-Symbol. Das Feld ist mit dem aktuellen Post vorbelegt, und man kann mehrere Links einfügen, einen pro Zeile.

Jedes Paket landet als ZIP im Download-Ordner unter `Custody/`. Das Popup zeigt die Captures der laufenden Sitzung mit Status, Flags und Manifest-Hash.

## Was im Paket steckt

Das Paketformat ist dasselbe wie bei der Server-Version:
- **Rohantworten** von Syndication, FxTwitter, vxTwitter und x.com, byte-genau gespeichert
- **Medien:** Fotos in Originalgröße, Videos in höchster Bitrate
- **Daten und Abgleich:** `capture.json` mit Quellenabgleich und Flags
- **Lesbarer Record:** `record.html`, im Browser über „Drucken → Als PDF speichern“ auch als PDF ablegbar
- **Hashes:** `manifest.json`, `manifest.sha256` und `SHA256SUMS`, prüfbar mit `sha256sum -c SHA256SUMS`

Pakete aus der Erweiterung lassen sich auch in eine Custody-Server-Instanz legen. Ein entpacktes Paket in `data/captures/` erscheint im Index und besteht die Integritätsprüfung.

**Unterschiede zur Server-Version:** Es gibt kein OCR und kein fertiges PDF (stattdessen druckbarer Record). Medien sind auf 200 MB pro Datei begrenzt, und es gibt keinen Bestand und keine Suche. Wer das braucht, nutzt die Server-Version.

## Datenschutz

- **Sparsame Übertragung:** Die Erweiterung sendet keine Daten an die Entwickler. Beim Sichern geht nur der Link des Posts an die Quellen (X, fxtwitter, vxtwitter), ohne Cookies und ohne X-Anmeldung. Popup und Tooltip des Knopfs sagen das. Damit sind Mozillas Bedingungen für vom Nutzer ausgelöste Übertragungen erfüllt, und das Manifest erklärt `data_collection_permissions: none`. Datenschutzerklärung: https://crisisindata.org/custody/privacy
- **Ohne Anmeldung:** Alle Abrufe laufen mit `credentials: "omit"`. Die eigene X-Anmeldung wird nie mitgeschickt, gesichert wird also die öffentliche Sicht.
- **Keine Speicherung:** Die Erweiterung legt nichts dauerhaft ab. Die Liste im Popup existiert nur im Arbeitsspeicher, bis Firefox die Erweiterung schlafen legt oder neu startet.
- **Knopf auf x.com:** Das Skript dort liest nur den Link des jeweiligen Posts.
- **Berechtigungen:**
  - Zugriff auf x.com, twitter.com, cdn.syndication.twimg.com, pbs.twimg.com, video.twimg.com, api.fxtwitter.com und api.vxtwitter.com
  - `downloads` zum Speichern des ZIPs
  - `menus` für das Kontextmenü

Zieht man die Berechtigungen in `about:addons` zurück, zeigt das Popup einen Knopf, um sie erneut zu erteilen.

## Entwickeln und testen

```bash
cd extension
npm test                 # Node-Tests: Kernlogik, ZIP, Hintergrund mit nachgebildeter Firefox-API
npx web-ext lint         # Mozillas Prüfung (0 Fehler, 0 Warnungen)
npx web-ext run          # startet einen frischen Firefox mit geladener Erweiterung
npx web-ext build        # → dist/custody-1.0.0.zip
```

Zum schnellen Ausprobieren ohne web-ext: `about:debugging` → *Dieser Firefox* → *Temporäres Add-on laden* → `extension/manifest.json` auswählen. Die Erweiterung bleibt dann bis zum Neustart von Firefox geladen.

Voraussetzung ist Firefox 140 oder neuer, auf Android 142.

## Veröffentlichen

Firefox installiert dauerhaft nur von Mozilla signierte Erweiterungen. Dafür gibt es zwei Wege, beide mit einem kostenlosen Konto auf addons.mozilla.org (AMO):

1. **Gelistet auf AMO (empfohlen für normale Nutzer:innen):** Das Paket `dist/custody-1.0.0.zip` unter *Developer Hub → Submit a New Add-on → On this site* hochladen. Nach der Prüfung durch Mozilla ist Custody im Add-on-Store mit einem Klick installierbar und aktualisiert sich automatisch. Texte für den Eintrag stehen in [`../docs/AMO_LISTING.md`](../docs/AMO_LISTING.md).
2. **Unlisted, also selbst verteilt:** `npx web-ext sign --channel=unlisted --api-key=… --api-secret=…` liefert eine signierte `.xpi`, die du z. B. als GitLab-Release anbietest. Die API-Schlüssel gibt es im Developer Hub unter *Manage API Keys*.

Der Code ist weder gebündelt noch minifiziert. Mozilla braucht deshalb keinen separaten Quellcode-Upload.
