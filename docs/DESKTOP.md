# Custody als Desktop-App

*[English version](DESKTOP.en.md)*

Die Desktop-App bringt die volle Custody-Oberfläche auf den eigenen Rechner: Bestand mit Suche, Tags, Notizen, Export und Integritätsprüfung. Man braucht weder Docker noch Python noch ein Terminal.

## Installieren und starten

| System | Download | Starten |
|---|---|---|
| Windows 10/11 | `Custody-<version>-windows-x64.zip` | Entpacken, im Ordner `Custody` auf **Custody.exe** doppelklicken |
| macOS 12+ | `Custody-<version>-macos-arm64.zip` (Apple Silicon) bzw. `…-x64.zip` (Intel) | Entpacken, **Custody.app** in „Programme“ ziehen, öffnen |
| Linux | `Custody-<version>-linux-x64.tar.gz` | Entpacken, `Custody/Custody` starten |

Danach passiert Folgendes:
- Der Browser öffnet sich mit Custody.
- Ein kleines Fenster zeigt, dass Custody läuft. Es hat Knöpfe für **„Im Browser öffnen“**, **„Ordner öffnen“** und **„Beenden“**.
- Ein zweiter Doppelklick öffnet nur wieder den Browser.

**Daten:** Alle Captures liegen in `Dokumente/Custody`, oder in `~/Custody`, falls es keinen Dokumente-Ordner gibt. Dort steht auch das Protokoll `custody.log`. Den Ordner kannst du sichern oder kopieren wie jeden anderen.

**Netzwerk:** Custody läuft nur auf `127.0.0.1` und ist von anderen Geräten im Netz nicht erreichbar.

### Erster Start: Warnung des Betriebssystems

Die App ist nicht mit einem kostenpflichtigen Entwicklerzertifikat signiert. Deshalb warnen Windows und macOS beim ersten Start.

- **Windows (SmartScreen):** „Der Computer wurde durch Windows geschützt“ → **Weitere Informationen** → **Trotzdem ausführen**.
- **macOS (Gatekeeper):** „Custody kann nicht geöffnet werden …“ → **OK**. Danach unter **Systemeinstellungen → Datenschutz & Sicherheit** ganz unten **„Dennoch öffnen“** wählen und bestätigen. Alternativ geht es im Terminal mit `xattr -dr com.apple.quarantine /Applications/Custody.app`.
- **Linux:** Falls nötig, die Datei ausführbar machen: `chmod +x Custody/Custody`.

Wer der Datei nicht blind vertrauen will, prüft den SHA-256-Hash des Downloads gegen den Wert auf der Release-Seite.

## Was die Desktop-App kann und was nicht

- **Wie die Server-Version:** alle Quellen, Quellenabgleich, Medien, Manifest, ZIP, Record, Suche, Tags, Notizen, Export und Integritätsprüfung.
- **PDF und OCR:** Beides wird nur genutzt, wenn auf dem Rechner WeasyPrint bzw. Tesseract installiert ist. Ohne sie fehlt nur die `capture.pdf`. Der `record.html` lässt sich im Browser als PDF drucken.
- **Updates:** Es gibt keine automatischen Updates. Eine neue Version lädt man herunter und ersetzt die alte. Die Daten in `Dokumente/Custody` bleiben dabei erhalten.

## Bauen

PyInstaller baut immer nur für das System, auf dem es läuft.

```bash
python3 -m venv .venv && . .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements-desktop.txt
python scripts/build_desktop.py                    # → dist/Custody-<version>-<system>-<arch>.(zip|tar.gz)
```

- **macOS:** Auf dem eigenen Mac ausführen. Das Skript packt die `.app` mit `ditto`, damit Symlinks im Bundle erhalten bleiben. Für einen Build ohne Gatekeeper-Warnung bräuchte es eine Apple-Developer-ID (99 $/Jahr) und eine Notarisierung.
- **Pipeline:** Die GitLab-CI baut Linux und Windows bei jedem Tag `v1.2.3` automatisch, macOS per Klick (eigener Mac als Runner oder GitLab-macOS-Runner). Die Pakete landen mit Prüfsumme in der Package Registry und im GitLab-Release. Einrichtung und Ablauf: [`RELEASE.md`](RELEASE.md).
  - Der Windows-Job nutzt GitLabs gehosteten Windows-Runner, der noch im Beta-Status ist. *Dieser Job ist noch nicht gelaufen.* Der erste Durchlauf zeigt, ob die Python-Installation über Chocolatey wie erwartet funktioniert.
- Für Linux wurde der Build hier getestet: Server, Seiten, Capture und der zweite Start, der nur den Browser öffnet, funktionieren. Das Statusfenster braucht Tcl/Tk, ohne Tk läuft Custody im Terminal weiter.
