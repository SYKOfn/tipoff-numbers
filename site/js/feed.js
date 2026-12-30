/* Tip-Off Numbers: the Feed (#/feed). Short posts the data update writes every 15 minutes (pipeline/feed.py) plus a
   few from the news desk. Videos load from YouTube only when the reader presses Play (privacy-enhanced mode). */
"use strict";
const FKIND = { status: "Status", move: "Projection", final: "Final", story: "Story", video: "Video", note: "Desk" };
const fAgo = t => { const m = Math.round((Date.now() - new Date(t)) / 6e4); return m < 60 ? `${Math.max(m, 1)} min` : m < 1440 ? `${Math.round(m / 60)} h` : `${Math.round(m / 1440)} d`; };
function ytBox(v, title) {
  return `<div class="yt" data-yt="${h(v.id)}"><button type="button" class="yt-play" aria-label="Play video: ${h(title)}">Play video</button>
<span class="yt-src">${h(v.channel || "YouTube")} on YouTube · <a href="https://www.youtube.com/watch?v=${h(v.id)}" target="_blank" rel="noopener">Open</a></span></div>`;
}
document.addEventListener("click", e => {
  const b = e.target.closest(".yt-play"); if (!b) return;
  const box = b.closest(".yt"), f = document.createElement("iframe");
  f.src = `https://www.youtube-nocookie.com/embed/${encodeURIComponent(box.dataset.yt)}?autoplay=1`;
  f.title = b.getAttribute("aria-label").replace("Play video: ", ""); f.allow = "autoplay; encrypted-media; picture-in-picture"; f.allowFullscreen = true;
  box.replaceChildren(f); box.classList.add("on");
});
/* X-style timeline (owner, 2026-12-19): one column, name + time line, link cards for stories, share action,
   "Show new posts" pill when the 15-minute update adds posts. No counts: we never show numbers we don't have. */
