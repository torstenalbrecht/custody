// Popup: Links einfügen (vorbelegt mit dem aktuellen Post), Berechtigungen, Captures dieser Sitzung
import { HOST_ORIGINS } from "../core/sources.js";
import { flagLabel } from "../core/record.js";

const lang = (browser.i18n.getUILanguage() || "en").toLowerCase().startsWith("de") ? "de" : "en";
const S = {
  de: {
    local: "ohne Konto", capture: "Sichern", hint: "Ein Link pro Zeile",
    placeholder: "https://x.com/nutzer/status/1234567890123456789",
    session: "Diese Sitzung", empty: "Noch nichts gesichert. Tipp: Auf x.com gibt es an jedem Post einen Knopf „Sichern“.",
    footer: "Pakete landen im Download-Ordner unter Custody/.", source: "Quellcode", help: "Hilfe",
    disclosure: "Beim Sichern geht der Link des Posts an X, fxtwitter.com und vxtwitter.com, ohne deine X-Anmeldung. Sonst wird nichts übertragen.",
    privacy: "Datenschutz",
    perm_text: "Custody braucht Zugriff auf X und die Quellen-Dienste, um Posts abzurufen.",
    perm_button: "Zugriff erlauben", perm_missing: "Zugriff fehlt – bitte oben erlauben.",
    pending: "wartet", running: "läuft", done: "gesichert", error: "Fehler", unavailable: "nicht verfügbar",
    show: "Im Ordner zeigen", copy: "Hash kopieren", copied: "kopiert",
    flag: (n) => `${n} Flag${n > 1 ? "s" : ""}`, media: "Medien", invalid: "Ignoriert:",
  },
  en: {
    local: "no account", capture: "Capture", hint: "One link per line",
    placeholder: "https://x.com/user/status/1234567890123456789",
    session: "This session", empty: "Nothing captured yet. Tip: on x.com every post has a “Capture” button.",
    footer: "Packages go to your downloads folder under Custody/.", source: "Source code", help: "Help",
    disclosure: "Capturing sends the post's link to X, fxtwitter.com and vxtwitter.com, without your X login. Nothing else is transmitted.",
    privacy: "Privacy",
    perm_text: "Custody needs access to X and the source services to fetch posts.",
    perm_button: "Allow access", perm_missing: "Access missing – please allow it above.",
    pending: "pending", running: "running", done: "captured", error: "error", unavailable: "unavailable",
    show: "Show in folder", copy: "Copy hash", copied: "copied",
    flag: (n) => `${n} flag${n > 1 ? "s" : ""}`, media: "media", invalid: "Ignored:",
  },
}[lang];

const $ = (id) => document.getElementById(id);
document.querySelectorAll("[data-i18n]").forEach((el) => { el.textContent = S[el.dataset.i18n]; });
if (lang === "en") {
  document.getElementById("help").href = "https://crisisindata.org/en/custody/support";
  document.getElementById("privacy").href = "https://crisisindata.org/en/custody/privacy";
}
$("urls").placeholder = S.placeholder;

async function checkPermissions() {
  const ok = await browser.permissions.contains({ origins: HOST_ORIGINS });
  $("perm").hidden = ok;
  return ok;
}

$("grant").addEventListener("click", async () => {
  // permissions.request muss direkt aus der Nutzeraktion kommen
  await browser.permissions.request({ origins: HOST_ORIGINS });
  checkPermissions();
});

// Aktuellen Tab vorbelegen, wenn es ein Post ist
browser.tabs.query({ active: true, currentWindow: true }).then(([tab]) => {
  if (tab?.url && /^https:\/\/(x|twitter)\.com\/[^/]+\/status\/\d+/.test(tab.url)) $("urls").value = tab.url.split("?")[0];
});

$("form").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  const text = $("urls").value.trim();
  if (!text) return;
  const res = await browser.runtime.sendMessage({ type: "capture", urls: [text] });
  const msgs = [];
  if (res.permissionMissing) msgs.push(S.perm_missing);
  if (res.errors?.length) msgs.push(`${S.invalid} ${res.errors.join(" · ")}`);
  $("msg").hidden = !msgs.length;
  $("msg").textContent = msgs.join(" ");
  if (res.accepted) $("urls").value = "";
  checkPermissions();
});

$("urls").addEventListener("keydown", (e) => {
  if ((e.metaKey || e.ctrlKey) && e.key === "Enter") $("form").requestSubmit();
});

function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
}

function render(items) {
  const list = $("list");
  list.replaceChildren();
  $("empty").hidden = items.length > 0;
  for (const it of items) {
    const li = el("li");
    const top = el("div", "top");
    const handle = it.summary?.screen_name || it.screenName;
    top.append(el("span", "handle", handle ? `@${handle}` : it.tweetId));
    const status = it.state === "done" ? it.summary.status : it.state;
    top.append(el("span", `pill ${status}`, it.state === "done" && status !== "live" ? S[status] || status : S[it.state]));
    if (it.summary?.flags?.length) {
      const f = el("span", "flags", S.flag(it.summary.flags.length));
      f.title = it.summary.flags.map((x) => flagLabel(lang, x)).join("\n");
      top.append(f);
    }
    li.append(top);
    if (it.state === "running" && it.step) li.append(el("div", "meta", `… ${it.step}`));
    if (it.summary) {
      li.append(el("div", "meta", `${it.summary.media_count} ${S.media} · ${(it.summary.bytes / 1048576).toFixed(1)} MB · SHA-256 ${it.summary.manifest_sha256.slice(0, 16)}…`));
    }
    if (it.error) li.append(el("div", "err", it.error));
    if (it.state === "done") {
      const actions = el("div", "actions");
      const show = el("button", "link", S.show);
      show.addEventListener("click", () => browser.runtime.sendMessage({ type: "show", downloadId: it.downloadId }));
      const copy = el("button", "link", S.copy);
      copy.title = it.summary.manifest_sha256;
      copy.addEventListener("click", async () => {
        await navigator.clipboard.writeText(it.summary.manifest_sha256);
        copy.textContent = S.copied;
      });
      actions.append(show, copy);
      li.append(actions);
    }
    list.append(li);
  }
}

browser.runtime.onMessage.addListener((msg) => {
  if (msg?.type === "state-changed") render(msg.items);
});
browser.runtime.sendMessage({ type: "state" }).then((s) => render(s.items));
checkPermissions();
