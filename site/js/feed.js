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
function fPost(p) {
  const tm = p.team && T(p.team), who = tm && tm.logo ? `<img class="f-av" src="${h(tm.logo)}" alt="" loading="lazy">` : `<img class="f-av" src="icons/mark.svg" alt="">`;
  const txt = p.link ? `<a href="${h(p.link)}">${h(p.text)}</a>` : h(p.text);
  return `<li class="f-post">${who}<div><p class="f-meta"><b>${FKIND[p.kind] || "Post"}</b> <time datetime="${h(p.at)}">${fAgo(p.at)}</time></p>
<p class="f-txt">${txt}</p>${p.video ? ytBox(p.video, p.text) : ""}</div></li>`;
}
async function feedPage() {
  setTitle("Feed");
  const d = await get("feed.json").catch(() => ({ posts: [] })), ps = d.posts || [];
  const kinds = [...new Set(ps.map(p => p.kind))];
  app.innerHTML = `<div class="wrap pt40 f-wrap"><h1>Feed</h1><p class="sub">What changed, as it happens. Updated every 15 minutes.</p>
${kinds.length > 1 ? `<div class="f-flt" role="group" aria-label="Show">${["all", ...kinds].map(k => `<button type="button" data-fk="${k}" aria-pressed="${k === "all"}">${k === "all" ? "All" : FKIND[k] || k}</button>`).join("")}</div>` : ""}
${ps.length ? `<ol class="f-list">${ps.map(fPost).join("")}</ol>` : `<p class="empty">The first posts appear after the next update.</p>`}</div>`;
  app.querySelectorAll("[data-fk]").forEach(b => b.onclick = () => {
    const k = b.dataset.fk;
    app.querySelectorAll("[data-fk]").forEach(x => x.setAttribute("aria-pressed", x === b));
    app.querySelector(".f-list").innerHTML = ps.filter(p => k === "all" || p.kind === k).map(fPost).join("");
  });
}
