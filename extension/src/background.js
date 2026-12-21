// Custody für Firefox – Hintergrund (Event Page).
// Nimmt Aufträge von Popup, Kontextmenü und dem „Sichern“-Knopf auf x.com an, arbeitet sie
// nacheinander ab und legt jedes Evidence-Paket als ZIP im Download-Ordner ab (Custody/…).
// Es wird nichts in der Erweiterung gespeichert. Nach außen geht nur der Link des Posts an die Quellen.
import { runCapture } from "./core/capture.js";
import { parseLines } from "./core/parse.js";
import { HOST_ORIGINS } from "./core/sources.js";

const MAX_ITEMS = 30;
const MAX_MEDIA_BYTES = 200 * 1024 * 1024;
const items = [];          // nur im Arbeitsspeicher dieser Sitzung
const queue = [];
let running = false;
let seq = 0;

const lang = () => ((browser.i18n.getUILanguage() || "en").toLowerCase().startsWith("de") ? "de" : "en");

// ---------------------------------------------------------------- Kontextmenü

browser.runtime.onInstalled.addListener(() => {
  browser.menus.removeAll().then(() => {
    browser.menus.create({
      id: "custody-link", contexts: ["link"], title: browser.i18n.getMessage("menuCaptureLink"),
      targetUrlPatterns: ["https://x.com/*/status/*", "https://twitter.com/*/status/*"],
    });
    browser.menus.create({
      id: "custody-page", contexts: ["page"], title: browser.i18n.getMessage("menuCapturePage"),
      documentUrlPatterns: ["https://x.com/*/status/*", "https://twitter.com/*/status/*"],
    });
  });
});

browser.menus.onClicked.addListener((info, tab) => {
  const url = info.menuItemId === "custody-link" ? info.linkUrl : info.pageUrl;
  if (url) enqueue(url, tab?.id ?? null);
});

// ---------------------------------------------------------------- Nachrichten

browser.runtime.onMessage.addListener((msg, sender) => {
  if (msg?.type === "capture") return enqueue(msg.urls.join("\n"), sender.tab?.id ?? null);
  if (msg?.type === "state") return Promise.resolve({ items: items.map(publicItem), running });
  if (msg?.type === "show" && msg.downloadId) return browser.downloads.show(msg.downloadId);
  return undefined;
});

async function hasPermissions() {
  return browser.permissions.contains({ origins: HOST_ORIGINS });
}

async function enqueue(text, tabId) {
  const { entries, errors } = parseLines(text);
  if (!(await hasPermissions())) return { accepted: 0, errors, permissionMissing: true };
  const added = [];
  for (const e of entries) {
    const item = { id: ++seq, input: e.input, tweetId: e.tweetId, screenName: e.screenName, tabId,
                   state: "pending", step: null, summary: null, folder: null, error: null, downloadId: null };
    items.unshift(item);
    queue.push(item);
    added.push(publicItem(item));
  }
  items.splice(MAX_ITEMS);
  changed();
  processQueue();
  return { accepted: entries.length, errors, items: added, permissionMissing: false };
}

// ---------------------------------------------------------------- Abarbeitung

async function processQueue() {
  if (running) return;
  running = true;
  // Firefox beendet untätige Event Pages; regelmäßige API-Aufrufe halten sie während der Arbeit wach.
  const keepAlive = setInterval(() => browser.runtime.getPlatformInfo(), 20000);
  try {
    while (queue.length) {
      const item = queue.shift();
      item.state = "running";
      changed(item);
      try {
        const res = await runCapture({
          tweetId: item.tweetId, screenName: item.screenName, lang: lang(), maxMediaBytes: MAX_MEDIA_BYTES,
          onStep: (s) => { item.step = s; changed(item); },
        });
        item.folder = res.folder;
        item.summary = res.summary;
        item.step = "download";
        changed(item);
        item.downloadId = await saveZip(res.folder, res.parts);
        item.state = "done";
      } catch (e) {
        item.state = "error";
        item.error = `${e.name}: ${e.message}`.slice(0, 300);
      }
      item.step = null;
      changed(item);
    }
  } finally {
    clearInterval(keepAlive);
    running = false;
    changed();
  }
}

const blobUrls = new Map();   // downloadId → objectURL

async function saveZip(folder, parts) {
  const url = URL.createObjectURL(new Blob(parts, { type: "application/zip" }));
  const id = await browser.downloads.download({ url, filename: `Custody/${folder}.zip`, conflictAction: "uniquify", saveAs: false });
  blobUrls.set(id, url);
  return id;
}

browser.downloads.onChanged.addListener((delta) => {
  const state = delta.state?.current;
  if ((state === "complete" || state === "interrupted") && blobUrls.has(delta.id)) {
    URL.revokeObjectURL(blobUrls.get(delta.id));   // Paket aus dem Speicher der Erweiterung entfernen
    blobUrls.delete(delta.id);
  }
});

// ---------------------------------------------------------------- Status an Popup, Tab und Symbol

function publicItem(i) {
  const { tabId, ...rest } = i;
  return rest;
}

function changed(item) {
  const active = items.filter((i) => i.state === "pending" || i.state === "running").length;
  browser.action.setBadgeBackgroundColor({ color: "#2F6F8F" });
  browser.action.setBadgeText({ text: active ? String(active) : "" });
  browser.runtime.sendMessage({ type: "state-changed", items: items.map(publicItem), running }).catch(() => {});
  if (item?.tabId != null) {
    browser.tabs.sendMessage(item.tabId, { type: "item", item: publicItem(item) }).catch(() => {});
  }
}
