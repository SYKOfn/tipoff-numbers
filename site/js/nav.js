/* Tip-Off Numbers: Search, routing between pages, page transitions and the status line.
Plain scripts loaded in order (index.html); they share one global scope, no build step. */
"use strict";
/* ---------------------------------------------------------------- search & routing */
/* search: players, teams, tonight's games and every page, fully usable from the keyboard (an ARIA combobox) */
const PAGES = [["Tonight", "#/", "Tonight's games, chances and projections"],
["Games", "#/games", "Every upcoming game"], ["Players", "#/players", "Every player, projections and lines"],
["Big nights", "#/nights", "First basket, double-double, triple-double, 40 points"], ["Lab", "#/lab", "Ten analyst tools: explore, search, simulate"], ["Put a card on your site", "#/embed", "Free game and player cards that update themselves"], ["Player explorer", "#/lab/explore", "Any stat against any stat"], ["Season simulator", "#/lab/season", "Playoff and lottery odds with your what-ifs"],
["Game finder", "#/lab/finder", "Search every box score, streaks and records"], ["What if", "#/lab/whatif", "Change minutes, see the chances move"], ["Matchup machine", "#/lab/matchup", "Any two teams, any court"], ["Team map", "#/lab/teams", "Attack, defence, four factors, form"],
["Lineups", "#/lab/lineups", "Best fives, pairs, on and off"], ["Position map", "#/lab/defence", "How each team attacks and defends by position"], ["Schedule strength", "#/lab/schedule", "Rest, back-to-backs, difficulty"], ["Injury report", "#/lab/injuries", "Every player out, by team"],
["Standings", "#/standings", "Both conferences"], ["Teams", "#/teams", "All 30 teams"],
["Model accuracy", "#/accuracy", "How often the chances came true"], ["Mind ranking", "#/mind", "Psychological edges by team"],
["How it works", "#/about", "Methods and tests"]];
function searchHits(q, ps, games) {
const has = (...xs) => xs.join(" ").toLowerCase().includes(q);
const out = [];
PAGES.filter(([n, u, d]) => q ? has(n, d) : !u.startsWith("#/lab/")).slice(0, q ? 4 : PAGES.length).forEach(([n, href, d]) => out.push({ href, kind: "Page", html: `<b>${h(n)}</b><span class="sub">${h(d)}</span>` }));
games.filter(g => !q || has(T(g.away).name, T(g.home).name, g.away, g.home)).slice(0, q ? 4 : 0)
.forEach(g => out.push({ href: `#/game/${g.id}`, kind: "Game", html: `${disc(g.away, "xs")}${disc(g.home, "xs")}<b>${h(T(g.away).short)} at ${h(T(g.home).short)}</b><span class="sub">${tip(g.tip)}</span>` }));
if (q) {
Object.values(TEAMS).filter(t => has(t.name, t.abbr)).slice(0, 4).forEach(t => out.push({ href: `#/team/${t.abbr}`, kind: "Team", html: `${disc(t.abbr, "xs")}<b>${h(t.name)}</b><span class="sub">${h(t.record || "")}</span>` }));
if (q.length >= 2) ps.filter(p => p.name.toLowerCase().includes(q)).slice(0, 8).forEach(p => out.push({ href: `#/player/${p.id}`, kind: "Player", html: `${disc(p.team, "xs")}<b>${h(p.name)}</b><span class="sub">${fx(p.ppg)} ppg</span>` }));
}
return out;
}
/* search answers (design 2026-12-19): "luka 30", "jokic 12 reb", "sga o5.5 ast" give our chance at that number in the
   player's next game, from the same numbers as his page's "chance of at least" ladder */
