// Überführt die Rohantworten der Quellen in ein gemeinsames Schema (wie app/normalize.py).
export const METRICS = ["likes", "retweets", "replies", "quotes", "views", "bookmarks"];

export function emptyPost() {
  return {
    text: null, screen_name: null, name: null,
    created_at_utc: null, created_at_raw: null, lang: null,
    likes: null, retweets: null, replies: null, quotes: null, views: null, bookmarks: null,
    media: [], quoted_id: null, reply_to: null, community_note: null,
  };
}

const iso = (ms) => new Date(ms).toISOString().replace(/\.\d{3}Z$/, "Z");

function fromEpoch(v) {
  const n = Number(v);
  return Number.isFinite(n) && v !== null && v !== "" ? iso(n * 1000) : null;
}

const MONTHS = { Jan: 0, Feb: 1, Mar: 2, Apr: 3, May: 4, Jun: 5, Jul: 6, Aug: 7, Sep: 8, Oct: 9, Nov: 10, Dec: 11 };

export function parseDate(s) {
  if (!s) return null;
  let m = s.match(/^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})(?:\.\d+)?Z$/);
  if (m) return iso(Date.UTC(+m[1], +m[2] - 1, +m[3], +m[4], +m[5], +m[6]));
  // Twitter-Format: "Tue Mar 21 20:50:14 +0000 2006"
  m = s.match(/^\w{3} (\w{3}) (\d{2}) (\d{2}):(\d{2}):(\d{2}) ([+-])(\d{2})(\d{2}) (\d{4})$/);
  if (m && m[1] in MONTHS) {
    const offset = (m[6] === "-" ? -1 : 1) * (+m[7] * 60 + +m[8]);
    return iso(Date.UTC(+m[9], MONTHS[m[1]], +m[2], +m[3], +m[4], +m[5]) - offset * 60000);
  }
  return null;
}

const int = (v) => (v === null || v === undefined || v === "" || !Number.isFinite(Number(v)) ? null : Math.trunc(Number(v)));

function json(res) {
  try {
    const d = JSON.parse(new TextDecoder().decode(res.body));
    return d && typeof d === "object" && !Array.isArray(d) ? d : null;
  } catch { return null; }
}

export function parseSyndication(res) {
  const d = json(res);
  if (!d || d.__typename === "TweetTombstone" || !(d.text || d.id_str)) return null;
  const p = emptyPost();
  p.text = d.note_tweet?.text || d.text;
  p.screen_name = d.user?.screen_name ?? null;
  p.name = d.user?.name ?? null;
  p.created_at_raw = d.created_at ?? null;
  p.created_at_utc = parseDate(d.created_at);
  p.lang = d.lang ?? null;
  p.likes = int(d.favorite_count);
  p.replies = int(d.conversation_count);
  p.retweets = int(d.retweet_count);
  p.quoted_id = d.quoted_tweet?.id_str ?? null;
  p.reply_to = d.in_reply_to_screen_name ?? null;
  const sub = d.birdwatch_pivot?.subtitle;
  p.community_note = sub && typeof sub === "object" ? sub.text ?? null : null;
  for (const m of d.mediaDetails || []) {
    if (m.type === "photo") p.media.push({ type: "photo", url: m.media_url_https });
    else if (m.type === "video" || m.type === "animated_gif") {
      const info = m.video_info || {};
      const mp4 = (info.variants || []).filter((v) => v.content_type === "video/mp4")
        .sort((a, b) => (b.bitrate || 0) - (a.bitrate || 0));
      p.media.push({ type: m.type === "animated_gif" ? "gif" : "video", url: mp4[0]?.url ?? null,
                     poster: m.media_url_https, duration_ms: info.duration_millis ?? null });
    }
  }
  return p;
}

