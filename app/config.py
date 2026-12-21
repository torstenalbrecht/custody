"""Zentrale Konfiguration – alles über Umgebungsvariablen steuerbar."""
import os
from pathlib import Path

TOOL_NAME = os.getenv("CUSTODY_NAME", "Custody")
VERSION = "1.0.0"

DATA_DIR = Path(os.getenv("CUSTODY_DATA", "./data")).resolve()
CAPTURES_DIR = DATA_DIR / "captures"

USER_AGENT = os.getenv(
    "CUSTODY_UA",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36",
)
HTTP_TIMEOUT = float(os.getenv("CUSTODY_TIMEOUT", "20"))
MAX_MEDIA_BYTES = int(os.getenv("CUSTODY_MAX_MEDIA_MB", "300")) * 1024 * 1024

# Quellen in Prioritätsreihenfolge (erste verfügbare liefert Text/Medien für den Record)
SOURCES = [s.strip() for s in os.getenv(
    "CUSTODY_SOURCES", "syndication,fxtwitter,vxtwitter,x_page").split(",") if s.strip()]

OCR_ENABLED = os.getenv("CUSTODY_OCR", "1") == "1"
OCR_LANGS = os.getenv("CUSTODY_OCR_LANGS", "deu+eng")
PDF_ENABLED = os.getenv("CUSTODY_PDF", "1") == "1"

# Toleranz beim Zahlenabgleich (Quellen werden Sekunden nacheinander abgefragt)
COUNT_TOL_ABS = int(os.getenv("CUSTODY_COUNT_TOL_ABS", "5"))
COUNT_TOL_REL = float(os.getenv("CUSTODY_COUNT_TOL_REL", "0.02"))

# Nacheinander statt parallel – schont die Endpunkte, vermeidet Rate-Limits
WORKERS = int(os.getenv("CUSTODY_WORKERS", "1"))

# Optional: API-Token für /api/* (leer = kein Token nötig, z. B. hinter Keycloak/oauth2-proxy)
API_TOKEN = os.getenv("CUSTODY_API_TOKEN", "")

DEFAULT_LANG = os.getenv("CUSTODY_LANG", "de")

# Ephemeral Mode: nichts dauerhaft speichern. Captures laufen in einen Temp-Ordner,
# das ZIP liegt EPHEMERAL_TTL Sekunden zum einmaligen Download bereit und wird dann gelöscht.
# Index, Suche, Tags und Export sind abgeschaltet; Logs enthalten keine Handles/Post-IDs.
EPHEMERAL = os.getenv("CUSTODY_EPHEMERAL", "0") == "1"
EPHEMERAL_TTL = int(os.getenv("CUSTODY_EPHEMERAL_TTL", "600"))
TMP_DIR = Path(os.getenv("CUSTODY_TMP", "")).resolve() if os.getenv("CUSTODY_TMP") else None

# Missbrauchsschutz (vor allem für den öffentlichen Betrieb):
# höchstens RATE_LIMIT gesicherte Posts pro Client und RATE_WINDOW Sekunden (0 = aus),
# höchstens MAX_BATCH Links pro Auftrag (0 = unbegrenzt).
RATE_LIMIT = int(os.getenv("CUSTODY_RATE_LIMIT", "0"))
RATE_WINDOW = int(os.getenv("CUSTODY_RATE_WINDOW", "3600"))
MAX_BATCH = int(os.getenv("CUSTODY_MAX_BATCH", "0"))

# Betreiberangaben für Impressum und Datenschutzerklärung (öffentlicher Betrieb).
# Zeilenumbrüche in der Adresse als "|" angeben, z. B. "Musterstraße 1|30159 Hannover".
OPERATOR_NAME = os.getenv("CUSTODY_OPERATOR_NAME", "")
OPERATOR_ADDRESS = os.getenv("CUSTODY_OPERATOR_ADDRESS", "")
OPERATOR_EMAIL = os.getenv("CUSTODY_OPERATOR_EMAIL", "")
HOSTING = os.getenv("CUSTODY_HOSTING", "Hetzner Online GmbH, Industriestr. 25, 91710 Gunzenhausen")
SUPERVISORY_AUTHORITY = os.getenv(
    "CUSTODY_SUPERVISORY_AUTHORITY",
    "Die Landesbeauftragte für den Datenschutz Niedersachsen, Prinzenstraße 5, 30159 Hannover")
LEGAL_PAGES = os.getenv("CUSTODY_LEGAL_PAGES", "1" if os.getenv("CUSTODY_EPHEMERAL") == "1" else "0") == "1"
