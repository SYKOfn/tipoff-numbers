/* Tip-Off Numbers: Page-wide behaviour (depth, offline, install, tab bar) and start-up. Loaded last: init calls into every other file.
Plain scripts loaded in order (index.html); they share one global scope, no build step. */
"use strict";
/* Data-driven sizes and colours arrive as data-s / data-w (no style attributes in markup): applied as nodes are added. */
{ const done = new WeakSet(), one = e => { if (done.has(e)) return; done.add(e); if (e.dataset.s) e.style.cssText += ";" + e.dataset.s; if (e.dataset.w) e.style.width = e.dataset.w + "%"; };
const all = n => { if (n.nodeType !== 1) return; if (n.matches("[data-s],[data-w]")) one(n); n.querySelectorAll("[data-s],[data-w]").forEach(one); };
new MutationObserver(ms => ms.forEach(m => m.addedNodes.forEach(all))).observe(document.documentElement, {childList: true, subtree: true}); all(document.body); }
/* ---------------------------------------------------------------- depth: cards lean toward the pointer and catch the light */
(function tilt() {
if (REDUCED || !window.matchMedia("(hover: hover) and (pointer: fine)").matches) return;
const SEL = "[data-tilt], .gm, .tile, .pc, .hw-card, .panel";
let cur = null, raf = 0;
const reset = el => { el.style.removeProperty("--rx"); el.style.removeProperty("--ry"); el.classList.remove("lit"); };
document.addEventListener("pointermove", e => {
const el = e.target.closest && e.target.closest(SEL);
if (cur && cur !== el) reset(cur);
cur = el;
if (!el || raf) return;
raf = requestAnimationFrame(() => {
raf = 0;
const r = el.getBoundingClientRect(), x = (e.clientX - r.left) / r.width, y = (e.clientY - r.top) / r.height;
const k = el.matches("[data-tilt]") ? 2.2 : 3.5;  // big tickets lean less
el.style.setProperty("--rx", `${((0.5 - y) * k).toFixed(2)}deg`);
el.style.setProperty("--ry", `${((x - 0.5) * k).toFixed(2)}deg`);
el.style.setProperty("--mx", `${(x * 100).toFixed(1)}%`);
el.style.setProperty("--my", `${(y * 100).toFixed(1)}%`);
el.classList.add("lit");
});
}, { passive: true });
document.addEventListener("pointerleave", () => { if (cur) reset(cur); cur = null; });
})();
/* ---------------------------------------------------------------- installable app (home-screen icon, offline copy) */
if ("serviceWorker" in navigator && (location.protocol === "https:" || location.hostname === "localhost")) {
window.addEventListener("load", () => navigator.serviceWorker.register("sw.js", { updateViaCache: "none" }).then(r => r.update()).catch(() => {}));
const hadCtrl = !!navigator.serviceWorker.controller;
navigator.serviceWorker.addEventListener("controllerchange", () => { if (hadCtrl) window.addEventListener("hashchange", () => location.reload(), { once: true }); });
}
(function installPrompt() {
const standalone = window.matchMedia("(display-mode: standalone)").matches || navigator.standalone;
const phone = window.matchMedia("(max-width: 820px)").matches;
if (standalone || !phone || LS.get("tipoff.install.dismissed", false)) return;
const ios = /iphone|ipad|ipod/i.test(navigator.userAgent);
const bar = document.createElement("div");
bar.className = "installbar";
const close = () => { bar.remove(); LS.set("tipoff.install.dismissed", true); };
if (ios) {
bar.innerHTML = `<img src="icons/icon-192.png" alt=""><p><b>Get the app</b>Tap <span class="ios-share" aria-label="Share">⬆︎</span> Share, then <b class="in">Add to Home Screen</b>.</p><button type="button" aria-label="Close">✕</button>`;
bar.querySelector("button").onclick = close;
setTimeout(() => document.body.appendChild(bar), 2500);
} else {
window.addEventListener("beforeinstallprompt", e => {
e.preventDefault();
bar.innerHTML = `<img src="icons/icon-192.png" alt=""><p><b>Get the app</b>One tap, opens full screen, works without signal.</p><button type="button" class="go">Install</button><button type="button" aria-label="Close">✕</button>`;
bar.querySelector(".go").onclick = async () => { e.prompt(); await e.userChoice.catch(() => {}); close(); };
bar.querySelector("[aria-label=Close]").onclick = close;
document.body.appendChild(bar);
});
}
})();
function offlineNote() {
let n = document.getElementById("offline-note");
if (navigator.onLine) { if (n) n.remove(); return; }
if (!n) { n = document.createElement("div"); n.id = "offline-note"; n.textContent = "No signal: showing the last saved data."; document.body.appendChild(n); }
}
window.addEventListener("online", offlineNote); window.addEventListener("offline", offlineNote); offlineNote();
document.addEventListener("click", e => {
const tb = e.target.closest && e.target.closest("[data-tech]");
if (tb) { const tk = tb.closest(".ticket"); tk.classList.toggle("show-tech"); tb.textContent = tk.classList.contains("show-tech") ? "Hide the numbers behind it" : "Show the numbers behind it"; return; }
const b = e.target.closest && e.target.closest(".search-toggle");
if (!b) return;
const f = document.querySelector(".hsearch");
f.classList.toggle("open");
if (f.classList.contains("open")) f.querySelector("input").focus();
});
/* phones and tablets: the tabs live at the bottom of the screen. The header blurs what is behind it, and a
blurred box pins anything inside it, so the tab bar is moved out of the header (and back on desktop). */
(function placeTabs() {
const mq = window.matchMedia("(max-width: 900px), (hover: none) and (pointer: coarse), (display-mode: standalone)");
const nav = document.querySelector(".nav"), home = document.querySelector(".top-inner"), brand = home && home.querySelector(".brand");
if (!nav || !home) return;
const place = () => {
if (mq.matches) { if (nav.parentElement !== document.body) document.body.appendChild(nav); nav.classList.add("tabbar"); }
else { if (nav.parentElement !== home) brand.after(nav); nav.classList.remove("tabbar"); }
};
place();
(mq.addEventListener ? mq.addEventListener("change", place) : mq.addListener(place));
})();
/* ---------------------------------------------------------------- start-up */
(async function init() {
try {
const [m, list] = await Promise.all([get("meta.json"), get("teams.json")]);
META = m;
version = META.updated || version;
for (const t of list) TEAMS[t.abbr] = t;
document.getElementById("freshness").textContent = `Updated ${ago(META.updated)}, ${META.season} season${META.mode === "demo" ? " · simulated preview data" : ""}`;
statusLine();
} catch (e) { /* pages show their own error */ }
setupSearch();
ticker();
document.addEventListener("click", async e => {
const b = e.target.closest("[data-copy]");
if (!b) return;
try { await navigator.clipboard.writeText(b.dataset.copy); b.textContent = "Copied"; } catch (err) { b.textContent = "Copy failed"; }
});
window.addEventListener("hashchange", route);
route();
})();
/* colour theme: System (follows the device), Light or Dark; kept in this browser */
(() => {
const btns = document.querySelectorAll("[data-theme-set]");
const cur = () => { try { return localStorage.getItem("tipoff-theme") || "dark"; } catch (e) { return "dark"; } };
const sync = () => btns.forEach(b => b.setAttribute("aria-pressed", b.dataset.themeSet === cur()));
btns.forEach(b => b.addEventListener("click", () => {
  const t = b.dataset.themeSet;
  try { localStorage.setItem("tipoff-theme", t); } catch (e) { /* not kept */ }
  if (t === "system") delete document.documentElement.dataset.theme; else document.documentElement.dataset.theme = t;
  sync();
  if (typeof route === "function") route();  // redraw team colours for the new theme
}));
sync();
})();
