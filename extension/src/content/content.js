// Custody: „Sichern“-Knopf in der Aktionsleiste jedes Posts auf x.com / twitter.com.
// Liest nur den Link des jeweiligen Posts; sonst wird nichts von der Seite ausgewertet.
(() => {
  const DE = (browser.i18n.getUILanguage() || navigator.language || "en").toLowerCase().startsWith("de");
  const T = DE
    ? { btn: "Sichern", title: "Diesen Post mit Custody sichern. Sendet den Link des Posts an X, fxtwitter.com und vxtwitter.com.", queued: "Wird gesichert …",
        done: "Gesichert – ZIP im Download-Ordner (Custody/)", error: "Sichern fehlgeschlagen",
        perm: "Custody braucht Zugriff: Bitte im Custody-Symbol der Symbolleiste erlauben.", flags: (n) => (n === 1 ? "Abweichung" : "Abweichungen") }
    : { btn: "Capture", title: "Capture this post with Custody. Sends the post's link to X, fxtwitter.com and vxtwitter.com.", queued: "Capturing …",
        done: "Captured – ZIP in your downloads folder (Custody/)", error: "Capture failed",
        perm: "Custody needs access: please allow it via the Custody toolbar icon.", flags: (n) => (n === 1 ? "discrepancy" : "discrepancies") };

  function icon() {
    // Schild mit Haken, per DOM-Methoden gebaut
    const NS = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(NS, "svg");
    for (const [k, v] of Object.entries({ viewBox: "0 0 24 24", width: "16", height: "16", "aria-hidden": "true" })) svg.setAttribute(k, v);
    const path = document.createElementNS(NS, "path");
    for (const [k, v] of Object.entries({ fill: "none", stroke: "currentColor", "stroke-width": "2", "stroke-linecap": "round",
      "stroke-linejoin": "round", d: "M12 3l7 3v5c0 4.5-3 8.3-7 10-4-1.7-7-5.5-7-10V6z M8.5 12l2.5 2.5 4.5-5" })) path.setAttribute(k, v);
    svg.append(path);
    return svg;
  }
  const pending = new Map();   // tweetId → Knopf

  function statusUrl(article) {
    // Der Zeitstempel eines Posts verlinkt immer auf seine Statusseite
    const a = article.querySelector('a[href*="/status/"] time')?.closest("a");
    if (!a) return null;
    const m = a.getAttribute("href").match(/^\/([A-Za-z0-9_]{1,15})\/status\/(\d+)/);
    return m ? { url: `https://x.com/${m[1]}/status/${m[2]}`, id: m[2] } : null;
  }

  function toast(text, kind) {
    let box = document.getElementById("custody-toast");
    if (!box) {
      box = document.createElement("div");
      box.id = "custody-toast";
      document.body.append(box);
    }
    box.textContent = text;
    box.className = kind || "";
    box.hidden = false;
    clearTimeout(box._t);
    box._t = setTimeout(() => { box.hidden = true; }, kind === "error" ? 8000 : 5000);
  }

  function addButton(article) {
    if (article.dataset.custody) return;
    const bar = article.querySelector('div[role="group"]');
    const info = statusUrl(article);
    if (!bar || !info) return;
    article.dataset.custody = "1";
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "custody-btn";
    btn.title = T.title;
    btn.append(icon(), document.createTextNode(T.btn));
    btn.addEventListener("click", async (ev) => {
      ev.preventDefault();
      ev.stopPropagation();       // sonst öffnet x.com den Post
      btn.disabled = true;
      btn.classList.add("busy");
      try {
        const res = await browser.runtime.sendMessage({ type: "capture", urls: [info.url] });
        if (res.permissionMissing) { toast(T.perm, "error"); reset(btn); return; }
        pending.set(info.id, btn);
        toast(T.queued);
      } catch (e) {
        toast(`${T.error}: ${e.message}`, "error");
        reset(btn);
      }
    });
    bar.append(btn);
  }

  function reset(btn) {
    btn.disabled = false;
    btn.classList.remove("busy");
  }

  browser.runtime.onMessage.addListener((msg) => {
    if (msg?.type !== "item") return;
    const it = msg.item;
    const btn = pending.get(it.tweetId);
    if (it.state === "done") {
      const n = it.summary?.flags?.length || 0;
      toast(n ? `${T.done} · ${n} ${T.flags(n)}` : T.done, n ? "warn" : "ok");
      if (btn) { reset(btn); btn.classList.add("saved"); pending.delete(it.tweetId); }
    } else if (it.state === "error") {
      toast(`${T.error}: ${it.error}`, "error");
      if (btn) { reset(btn); pending.delete(it.tweetId); }
    }
  });

  const scan = () => document.querySelectorAll('article[data-testid="tweet"]').forEach(addButton);
  let scheduled = false;
  new MutationObserver(() => {
    if (scheduled) return;
    scheduled = true;
    requestAnimationFrame(() => { scheduled = false; scan(); });
  }).observe(document.body, { childList: true, subtree: true });
  scan();
})();
