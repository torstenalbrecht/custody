// Lesbarer, eigenständiger Evidence-Record (record.html) – Gegenstück zu app/templates/record.html.
const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
export const fmtNum = (v, lang = "de") => (v === null || v === undefined ? "–"
  : typeof v === "number" ? v.toLocaleString(lang === "de" ? "de-DE" : "en-US") : String(v));

const CHECK_LABELS = {
  de: { availability: "Verfügbarkeit", text: "Text", author: "Autor", created_at: "Zeitpunkt", likes: "Likes",
        replies: "Antworten", retweets: "Reposts", quotes: "Zitate", views: "Aufrufe", media: "Medien" },
  en: { availability: "availability", text: "text", author: "author", created_at: "timestamp", likes: "likes",
        replies: "replies", retweets: "reposts", quotes: "quotes", views: "views", media: "media" },
};
const CHECK_TEXT = {
  de: { available: "Verfügbar: {s}", failed: "; Fehler: {s}", none: "Keine Quelle lieferte den Post-Text.",
        text_bad: "Text weicht ab zwischen: {s}", text_ok: "Text stimmt überein ({s})", author: "Autor weicht ab: {v}",
        created_at: "Zeitpunkt weicht ab: {v}", metric_bad: "weichen ab: {v}", metric_ok: "stimmen überein: {v}",
        media: "Medienanzahl weicht ab: {v}" },
  en: { available: "Available from: {s}", failed: "; failed: {s}", none: "No source returned the post text.",
        text_bad: "Text differs between: {s}", text_ok: "Text matches ({s})", author: "Author differs: {v}",
        created_at: "Timestamp differs: {v}", metric_bad: "differ: {v}", metric_ok: "match: {v}",
        media: "Number of media differs: {v}" },
};

// Lesbarer Text eines Prüfpunkts in der Sprache des Records (wie check_text in app/i18n.py)
export function checkText(lang, c) {
  const d = c.data;
  if (!d) return c.detail || "";
  const T = CHECK_TEXT[lang] || CHECK_TEXT.de;
  const vals = Object.entries(d.values || {}).map(([k, v]) => `${k} ${fmtNum(v, lang)}`).join(" · ");
  const srcs = (d.sources || []).join(", ");
  const f = (tpl) => tpl.replace("{s}", srcs).replace("{v}", vals);
  if (c.check === "availability") {
    if (!d.sources?.length) return T.none;
    return f(T.available) + (d.failed?.length ? T.failed.replace("{s}", d.failed.join(", ")) : "");
  }
  if (c.check === "text") return f(c.ok ? T.text_ok : T.text_bad);
  if (["author", "created_at", "media"].includes(c.check)) return f(T[c.check]);
  return f(c.ok ? T.metric_ok : T.metric_bad);
}

const FLAG_LABELS = {
  de: {
    text_differs_between_sources: "Text weicht zwischen Quellen ab",
    post_unavailable_everywhere: "Post in keiner Quelle verfügbar",
    author_differs: "Autor weicht ab", created_at_differs: "Zeitpunkt weicht ab",
    media_count_differs: "Medienanzahl weicht ab", count_differs: "Zähler weichen ab", source_error: "Quellenfehler",
  },
  en: {
    text_differs_between_sources: "Text differs between sources",
    post_unavailable_everywhere: "Post unavailable everywhere",
    author_differs: "Author differs", created_at_differs: "Timestamp differs",
    media_count_differs: "Media count differs", count_differs: "Counts differ", source_error: "Source error",
  },
};

export function flagLabel(lang, flag) {
  const [base, arg] = flag.split(":");
  const label = (FLAG_LABELS[lang] || FLAG_LABELS.de)[base] || base;
  return arg ? `${label}: ${arg}` : label;
}

