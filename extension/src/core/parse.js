// Eingabe → (tweetId, screenName). Gleiche Regeln wie app/capture.py.
const STATUS_RE = /(?:twitter|x|fxtwitter|vxtwitter|fixupx|fixvx|nitter\.[a-z.]+)\.com\/([A-Za-z0-9_]{1,15})\/(?:web\/)?status(?:es)?\/(\d{5,25})/i;
const BARE_ID = /^\d{5,25}$/;

export function parseInput(line) {
  const s = line.trim();
  if (BARE_ID.test(s)) return { tweetId: s, screenName: null };
  const m = s.match(STATUS_RE);
  if (!m) throw new Error(`Kein X-/Twitter-Statuslink und keine Post-ID: ${s.slice(0, 80)}`);
  return { tweetId: m[2], screenName: m[1].toLowerCase() === "i" ? null : m[1] };
}

export function parseLines(text) {
  const ok = [], errors = [], seen = new Set();
  for (const raw of text.split(/\r?\n/)) {
    const s = raw.trim();
    if (!s || s.startsWith("#")) continue;
    try {
      const { tweetId, screenName } = parseInput(s);
      if (!seen.has(tweetId)) { seen.add(tweetId); ok.push({ tweetId, screenName, input: s }); }
    } catch (e) { errors.push(e.message); }
  }
  return { entries: ok, errors };
}
