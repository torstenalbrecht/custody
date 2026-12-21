// Ein Capture → ZIP-Teile. Gleiches Paketformat wie die Server-Version (app/capture.py).
import { crosscheck } from "./crosscheck.js";
import { merge, parse } from "./normalize.js";
import { renderRecord } from "./record.js";
import { FETCH_OPTS, SOURCES, fetchSource, sourceMeta, utcnow } from "./sources.js";
import { zipParts } from "./zip.js";

export const TOOL = "Custody for Firefox";
export const VERSION = "1.0.0";
export const MANIFEST_EXCLUDE = new Set(["manifest.json", "manifest.sha256", "SHA256SUMS"]);

export async function sha256Hex(bytes) {
  const d = await crypto.subtle.digest("SHA-256", bytes);
  return [...new Uint8Array(d)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

const enc = new TextEncoder();
const jsonBytes = (o) => enc.encode(JSON.stringify(o, null, 2));

function extFor(url, ctype, mtype) {
  if (mtype === "video" || mtype === "gif") return ".mp4";
  const path = url.toLowerCase().split("?")[0];
  for (const e of [".png", ".webp", ".gif", ".jpg", ".jpeg"]) {
    if (ctype.includes(e.slice(1)) || path.endsWith(e)) return e === ".jpeg" ? ".jpg" : e;
  }
  return ".jpg";
}

export function origPhotoUrl(url) {
  if (url.includes("pbs.twimg.com/media/") && !url.includes("name=")) return url + (url.includes("?") ? "&" : "?") + "name=orig";
  return url;
}

async function download(fetchFn, url, base, mtype, maxBytes, signal) {
  const info = { source_url: url, ok: false };
  let resp;
  try {
    resp = await fetchFn(url, { ...FETCH_OPTS, signal });
  } catch (e) {
    info.error = `${e.name}: ${e.message}`.slice(0, 300);
    return { info };
  }
  info.status_code = resp.status;
  if (resp.status !== 200) { info.error = `HTTP ${resp.status}`; return { info }; }
  const len = Number(resp.headers.get("content-length") || 0);
  if (len && len > maxBytes) { info.error = "zu groß / too large"; return { info }; }
  // Stückweise lesen, damit eine fehlende Content-Length das Limit nicht aushebelt
  const reader = resp.body.getReader();
  const chunks = [];
  let size = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    size += value.length;
    if (size > maxBytes) { await reader.cancel(); info.error = "zu groß / too large"; return { info }; }
    chunks.push(value);
  }
  const data = new Uint8Array(size);
  let o = 0;
  for (const c of chunks) { data.set(c, o); o += c.length; }
  const ctype = resp.headers.get("content-type") || "";
  const path = `media/${base}${extFor(url, ctype, mtype)}`;
  Object.assign(info, { ok: true, file: path, bytes: size, content_type: ctype });
  return { info, path, data };
}

async function hashFiles(files) {
  const out = [];
  for (const path of [...files.keys()].sort()) {
    if (MANIFEST_EXCLUDE.has(path)) continue;
    const data = files.get(path);
    out.push({ path, bytes: data.length, sha256: await sha256Hex(data) });
  }
  return out;
}

export const VERIFY_TXT = `Prüfung dieses Evidence-Pakets / Verifying this evidence package
================================================================

1. Integrität aller Dateien / Integrity of all files (Linux/macOS):
     sha256sum -c SHA256SUMS          # macOS: shasum -a 256 -c SHA256SUMS
   Windows (PowerShell), je Datei / per file:
     Get-FileHash -Algorithm SHA256 <Datei>

2. Der Hash von manifest.json steht in manifest.sha256 und deckt per Manifest jede
   Datei des Pakets ab. Diesen einen Wert extern festhalten (z. B. RFC-3161-Zeitstempel,
   E-Mail an sich selbst, Ticket), um das gesamte Paket zu fixieren.
   The hash of manifest.json (in manifest.sha256) covers every file via the manifest.
   Record this one value externally to pin the whole package.

3. VERIFY.txt ist nicht Teil des Manifests / is not part of the manifest.

Privater Capture, keine Bestätigung durch Dritte. / Private capture, not a third-party attestation.
`;

/**
 * Führt einen Capture aus.
 * @returns {Promise<{folder, parts: Uint8Array[], summary, record}>}
 */
export async function runCapture({ tweetId, screenName = null, fetchFn = fetch, now = new Date(),
                                   lang = "de", maxMediaBytes = 200 * 1024 * 1024, onStep = () => {},
                                   signal } = {}) {
  const captureTime = utcnow(now);
  const results = [], posts = {};
  for (const name of SOURCES) {
    onStep(name);
    const res = await fetchSource(fetchFn, name, tweetId, screenName);
    results.push(res);
    posts[name] = parse(res);
    if (posts[name]?.screen_name && !screenName) screenName = posts[name].screen_name;
  }
  const post = merge(posts, SOURCES);
  const { flags, checks } = crosscheck(results, posts);
  const handle = post.screen_name || screenName;
  const stamp = captureTime.replace(/[-:]/g, "");
  const folder = `${stamp}_${handle || "unknown"}_${tweetId}`;

  const files = new Map();
  for (const r of results) files.set(`sources/${r.file}`, r.body);

  const media = [];
  for (const [idx, m] of post.media.entries()) {
    const i = idx + 1;
    onStep(`media ${i}/${post.media.length}`);
    const base = `${m.type}_${String(i).padStart(2, "0")}`;
    const entry = { index: i, type: m.type, duration_ms: m.duration_ms ?? null };
    if (m.url) {
      const url = m.type === "photo" ? origPhotoUrl(m.url) : m.url;
      const { info, path, data } = await download(fetchFn, url, base, m.type, maxMediaBytes, signal);
      Object.assign(entry, info);
      if (path) files.set(path, data);
    }
    if (m.poster && m.type !== "photo") {
      const { info, path, data } = await download(fetchFn, origPhotoUrl(m.poster), `${base}_poster`, "photo", maxMediaBytes, signal);
      if (info.ok) { entry.poster_file = info.file; files.set(path, data); }
    }
    media.push(entry);
  }

  const status = post.text ? "live" : "unavailable";
  const { media: _drop, ...postFields } = post;
  const record = {
    folder, tool: TOOL, tool_version: VERSION, capture_time_utc: captureTime, tweet_id: tweetId,
    canonical_url: `https://x.com/${handle || "i"}/status/${tweetId}`, status,
    post: postFields, media,
    sources: results.map(sourceMeta),
    available_sources: results.filter((r) => posts[r.name]?.text).map((r) => r.name),
    flags, checks, ocr_text: "",
  };
  files.set("capture.json", jsonBytes(record));

  onStep("hash");
  const evidence = await hashFiles(files);
  files.set("record.html", enc.encode(renderRecord(record, evidence, lang)));

  const manifest = {
    tool: TOOL, tool_version: VERSION, hash_algorithm: "SHA-256", capture_time_utc: captureTime,
    tweet_id: tweetId, canonical_url: record.canonical_url,
    sources: record.sources.map(({ name, url, status_code, ok, error, fetched_at, file }) =>
      ({ name, url, status_code, ok, error, fetched_at, file })),
    files: await hashFiles(files),
  };
  const manifestBytes = jsonBytes(manifest);
  const digest = await sha256Hex(manifestBytes);
  files.set("manifest.json", manifestBytes);
  files.set("manifest.sha256", enc.encode(`${digest}  manifest.json\n`));
  files.set("SHA256SUMS", enc.encode(manifest.files.map((f) => `${f.sha256}  ${f.path}`).concat(`${digest}  manifest.json`).join("\n") + "\n"));

  const entries = [...files.keys()].sort().map((p) => ({ name: `${folder}/${p}`, data: files.get(p) }));
  entries.push({ name: `${folder}/VERIFY.txt`, data: enc.encode(VERIFY_TXT) });
  const parts = zipParts(entries, now);

  return {
    folder, parts, record,
    summary: {
      screen_name: post.screen_name, tweet_id: tweetId, status, flags,
      media_count: media.filter((m) => m.ok).length, available_sources: record.available_sources,
      manifest_sha256: digest, bytes: parts.reduce((n, p) => n + p.length, 0),
    },
  };
}
