/* Tip-Off Numbers: News. Short AI-assisted stories, approved by the owner before they appear (pipeline/newsroom.py).
   #/news: the lead story on its team colour, then the latest. #/news/{id}: one story. Loaded on demand. */
"use strict";
const NKIND = k => h({ take: "Our take", video: "Video" }[k] || k || "Story");
const ndate = d => new Date(d + "T12:00:00Z").toLocaleDateString("en-GB", { day: "numeric", month: "short" });
async function newsArt() {
const [n, phs] = await Promise.all([get("news.json").catch(() => ({ articles: [] })), get("photos.json").catch(() => ({}))]);
return { arts: n.articles || [], nba: phs.nba || {} };
}
/* the picture: the player's cutout on his team colour, or the final score for a team story */
function nPic(a, nba, big) {
const ts = teamSet(a.team);
const cut = (id, cls) => `<img class="${cls}" width="520" height="380" src="${h(cutout(id, nba[id], big))}" alt="" ${big && innerWidth > 700 ? "" : 'loading="lazy"'} data-fb="${h(cutoutErr(id, big))}">`;
/* card variety: trade = two players face to face; player/preview = a big number beside the cutout */
const st = a.stat && a.stat.n ? `<span class="n-stat"><b class="num">${h(a.stat.n)}</b><small>${h(a.stat.of || "")}${a.stat.vs ? `<br>we said ${h(a.stat.vs)}` : ""}</small></span>` : "";
/* story art (2026-12-30): four poster treatments of the same cutout, picked by the story's id so a feed is not one picture
   repeated: 0 giant outlined number, 1 black and white on the team colour, 2 stripes and a hard shadow, 3 spotlight with a white edge */
const art = a.player2 ? 5 : a.player ? [...String(a.id)].reduce((s, c) => s + c.charCodeAt(0), 0) % 4 : 4;  // 4 a team story: its crest on a court grid; 5 a trade: two teams' colours
const bign = a.stat && a.stat.n && (art === 0 || art === 2) ? `<span class="n-big num" aria-hidden="true">${h(a.stat.n)}</span>` : "";
const img = a.player && a.player2 ? `<span class="n-duo">${cut(a.player, "n-cut")}${cut(a.player2, "n-cut n-cut2")}</span>`
  : a.player ? bign + cut(a.player, "n-cut") + st
  : st || (a.score ? `<span class="n-score num" aria-hidden="true">${h(a.score.replace("-", "–"))}</span>` : "");
return `<div class="n-pic" data-art="${art}" data-bg="${h(ts.bg)}"${art === 5 ? ` data-bg2="${h(teamSet((a.teams || []).find(t => t !== a.team) || a.team).bg)}"` : ""} data-num="${h(ts.num)}">${T(a.team).logo && !bign ? `<img class="n-logo" ${crest(T(a.team).logo, 300)} alt="" loading="lazy">` : ""}${img}</div>`;
}
const nMeta = a => `<p class="n-meta">${NKIND(a.kind)} · ${ndate(a.date)} · AI-assisted</p>`;
function nPaint(root) { root.querySelectorAll("[data-bg]").forEach(e => { e.style.setProperty("--rbg", e.dataset.bg); if (e.dataset.bg2) e.style.setProperty("--rbg2", e.dataset.bg2); e.style.setProperty("--rnum", e.dataset.num); }); }
const nCard = (a, nba) => `<a class="n-card" href="#/news/${h(a.id)}">${nPic(a, nba)}<div>${nMeta(a)}<h3>${h(a.title)}</h3><p class="n-dek">${h(a.dek)}</p></div></a>`;
/* stories about a team or a player, for their pages and the home page */
async function newsFor(f) { const { arts, nba } = await newsArt(); return { list: arts.filter(f), nba }; }
const newsSection = (list, nba, title) => list.length ? `<section class="n-sec"><div class="n-sh"><h2>${h(title)}</h2><a class="n-all" href="#/news">All news</a></div><div class="n-grid">${list.map(a => nCard(a, nba)).join("")}</div></section>` : "";
async function news(id) {
const { arts, nba } = await newsArt();
if (id) return newsOne(arts.find(a => a.id === id), arts, nba);
setTitle("News");
if (!arts.length) { app.innerHTML = `<div class="wrap pt40">${newsTabs("news")}<h1>News</h1><p class="sub">The first stories appear here after tonight's games.</p></div>`; return; }
const [lead, ...rest] = arts;
app.innerHTML = `<div class="gp news"><div class="wrap">${newsTabs("news")}</div>
<a class="n-lead" href="#/news/${h(lead.id)}">${nPic(lead, nba, true)}<div class="n-lead-t wrap">${nMeta(lead)}<h1>${h(lead.title)}</h1><p class="n-dek">${h(lead.dek)}</p></div></a>
<div class="wrap"><div class="n-sh"><h2>Latest</h2><span class="n-meta">Previews, recaps and streaks, written with AI from our numbers and linked sources</span></div>
<div class="n-grid">${rest.map(a => nCard(a, nba)).join("")}</div></div></div>`;
foldList(app.querySelector(".n-grid"), ".n-card", 12, "stories");
nPaint(app);
}
function newsOne(a, arts, nba) {
if (!a) { app.innerHTML = `<div class="wrap pt40">${nothing("This story is gone", "Stories stay up for the season; older ones are removed.", [["All stories", "#/news"], ["Tonight's games", "#/"]])}</div>`; return; }
setTitle(a.title);
const more = arts.filter(x => x.id !== a.id).slice(0, 3);
app.innerHTML = `<div class="gp news"><article>
<header class="n-lead n-art">${nPic(a, nba, true)}<div class="n-lead-t wrap">${nMeta(a)}<h1>${h(a.title)}</h1><p class="n-dek">${h(a.dek)}</p></div></header>
<div class="wrap n-body">${a.video && typeof ytBox === "function" ? ytBox(a.video, a.video.title || a.title) : ""}${a.body.map(p => `<p>${h(p)}</p>`).join("")}
<p class="n-foot">By Tip-Off Numbers. AI-assisted, from our published numbers${(() => { const s = a.source, link = typeof s === "string" ? s : s && s.link; if (!link) return ""; const name = typeof s === "string" ? "the ESPN recap" : `the report by ${s.name || "ESPN"}`; return `; ${a.kind === "trade" ? "trade details from" : "game facts from"} <a href="${h(link)}" target="_blank" rel="noopener">${h(name)}</a>`; })()}. Predictions, not betting advice.</p>
<p class="n-links">${a.player ? `<a href="#/player/${h(a.player)}">Player page</a>` : ""}${a.game ? `<a href="#/game/${h(a.game)}">Game page</a>` : ""}<a href="#/team/${h(a.team)}">${h(T(a.team).name || a.team)}</a><button type="button" class="n-share" data-url="${h(new URL(`s/n/${a.id}.html`, location.href.split("#")[0]).href)}">Share</button></p></div></article>
${more.length ? `<div class="wrap"><div class="n-sh"><h2>More stories</h2></div><div class="n-grid">${more.map(x => `<a class="n-card" href="#/news/${h(x.id)}">${nPic(x, nba)}<div>${nMeta(x)}<h3>${h(x.title)}</h3></div></a>`).join("")}</div></div>` : ""}</div>`;
nPaint(app);
}

/* share the story's own page (it carries the preview image), not the app link */
document.addEventListener("click", async e => {
  const b = e.target.closest(".n-share"); if (!b) return;
  const url = b.dataset.url, title = document.title;
  try { if (navigator.share) { await navigator.share({ title, url }); return; } await navigator.clipboard.writeText(url); b.textContent = "Link copied"; }
  catch (err) { /* share sheet closed */ }
});