export function parseFxtwitter(res) {
  const t = json(res)?.tweet;
  if (!t) return null;
  const p = emptyPost();
  p.text = t.text ?? null;
  p.screen_name = t.author?.screen_name ?? null;
  p.name = t.author?.name ?? null;
  p.created_at_raw = t.created_at ?? null;
  p.created_at_utc = fromEpoch(t.created_timestamp) || parseDate(t.created_at);
  p.lang = t.lang ?? null;
  for (const k of METRICS) p[k] = int(t[k]);
  p.quoted_id = t.quote?.id ?? null;
  p.reply_to = t.replying_to ?? null;
  p.community_note = t.community_note && typeof t.community_note === "object" ? t.community_note.text ?? null : null;
  for (const m of t.media?.all || []) {
    if (m.type === "photo") p.media.push({ type: "photo", url: m.url });
    else if (m.type === "video" || m.type === "gif") {
      p.media.push({ type: m.type, url: m.url, poster: m.thumbnail_url ?? null,
                     duration_ms: m.duration ? Math.trunc(m.duration * 1000) : null });
    }
  }
  return p;
}

export function parseVxtwitter(res) {
  const d = json(res);
  if (!d || d.text === undefined || d.text === null || !d.tweetID) return null;
  const p = emptyPost();
  p.text = d.text;
  p.screen_name = d.user_screen_name ?? null;
  p.name = d.user_name ?? null;
  p.created_at_raw = d.date ?? null;
  p.created_at_utc = fromEpoch(d.date_epoch) || parseDate(d.date);
  p.lang = d.lang ?? null;
  p.likes = int(d.likes); p.retweets = int(d.retweets); p.replies = int(d.replies);
  const q = (d.qrtURL || "").match(/\/status\/(\d+)/);
  p.quoted_id = q ? q[1] : null;
  p.reply_to = d.replyingTo ?? null;
  for (const m of d.media_extended || []) {
    const type = { image: "photo", video: "video", gif: "gif" }[m.type] || m.type;
    p.media.push({ type, url: m.url, poster: m.thumbnail_url ?? null, duration_ms: m.duration_millis ?? null });
  }
  return p;
}

export function decodeEntities(s) {
  const named = { amp: "&", lt: "<", gt: ">", quot: '"', apos: "'", nbsp: "\u00a0" };
  return s.replace(/&(#x[0-9a-f]+|#\d+|[a-z]+);/gi, (all, e) => {
    if (e[0] === "#") {
      const cp = e[1].toLowerCase() === "x" ? parseInt(e.slice(2), 16) : parseInt(e.slice(1), 10);
      return Number.isFinite(cp) ? String.fromCodePoint(cp) : all;
    }
    return named[e.toLowerCase()] ?? all;
  });
}

export function parseXPage(res) {
  // x.com liefert ohne Anmeldung meist nur eine JS-Hülle; gespeichert wird sie trotzdem.
  const html = new TextDecoder().decode(res.body);
  const re = /<meta\s+[^>]*(?:property|name)="(og:[a-z:]+)"[^>]*content="([^"]*)"/gi;
  const meta = {};
  for (const m of html.matchAll(re)) meta[m[1].toLowerCase()] = decodeEntities(m[2]);
  const p = emptyPost();
  if (meta["og:description"]) p.text = meta["og:description"].trim().replace(/^[“”"]+|[“”"]+$/g, "");
  return p;
}

const PARSERS = { syndication: parseSyndication, fxtwitter: parseFxtwitter, vxtwitter: parseVxtwitter, x_page: parseXPage };

export function parse(res) {
  return res.ok ? PARSERS[res.name](res) : null;
}

export function merge(posts, order) {
  const out = emptyPost();
  const fieldSource = {};
  for (const key of Object.keys(out)) {
    for (const name of order) {
      const v = posts[name]?.[key];
      if (v !== null && v !== undefined && v !== "" && !(Array.isArray(v) && v.length === 0)) {
        out[key] = v; fieldSource[key] = name; break;
      }
    }
  }
  out.field_source = fieldSource;
  return out;
}
