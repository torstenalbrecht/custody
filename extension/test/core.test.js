import { test } from "node:test";
import assert from "node:assert/strict";
import { writeFileSync, mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { parseInput, parseLines } from "../src/core/parse.js";
import { syndicationToken } from "../src/core/sources.js";
import { crosscheck } from "../src/core/crosscheck.js";
import { emptyPost, parseDate } from "../src/core/normalize.js";
import { crc32 } from "../src/core/zip.js";
import { runCapture } from "../src/core/capture.js";
import { mockFetch, calls } from "./mocks.js";

test("parseInput / parseLines", () => {
  assert.deepEqual(parseInput("https://x.com/foo_bar/status/1234567890123456789?s=20"), { tweetId: "1234567890123456789", screenName: "foo_bar" });
  assert.deepEqual(parseInput("https://x.com/i/web/status/123456789"), { tweetId: "123456789", screenName: null });
  assert.deepEqual(parseInput(" 1234567890123 "), { tweetId: "1234567890123", screenName: null });
  assert.throws(() => parseInput("https://example.com/x"));
  const { entries, errors } = parseLines("123456789\n\n# x\nmüll\nhttps://x.com/a/status/123456789");
  assert.equal(entries.length, 1); assert.equal(errors.length, 1);
});

test("token, dates, crc", () => {
  const tok = syndicationToken("1900000000000000099");
  assert.ok(tok && !/[0.]/.test(tok));
  assert.equal(parseDate("Tue Mar 21 20:50:14 +0000 2006"), "2006-03-21T20:50:14Z");
  assert.equal(parseDate("2026-12-10T23:13:50.000Z"), "2026-12-10T23:13:50Z");
  assert.equal(crc32(new TextEncoder().encode("123456789")), 0xcbf43926);
});

test("crosscheck tolerance (wie Python)", () => {
  const a = emptyPost(), b = emptyPost();
  Object.assign(a, { text: "Hallo Welt https://t.co/x", likes: 1000, replies: 10 });
  Object.assign(b, { text: "@someone Hallo   Welt", likes: 1010, replies: 40 });
  const { flags } = crosscheck([], { syndication: a, fxtwitter: b });
  assert.ok(!flags.includes("text_differs_between_sources"));
  assert.ok(!flags.includes("count_differs:likes"));
  assert.ok(flags.includes("count_differs:replies"));
});

test("full capture → ZIP", async () => {
  calls.length = 0;
  const res = await runCapture({ tweetId: "1900000000000000002", fetchFn: mockFetch, now: new Date("2026-12-21T10:00:00Z") });
  assert.equal(res.folder, "20261221T100000Z_andere_stimme_1900000000000000002");
  assert.equal(res.record.status, "live");
  assert.ok(res.record.flags.includes("text_differs_between_sources"));
  assert.ok(res.record.flags.includes("count_differs:likes"));
  assert.equal(res.record.media[0].file, "media/video_01.mp4");
  assert.equal(res.record.media[0].source_url, "https://video.twimg.com/a/hi.mp4");
  assert.ok(res.record.post.community_note);
  assert.deepEqual(res.record.available_sources, ["syndication", "fxtwitter"]);
  // Nie die Anmeldung der Nutzer:in mitschicken
  assert.ok(calls.every((c) => c.opts.credentials === "omit"));
  const dir = process.env.CUSTODY_TEST_OUT || mkdtempSync(join(tmpdir(), "custody-"));
  writeFileSync(join(dir, "capture.zip"), Buffer.concat(res.parts.map((p) => Buffer.from(p))));
  console.log("ZIP:", join(dir, "capture.zip"));
});

test("unavailable", async () => {
  const res = await runCapture({ tweetId: "1234567890123", fetchFn: mockFetch });
  assert.equal(res.record.status, "unavailable");
  assert.deepEqual(res.record.flags, ["post_unavailable_everywhere"]);
});

test("Medien-Limit", async () => {
  const res = await runCapture({ tweetId: "1900000000000000002", fetchFn: mockFetch, maxMediaBytes: 1000 });
  assert.equal(res.record.media[0].ok, false);
  assert.match(res.record.media[0].error, /too large/);
});

test("Record: Abgleich und Zahlen in der Sprache des Records", async () => {
  const { checkText, fmtNum } = await import("../src/core/record.js");
  const c = { check: "likes", ok: false, data: { values: { syndication: 120, fxtwitter: 480 } } };
  assert.equal(checkText("en", c), "differ: syndication 120 · fxtwitter 480");
  assert.equal(checkText("de", { check: "text", ok: false, data: { sources: ["syndication", "fxtwitter"] } }),
               "Text weicht ab zwischen: syndication, fxtwitter");
  assert.equal(fmtNum(2318, "en"), "2,318");
  assert.equal(fmtNum(2318, "de"), "2.318");
  const res = await runCapture({ tweetId: "1900000000000000002", fetchFn: mockFetch, lang: "en" });
  assert.ok(res.record.checks.every((ch) => ch.data));
});