const T = {
  de: { title: "Evidence-Record", public: "Öffentlicher X-Post von", captured: "Gesichert", post_id: "Post-ID",
        no_text: "(kein Text in einer Quelle verfügbar)", reply: "Antwort an", data: "Post-Daten", author: "Autor",
        posted_norm: "Gepostet (UTC, normalisiert)", posted_raw: "Gepostet (laut Quelle)", language: "Sprache",
        canonical: "Kanonische URL", quoted: "Zitierter Post", text_src: "Text-Quelle",
        metrics: "Kennzahlen zum Zeitpunkt der Sicherung", sources: "Abgerufene Quellen", source: "Quelle",
        status: "Status", file: "Datei · SHA-256", check: "Abgleich", no_flags: "Keine Abweichungen festgestellt.",
        files: "Dateien im Paket (vor Record und Manifest)", not_loaded: "nicht geladen", note: "Community Note",
        print: "Tipp: Über „Drucken → Als PDF speichern“ lässt sich dieser Record als PDF ablegen.",
        m: ["Likes", "Reposts", "Antworten", "Zitate", "Aufrufe", "Lesezeichen"],
        foot: "Privater Capture, keine Bestätigung durch Dritte. Der Beweiswert beruht auf den Rohantworten der Quellen (Ordner sources/) und den SHA-256-Hashes in manifest.json. Der Hash von manifest.json steht in manifest.sha256. Die verwendeten Endpunkte sind inoffiziell und können sich jederzeit ändern." },
  en: { title: "Evidence record", public: "Public X post by", captured: "Captured", post_id: "Post ID",
        no_text: "(no text available from any source)", reply: "Reply to", data: "Post data", author: "Author",
        posted_norm: "Posted (UTC, normalised)", posted_raw: "Posted (as reported)", language: "Language",
        canonical: "Canonical URL", quoted: "Quoted post", text_src: "Text source",
        metrics: "Metrics at capture time", sources: "Sources fetched", source: "Source",
        status: "Status", file: "File · SHA-256", check: "Cross-check", no_flags: "No discrepancies detected.",
        files: "Files in the package (before record and manifest)", not_loaded: "not loaded", note: "Community note",
        print: "Tip: use “Print → Save as PDF” to keep this record as a PDF.",
        m: ["Likes", "Reposts", "Replies", "Quotes", "Views", "Bookmarks"],
        foot: "Private capture, not a third-party attestation. Evidential value rests on the raw source responses (folder sources/) and the SHA-256 hashes in manifest.json. The hash of manifest.json is in manifest.sha256. The endpoints used are unofficial and may change at any time." },
};

