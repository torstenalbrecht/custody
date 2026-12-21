// Abruf der öffentlichen Quellen. Jede Antwort wird byte-genau als Rohbeleg behalten.
export const SOURCES = ["syndication", "fxtwitter", "vxtwitter", "x_page"];

export const FILE_NAMES = {
  syndication: "syndication.json",
  fxtwitter: "fxtwitter.json",
  vxtwitter: "vxtwitter.json",
  x_page: "x_page.html",
};

// Hosts, für die die Erweiterung Berechtigungen braucht (siehe manifest.json)
export const HOST_ORIGINS = [
  "https://cdn.syndication.twimg.com/*", "https://api.fxtwitter.com/*", "https://api.vxtwitter.com/*",
  "https://x.com/*", "https://twitter.com/*", "https://pbs.twimg.com/*", "https://video.twimg.com/*",
];

const KEEP_HEADERS = ["date", "content-type", "server", "cf-ray", "x-response-time",
                      "last-modified", "etag", "age", "x-cache"];

export function utcnow(d = new Date()) {
  return d.toISOString().replace(/\.\d{3}Z$/, "Z");
}

export function syndicationToken(tweetId) {
  // wie das öffentliche Embed-Widget von X
  return ((Number(tweetId) / 1e15) * Math.PI).toString(36).replace(/(0+|\.)/g, "");
}

export function sourceUrl(name, tweetId, screenName) {
  const user = screenName || "i";
  switch (name) {
    case "syndication":
      return `https://cdn.syndication.twimg.com/tweet-result?id=${tweetId}&lang=en&token=${syndicationToken(tweetId)}`;
    case "fxtwitter": return `https://api.fxtwitter.com/${user}/status/${tweetId}`;
    case "vxtwitter": return `https://api.vxtwitter.com/${user}/status/${tweetId}`;
    case "x_page": return `https://x.com/${user}/status/${tweetId}`;
    default: throw new Error(name);
  }
}

function looksLikeChallenge(headers, body) {
  const server = (headers.get("server") || "").toLowerCase();
  const head = new TextDecoder().decode(body.slice(0, 4000)).toLowerCase();
  return server.includes("cloudflare") || head.includes("just a moment") || head.includes("cf-chl");
}

// credentials: "omit" – niemals die X-Sitzung der Nutzer:in mitschicken
export const FETCH_OPTS = { credentials: "omit", cache: "no-store", redirect: "follow", referrerPolicy: "no-referrer" };

export async function fetchSource(fetchFn, name, tweetId, screenName) {
  const url = sourceUrl(name, tweetId, screenName);
  const res = { name, url, file: FILE_NAMES[name], fetched_at: utcnow(), status_code: null, ok: false,
                error: null, content_type: "", headers: {}, body: new Uint8Array() };
  let resp;
  try {
    resp = await fetchFn(url, { ...FETCH_OPTS, headers: { Accept: name === "x_page" ? "text/html" : "application/json" } });
  } catch (e) {
    res.error = `network: ${e.name}: ${e.message}`.slice(0, 300);
    return res;
  }
  res.status_code = resp.status;
  res.content_type = resp.headers.get("content-type") || "";
  for (const k of KEEP_HEADERS) {
    const v = resp.headers.get(k);
    if (v !== null) res.headers[k] = v;
  }
  res.body = new Uint8Array(await resp.arrayBuffer());
  if (resp.status === 200) res.ok = true;
  else if (resp.status === 403 && looksLikeChallenge(resp.headers, res.body)) res.error = "403 (möglicherweise Cloudflare-Challenge)";
  else if (resp.status === 404) res.error = "404 (nicht gefunden)";
  else res.error = `HTTP ${resp.status}`;
  return res;
}

export function sourceMeta(r) {
  const { body, ...rest } = r;
  return { ...rest, bytes: body.length };
}
