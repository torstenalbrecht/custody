// Quellenabgleich (wie app/crosscheck.py)
import { decodeEntities } from "./normalize.js";

export const COUNT_TOL_ABS = 5;
export const COUNT_TOL_REL = 0.02;

export function normText(t) {
  if (!t) return "";
  let s = decodeEntities(t).replace(/https?:\/\/\S+/g, "");
  s = s.trim().replace(/^(?:@\w{1,15}\s+)+/, "");
  return s.replace(/\s+/g, " ").trim();
}

const differs = (a, b) => {
  const d = Math.abs(a - b);
  return d > COUNT_TOL_ABS && d > COUNT_TOL_REL * Math.max(a, b);
};

export function crosscheck(results, posts) {
  const flags = [], checks = [];
  const live = Object.fromEntries(Object.entries(posts).filter(([, p]) => p));
  const withText = Object.fromEntries(Object.entries(live).filter(([, p]) => p.text));

  for (const r of results) {
    if (r.error && (r.status_code === null || r.status_code >= 500)) flags.push(`source_error:${r.name}`);
  }

  const names = Object.keys(withText);
  if (!names.length) {
    flags.push("post_unavailable_everywhere");
    checks.push({ check: "availability", ok: false, detail: "Keine Quelle lieferte den Post-Text.", data: { sources: [], failed: [] } });
    return { flags, checks };
  }
  const failed = results.filter((r) => !r.ok).map((r) => r.name);
  checks.push({ check: "availability", ok: true,
                detail: "Verfügbar: " + names.join(", ") + (failed.length ? "; Fehler: " + failed.join(", ") : ""),
                data: { sources: names, failed } });

  if (names.length > 1) {
    const normed = Object.fromEntries(names.map((n) => [n, normText(withText[n].text)]));
    if (new Set(Object.values(normed)).size > 1) {
      flags.push("text_differs_between_sources");
      checks.push({ check: "text", ok: false, detail: "Text weicht ab zwischen: " + names.join(", "), data: { sources: names } });
    } else {
      checks.push({ check: "text", ok: true, detail: "Text stimmt überein (" + names.join(", ") + ")", data: { sources: names } });
    }
  }

  const authors = Object.fromEntries(Object.entries(live).filter(([, p]) => p.screen_name)
    .map(([n, p]) => [n, p.screen_name.toLowerCase()]));
  if (new Set(Object.values(authors)).size > 1) {
    flags.push("author_differs");
    checks.push({ check: "author", ok: false, detail: "Autor weicht ab: " + JSON.stringify(authors), data: { values: authors } });
  }

  const times = Object.fromEntries(Object.entries(live).filter(([, p]) => p.created_at_utc)
    .map(([n, p]) => [n, p.created_at_utc]));
  const tv = Object.values(times).map((v) => Date.parse(v));
  if (tv.length > 1 && Math.max(...tv) - Math.min(...tv) > 1000) {
    flags.push("created_at_differs");
    checks.push({ check: "created_at", ok: false, detail: "Zeitpunkt weicht ab: " + JSON.stringify(times), data: { values: times } });
  }

  for (const metric of ["likes", "replies", "retweets", "quotes", "views"]) {
    const vals = Object.fromEntries(Object.entries(live).filter(([, p]) => p[metric] !== null && p[metric] !== undefined)
      .map(([n, p]) => [n, p[metric]]));
    const nums = Object.values(vals);
    if (nums.length < 2) continue;
    if (differs(Math.min(...nums), Math.max(...nums))) {
      flags.push(`count_differs:${metric}`);
      checks.push({ check: metric, ok: false, detail: `${metric} weichen ab: ${JSON.stringify(vals)}`, data: { values: vals } });
    } else {
      checks.push({ check: metric, ok: true, detail: `${metric} stimmen überein: ${JSON.stringify(vals)}`, data: { values: vals } });
    }
  }

  const mcounts = Object.fromEntries(Object.entries(live).filter(([n]) => n !== "x_page")
    .map(([n, p]) => [n, p.media.length]));
  if (new Set(Object.values(mcounts)).size > 1) {
    flags.push("media_count_differs");
    checks.push({ check: "media", ok: false, detail: "Medienanzahl weicht ab: " + JSON.stringify(mcounts), data: { values: mcounts } });
  }
  return { flags, checks };
}
