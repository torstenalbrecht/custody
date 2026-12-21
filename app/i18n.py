"""Deutsch/Englisch. Schlüssel fehlen → Schlüssel selbst wird angezeigt."""

STRINGS = {
    "de": {
        "new_capture": "Neuer Capture", "captures": "Captures",
        "hero": "Jeder Post bekommt einen Beleg.",
        "hero_sub": "X- oder Twitter-Links oder nackte Post-IDs einfügen – eine pro Zeile.",
        "badge_local": "Läuft lokal", "badge_nostore": "Nichts gespeichert", "badge_nologin": "Kein X-Login",
        "badge_sources": "Jede Quelle gehasht", "badge_sha": "SHA-256-Beleg",
        "capture_btn": "Sichern",
        "urls_ph": "https://x.com/nutzer/status/1234567890123456789\nhttps://twitter.com/andere/status/…\n1234567890123456789", "batch_note": "Batch-Modus: ein Link pro Zeile.",
        "recent": "Zuletzt gesichert", "all_captures": "Alle Captures",
        "disclaimer": "Privater Capture, keine Bestätigung durch Dritte. Der Beweiswert beruht auf den "
                      "Rohantworten der Quellen und den SHA-256-Hashes.",
        "export_json": "Index exportieren (JSON)", "export_csv": "Index exportieren (CSV)",
        "search": "Suchen", "search_ph": "Suche: Text, Handle, Tag, OCR", "handle_ph": "@handle",
        "date_ph": "JJJJ-MM-TT", "date_hint": "Datum als JJJJ, JJJJ-MM oder JJJJ-MM-TT – trifft Sicherungs- oder Postdatum.",
        "reset": "Zurücksetzen",
        "status_any": "Alle Status", "live": "live", "unavailable": "nicht verfügbar (kein Text)",
        "flag_any": "Flags egal", "flag_yes": "nur mit Flags", "flag_no": "ohne Flags",
        "tag_any": "Alle Tags", "n_captures": "Captures", "media": "Medien", "flag": "Flag",
        "flags": "Flags", "no_results": "Keine Treffer.", "back": "← Zurück zu den Captures",
        "captured": "Gesichert", "posted": "Gepostet", "author": "Autor",
        "download_zip": "Evidence-ZIP herunterladen", "download_pdf": "PDF herunterladen",
        "open_record": "Record öffnen", "manifest_sha": "Manifest SHA-256",
        "manifest_note": "Deckt manifest.json ab, das den SHA-256 jeder Datei im Paket enthält.",
        "no_flags": "Keine Abweichungen festgestellt.",
        "tags": "Tags", "note": "Notiz", "save": "Speichern",
        "tags_ph": "kommagetrennt, z. B. Matryoshka, Desinformation",
        "annotation_hint": "Tags und Notiz liegen außerhalb des Beweispakets und verändern keine Hashes.",
        "verify": "Integrität prüfen", "verify_ok": "Alle Dateien stimmen mit dem Manifest überein.",
        "verify_fail": "Integritätsprüfung fehlgeschlagen", "files_checked": "Dateien geprüft",
        "recapture": "Erneut sichern", "versions": "Andere Captures dieses Posts",
        "sources": "Abgerufene Quellen", "checks": "Abgleich", "metrics": "Kennzahlen",
        "community_note": "Community Note", "ocr": "OCR-Text (abgeleitet)",
        "job": "Capture-Auftrag", "job_running": "läuft …", "job_done": "fertig",
        "pending": "wartet", "running": "läuft", "done": "fertig", "error": "Fehler",
        "input_errors": "Ignorierte Zeilen", "post_id": "Post-ID", "canonical_url": "Original-URL",
        "language": "Sprache", "quoted": "Zitierter Post", "reply_to": "Antwort an",
        "file": "Datei", "status": "Status",
        "m_likes": "Likes", "m_retweets": "Reposts", "m_replies": "Antworten", "m_quotes": "Zitate",
        "m_views": "Aufrufe", "m_bookmarks": "Lesezeichen",
        "c_availability": "Verfügbarkeit", "c_text": "Text", "c_author": "Autor", "c_created_at": "Zeitpunkt",
        "c_likes": "Likes", "c_replies": "Antworten", "c_retweets": "Reposts", "c_quotes": "Zitate",
        "c_views": "Aufrufe", "c_media": "Medien",
        "eph_title": "Nichts wird dauerhaft gespeichert",
        "eph_head": "Ephemeral Mode – nichts wird gespeichert.",
        "eph_body": "Jeder Capture läuft in einem temporären Ordner. Das Evidence-Paket liegt danach {} Minuten "
                    "zum einmaligen Download bereit und wird dann gelöscht. Es gibt keinen Index, keine Suche "
                    "und keine Protokolle mit Post-Links.",
        "eph_expires": "noch ca. {} min, nur einmal abrufbar",
        "eph_gone": "abgerufen oder abgelaufen – gelöscht",
        "eph_once": "Jedes Paket kann genau einmal heruntergeladen werden. Bewahre es selbst sicher auf – "
                    "auf dem Server existiert danach keine Kopie mehr.",
    },
    "en": {
        "new_capture": "New capture", "captures": "Captures",
        "hero": "Every post gets a receipt.",
        "hero_sub": "Paste one or more X or Twitter links, or bare post IDs. One per line.",
        "badge_local": "Runs locally", "badge_nostore": "Nothing stored", "badge_nologin": "No X login",
        "badge_sources": "Every source hashed", "badge_sha": "SHA-256 evidence",
        "capture_btn": "Capture",
        "urls_ph": "https://x.com/user/status/1234567890123456789\nhttps://twitter.com/other/status/…\n1234567890123456789", "batch_note": "Batch mode: one link per line.",
        "recent": "Recent captures", "all_captures": "All captures",
        "disclaimer": "Private capture, not a third-party attestation. Evidential value rests on the raw "
                      "source responses and the SHA-256 hashes.",
        "export_json": "Export index (JSON)", "export_csv": "Export index (CSV)",
        "search": "Search", "search_ph": "Search: text, handle, tag, OCR", "handle_ph": "@handle",
        "date_ph": "YYYY-MM-DD", "date_hint": "Date as YYYY, YYYY-MM or YYYY-MM-DD – matches capture or post date.",
        "reset": "Reset",
        "status_any": "Any status", "live": "live", "unavailable": "unavailable (no text)",
        "flag_any": "Any flags", "flag_yes": "flagged only", "flag_no": "no flags",
        "tag_any": "All tags", "n_captures": "captures", "media": "media", "flag": "flag",
        "flags": "Flags", "no_results": "No results.", "back": "← Back to captures",
        "captured": "Captured", "posted": "Posted", "author": "Author",
        "download_zip": "Download evidence ZIP", "download_pdf": "Download PDF",
        "open_record": "Open record", "manifest_sha": "Manifest SHA-256",
        "manifest_note": "Covers manifest.json, which holds the SHA-256 of every file in the package.",
        "no_flags": "No discrepancies detected.",
        "tags": "Tags", "note": "Note", "save": "Save",
        "tags_ph": "comma separated, e.g. Matryoshka, disinformation",
        "annotation_hint": "Tags and note live outside the evidence package and change no hashes.",
        "verify": "Verify integrity", "verify_ok": "All files match the manifest.",
        "verify_fail": "Integrity check failed", "files_checked": "files checked",
        "recapture": "Capture again", "versions": "Other captures of this post",
        "sources": "Sources fetched", "checks": "Cross-check", "metrics": "Metrics",
        "community_note": "Community note", "ocr": "OCR text (derived)",
        "job": "Capture job", "job_running": "running …", "job_done": "done",
        "pending": "pending", "running": "running", "done": "done", "error": "error",
        "input_errors": "Ignored lines", "post_id": "Post ID", "canonical_url": "Canonical URL",
        "language": "Language", "quoted": "Quoted post", "reply_to": "Reply to",
        "file": "File", "status": "Status",
        "m_likes": "likes", "m_retweets": "reposts", "m_replies": "replies", "m_quotes": "quotes",
        "m_views": "views", "m_bookmarks": "bookmarks",
        "c_availability": "availability", "c_text": "text", "c_author": "author", "c_created_at": "timestamp",
        "c_likes": "likes", "c_replies": "replies", "c_retweets": "reposts", "c_quotes": "quotes",
        "c_views": "views", "c_media": "media",
        "eph_title": "Nothing is stored permanently",
        "eph_head": "Ephemeral mode – nothing is stored.",
        "eph_body": "Each capture runs in a temporary folder. The evidence package is then available for a "
                    "single download for {} minutes and deleted afterwards. There is no index, no search and "
                    "no log of post links.",
        "eph_expires": "about {} min left, single download",
        "eph_gone": "downloaded or expired – deleted",
        "eph_once": "Each package can be downloaded exactly once. Keep it safe yourself – no copy remains "
                    "on the server.",
    },
}