export function renderRecord(r, hashes, lang = "de") {
  const t = T[lang] || T.de;
  const p = r.post;
  const hashOf = (path) => hashes.find((h) => h.path === path)?.sha256 || "–";
  const media = (r.media || []).map((m) => {
    let el = "";
    if (m.ok && m.type === "photo") el = `<img src="${esc(m.file)}" alt="">`;
    else if (m.ok) el = `<video src="${esc(m.file)}" controls preload="metadata"${m.poster_file ? ` poster="${esc(m.poster_file)}"` : ""}></video>`
      + (m.poster_file ? `<img class="print-only" src="${esc(m.poster_file)}" alt="">` : "");
    const dur = m.duration_ms ? ` · ${(m.duration_ms / 1000).toFixed(1)} s` : "";
    const cap = m.ok ? esc(m.file) : `<span class="bad">${t.not_loaded}${m.error ? ` (${esc(m.error)})` : ""}</span>`;
    return `<figure>${el}<figcaption>${esc(m.type)} ${m.index}${dur} · ${cap}</figcaption></figure>`;
  }).join("");
  const metrics = ["likes", "retweets", "replies", "quotes", "views", "bookmarks"]
    .map((k, i) => `<div><b>${fmtNum(p[k], lang)}</b><span>${t.m[i]}</span></div>`).join("");
  const sources = r.sources.map((s) => `<tr><td>${esc(s.name)}</td><td class="${s.ok ? "ok" : "bad"}">${s.ok ? `ok, ${s.status_code}` : esc(s.error || s.status_code)}<br><span class="mono">${esc(s.fetched_at)}</span></td><td><span class="mono">sources/${esc(s.file)} (${s.bytes} B)</span><br><span class="hash">${hashOf("sources/" + s.file)}</span></td></tr>`).join("");
  const flags = r.flags.length
    ? `<div class="flags">${r.flags.map((f) => `<span>${esc(flagLabel(lang, f))}</span>`).join("")}</div>`
    : `<p class="ok">${t.no_flags}</p>`;
  const checks = r.checks.map((c) => `<tr><th>${esc((CHECK_LABELS[lang] || CHECK_LABELS.de)[c.check] || c.check)}</th><td class="${c.ok ? "ok" : "bad"}">${c.ok ? "✓" : "✗"} ${esc(checkText(lang, c))}</td></tr>`).join("");
  const files = hashes.map((f) => `<tr><td class="mono" style="width:38%">${esc(f.path)}<br>${f.bytes} B</td><td class="hash">${f.sha256}</td></tr>`).join("");

  return `<!DOCTYPE html>
<html lang="${lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${t.title} – @${esc(p.screen_name || "unknown")} / ${esc(r.tweet_id)}</title>
<style>
  @page { size: A4; margin: 16mm 14mm 18mm; }
  :root { --ink:#1D2430; --mute:#5A6472; --line:#C9D0D7; --soft:#EEF1F3; --acc:#4E7F2F; --warn:#B3302A; --note:#A8742A; --blue:#2F6F8F; }
  * { box-sizing: border-box; }
  body { font-family: "Archivo", "Arial Narrow", "Helvetica Neue", Arial, sans-serif; color: var(--ink); margin: 0 auto; max-width: 860px; padding: 28px 22px 60px; font-size: 14px; line-height: 1.5; background: #fff; }
  h1 { font-size: 20px; margin: 0 0 4px; }
  h2 { font-size: 12px; text-transform: uppercase; letter-spacing: .08em; margin: 28px 0 8px; border-top: 3px solid var(--ink); padding-top: 6px; }
  .head { display: flex; justify-content: space-between; gap: 16px; border-bottom: 2px solid var(--ink); padding-bottom: 12px; }
  .head .meta { font-family: ui-monospace, Menlo, monospace; font-size: 11.5px; color: var(--mute); text-align: right; }
  .post { border-top: 3px solid var(--blue); background: #F7F9FA; padding: 16px 18px; margin-top: 18px; }
  .author span { color: var(--mute); }
  .text { white-space: pre-wrap; font-family: "Literata", Georgia, serif; font-size: 15.5px; margin: 10px 0 4px; overflow-wrap: anywhere; }
  .media { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 8px; margin-top: 12px; }
  .media figure { margin: 0; } .media img, .media video { width: 100%; border: 1px solid var(--line); background: var(--soft); }
  .media figcaption { font: 11px ui-monospace, Menlo, monospace; color: var(--mute); }
  .print-only { display: none; }
  @media print { .print-only { display: block; } video, .tip { display: none; } body { padding: 0; } .media { display: block; } }
  .note { border-left: 3px solid var(--note); background: #F6EFE4; padding: 10px 14px; margin-top: 12px; }
  table { width: 100%; border-collapse: collapse; font-size: 12.5px; }
  td, th { text-align: left; padding: 6px 8px; border-bottom: 1px solid var(--line); vertical-align: top; }
  th { color: var(--mute); font-weight: 500; width: 34%; }
  .mono, .hash { font-family: ui-monospace, Menlo, monospace; font-size: 11px; overflow-wrap: anywhere; }
  .ok { color: var(--acc); } .bad { color: var(--warn); }
  .metrics { display: grid; grid-template-columns: repeat(6, 1fr); gap: 6px; }
  .metrics div { background: var(--soft); padding: 8px; text-align: center; }
  .metrics b { display: block; font-size: 15px; } .metrics span { font-size: 11px; color: var(--mute); }
  .flags span { display: inline-block; background: #F5E3E1; color: var(--warn); padding: 2px 8px; margin: 0 4px 4px 0; font-size: 12px; }
  .tip { font-size: 12px; color: var(--mute); margin-top: 8px; }
  .foot { margin-top: 32px; font-size: 11.5px; color: var(--mute); border-top: 1px solid var(--line); padding-top: 10px; }
</style>
</head>
<body>
<div class="head">
  <div><h1>${t.title}</h1><div>${t.public} <b>${esc(p.name || "–")}</b> (@${esc(p.screen_name || "unknown")})</div></div>
  <div class="meta">${t.captured} ${esc(r.capture_time_utc)} (UTC)<br>${esc(r.tool)} v${esc(r.tool_version)}<br>${t.post_id} ${esc(r.tweet_id)}<br>${t.status} <b class="${r.status === "live" ? "ok" : "bad"}">${esc(r.status)}</b></div>
</div>
<div class="post">
  <div class="author"><b>${esc(p.name || "–")}</b> <span>@${esc(p.screen_name || "–")} · ${esc(p.created_at_utc || "–")}</span></div>
  ${p.reply_to ? `<div class="mono">${t.reply} @${esc(p.reply_to)}</div>` : ""}
  <div class="text">${esc(p.text || t.no_text)}</div>
  ${media ? `<div class="media">${media}</div>` : ""}
  ${p.community_note ? `<div class="note"><b>${t.note}</b><br>${esc(p.community_note)}</div>` : ""}
</div>
<p class="tip">${t.print}</p>
<h2>${t.data}</h2>
<table>
  <tr><th>${t.author}</th><td>${esc(p.name || "–")} (@${esc(p.screen_name || "–")})</td></tr>
  <tr><th>${t.posted_norm}</th><td class="mono">${esc(p.created_at_utc || "–")}</td></tr>
  <tr><th>${t.posted_raw}</th><td class="mono">${esc(p.created_at_raw || "–")}${p.field_source?.created_at_raw ? ` (${esc(p.field_source.created_at_raw)})` : ""}</td></tr>
  <tr><th>${t.language}</th><td>${esc(p.lang || "–")}</td></tr>
  <tr><th>${t.canonical}</th><td class="mono">${esc(r.canonical_url)}</td></tr>
  ${p.quoted_id ? `<tr><th>${t.quoted}</th><td class="mono">${esc(p.quoted_id)}</td></tr>` : ""}
  <tr><th>${t.text_src}</th><td>${esc(p.field_source?.text || "–")}</td></tr>
</table>
<h2>${t.metrics}</h2>
<div class="metrics">${metrics}</div>
<h2>${t.sources}</h2>
<table><tr><th style="width:16%">${t.source}</th><th style="width:26%">${t.status}</th><th>${t.file}</th></tr>${sources}</table>
<h2>${t.check}</h2>
${flags}
<table>${checks}</table>
<h2>${t.files}</h2>
<table>${files}</table>
<div class="foot">${esc(r.tool)} v${esc(r.tool_version)} · ${t.foot}</div>
</body>
</html>
`;
}
