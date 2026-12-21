# Interessenabwägung nach Art. 6 Abs. 1 lit. f DSGVO

**Verarbeitungstätigkeit:** Betrieb des öffentlichen Dienstes Custody (custody.torstenalbrecht.com) im Ephemeral Mode
**Verantwortlicher:** Torsten Albrecht
**Stand:** Dezember 2026 – *Entwurf, vor Inbetriebnahme prüfen und anpassen*

> Diese Vorlage ist keine Rechtsberatung. Sie hält die Überlegungen fest, damit du sie auf Nachfrage
> (Betroffene, Aufsichtsbehörde) belegen kannst (Rechenschaftspflicht, Art. 5 Abs. 2 DSGVO).

## 1. Beschreibung der Verarbeitung

| | |
|---|---|
| **Betroffene** | (a) Verfasser:innen öffentlicher Posts auf X; (b) Nutzer:innen des Dienstes |
| **Daten (a)** | Name, Benutzername, Post-Text, Zeitpunkt, Bilder/Videos, Reaktionszahlen, ggf. Community Note, Inhalte der Quellantworten |
| **Daten (b)** | IP-Adresse (über Cloudflare; in der App nur als HMAC im RAM für das Rate-Limit), eingegebene Links, optional Sprach-Cookie |
| **Quellen** | Öffentliche Endpunkte von X (cdn.syndication.twimg.com, x.com, pbs/video.twimg.com), FxTwitter, vxTwitter |
| **Empfänger** | Die Nutzerin bzw. der Nutzer, der den Capture auslöst (Download); Auftragsverarbeiter: Hetzner (Hosting), Cloudflare (Reverse Proxy) |
| **Speicherdauer** | Capture-Ordner: Sekunden (sofort nach dem Packen gelöscht). ZIP: bis zum ersten Download, höchstens 10 Minuten. Eingegebene Links: 10 Minuten nach Auftragsende. Rate-Limit-Hash: 1 Stunde. Keine Zugriffs-Logs. |

## 2. Berechtigte Interessen

1. **Beweissicherung gegen Desinformation, Hetze und Drohungen.** Öffentliche Posts werden häufig bearbeitet oder gelöscht, sobald sie Gegenstand von Kritik, Meldungen oder Ermittlungen werden. Screenshots sind leicht zu fälschen und haben deshalb wenig Beweiswert. Ein nachprüfbarer Beleg (Rohantworten mehrerer Quellen plus SHA-256-Manifest) dient
   - Betroffenen von Hetze für Meldungen nach dem Digital Services Act und für Strafanzeigen,
   - Recherche und Faktencheck,
   - der zivilgesellschaftlichen Dokumentation (z. B. AfD-Monitor, Crisis in Data).
2. **Meinungs- und Informationsfreiheit** (Art. 11 GRCh) der Nutzer:innen und der Öffentlichkeit, die sich mit öffentlichen Äußerungen auseinandersetzen will.
3. **Sicherer Betrieb** des Dienstes (Rate-Limit, Abwehr von Missbrauch).

Das sind rechtlich anerkannte Interessen; die Verarbeitung dient ihnen unmittelbar.

## 3. Erforderlichkeit

- Ohne Abruf der Post-Daten ist keine Beweissicherung möglich. Mildere, gleich geeignete Mittel gibt es nicht: Ein Screenshot oder Link bietet keinen nachprüfbaren Beleg, und eine reine Browser-Version kann Videos und den Embed-Endpunkt von X nicht abrufen (getestet Dezember 2026).
- **Datenminimierung:**
  - Es wird nur der einzelne angefragte Post gesichert, keine Profile, Timelines oder Antworten.
  - Es gibt keinen Index, keine Suche und keine Speicherung über den Download hinaus.
  - Es wird keine Verknüpfung zwischen Nutzer:in und gesichertem Post gespeichert.

## 4. Interessen und Erwartungen der Betroffenen

