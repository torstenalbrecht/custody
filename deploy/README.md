# Custody öffentlich betreiben: custody.torstenalbrecht.com

Ausrollen im Ephemeral Mode auf einem Server mit Docker und `cloudflared` als Systemdienst. Cloudflare Tunnel ist dabei der einzige Zugang von außen. Der Container lauscht nur auf `127.0.0.1:8077`.

## 1. Vorab (einmalig)

- [ ] **Auftragsverarbeitung mit Hetzner** abschließen: im Hetzner-Kundenkonto im Bereich „Auftragsverarbeitung“ bzw. „AVV“. Darauf verweist die Datenschutzerklärung.
- [ ] **Auftragsverarbeitung mit Cloudflare:** Laut Cloudflare ist die Customer DPA Teil des Hauptvertrags (cloudflare.com/dpa). Lege dir die aktuelle Fassung als PDF zu den Unterlagen.
- [ ] **Postfach** für die Kontaktadresse aus dem Impressum anlegen, z. B. `custody@torstenalbrecht.com`.
- [ ] **Interessenabwägung** (`docs/interessenabwaegung.md`) lesen, anpassen und für dich ablegen.

## 2. Container starten

```bash
sudo mkdir -p /opt/custody && sudo chown "$USER" /opt/custody
git clone https://gitlab.com/powertothepeople/custody.git /opt/custody
cd /opt/custody

cp deploy/custody.env.example deploy/custody.env
nano deploy/custody.env          # Name, Adresse (Zeilen mit | trennen), E-Mail

docker compose -f compose.ephemeral.yaml up -d --build
curl -s http://127.0.0.1:8077/healthz      # → {"ok":true,"version":"1.0.0","ephemeral":true}
python3 deploy/smoketest.py http://127.0.0.1:8077
```

Der Smoke-Test sichert einen echten öffentlichen Post (`x.com/jack/status/20`), lädt das ZIP und prüft alle Hashes. Er prüft auch, dass ein zweiter Download abgelehnt wird. Er zeigt außerdem, welche Quellen von deinem Server aus antworten. Wenn eine einzelne Quelle 403 liefert, ist das normal.

Ist Port 8077 auf dem Server schon belegt, änderst du in `compose.ephemeral.yaml` die linke Zahl unter `ports`.

## 3. Cloudflare Tunnel

**Lokal verwalteter Tunnel** (`/etc/cloudflared/config.yml`): Eintrag oberhalb der abschließenden 404-Regel ergänzen.

```yaml
ingress:
  # … bestehende Dienste …
  - hostname: custody.torstenalbrecht.com
    service: http://127.0.0.1:8077
  - service: http_status:404
```

```bash
cloudflared tunnel route dns <TUNNEL-NAME-ODER-ID> custody.torstenalbrecht.com
sudo cloudflared tunnel ingress validate
sudo systemctl restart cloudflared
```

**Im Dashboard verwalteter Tunnel:** In Zero Trust → Networks → Tunnels → dein Tunnel → *Public Hostname* → *Add*:
- Subdomain `custody`, Domain `torstenalbrecht.com`
- Typ `HTTP`, URL `127.0.0.1:8077`

## 4. Cloudflare-Einstellungen für torstenalbrecht.com

Die Datenschutzerklärung verspricht „keine externen Skripte, keine weiteren Cookies“. Damit das stimmt, darf Cloudflare nichts in die Seite einbauen:

- [ ] **Web Analytics / Real User Monitoring** für diesen Hostnamen aus. Es fügt sonst ein Beacon-Skript ein.
- [ ] **Rocket Loader** aus, **E-Mail-Adressen verschleiern** (Scrape Shield) aus. Beides fügt Skripte ein.
- [ ] **Bot Fight Mode** aus. Er setzt das Cookie `__cf_bm`. Willst du ihn behalten, musst du die Datenschutzerklärung ergänzen.
- [ ] **Cache-Regel:** Für `custody.torstenalbrecht.com/*` *Bypass cache* setzen. Custody sendet zwar `Cache-Control: no-store`, aber so ist es eindeutig.
- [ ] **SSL/TLS:** Den Modus *Full* brauchst du beim Tunnel nicht, aber *Always Use HTTPS* sollte an sein.
- [ ] Optional: eine **WAF-Rate-Limiting-Regel** für `POST /capture` und `POST /api/captures` als zweite Sperre vor dem Limit in der App.

## 5. Abnahme von außen

```bash
python3 deploy/smoketest.py https://custody.torstenalbrecht.com
curl -sI https://custody.torstenalbrecht.com/ | grep -i -E 'cache-control|referrer-policy|set-cookie'
```

Erwartet: `cache-control: no-store` und `referrer-policy: no-referrer`, aber **kein** `set-cookie`.

Danach im Browser prüfen:
- [ ] `/impressum` und `/datenschutz` zeigen keine roten `[CUSTODY_…]`-Platzhalter mehr.
- [ ] Die Logs enthalten keine Handles und Post-IDs: `docker compose -f compose.ephemeral.yaml logs --tail 50` zeigt nur Zeilen wie `Capture fertig (live, 0 Flags)`.

## 6. Aktualisieren

```bash
cd /opt/custody && git pull
docker compose -f compose.ephemeral.yaml up -d --build
python3 deploy/smoketest.py http://127.0.0.1:8077
```

Ein Neustart löscht alle noch nicht abgerufenen Pakete, denn sie liegen nur im tmpfs. Das ist so gewollt.

## Grenzen

- **RAM:** Das tmpfs ist auf 1 GB begrenzt, Videos auf 100 MB pro Datei. Bei 30 Posts pro Stunde und Client und 10 Minuten Frist reicht das für normale Nutzung. Läuft das tmpfs voll, schlägt der einzelne Capture mit einer Fehlermeldung fehl, der Dienst läuft weiter.
- **Quellen:** Die Endpunkte sind inoffiziell. Fällt eine Quelle dauerhaft aus, steht das im Smoke-Test und im Record. Mit `CUSTODY_SOURCES` in `compose.ephemeral.yaml` lässt sich die Liste anpassen.
- **Eine Instanz:** Aufträge und Download-Tokens liegen im Arbeitsspeicher eines Prozesses. Betreibe deshalb nicht mehrere Replikas hinter einem Load Balancer.