const fAgoX = t => { const d = new Date(t), m = Math.round((Date.now() - d) / 6e4); return m < 60 ? `${Math.max(m, 1)}m` : m < 1440 ? `${Math.round(m / 60)}h` : d.toLocaleDateString("en-GB", { day: "numeric", month: "short" }); };
let F_NEWS = {};
function fCard(p) {
  const id = (p.link || "").startsWith("#/news/") ? p.link.slice(7) : null, a = id && F_NEWS[id];
  if (!a) return "";
  return `<a class="f-card" href="${h(p.link)}"><span class="f-card-k">Story</span><b>${h(a.title)}</b>${a.dek ? `<span>${h(a.dek)}</span>` : ""}</a>`;
}
function fPost(p) {
  const tm = p.team && T(p.team), card = fCard(p), url = `${location.origin}${location.pathname}${p.link || "#/feed"}`;
  const txt = p.link && !card ? `<a href="${h(p.link)}">${h(p.text)}</a>` : h(p.text);
  return `<li class="f-post" data-k="${h(p.kind)}"><img class="f-av" src="icons/mark.svg" alt=""><div class="f-body">
<p class="f-meta"><b>Tip-Off Numbers</b><span>${h(FKIND[p.kind] || "Post")}${tm ? ` · ${h(tm.short || tm.name)}` : ""} · <time datetime="${h(p.at)}" title="${h(new Date(p.at).toLocaleString("en-GB"))}">${fAgoX(p.at)}</time></span></p>
<p class="f-txt">${txt}</p>${card}${p.video ? ytBox(p.video, p.text) : ""}
<div class="f-act">${p.link ? `<a href="${h(p.link)}">Open</a>` : ""}<button type="button" data-fshare="${h(url)}" data-ftxt="${h(p.text)}">Share</button></div></div></li>`;
}
document.addEventListener("click", async e => {
  const b = e.target.closest("[data-fshare]"); if (!b) return;
  const d = { title: "Tip-Off Numbers", text: b.dataset.ftxt, url: b.dataset.fshare };
  try { if (navigator.share) await navigator.share(d); else { await navigator.clipboard.writeText(`${d.text} ${d.url}`); b.textContent = "Copied"; } } catch (err) { /* closed */ }
});
let F_POLL = 0;
/* News and the feed are one section since 2026-12-30 (five main tabs): the same two tabs open both pages */
const newsTabs = on => `<nav class="sec2" aria-label="News and community"><a href="#/news"${on === "news" ? ' aria-current="page"' : ""}>Stories</a><a href="#/feed"${on === "feed" ? ' aria-current="page"' : ""}>Community</a></nav>`;
async function feedPage() {
  setTitle("Community");
  const [d, nw] = await Promise.all([get("feed.json").catch(() => ({ posts: [] })), get("news.json").catch(() => ({ articles: [] }))]);
  F_NEWS = Object.fromEntries((nw.articles || []).map(a => [a.id, a]));
  let ps = d.posts || [], k = "all";
  const kinds = [...new Set(ps.map(p => p.kind))];
  /* X's "Following": posts about the teams of My players (this browser, or synced to your account) */
  let my = []; try { my = JSON.parse(localStorage.getItem(MY_K)) || []; } catch (e) { /* none */ }
  const fteams = my.length ? new Set((await get("players.json").catch(() => [])).filter(p => my.includes(p.id)).map(p => p.team)) : new Set();
  /* people's posts (social.js): merged into For you by time; Following adds the people you follow */
  let fol = new Set();
  if (typeof sbOn === "function" && sbOn()) {
    const me = await sMe(), up = await sPosts("&parent_id=is.null");
    if (me) fol = new Set(((await sb(`/rest/v1/follows?select=followee&follower=eq.${me.id}`).catch(() => [])) || []).map(f => f.followee));
    ps = [...ps, ...up.map(u => ({ ...u, kind: "people", at: u.created }))].sort((x, y) => String(y.at).localeCompare(String(x.at)));
    if (up.length || me) kinds.unshift("people");
  }
  if (fteams.size || fol.size) kinds.unshift("following");
  const one = p => p.kind === "people" ? sPost(p) : fPost(p); let max = 20;
  const list = () => ps.filter(p => k === "all" || (k === "following" ? (p.kind === "people" ? fol.has(p.user_id) : fteams.has(p.team)) : p.kind === k)).slice(0, max).map(one).join("") || `<li class="empty">Nothing here yet.</li>`;
  app.innerHTML = `<div class="wrap pt40 f-wrap">${newsTabs("feed")}<h1>Community</h1><p class="sub">What changed, as it happens. Updated every 15 minutes.</p>
${kinds.length > 1 ? `<div class="f-tabs" role="group" aria-label="Show">${["all", ...kinds].map(x => `<button type="button" data-fk="${x}" aria-pressed="${x === "all"}">${x === "all" ? "For you" : x === "following" ? "Following" : x === "people" ? "People" : FKIND[x] || x}</button>`).join("")}</div>` : ""}
${typeof sComposer === "function" && sbOn() ? sComposer() : ""}<button type="button" class="f-new" hidden></button>
${ps.length ? `<ol class="f-list">${list()}</ol><button type="button" class="fold">Show more posts</button>` : `<p class="empty">The first posts appear after the next update.</p>`}</div>`;
  document.documentElement.style.setProperty("--toph", (document.querySelector(".top")?.offsetHeight || 0) + "px");
  const ol = app.querySelector(".f-list"), pill = app.querySelector(".f-new");
  app.querySelectorAll("[data-fk]").forEach(b => b.onclick = () => {
    k = b.dataset.fk; app.querySelectorAll("[data-fk]").forEach(x => x.setAttribute("aria-pressed", x === b));
    if (ol) { max = 20; ol.innerHTML = list(); left(); }
  });
  const fb = app.querySelector(".fold"), left = () => { if (fb) fb.hidden = ol.children.length < max; };
  if (fb) fb.onclick = () => { const n = ol.children.length; max += 40; ol.innerHTML = list(); left(); const a = ol.children[n]?.querySelector("a"); if (a) a.focus({ preventScroll: true }); };
  left();
  let fresh = null;
  pill.onclick = () => { pill.hidden = true; window.scrollTo({ top: 0, behavior: "smooth" }); route(); };
  clearInterval(F_POLL);
  F_POLL = setInterval(async () => {
    if (location.hash !== "#/feed" || document.hidden) return;
    try {
      const r = await fetch(`data/feed.json?t=${Date.now()}`).then(x => x.json()), seen = new Set(ps.map(p => p.at + p.text));
      const n = (r.posts || []).filter(p => !seen.has(p.at + p.text)).length;
      if (n) { fresh = r.posts; pill.textContent = `Show ${n} new post${n > 1 ? "s" : ""}`; pill.hidden = false; }
    } catch (err) { /* offline */ }
  }, 120000);
}