FLAG_LABELS = {
    "de": {
        "text_differs_between_sources": "Text weicht zwischen Quellen ab",
        "post_unavailable_everywhere": "Post in keiner Quelle verfügbar",
        "author_differs": "Autor weicht ab", "created_at_differs": "Zeitpunkt weicht ab",
        "media_count_differs": "Medienanzahl weicht ab",
        "count_differs": "Zähler weichen ab", "source_error": "Quellenfehler",
    },
    "en": {
        "text_differs_between_sources": "Text differs between sources",
        "post_unavailable_everywhere": "Post unavailable everywhere",
        "author_differs": "Author differs", "created_at_differs": "Timestamp differs",
        "media_count_differs": "Media count differs",
        "count_differs": "Counts differ", "source_error": "Source error",
    },
}


def t(lang: str, key: str) -> str:
    return STRINGS.get(lang, STRINGS["de"]).get(key, key)


def flag_label(lang: str, flag: str) -> str:
    base, _, arg = flag.partition(":")
    label = FLAG_LABELS.get(lang, FLAG_LABELS["de"]).get(base, base)
    return f"{label}: {arg}" if arg else label


def fmt_num(v, lang: str = "de") -> str:
    """Tausendertrennung je Sprache: 2.318 (de) bzw. 2,318 (en)."""
    if v is None:
        return "–"
    if not isinstance(v, (int, float)):
        return str(v)
    s = f"{v:,}"
    return s.replace(",", ".") if lang == "de" else s


