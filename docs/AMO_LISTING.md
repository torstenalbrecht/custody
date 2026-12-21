# Texte für addons.mozilla.org (AMO)

## Deutsch

**Name:** Custody – Beweissicherung für X-Posts

**Zusammenfassung** (max. 250 Zeichen):
Sichert öffentliche X-Posts als nachprüfbares Evidence-Paket: Rohantworten mehrerer Quellen, Quellenabgleich, Medien und SHA-256-Manifest. Läuft komplett lokal, ohne Konto, ohne Server.

**Beschreibung:**
Posts werden bearbeitet, gelöscht oder bestritten, und ein Screenshot beweist wenig. Custody sichert einen öffentlichen Post so, dass sich später nachprüfen lässt, was wann online stand.

So funktioniert es:
• Auf x.com hat jeder Post einen Knopf „Sichern“. Alternativ geht es per Rechtsklick oder über das Custody-Symbol, auch für mehrere Links auf einmal.
• Custody ruft den Post bei vier unabhängigen Quellen ab und speichert jede Antwort unverändert.
• Die Quellen werden verglichen. Abweichungen wie geänderter Text oder unterschiedliche Zahlen werden markiert.
• Fotos und Videos werden in voller Qualität mitgesichert.
• Alles landet als ZIP im Download-Ordner: mit lesbarem Record, Manifest und SHA-256-Hash jeder Datei, prüfbar mit sha256sum.

Datenschutz: Custody hat kein Konto, keine Statistik und keinen eigenen Server, die Entwickler erhalten keine Daten. Erst wenn du auf „Sichern“ klickst, geht der Link dieses einen Posts an X, fxtwitter.com und vxtwitter.com, um ihn abzurufen, ohne Cookies und ohne deine X-Anmeldung. Gespeichert wird nur in deinem Download-Ordner. Der Quellcode ist offen (AGPL-3.0).

Gedacht für Recherche, Faktencheck, Meldungen nach dem Digital Services Act und die Dokumentation von Hetze und Desinformation. Bitte nicht zur Überwachung von Privatpersonen nutzen.

**Kategorie:** Privacy & Security (alternativ: Social & Communication)
**Tags:** evidence, archive, osint, fact-checking, twitter, x
**Homepage:** https://crisisindata.org/custody
**Support-Website:** https://crisisindata.org/custody/support (englisch: https://crisisindata.org/en/custody/support)
**Support-E-Mail:** custody@torstenalbrecht.com
**Datenschutzerklärung:** https://crisisindata.org/custody/privacy (englisch: https://crisisindata.org/en/custody/privacy). Im Developer Hub unter „Datenschutzerklärung“ als Link eintragen oder den Text dort einfügen.
**Quellcode:** https://gitlab.com/privacy-and-activism/custody
**Lizenz:** GNU Affero General Public License v3.0 or later

Im Developer Hub stehen Homepage und Support-Website unter „Details bearbeiten“ → „Support-Informationen“. Für die englische Fassung des Eintrags lassen sich dort eigene Links je Sprache hinterlegen.

## English

**Name:** Custody – evidence capture for X posts

**Summary** (max. 250 characters):
Captures public X posts as a verifiable evidence package: raw responses from several sources, cross-check, media and a SHA-256 manifest. Runs entirely locally, no account, no server.

**Description:**
Posts get edited, deleted or disputed, and a screenshot proves little. Custody captures a public post so you can later show what was online and when.

How it works:
• On x.com every post gets a "Capture" button. You can also right-click a post or use the Custody toolbar icon, including for several links at once.
• Custody fetches the post from four independent sources and stores every response unaltered.
• It compares the sources and flags discrepancies such as edited text or differing counts.
• Photos and videos are saved in full quality.
• Everything goes into a ZIP in your downloads folder, with a readable record, a manifest and the SHA-256 hash of every file, verifiable with sha256sum.

Privacy: Custody has no account, no analytics and no server of its own; its developers receive no data. Only when you click "Capture" does it send that one post's link to X, fxtwitter.com and vxtwitter.com to fetch it, without cookies or your X login. Results are saved only in your downloads folder. The source code is open (AGPL-3.0).

Made for research, fact-checking, reports under the Digital Services Act and documenting hate speech and disinformation. Please do not use it to monitor private individuals.

## Hinweise für die Prüfung durch Mozilla („Notes to reviewer“)

Data collection is declared as `none`. Custody transmits data only under the user-initiated exception of the add-on policies (section on implicit consent):
1. Transmission happens only directly after a deliberate user action on a clearly labelled control ("Capture" button under a post, context menu "Capture post with Custody", or the popup's "Capture" button).
2. The name ("evidence capture for X posts") and the listing say what is sent and why: the post's link, to fetch that post.
3. The UI states which data goes to which service: the popup shows "Capturing sends the post's link to X, fxtwitter.com and vxtwitter.com, without your X login. Nothing else is transmitted." with a link to the privacy policy, and the button's tooltip says the same.
4. Only the post the user acted on is fetched; no identifiers, analytics, cookies (`credentials: "omit"`) or unrelated data are sent, and nothing is sent to the developer.

Privacy policy: https://crisisindata.org/en/custody/privacy

Custody fetches a single public X post on explicit user action (button, context menu, popup) from:
- cdn.syndication.twimg.com (X's public embed endpoint)
- api.fxtwitter.com and api.vxtwitter.com (public embed services)
- x.com (the post's HTML)
- pbs.twimg.com and video.twimg.com (media)

All requests use `credentials: "omit"`. Responses are hashed (SHA-256), packed into a ZIP (custom stored-ZIP writer in `src/core/zip.js`) and saved via `downloads.download` from a blob URL that is revoked afterwards. Nothing is stored and nothing is sent anywhere else. The content script only adds a button to each post and reads the post's own status link. The code is not bundled or minified; tests are in the GitLab repository (`extension/test`).

## Screenshots

In `docs/amo/`, je 1280 × 800 Pixel, auf Englisch (`-en`) und Deutsch (`-de`). Im Developer Hub unter „Medien“ hochladen. Die Bildunterschriften lassen sich dort je Sprache eintragen:

| Datei | Bildunterschrift (EN) | Bildunterschrift (DE) |
|---|---|---|
| `custody-1-button` | A "Capture" button under every post on x.com | Ein Knopf „Sichern“ unter jedem Post auf x.com |
| `custody-2-popup` | The popup: several links at once, hashes, discrepancies, and what is sent where | Das Popup: mehrere Links, Hashes, Abweichungen und was wohin übertragen wird |
| `custody-3-record` | record.html: metrics, raw responses with SHA-256 and the cross-check of the sources | record.html: Kennzahlen, Rohantworten mit SHA-256 und der Abgleich der Quellen |
| `custody-4-verify` | Verify the package with sha256sum -c | Das Paket mit sha256sum -c prüfen |

Alle Konten, Posts und Zahlen sind erfunden. Die Pakete in den Bildern wurden mit dem Code der Erweiterung erzeugt, die Hashes im Popup und im Terminal stimmen mit den echten Paketen überein.
