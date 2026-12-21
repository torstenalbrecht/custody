// Simulierte Quellen (Gegenstück zu tests/mocks.py)
const POSTS = {
  "1900000000000000001": { sn: "beispiel_konto", name: "Beispiel Konto",
    synText: "Das ist ein öffentlicher Beispielpost mit Bild. https://t.co/abc",
    fxText: "Das ist ein öffentlicher Beispielpost mit Bild.", synLikes: 5162, fxLikes: 5164, media: "photo",
    created: "2026-12-10T23:13:50.000Z" },
  "1900000000000000002": { sn: "andere_stimme", name: "Andere Stimme",
    synText: "Ursprünglicher Wortlaut vor der Bearbeitung.", fxText: "Bearbeiteter Wortlaut nach dem Edit.",
    synLikes: 120, fxLikes: 480, media: "video", created: "2026-12-09T08:00:00.000Z" },
};

const json = (o, status = 200) => new Response(JSON.stringify(o), { status, headers: { "content-type": "application/json" } });

export const calls = [];

export async function mockFetch(url, opts = {}) {
  calls.push({ url, opts });
  const u = new URL(url);
  if (u.host === "pbs.twimg.com") return new Response(new Uint8Array([0xff, 0xd8, 0xff, 0xe0, ...new Array(500).fill(7)]), { headers: { "content-type": "image/jpeg" } });
  if (u.host === "video.twimg.com") return new Response(new Uint8Array(3000).fill(1), { headers: { "content-type": "video/mp4" } });
  const tid = u.searchParams.get("id") || u.pathname.split("/").pop();
  const p = POSTS[tid];
  if (u.host === "cdn.syndication.twimg.com") {
    if (!p) return json({ __typename: "TweetTombstone" });
    const md = p.media === "photo"
      ? [{ type: "photo", media_url_https: "https://pbs.twimg.com/media/ABC.jpg" }]
      : [{ type: "video", media_url_https: "https://pbs.twimg.com/ext_tw_video_thumb/1/pu/img/x.jpg",
           video_info: { duration_millis: 6100, variants: [
             { content_type: "video/mp4", bitrate: 832000, url: "https://video.twimg.com/a/lo.mp4" },
             { content_type: "video/mp4", bitrate: 2176000, url: "https://video.twimg.com/a/hi.mp4" },
             { content_type: "application/x-mpegURL", url: "https://video.twimg.com/a/pl.m3u8" }] } }];
    return json({ __typename: "Tweet", id_str: tid, text: p.synText, lang: "de", created_at: p.created,
                  favorite_count: p.synLikes, conversation_count: 757, user: { screen_name: p.sn, name: p.name },
                  mediaDetails: md,
                  birdwatch_pivot: p.media === "video" ? { subtitle: { text: "Das Video ist KI-generiert (Beispiel-Note)." } } : null });
  }
  if (u.host === "api.fxtwitter.com") {
    if (!p) return json({ code: 404, message: "NOT_FOUND" }, 404);
    const all = p.media === "photo" ? [{ type: "photo", url: "https://pbs.twimg.com/media/ABC.jpg" }]
      : [{ type: "video", url: "https://video.twimg.com/a/hi.mp4", duration: 6.1, thumbnail_url: "https://pbs.twimg.com/ext_tw_video_thumb/1/pu/img/x.jpg" }];
    return json({ code: 200, message: "OK", tweet: { id: tid, text: p.fxText, created_timestamp: Date.parse(p.created) / 1000,
                  author: { screen_name: p.sn, name: p.name }, likes: p.fxLikes, retweets: 1777, replies: 757, quotes: 236,
                  views: 121904, bookmarks: 368, lang: "de", media: { all } } });
  }
  if (u.host === "api.vxtwitter.com") return new Response("<html><title>Just a moment...</title></html>", { status: 403, headers: { server: "cloudflare", "content-type": "text/html" } });
  if (u.host === "x.com") return new Response("<!DOCTYPE html><html><head><title>X</title></head><body>JavaScript is not available.</body></html>", { headers: { "content-type": "text/html" } });
  return new Response("", { status: 404 });
}