_CHECK_TEXT = {
    "de": {"available": "Verfügbar: {s}", "failed": "; Fehler: {s}", "none": "Keine Quelle lieferte den Post-Text.",
           "text_bad": "Text weicht ab zwischen: {s}", "text_ok": "Text stimmt überein ({s})",
           "author": "Autor weicht ab: {v}", "created_at": "Zeitpunkt weicht ab: {v}",
           "metric_bad": "weichen ab: {v}", "metric_ok": "stimmen überein: {v}", "media": "Medienanzahl weicht ab: {v}"},
    "en": {"available": "Available from: {s}", "failed": "; failed: {s}", "none": "No source returned the post text.",
           "text_bad": "Text differs between: {s}", "text_ok": "Text matches ({s})",
           "author": "Author differs: {v}", "created_at": "Timestamp differs: {v}",
           "metric_bad": "differ: {v}", "metric_ok": "match: {v}", "media": "Number of media differs: {v}"},
}


def check_text(lang: str, c: dict) -> str:
    """Lesbarer Text eines Prüfpunkts in der Sprache des Records. Ältere Captures ohne 'data' behalten 'detail'."""
    d = c.get("data")
    if d is None:
        return c.get("detail", "")
    T = _CHECK_TEXT.get(lang, _CHECK_TEXT["de"])
    vals = " · ".join(f"{k} {fmt_num(v, lang)}" for k, v in (d.get("values") or {}).items())
    srcs = ", ".join(d.get("sources") or [])
    k = c.get("check")
    if k == "availability":
        if not d.get("sources"):
            return T["none"]
        return T["available"].format(s=srcs) + (T["failed"].format(s=", ".join(d["failed"])) if d.get("failed") else "")
    if k == "text":
        return T["text_ok" if c.get("ok") else "text_bad"].format(s=srcs)
    if k in ("author", "created_at", "media"):
        return T[k].format(v=vals)
    return T["metric_ok" if c.get("ok") else "metric_bad"].format(v=vals)
