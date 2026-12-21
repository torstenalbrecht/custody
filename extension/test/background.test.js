// Hintergrundprozess mit nachgebildeter Firefox-API: Batch → Warteschlange → Download → Freigabe
import { test } from "node:test";
import assert from "node:assert/strict";
import { mockFetch, calls } from "./mocks.js";

const log = { downloads: [], revoked: [], badges: [], tabMsgs: [], menus: [] };
let perm = true;
const listeners = { message: null, changed: null, installed: null };
let nextId = 100;

globalThis.fetch = mockFetch;
const origRevoke = URL.revokeObjectURL;
URL.revokeObjectURL = (u) => { log.revoked.push(u); origRevoke(u); };

globalThis.browser = {
  i18n: { getUILanguage: () => "de", getMessage: (k) => k },
  menus: { removeAll: async () => {}, create: (o) => log.menus.push(o), onClicked: { addListener: () => {} } },
  runtime: {
    onInstalled: { addListener: (f) => { listeners.installed = f; } },
    onMessage: { addListener: (f) => { listeners.message = f; } },
    sendMessage: async () => { throw new Error("no popup"); },   // Popup geschlossen
    getPlatformInfo: async () => ({}),
  },
  permissions: { contains: async () => perm },
  downloads: {
    download: async (o) => { const id = nextId++; log.downloads.push({ id, ...o }); return id; },
    onChanged: { addListener: (f) => { listeners.changed = f; } },
    show: async () => {},
  },
  action: { setBadgeText: (o) => log.badges.push(o.text), setBadgeBackgroundColor: () => {} },
  tabs: { sendMessage: async (id, m) => { log.tabMsgs.push({ id, m }); } },
};

await import("../src/background.js");

const waitFor = async (fn, ms = 5000) => {
  const t0 = Date.now();
  while (!fn()) { if (Date.now() - t0 > ms) throw new Error("timeout"); await new Promise((r) => setTimeout(r, 20)); }
};

test("Kontextmenüs werden bei Installation angelegt", async () => {
  await listeners.installed();
  assert.deepEqual(log.menus.map((m) => m.id), ["custody-link", "custody-page"]);
});

test("ohne Berechtigung: nichts wird abgerufen", async () => {
  perm = false; calls.length = 0;
  const res = await listeners.message({ type: "capture", urls: ["https://x.com/a/status/1900000000000000001"] }, {});
  assert.equal(res.permissionMissing, true);
  assert.equal(calls.length, 0);
  perm = true;
});

test("Batch aus dem Knopf auf x.com: Warteschlange, ZIP-Download, Freigabe, Tab-Meldung", async () => {
  const res = await listeners.message(
    { type: "capture", urls: ["https://x.com/andere_stimme/status/1900000000000000002\n1900000000000000001\nquatsch"] },
    { tab: { id: 42 } });
  assert.equal(res.accepted, 2);
  assert.equal(res.errors.length, 1);
  let state;
  for (let i = 0; i < 250; i++) {
    state = await listeners.message({ type: "state" }, {});
    if (state.items.slice(0, 2).every((it) => it.state === "done" || it.state === "error")) break;
    await new Promise((r) => setTimeout(r, 20));
  }
  assert.ok(state.items.slice(0, 2).every((i) => i.state === "done"), JSON.stringify(state.items.map((i) => [i.state, i.error])));
  assert.ok(log.downloads.every((d) => /^Custody\/\d{8}T\d{6}Z_\w+_\d+\.zip$/.test(d.filename) && d.saveAs === false));
  assert.ok(log.downloads.every((d) => d.url.startsWith("blob:")));
  // Download fertig → Blob-URL wird freigegeben
  for (const d of log.downloads) listeners.changed({ id: d.id, state: { current: "complete" } });
  assert.deepEqual(log.revoked.sort(), log.downloads.map((d) => d.url).sort());
  // Der Tab bekommt Statusmeldungen, das Symbol zeigt am Ende nichts mehr an
  assert.ok(log.tabMsgs.some((t) => t.id === 42 && t.m.item.state === "done" && t.m.item.summary.flags.length));
  assert.ok(!("tabId" in state.items[0]));
  assert.equal(log.badges.at(-1), "");
  // Zusammenfassung enthält den Manifest-Hash
  assert.match(state.items[0].summary.manifest_sha256, /^[0-9a-f]{64}$/);
});