const ASK_ST = { p: "pts", pt: "pts", pts: "pts", point: "pts", points: "pts", r: "reb", reb: "reb", rebs: "reb", rebound: "reb", rebounds: "reb",
a: "ast", ast: "ast", asts: "ast", assist: "ast", assists: "ast", 3: "tpm", "3s": "tpm", "3pm": "tpm", "3pt": "tpm", three: "tpm", threes: "tpm", tpm: "tpm", pra: "pra" };
const ASK_NM = { pts: "points", reb: "rebounds", ast: "assists", tpm: "threes", pra: "points + rebounds + assists" };
const fold = s => s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
async function askAnswer(q, ps) {
const m = q.match(/^(.*?[a-z].*?)\s+(?:over\s+|o)?(\d{1,2}(?:\.5)?)\s*\+?\s*([a-z0-9]+)?$/);
const st = m && (m[3] ? ASK_ST[m[3]] : "pts");
if (!st || !ps.length) return null;
const w = fold(m[1]).trim(), tok = w.split(/\s+/);
const p = ps.filter(x => { const parts = fold(x.name).split(/[\s.'-]+/).filter(Boolean); return tok.every(t => parts.some(y => y.startsWith(t))) || (tok.length === 1 && w.length > 1 && parts.map(y => y[0]).join("") === w); })
.sort((a, b) => (!!b.next_game - !!a.next_game) || (b.ppg || 0) - (a.ppg || 0))[0];
if (!p) return null;
let k = Math.ceil(parseFloat(m[2])), n = null, lg = [];
try { const pj = await get(`player/${p.id}.json`); n = pj.next; lg = (pj.log || []).filter(g => g.min).slice(0, 20); } catch (e) { n = null; }
const val = g => st === "pra" ? (g.pts || 0) + (g.reb || 0) + (g.ast || 0) : g[st], l20 = () => lg.length >= 5 ? ` · reached in ${lg.filter(g => (val(g) ?? -1) >= k).length} of his last ${lg.length}` : "";
const A = (v, sub, pr) => ({ href: `#/player/${p.id}`, kind: "Answer", html: `${disc(p.team, "xs")}<span class="ans-t"><b>${h(p.name)} ${k}+ ${ASK_NM[st]}</b><span class="sub">${sub}</span>${pr != null ? dots(pr) : ""}</span>${v ? `<b class="num ans-v">${v}</b>` : ""}` });
if (!n || !n.game) return A("", "No game in the next few days");
if (n.out) return A("", `Out for the next game${n.status ? ` (${h(n.status)})` : ""}`);
const when = `${tip(n.tip)} vs ${h(T(n.opp).short || n.opp)}`, ge = n.ge && n.ge[st];
if (ge) { const i = k - ge[0], pr = i < 0 ? .995 : i >= ge[1].length ? .005 : ge[1][i]; return A(i < 0 ? "over 99%" : i >= ge[1].length ? "under 1%" : pct(pr), `${when} · our chance${l20()}`, pr); }
const ls = (n.lines || {})[st] || [];
if (!ls.length) return A("", "No projection for this number");
const near = ls.reduce((a, b) => Math.abs(Math.ceil(b.line) - k) < Math.abs(Math.ceil(a.line) - k) ? b : a), exact = Math.ceil(near.line) === k;
k = Math.ceil(near.line);
return A(pct(near.over), `${when} · our chance${exact ? "" : " (the nearest number we publish)"}${l20()}`, near.over);
}
/* a shareable answer page (research 2026-12-19): #/ask/luka%2030. Not indexed (hash address); the player page stays the canonical one */
async function askPage(q) {
setTitle(q ? `${q}: our chance` : "Ask");
const a = q ? await askAnswer(q.toLowerCase(), await get("players.json")) : null;
app.innerHTML = `<div class="wrap tm-page"><h1>${h(q || "Ask")}</h1>${a ? `<p class="drop ask-c"><a class="ans" href="${a.href}">${a.html}</a></p>
<p class="tsub mt8"><button type="button" class="btn2" data-askcopy>Copy link</button> <a href="${a.href}">Full player page</a></p>`
: `<p class="sub">No answer for “${h(q)}”. Type a player and a number in the search box, like “luka 30” or “jokic 12 reb”.</p>`}<p class="tsub">Predictions, not betting advice.</p></div>`;
const b = app.querySelector("[data-askcopy]");
if (b) b.onclick = async () => { try { await navigator.clipboard.writeText(location.href); b.textContent = "Link copied"; } catch (e) { prompt("Copy this link", location.href); } };
}
function setupSearch() {
const f = document.querySelector("[data-search]");
const input = f.querySelector("input"), drop = f.querySelector(".drop");
let hits = [], act = -1, ps = null, games = null;
const close = () => { f.classList.remove("cmd"); drop.hidden = true; act = -1; input.setAttribute("aria-expanded", "false"); input.removeAttribute("aria-activedescendant"); };
const mark = () => {
drop.querySelectorAll("[role=option]").forEach((o, i) => { o.setAttribute("aria-selected", i === act ? "true" : "false"); if (i === act) o.scrollIntoView({ block: "nearest" }); });
if (act >= 0) input.setAttribute("aria-activedescendant", `hq-o${act}`); else input.removeAttribute("aria-activedescendant");
};
const go = i => { const x = hits[i]; if (!x) return; close(); input.value = ""; input.blur(); f.classList.remove("open"); location.hash = x.href; };
const show = async () => {
const q = input.value.trim().toLowerCase();
if (ps === null) { try { ps = await get("players.json"); } catch (e) { ps = []; } }
if (games === null) { try { games = ((await get("schedule.json")).upcoming || []).slice(0, 15); } catch (e) { games = []; } }
if (input.value.trim().toLowerCase() !== q) return;
hits = searchHits(q, ps, games);
const ans = await askAnswer(q, ps);
if (input.value.trim().toLowerCase() !== q) return;
if (ans) hits.unshift(ans, { href: `#/ask/${encodeURIComponent(q)}`, kind: "Answer", html: `<span class="sub">Open this answer as a page to share it</span>` });
act = hits.length ? 0 : -1;
let last = "";
drop.innerHTML = hits.length ? hits.map((x, i) => `${x.kind !== last ? (last = x.kind, `<p class="drop-h" role="presentation">${x.kind}s</p>`) : ""}<a id="hq-o${i}" role="option"${x.kind === "Answer" ? ' class="ans"' : ""} aria-selected="false" href="${x.href}" tabindex="-1">${x.html}</a>`).join("")
: `<p class="p8 sub" role="presentation">Nothing found for “${h(q)}”.</p>`;
drop.hidden = false; input.setAttribute("aria-expanded", "true"); mark();
};
input.addEventListener("input", show);
/* command bar (design 2026-12-19): Ctrl or Cmd + K opens the search in the middle of the screen */
input.setAttribute("aria-keyshortcuts", "/ Control+K Meta+K");
document.addEventListener("keydown", e => { if (e.key.toLowerCase() !== "k" || !(e.metaKey || e.ctrlKey) || e.altKey || e.shiftKey) return;
e.preventDefault(); f.classList.add("open", "cmd"); input.focus(); show(); });
input.addEventListener("focus", show);
input.addEventListener("keydown", e => {
if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); if (drop.hidden) return show(); if (!hits.length) return; act = (act + (e.key === "ArrowDown" ? 1 : -1) + hits.length) % hits.length; mark(); }
else if (e.key === "Escape") { e.preventDefault(); close(); input.value = ""; input.blur(); f.classList.remove("open"); }
});
drop.addEventListener("mousedown", e => e.preventDefault());  // keep focus in the field while clicking a result
drop.addEventListener("click", e => { const a = e.target.closest("[role=option]"); if (a) { e.preventDefault(); go(+a.id.slice(4)); } });
f.addEventListener("submit", e => { e.preventDefault(); go(act >= 0 ? act : 0); });
document.addEventListener("click", e => { if (!f.contains(e.target) && !e.target.closest(".search-toggle")) close(); });
window.addEventListener("hashchange", close);
document.addEventListener("click", e => { if (e.target.closest("[data-open-search]")) { f.classList.add("open"); input.focus(); } });
document.addEventListener("keydown", e => {
if (e.key !== "/" || e.metaKey || e.ctrlKey || e.altKey || /^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName) || document.activeElement.isContentEditable) return;
e.preventDefault(); f.classList.add("open"); input.focus();
});
}
/* the "More" menu closes with Escape (focus back on its button) and when a link inside it is followed */
(function moreMenu() {
const d = document.querySelector("details.more");
if (!d) return;
d.addEventListener("keydown", e => { if (e.key === "Escape" && d.open) { d.open = false; d.querySelector("summary").focus(); } });
document.addEventListener("click", e => { if (d.open && !d.contains(e.target)) d.open = false; });
})();
/* skip link: straight to the page content (a plain #app link would be read as a route) */
document.addEventListener("click", e => {
const s = e.target.closest && e.target.closest("[data-skip]");
if (s) { e.preventDefault(); app.focus(); app.scrollIntoView(); }
});
let LAST_HASH = null;
let NAVIGATED = false;
let LAST_GAME = null;
let LAST_PLAYER = null;  // the player page we came from (its name flies back into the list)  // the game page we came from (its card grows back on the way home)
const SCROLL = {};
let ROUTE = 0, SHOWN = 0;  // the newest page asked for, and the newest one drawn
/* "On this page" (2026-12-30): long pages get a row of section links that stays under the header and marks where you are.
   Built from the page's own headings, so a new section appears in it without more code. */
const JUMP = { "Last games against our projection": "Last games", "Chance of at least": "Chances", "Hit rate against a line": "Hit rate", "With a teammate off the floor": "Teammates", "Stories about him": "News", "Against each opponent": "By opponent", "Season by season": "Seasons", "Live record": "Live record", "Player projections vs the bookmakers' line": "Against the market", "Player chances": "Said and came", "This season's model checks": "Checks", "What each factor is worth": "Factors" };
let JUMP_OFF = null;
function jumpBar(page, again) {
  if (JUMP_OFF) { JUMP_OFF(); JUMP_OFF = null; }
  app.querySelector(".jump")?.remove();
  if (!["player", "accuracy", "team", "game"].includes(page)) return;
  const hs = [...app.querySelectorAll("h2")].filter(e => e.offsetParent && !e.closest("a,article") && (e.closest("summary") || !e.closest("details:not([open])")));
  if (!again) { const here = location.hash, n0 = app.querySelectorAll("h2").length; setTimeout(() => { if (location.hash === here && app.querySelectorAll("h2").length !== n0) jumpBar(page, true); }, 1800); }
  if (hs.length < 5) return;
  let anc = hs[0].parentElement;
  while (anc !== app && (!anc.contains(hs[hs.length - 1]) || /grid|flex/.test(getComputedStyle(anc).display))) anc = anc.parentElement;
  let first = hs[0]; while (first.parentElement !== anc) first = first.parentElement;
  const top = document.querySelector(".top")?.offsetHeight || 0, nav = document.createElement("nav");
  document.documentElement.style.setProperty("--toph", top + "px");
  nav.className = "jump"; nav.setAttribute("aria-label", "On this page");
  nav.innerHTML = hs.map((e, i) => { const t = (e.childNodes[0]?.textContent || e.textContent).trim(), k = t.split(/[:,]/)[0].trim(); return `<button type="button" data-i="${i}">${h(JUMP[t] || JUMP[k] || k)}</button>`; }).join("");
  anc.insertBefore(nav, first);
  if (nav.getBoundingClientRect().left < 8) nav.classList.add("wrap");  // full-width parent: line the chips up with the page's text
  const bs = [...nav.children], off = () => top + nav.offsetHeight + 10;
  let cur = -1, tick = 0, held = -1;  // held: the chip pressed last; it stays marked while its section is in the row on top (two can sit side by side)
  const mark = () => { tick = 0; let i = -1; const y = hs.map(e => e.getBoundingClientRect().top); y.forEach((t, j) => { if (t < off() + 24) i = j; });
    if (i >= 0) i = held >= 0 && (Math.abs(y[held] - y[i]) < 5 || (held > i && innerHeight + scrollY > document.documentElement.scrollHeight - 3)) ? held : y.findIndex(t => Math.abs(t - y[i]) < 5);
    if (i === cur) return; cur = i;
    bs.forEach((b, j) => j === i ? b.setAttribute("aria-current", "true") : b.removeAttribute("aria-current"));
    if (i >= 0) nav.scrollLeft = Math.max(0, bs[i].offsetLeft - nav.clientWidth / 2 + bs[i].offsetWidth / 2); };
  const on = () => { if (!tick) tick = requestAnimationFrame(mark); };
  nav.onclick = e => { const b = e.target.closest("button"); if (!b) return; const t = hs[held = +b.dataset.i], d = t.closest(".shut"); if (d) d.open = true;
    window.scrollTo({ top: t.getBoundingClientRect().top + scrollY - off(), behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" }); on(); t.classList.add("hit"); setTimeout(() => t.classList.remove("hit"), 1400); };
  window.addEventListener("scroll", on, { passive: true }); JUMP_OFF = () => window.removeEventListener("scroll", on);
}
async function route(quiet) {
quiet = quiet === true;  // redraw without motion (hashchange passes its event here)
if (app.dataset.drawn != null) {  // the home page came drawn (tools/draw_home.py): live data goes in place, without motion
if (document.documentElement.classList.contains("nodrawn")) { app.innerHTML = ""; delete app.dataset.drawn; } else quiet = true;
}
const MINE = ++ROUTE;
if (/^#(access_token|error)=/.test(location.hash)) { await need("js/account.js"); return authCallback(); }
if (LAST_HASH !== null) SCROLL[LAST_HASH] = window.scrollY;
const HERE = location.hash || "#/";
LAST_HASH = HERE;
app.oninput = app.onchange = app.onclick = null;
const parts = location.hash.replace(/^#\/?/, "").split("/");
const [page, arg] = parts;
document.querySelectorAll("[data-nav]").forEach(a => a.setAttribute("aria-current", a.dataset.nav === (page || "home") || (page === "game" && a.dataset.nav === "games") || (page === "team" && a.dataset.nav === "teams") || ((page === "player" || page === "compare") && a.dataset.nav === "players") || ((page === "you" || page === "misses") && a.dataset.nav === "accuracy") || (["feed", "post", "u"].includes(page) && a.dataset.nav === "news") ? "page" : "false"));
const more = document.querySelector("[data-nav-more]");
if (more) {
more.setAttribute("aria-current", document.querySelector(".more-menu [aria-current='page']") && !document.querySelector(".nav > a[aria-current='page']") ? "page" : "false");
more.parentElement.open = false;
}
const render = async () => {
stopLive();
try {
if (page && page !== "home") await Promise.all([need("js/views.js"), need("js/players.js")]);
if (!page) await home();
else if (page === "games") await games(arg);
else if (page === "game") await game(arg);
else if (page === "standings") await standings();
else if (page === "teams") await teams();
else if (page === "team") await team(arg);
else if (page === "players") await playersPage();
else if (page === "player") await player(arg);
else if (page === "mind") await mind();
else if (page === "compare") { await need("js/extras.js"); await comparePage(arg, parts[2]); }
else if (["parlay", "results", "ladder", "you"].includes(page)) { location.hash = "#/"; return; }  // predictions only since Nov 2026
else if (page === "news") { await need("js/feed.js"); await need("js/news.js"); await news(arg); }
else if (page === "feed") { await need("js/account.js"); await need("js/social.js"); await need("js/feed.js"); await feedPage(); }
else if (page === "post" || page === "u") { await need("js/account.js"); await need("js/social.js"); await (page === "post" ? postPage(arg) : userPage(decodeURIComponent(arg || ""))); }
else if (page === "account" || page === "calls" || page === "leaders") { await need("js/account.js"); await ({ account: accountPage, calls: callsPage, leaders: leadersPage })[page](); }
else if (page === "props") { await need("js/props.js"); await props(); }
else if (page === "check" || page === "card") { await need("js/check.js"); await (page === "card" ? cardPage() : checkPage(arg, ...parts.slice(2))); }
else if (page === "nights") { await need("js/nights.js"); await nightsPage(arg); }
else if (page === "lab") { await need("js/lab.js"); await labPage(arg, parts.slice(2).join("/")); }
else if (page === "ask") await askPage(decodeURIComponent(arg || ""));
else if (page === "accuracy") await accuracy();
else if (page === "misses") { await need("js/fan.js"); await missesPage(); }
else if (page === "embed") { await need("js/embed-make.js"); await embedPage(parts[1], parts[2]); }
else if (page === "about") { await about(); const s = arg && document.getElementById(arg); if (s) { s.querySelectorAll("details.shut").forEach(d => { d.open = true; }); SCROLL[HERE] = SCROLL[HERE] || s.getBoundingClientRect().top + scrollY - 70; } }
else await home();
app.querySelectorAll(".tscroll").forEach(e => { e.tabIndex = 0; e.setAttribute("role", "region"); e.setAttribute("aria-label", "Table, scrolls sideways"); });
jumpBar(page);
} catch (err) {
const gone = /^404 /.test(err.message), net = !navigator.onLine || /fetch|network|load failed/i.test(err.message);
if (!gone && !net) console.error(err);
app.innerHTML = `<div class="pt40 wrap">${nothing(gone ? "Nothing at this address" : "Couldn't load this page", gone ? "The game may be old, or the player may have left the league." : net ? "There is no connection right now." : "Something went wrong on our side.", [...(gone ? [] : [["Try again"]]), ["Tonight's games", "#/"], ["All players", "#/players/all"]])}</div>`;
const again = app.querySelector("[data-again]"); if (again) again.onclick = () => route();
}
delete app.dataset.drawn;
if (MINE !== ROUTE) {  // a slow page finished after the visitor had moved on: put back the one they chose
if (SHOWN === ROUTE) await route(true);
return;
}
SHOWN = MINE;
window.scrollTo(0, SCROLL[HERE] || 0);
enhance(app);
if (VT) nameNew(page, prev);
};
const VT = !!(!quiet && document.startViewTransition && !REDUCED && app.firstElementChild && !app.querySelector(".sk, .loading"));
const depth = depthOf(page, arg), root = document.documentElement, prev = { page: LAST_PAGE, depth: LAST_DEPTH, player: LAST_PLAYER, game: LAST_GAME };
LAST_DEPTH = depth; LAST_PAGE = page || "home";
LAST_GAME = page === "game" ? arg : LAST_GAME;
LAST_PLAYER = page === "player" ? arg : page === "players" ? LAST_PLAYER : null;
if (VT) {
nameOld(page, prev);
root.dataset.dir = prev.depth == null || depth === prev.depth ? "" : depth > prev.depth ? "fwd" : "back";
app.classList.remove("entering", "leaving");
const tr = CUR_TR = document.startViewTransition(render);
tr.ready.catch(() => {}); tr.updateCallbackDone.catch(() => {});
try { await tr.finished; } catch (e) { /* skipped: the page is still rendered */ }
if (CUR_TR === tr) {  // a newer navigation owns the names and the direction now
document.querySelectorAll("[style*='view-transition-name']").forEach(e => { e.style.viewTransitionName = ""; });
delete root.dataset.dir;
}
} else if (quiet) {
app.classList.remove("entering", "leaving");
await render();
} else {
app.classList.remove("entering");
app.classList.add("leaving");
const leaveDone = new Promise(r => setTimeout(r, REDUCED ? 0 : 140));
if (!app.firstElementChild || app.querySelector(".loading")) app.innerHTML = skeleton();
await leaveDone;
await render();
if (MINE !== ROUTE) return;
app.classList.remove("leaving");
void app.offsetWidth;  // restart the entrance animation
app.classList.add("entering");
document.querySelectorAll("[style*='view-transition-name']").forEach(e => { e.style.viewTransitionName = ""; });
}
const first = !NAVIGATED;
NAVIGATED = true;
if (MINE !== ROUTE || quiet) return;  // only the page on screen takes the focus and is announced
if (!first) app.focus({ preventScroll: true });
const ann = document.getElementById("announce");
if (ann) { const h1 = app.querySelector("h1"); ann.textContent = `${h1 ? h1.innerText.replace(/\s+/g, " ").trim() : document.title}, page loaded`; }
}
/* ---------------------------------------------------------------- motion */
/* slide-over and morph (design 2026-12-19): a deeper page slides in over the last one and back slides it away; the
   tapped player or game grows into the next page's header and shrinks back into its row on the way back */
let LAST_PAGE = null, LAST_DEPTH = null, CLICKED = null, MORPH_FWD = false, CUR_TR = null;
const depthOf = (page, arg) => page === "player" ? 2 : ["game", "team", "compare"].includes(page) || (page === "news" && arg) ? 1 : 0;
document.addEventListener("click", e => { const a = e.target.closest && e.target.closest('a[href^="#/player/"], a[href^="#/game/"]'); CLICKED = a ? { a, href: a.getAttribute("href"), t: Date.now() } : null; }, true);
const inView = e => { if (!e) return false; const r = e.getBoundingClientRect(); return r.width > 0 && r.bottom > 0 && r.top < innerHeight; };
const vtn = (e, n) => { if (inView(e) && !(e.tagName === "IMG" && !(e.complete && e.naturalWidth))) e.style.viewTransitionName = n; };
function nameLink(a, kind) {
if (!a) return;
if (kind === "game") return vtn(a.matches(".gm") ? a : a.querySelector(".gm") || a, "game-hero");
vtn(a.querySelector("img"), "player-photo");
vtn(a.matches(".pc-name") ? a : a.querySelector(".pc-name, b") || a, "player-name");
}
function nameHead(kind) {
if (kind === "game") return vtn(app.querySelector(".slab"), "game-hero");
vtn(app.querySelector(".phero img"), "player-photo"); vtn(app.querySelector(".pid h1"), "player-name");
}
function nameOld(page, prev) {
MORPH_FWD = !!(CLICKED && Date.now() - CLICKED.t < 2000 && CLICKED.href === location.hash && CLICKED.a.isConnected && inView(CLICKED.a));
if (MORPH_FWD) return nameLink(CLICKED.a, page);
if (prev.page === "player" && page !== "player") nameHead("player");
else if (prev.page === "game" && page !== "game") nameHead("game");
}
function nameNew(page, prev) {
if (page === "player" || page === "game") nameHead(page);
if (MORPH_FWD) return;
const back = prev.page === "player" && prev.player ? ["player", `#/player/${CSS.escape(prev.player)}`] : prev.page === "game" && prev.game ? ["game", `#/game/${CSS.escape(prev.game)}`] : null;
if (back && back[0] !== page) nameLink([...app.querySelectorAll(`a[href="${back[1]}"]`)].find(inView), back[0]);
}
/* rows glide to their new places when a table is sorted or filtered (measure, redraw, play back the difference) */
async function glide(root, draw) {
const rows = () => { const n = {}; return [...root.querySelectorAll("tbody tr")].slice(0, 80).map(r => { const a = r.querySelector("a[href]"), k = a ? a.getAttribute("href") : ""; n[k] = (n[k] || 0) + 1; return [`${k}|${n[k]}`, r]; }); };
const was = REDUCED ? null : new Map(rows().filter(([, r]) => inView(r)).map(([k, r]) => [k, r.getBoundingClientRect().top]));
await draw();
seenNote(root);
if (!was || !was.size) return;
rows().forEach(([k, r]) => { if (!inView(r)) return; const y = was.get(k), e = { duration: 220, easing: "cubic-bezier(.2,.8,.2,1)" };
if (y == null) r.animate([{ opacity: 0 }, { opacity: 1 }], e); else { const dy = y - r.getBoundingClientRect().top; if (Math.abs(dy) > 1) r.animate([{ transform: `translateY(${dy}px)` }, { transform: "none" }], e); } });
}
const seenNote = root => { const t = root && root.querySelector(".chg") && !root.querySelector(".chg-note") && root.querySelector("table"); if (t) (t.closest(".tw, .tscroll") || t).insertAdjacentHTML("afterend", `<p class="tsub chg-note">▲▼ changed since you last looked.</p>`); };
/* live numbers roll to their new value and glow once */
function liveSwap(box, html) {
const old = [...box.querySelectorAll(".n, .num")].map(e => e.textContent);
box.innerHTML = html;
if (REDUCED) return;
box.querySelectorAll(".n, .num").forEach((e, i) => { if (old[i] == null || old[i] === e.textContent) return;
const up = parseFloat(e.textContent) >= parseFloat(old[i]); e.innerHTML = `<span class="rl flash">${e.innerHTML}</span>`;
e.firstChild.animate([{ transform: `translateY(${up ? 8 : -8}px)`, opacity: 0 }, { transform: "none", opacity: 1 }], { duration: 250, easing: "cubic-bezier(.2,.8,.2,1)" }); });
}
const REDUCED = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
function skeleton() {
const blk = (w, hgt, r = 18) => `<div class="sk" data-s="width:${w};height:${hgt}px;border-radius:${r}px"></div>`;
return `<div class="pt72 wrap">${blk("180px", 14, 7)}<div class="h18"></div>${blk("60%", 64, 14)}<div class="h14"></div>${blk("40%", 20, 8)}
<div class="gfill">${blk("100%", 190, 22).repeat(4)}</div></div>`;
}
function enhance(root) {
seenNote(root);
if (!REDUCED) root.querySelectorAll(".tile .v.num, .take .v, .tk-foot .v, .rec-tiles .v.num, .ph-tiles .v, .count").forEach(el => countUp(el));
}
function countUp(el) {
const txt = el.textContent.trim(), m = txt.match(/^([^0-9\-−+]*)([+\-−]?)([0-9]+(?:[.,][0-9]+)?)(.*)$/);
if (!m || el.dataset.counted || /[:\/]/.test(txt)) return;
el.dataset.counted = "1";
const [, pre, sign, num, post] = m, target = parseFloat(num.replace(",", ".")), dec = (num.split(/[.,]/)[1] || "").length;
if (!isFinite(target) || target === 0) return;
const t0 = performance.now(), dur = 700;
const step = t => {
const k = Math.min(1, (t - t0) / dur), e = 1 - Math.pow(1 - k, 3);
el.textContent = `${pre}${sign}${(target * e).toFixed(dec)}${post}`;
if (k < 1) requestAnimationFrame(step); else el.textContent = txt;
};
requestAnimationFrame(step);
}
/* status line: is everything working? */
async function statusLine() {
const el = document.getElementById("status");
if (!el || !META.updated) return;
const st = META.status || {};
let chk = null, blocked = null;
// this file exists only after a failed safety check, which also stops the data: ask only when the data is late
if (Date.now() - new Date(META.updated) > 40 * 60000) try { blocked = await get("checks_failed.json"); } catch (e) { blocked = null; }
try { chk = await get("checks.json"); } catch (e) { chk = null; }
const hm = iso => new Date(iso).toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" });
const ageMin = (Date.now() - new Date(META.updated)) / 60000;
const parts = [];
parts.push(`<span class="${ageMin > 200 ? "down" : "up"}">●</span> Last update ${hm(META.updated)}${ageMin > 200 ? " (late)" : ""}`);
if (META.injuries_as_of) parts.push(`Injury report checked ${hm(META.injuries_as_of)}`);
parts.push(blocked ? `<span class="down">Safety checks blocked the last run: showing the previous good version</span>`
: chk ? (chk.ok ? `Safety checks passed (${chk.games_checked} games)` : `<span class="down">Safety checks failed</span>`) : "Safety checks: not run yet");
if (st.next_refresh) parts.push(`Next refresh about ${hm(st.next_refresh)} (your local time)`);
if (st.collector_errors && st.collector_errors.length) parts.push(`<span class="down" title="${h(st.collector_errors.join(" | "))}">feed warnings: ${st.collector_errors.length}</span>`);
el.innerHTML = parts.join(" · ");
const pill = document.getElementById("statuspill");
if (pill) {
const bad = blocked || (chk && !chk.ok) || ageMin > 200;
pill.innerHTML = `<span class="dot ${bad ? "bad" : ""}"></span>Updated ${hm(META.updated)}<span class="pill-x"> · ${blocked ? "showing last good version" : chk ? (chk.ok ? "Safety checks passed" : "Safety checks failed") : "checks pending"}</span>`;
pill.title = pill.textContent;
}
}
/* the next page starts loading on press, about a tenth of a second before the click counts */
document.addEventListener("pointerdown", e => {
const a = e.button ? null : e.target.closest && e.target.closest('a[href^="#/"]'), m = a && /^#\/(player|game|team)\/(\w+)$/.exec(a.getAttribute("href"));
if (m) get(`${m[1]}/${m[2]}.json`).catch(() => {});
}, { passive: true });