**Verfasser:innen (a):**
- Sie haben die Posts selbst öffentlich gemacht. Eine Weiterverbreitung und Dokumentation öffentlicher Äußerungen ist für sie absehbar; Posts auf X werden regelmäßig zitiert, eingebettet und archiviert (Internet Archive, archive.today).
- Die Eingriffstiefe ist gering: Die Daten werden nicht dauerhaft gespeichert, nicht ausgewertet, nicht veröffentlicht und nicht zu Profilen verknüpft.
- Ein schutzwürdiges Interesse, dass eine einmal öffentlich getätigte Äußerung nicht belegt werden kann, ist im Regelfall nicht anzuerkennen. Das gilt insbesondere bei rechtswidrigen Inhalten.
- **Risiko:** Missbrauch zur Belästigung oder Überwachung von Privatpersonen. **Gegenmaßnahmen:**
  - Rate-Limit (30 Posts pro Stunde) und Batch-Obergrenze (10)
  - keine Profil- oder Timeline-Funktion
  - Nutzungshinweis in der README („Responsible use“)
  - der Dienst stellt nichts öffentlich bereit
- **Besondere Kategorien** (Art. 9 DSGVO) können in Posts enthalten sein, etwa politische Meinungen. Art. 9 Abs. 2 lit. e (offensichtlich öffentlich gemacht) ist einschlägig. Die Verarbeitung ist flüchtig und zweckgebunden.

**Nutzer:innen (b):**
- Sie nutzen den Dienst freiwillig. Verarbeitet wird nur das technisch Nötige.
- Es gibt kein Tracking. Die IP-Adresse wird nur als HMAC mit wechselndem Schlüssel und nur flüchtig gehalten.

## 5. Abwägung und Ergebnis

Die berechtigten Interessen an der Beweissicherung öffentlicher Äußerungen überwiegen. Dafür sprechen die
- geringe Eingriffstiefe (flüchtig, kein Bestand, keine Profilbildung),
- Selbstveröffentlichung durch die Betroffenen,
- technisch durchgesetzte Datenminimierung.

Die Verarbeitung ist auf Art. 6 Abs. 1 lit. f DSGVO gestützt.

**Informationspflicht gegenüber den Verfasser:innen (Art. 14):** Eine individuelle Information wäre unmöglich oder unverhältnismäßig: Es entsteht kein Bestand, und eine Kontaktaufnahme erforderte zusätzliche Verarbeitung. Deshalb gilt Art. 14 Abs. 5 lit. b. Als Ausgleich ist die Datenschutzerklärung öffentlich abrufbar und der Quellcode offen.

**Widerspruch (Art. 21):** Wegen der Flüchtigkeit liegen nach spätestens 10 Minuten keine Daten mehr vor. Künftige Abrufe einzelner Posts lassen sich nicht sinnvoll sperren, ohne gerade dafür eine Liste mit Personendaten anzulegen.

## 6. Technische und organisatorische Maßnahmen

- Ephemeral Mode: Temp-Ordner, einmaliger Download, automatische Löschung nach Frist, Löschung beim Start
- Container-Dateisystem schreibgeschützt, Schreibzugriffe nur in ein tmpfs im RAM
- Keine Zugriffs-Logs. Anwendungs-Logs ohne Handles und Post-IDs; Logs ausgehender Anfragen (httpx) abgeschaltet
- Rate-Limit mit HMAC statt IP-Adresse; `Cache-Control: no-store`, `Referrer-Policy: no-referrer`, `noindex` für Auftrags- und Download-Seiten
- Kein öffentlicher Port: Zugang nur über Cloudflare Tunnel, Container bindet an 127.0.0.1
- Verträge zur Auftragsverarbeitung mit Hetzner und Cloudflare
- Offener Quellcode (AGPL-3.0)

## 7. Offene Punkte

- [ ] Prüfen, ob für Teile der Nutzung (Recherche, Berichterstattung) das Medienprivileg nach Art. 85 DSGVO i. V. m. Landesrecht greift. Das ist in Deutschland für zivilgesellschaftliche Akteure nicht eindeutig geklärt; diese Abwägung trägt auch ohne Medienprivileg.
- [ ] Bedingungen von X zu automatisierten Abrufen (unabhängig vom Datenschutz).
- [ ] Wiedervorlage bei wesentlichen Änderungen (neue Quellen, Speicherung, Funktionen), spätestens nach 12 Monaten.
