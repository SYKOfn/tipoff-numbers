/* Tip-Off Numbers offline support.
   Data (data/*.json) is fetched fresh from the network first (it changes every 15 minutes and must never be stale);
   the last good copy is used only when there is no signal.
   The app shell (HTML, CSS, JS, icons) opens straight from the cache and is refreshed in the background, so a return
   visit paints without waiting for the network; a new version shows on the next open. */
const CACHE = "tipoff-v56";
const SHELL = ["./", "./index.html", "./styles.css", "./more.css", "./js/core.js", "./js/pages.js", "./js/nav.js", "./js/players.js", "./js/views.js", "./js/boot.js", "./js/duel.js", "./js/extras.js", "./js/news.js", "./js/props.js", "./js/fan.js", "./js/feed.js", "./fonts/inter-latin.woff2", "./manifest.webmanifest", "./icons/icon-192.png", "./icons/mark.svg", "./favicon.svg"];

self.addEventListener("install", e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(SHELL.map(u => new Request(u, { cache: "reload" })))).then(() => self.skipWaiting()));
});
self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener("fetch", e => {
  const req = e.request;
  if (req.method !== "GET" || new URL(req.url).origin !== location.origin) return;
  const fresh = () => fetch(req, { cache: "no-cache" }).then(res => {
    if (res.ok) { const copy = res.clone(); caches.open(CACHE).then(c => c.put(stripVersion(req), copy)); }
    return res;
  });
  if (new URL(req.url).pathname.includes("/data/")) {
    e.respondWith(fresh().catch(() => caches.match(stripVersion(req)).then(r => r || Response.error())));
    return;
  }
  // shell: cached copy now, refreshed in the background
  e.respondWith(caches.match(stripVersion(req)).then(hit => {
    const net = fresh().catch(() => hit || caches.match("./index.html"));
    if (hit) { e.waitUntil(net.catch(() => {})); return hit; }
    return net;
  }));
});
// core.js?v=123 and core.js are the same file for the offline copy
function stripVersion(req) {
  const u = new URL(req.url);
  if (u.searchParams.has("v") || u.searchParams.has("t")) { u.searchParams.delete("v"); u.searchParams.delete("t"); return new Request(u.toString()); }
  return req;
}
