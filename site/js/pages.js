/* Tip-Off Numbers: Pages: Tonight, games, standings, teams, a game, model accuracy, how it works.
Plain scripts loaded in order (index.html); they share one global scope, no build step. */
"use strict";
const T3 = [["pts", "Points"], ["reb", "Rebounds"], ["ast", "Assists"], ["tpm", "Threes"]];
/* ---------------------------------------------------------------- home */
/* ---------------------------------------------------------------- Tonight (home) */
/* likely range: a bar on a fixed scale per stat (points 0-50, rebounds 0-20, assists 0-15) with the projection
   marked, then the numbers; the bar is decoration, the text carries the meaning */
const RGMAX = { pts: 50, reb: 20, ast: 15, tpm: 10, pra: 70, min: 48 };
const rg = (p, s) => {
if (!p.rng || !p.rng[s]) return "";
const [lo, hi] = p.rng[s], mx = RGMAX[s] || 50, c = v => Math.max(0, Math.min(100, v / mx * 100)).toFixed(1);
const mark = p[s] != null ? `<b data-s="left:${c(p[s])}%"></b>` : "";
return `<small class="rg"><span class="rb" aria-hidden="true"><i data-s="left:${c(lo)}%;width:${(c(hi) - c(lo)).toFixed(1)}%"></i>${mark}</span>${lo}–${hi}</small>`;
};
function teamInk(ab) {
const t = T(ab), lum = c => { const n = parseInt((c || "#555").slice(1), 16); const r = n >> 16 & 255, g = n >> 8 & 255, b = n & 255; return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
return lum(t.color) >= 60 ? t.color : (lum(t.alt) >= 60 ? t.alt : "#5B6070");
}
function safeBg(c) {
let n = parseInt(c.slice(1), 16), r = n >> 16, g = n >> 8 & 255, b = n & 255;
const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }, L = () => 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b);
for (let i = 0; i < 12 && Math.max(1.05 / (L() + 0.05), (L() + 0.05) / 0.05) < 5; i++) { r = r * .88 | 0; g = g * .88 | 0; b = b * .88 | 0; }
return "#" + ((1 << 24) + (r << 16) + (g << 8) + b).toString(16).slice(1);
}
function teamCols(A, H) {
const q = c => parseInt(c.slice(1), 16), x = T(A).color || "#555", y = T(H).color || "#555", a = q(x), b = q(y);
const d = Math.abs((a >> 16) - (b >> 16)) + Math.abs((a >> 8 & 255) - (b >> 8 & 255)) + Math.abs((a & 255) - (b & 255));
return [x, d < 120 ? (T(H).alt || "#006BB6") : y].map(safeBg);
}
const tipTime = iso => { if (!iso) return ""; const d = new Date(iso), t = d.toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit", hour12: false }); return d.getHours() < 6 ? `${t} ${d.toLocaleDateString("en-GB", { weekday: "short" })}` : t; };
/* ---------------------------------------------------------------- Tonight cards (one answer per card, details on tap) */
/* First visits (2026-12-30): one line on what the site is and three ways in, in the top story's place on a phone so the
   board stays on the first screen. Shown for the first 5 home views or until closed; nothing leaves the browser. */
function helloHtml() {
  let n = 0; try { n = +localStorage.getItem("tipoff-hello") || 0; if (n < 5) localStorage.setItem("tipoff-hello", n + 1); } catch (e) { return ""; }
  return n >= 5 ? "" : `<div class="wrap hello-w"><aside class="hello" aria-label="New here?"><p><b>New here?</b> Predictions for every NBA game and player tonight, each one scored afterwards.</p>
<p class="hello-a"><a href="#/players">Find a player</a><a href="#/props">Props</a><a href="#/accuracy">Track record</a></p><button type="button" data-hello aria-label="Hide this note">&times;</button></aside></div>`;
}
document.addEventListener("click", e => { const b = e.target.closest && e.target.closest("[data-hello]"); if (!b) return; try { localStorage.setItem("tipoff-hello", 9); } catch (x) {} b.closest(".hello-w").remove(); });
/* put new markup in the place of old, touching only what changed: nothing already on the screen is drawn twice */
function patchIn(a, b) {
if (a.isEqualNode(b)) return;
if (a.nodeType !== 1 || a.nodeName !== b.nodeName || a.childNodes.length !== b.childNodes.length) { a.replaceWith(b); return; }
for (const x of [...a.attributes]) if (!b.hasAttribute(x.name) && x.name !== "style") a.removeAttribute(x.name);
for (const x of [...b.attributes]) if (a.getAttribute(x.name) !== x.value) a.setAttribute(x.name, x.value);
if (b.dataset.s) a.style.cssText = b.dataset.s; if (b.dataset.w) a.style.width = b.dataset.w + "%";
const B = [...b.childNodes]; [...a.childNodes].forEach((c, i) => patchIn(c, B[i]));
}
async function home() {
const [sch, acc, plist, hn] = await Promise.all([get("schedule.json"), get("accuracy.json"), get("players.json").catch(() => []), need("js/news.js").then(() => newsArt()).catch(() => null)]);
setTitle("");
const days = byDay(sch.upcoming);
const d1 = [...days.keys()][0];
const tonight = sch.upcoming.filter(c => c.day === d1).sort((a, b) => a.tip.localeCompare(b.tip));
const first = tonight.length ? tonight[0].tip : null;
const live = acc.live && acc.live.n ? acc.live : null;
const gj = await Promise.all(tonight.map(c => get("lite/" + c.id + ".json").catch(() => get("game/" + c.id + ".json")).catch(() => null)));
const nm = c => T(c.win_home >= .5 ? c.home : c.away).short;
const fav = c => Math.max(c.win_home, 1 - c.win_home);
const sl = [];
if (tonight.length) {
const cl = [...tonight].sort((x, y) => Math.abs(x.win_home - .5) - Math.abs(y.win_home - .5))[0], bf = [...tonight].sort((x, y) => fav(y) - fav(x))[0];
sl.push([cl, `Closest game: ${T(cl.away).short} at ${T(cl.home).short}, ${pct(cl.win_home)} to ${pct(1 - cl.win_home)}.`]);
sl.push([bf, `Biggest favourite: ${nm(bf)} at ${pct(fav(bf))} against ${T(bf.win_home >= .5 ? bf.away : bf.home).short}.`]);
let mx = null;
tonight.forEach((c, i) => { const g = gj[i]; if (g) ["home", "away"].forEach(sd => { const m = g[sd] && g[sd].missing; if (m != null && (!mx || m > mx.m)) mx = { c, m, ab: g[sd].abbr, l: (g[sd].missing_list || [])[0] }; }); });
if (mx && mx.m > 0) sl.push([mx.c, `Most missing: ${T(mx.ab).short} lack ${pct(mx.m)} of their usual production${mx.l ? `, led by ${mx.l.name}` : ""}.`]);
else { const ht = [...tonight].sort((x, y) => y.total - x.total)[0]; sl.push([ht, `Everyone is healthy tonight. Highest scoring: ${T(ht.away).short} at ${T(ht.home).short}, about ${fx(ht.total, 0)} points.`]); }
}
const now = Date.now();
const inPlay = tonight.filter(c => c.home_pts == null && (c.live || Date.parse(c.tip) <= now));
const nextTip = tonight.find(c => c.home_pts == null && Date.parse(c.tip) > now);
let w7 = "";
{ const rc = acc.recent || [], ld = rc.reduce((m, r) => r.day > m ? r.day : m, ""), cut = ld ? new Date(new Date(ld + "T12:00:00Z") - 6 * 864e5).toISOString().slice(0, 10) : "", w = rc.filter(r => r.day >= cut);
if (w.length) w7 = `; <b class="num">${w.filter(r => (r.margin >= 0) === (r.home_pts > r.away_pts)).length} of ${w.length}</b> in the last 7 days`; }
let calHtml = "";
{ const cal = live && live.calibration || [], bk = [[0, .65], [.65, .8], [.8, 2]].map(([lo, hi]) => { const q = cal.filter(x => x.p >= lo && x.p < hi), n = q.reduce((m, x) => m + x.n, 0); return n ? { p: q.reduce((m, x) => m + x.p * x.n, 0) / n, w: q.reduce((m, x) => m + x.hit * x.n, 0) / n, n } : null; }).filter(Boolean);
if (bk.length) calHtml = `<p class="rs-cal">${bk.map(b => `<span><i class="dot"></i>said <b class="num">${pct(b.p)}</b> → won <b class="num">${pct(b.w)}</b></span>`).join("")}</p>`; }
const rec = live ? `<a class="tn-rec" data-record href="#/accuracy"><span class="rs-k">Our record</span><span class="rs-v"><b class="num">${Math.round(live.hit * live.n)} of ${live.n}</b> <span>games called right this season (${pct(live.hit)})${w7}</span></span>${calHtml}<span class="rs-go">See the full record</span></a>` : `<a class="tn-rec" data-record href="#/accuracy">Our calls: record starts with tonight's games</a>`;
const story = sl.length ? `<ul class="tn-story" data-storylines>${sl.map(([c, t]) => `<li><a href="#/game/${h(c.id)}">${h(t)}</a></li>`).join("")}</ul>` : "";
const lastDay = sch.results.length ? sch.results[0].day : null;
const last = sch.results.filter(c => c.day === lastDay);
const lastHtml = last.length ? `<section class="panel2"><h2 class="h2t">Last night</h2>${last.map(c => `<a class="kv" href="#/game/${h(c.id)}"><span>${h(c.away)} ${c.away_pts} at ${h(c.home)} ${c.home_pts}</span><b class="${c.hit ? "ok-t" : "bad-t"}" aria-label="${c.hit ? "called right" : "called wrong"}">${c.hit ? "✓" : "✗"}</b></a>`).join("")}</section>` : "";
const rows = [];
tonight.forEach((c, i) => { const g = gj[i]; if (g && g.players) ["home", "away"].forEach(sd => (g.players[sd] || []).filter(p => !p.out && p.pts != null).forEach(p => rows.push({ ...p, team: g[sd].abbr, opp: (sd === "home" ? "vs " : "@ ") + (sd === "home" ? c.away : c.home), gid: c.id }))); });
const gcards = tonight.map(c => { const done = c.home_pts != null, ph = c.win_home, isLive = !done && (c.live || Date.parse(c.tip) <= now), ls = isLive && c.live && c.live.home_pts != null && c.live;
const row = sd => `<div class="gc-r">${T(c[sd]).logo ? `<img ${crest(T(c[sd]).logo)} alt="" loading="lazy">` : "<span></span>"}<b>${h(c[sd])}</b><small>${h(T(c[sd]).record || "")}</small><span class="num">${done ? c[sd + "_pts"] : ls ? ls[sd + "_pts"] : fx(c[sd + "_pts_proj"] ?? (sd === "home" ? (c.total + c.margin) / 2 : (c.total - c.margin) / 2), 0)}</span></div>`;
return `<a class="gc" href="#/game/${h(c.id)}" data-a="${h(T(c.away).color)}" data-h="${h(T(c.home).color)}"><div class="gc-t"><span>${done ? "Final" : isLive ? '<b class="live">Live</b>' : tipTime(c.tip)}</span><span>${done ? "" : ls ? h(ls.detail || "") : c.tv ? "TV · projected" : "projected"}</span></div>${row("away")}${row("home")}${winBar(1 - ph)}<div class="gc-p"><span>${pct(1 - ph)}</span>${done || isLive ? "<small>before tip-off</small>" : ""}<span>${pct(ph)}</span></div></a>`; }).join("");
const arts = hn ? hn.arts : [], lead = arts[0];
const hero = lead ? `<div class="news"><section class="h-top wrap" aria-label="Top stories"><a class="n-lead h-lead" href="#/news/${h(lead.id)}">${nPic(lead, hn.nba, true)}<div class="n-lead-t">${nMeta(lead)}<h2 class="h-h">${h(lead.title)}</h2><p class="n-dek">${h(lead.dek)}</p></div></a>
<aside class="h-stories"><h2 class="h2t">Top stories</h2><ol>${arts.slice(1, 6).map(a => `<li><a href="#/news/${h(a.id)}"><span class="n-meta">${NKIND(a.kind)}</span><b>${h(a.title)}</b></a></li>`).join("")}</ol><a class="n-all" href="#/news">All news</a></aside></section></div>` : "";
const conf = cf => Object.values(TEAMS).filter(t => t.conf === cf && t.seed).sort((a, b) => a.seed - b.seed).slice(0, 6);
const stand = `<section class="h-stand"><div class="n-sh"><h2>Standings</h2><a class="n-all" href="#/standings">Full standings</a></div><div class="h-confs">${["East", "West"].map(cf => `<div><h3 class="h2t">${cf}</h3><ol>${conf(cf).map(t => `<li><a href="#/team/${h(t.abbr)}"><span class="num">${t.seed}</span>${t.logo ? `<img ${crest(t.logo)} alt="" width="24" height="24" loading="lazy">` : ""}<b>${h(t.short || t.name)}</b><span class="num">${h(t.record || "")}</span></a></li>`).join("")}</ol></div>`).join("")}</div></section>`;
const html = `<div class="gp">${helloHtml()}<div class="wrap tn h-first">${demoBanner()}
<section class="h-games" aria-labelledby="hgh"><div class="n-sh"><h2 id="hgh">${tonight.length ? "Tonight's games" : "Games"}</h2><a class="n-all" href="#/games">All games</a></div><div class="gcs h-gcs">${gcards || '<p class="tsub">No games scheduled.</p>'}</div></section></div>${hero}<div class="wrap tn">
<button type="button" class="hero-q" data-open-search><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/></svg><span>Look up a player</span><small>Search any player, team or game</small></button>
<div id="close-now"></div><div class="tgrid tg2"><section aria-labelledby="tnh"><div class="tph"><h1 id="tnh">Tonight</h1><p>${tonight.length ? `${h(longDay(d1))}: our win chance for ${tonight.length} game${tonight.length === 1 ? "" : "s"} and the numbers we expect from every player. Fixed at tip-off, scored after.` : "Our win chances and player stats return with the next games."}</p></div><div id="xfollow" hidden></div><div id="board"></div>${tonight.length ? `<p class="cl-cue"><a href="#/calls">Make your calls on tonight's games</a>: free, no money, scored against our model.</p>` : ""}</section>
<aside class="rail" aria-label="Props, record and storylines">${propsStrip(plist)}${rec}${story ? `<section class="panel2"><h2 class="h2t">Storylines</h2>${story}</section>` : ""}${lastHtml}</aside></div>${(sch.big || []).length > 3 ? `<section class="bn-s" aria-labelledby="bnh"><div class="n-sh"><h2 id="bnh">Big nights</h2><a class="n-all" href="#/nights">Every player's chance</a></div><ul class="bn">${sch.big.map(b => `<li><a href="#/nights/${h(b.k)}"><span>${h(b.n)}</span><b>${b.p < .095 ? `${(b.p * 100).toFixed(1)}%` : pct(b.p)}</b><small>${h(b.name)}</small>${shot(b.id)}</a></li>`).join("")}</ul></section>` : ""}
${stand}</div></div>`;
if (app.dataset.drawn != null && app.firstElementChild) { const t = document.createElement("div"); t.innerHTML = html; patchIn(app.firstElementChild, t.firstElementChild); } else app.innerHTML = html;
if (window.nPaint) nPaint(app);
app.querySelectorAll(".gc").forEach(a => { a.style.setProperty("--a", a.dataset.a); a.style.setProperty("--h", a.dataset.h); });
sizeBars(app);
board(document.getElementById("board"), rows, tonight);
paceBoard(rows, tonight);
try { if (JSON.parse(localStorage.getItem("tipoff-follow") || "[]").length) need("js/fan.js").then(() => window.fanAlerts && fanAlerts(document.getElementById("xfollow"))); } catch (e) { /* no storage */ }
try { if (JSON.parse(localStorage.getItem("tipoff-follow") || "[]").length) need("js/extras.js").then(() => { const x = document.getElementById("xfollow"); if (x && window.xFollowHome) xFollowHome(x); }); } catch (e) { /* no storage */ }
}
/* Tonight board: one sortable table of every projected player tonight */
const BST = { stat: "pts", sort: "pts", dir: -1, game: "all", likely: true };
const BSTATS = [["pts", "Points"], ["reb", "Rebounds"], ["ast", "Assists"], ["tpm", "Threes"], ["pra", "PRA"]];
/* live games on the board: "on pace for" under our number, refreshed every minute while the page is open */
let LIVE_G = new Set(), BOARD_ROWS = [];
const PACE = {};
const liveIds = tonight => tonight.filter(c => c.home_pts == null && (c.live || Date.parse(c.tip) <= Date.now())).map(c => String(c.id));
function paceFill() {
document.querySelectorAll("[data-pace]").forEach(e => { const [pid, gid] = e.dataset.pace.split("|"), lg = PACE[gid], r = lg && BOARD_ROWS.find(x => String(x.id) === pid);
const t = lg && r && lg.state === "in" ? `on pace for ${fx(paceFor(r, BST.stat, lg), 0)}` : "";
if (e.textContent !== t) { e.textContent = t; if (t && !REDUCED) e.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 250 }); } });
}
function paceBoard(rows, tonight) {
BOARD_ROWS = rows;
const ids = liveIds(tonight);
if (!ids.length) return;
const tick = async () => { await Promise.all(ids.map(id => liveGame(id).then(lg => { PACE[id] = lg; }).catch(() => {}))); paceFill(); closeFill(tonight); cardFill(); };
cardFill(); tick(); liveTimer = setInterval(tick, 60000);
}
/* live games' cards: the score now and the clock it belongs to */
function cardFill() {
for (const id in PACE) { const g = PACE[id], a = document.querySelector(`.gc[href="#/game/${id}"]`); if (!a || g.state === "pre") continue;
const [l, r] = a.querySelectorAll(".gc-t span"), [x, y] = a.querySelectorAll(".gc-r .num");
if (g.final) l.textContent = "Final"; r.textContent = g.final ? "" : g.clock; x.textContent = g.away.pts; y.textContent = g.home.pts; }
}
/* "Closest right now" (research 2026-12-19): live games by score gap, from the same one-a-minute requests */
function closeFill(tonight) {
const el = document.getElementById("close-now"); if (!el) return;
const ls = tonight.map(g => ({ g, lg: PACE[String(g.id)] })).filter(x => x.lg && x.lg.state === "in" && x.lg.home && x.lg.away)
.sort((x, y) => Math.abs(x.lg.home.pts - x.lg.away.pts) - Math.abs(y.lg.home.pts - y.lg.away.pts));
const t = ls.length < 2 ? "" : `<section class="cn" aria-labelledby="cnh"><h2 class="h2t" id="cnh">Closest right now</h2><div class="cn-l">${ls.slice(0, 4).map(({ g, lg }) =>
`<a href="#/game/${h(g.id)}"><b class="num">${lg.away.pts}-${lg.home.pts}</b> ${h(T(g.away).short || g.away)} at ${h(T(g.home).short || g.home)} <span class="tsub">${h(lg.clock || "")}</span></a>`).join("")}</div></section>`;
if (el.innerHTML !== t) el.innerHTML = t;
}
function board(el, rows, tonight) {
if (!el) return;
LIVE_G = new Set(liveIds(tonight));
const RG = { pts: 50, reb: 20, ast: 15, tpm: 10, pra: 70 };
const draw = () => {
const st = BST.stat, list = rows.filter(r => (BST.game === "all" || r.gid === BST.game) && (!BST.likely || r.p_play == null || r.p_play >= .5));
const val = r => BST.sort === "form" ? (r.f10 ? r.f10[1] : -99) : BST.sort === "name" ? r.name : (r[BST.sort] ?? -1);
list.sort((a, b) => { const x = val(a), y = val(b); return (typeof x === "string" ? x.localeCompare(y) : x - y) * (BST.sort === "name" ? -BST.dir : BST.dir); });
const cols = [["name", "Player", ""], [st, BSTATS.find(s => s[0] === st)[1], "n"], [null, "Likely range", ""], ...BSTATS.filter(s => s[0] !== st).map(s => [s[0], { pts: "Pts", reb: "Reb", ast: "Ast", tpm: "3PM", pra: "PRA" }[s[0]], "n"]), ["min", "Min", "n"], ["p_play", "Plays", "n"], [null, "Last 10 vs proj.", ""], ["form", "Form", "n"]];
const th = cols.map(([k, l, c]) => k ? `<th class="${c}"${BST.sort === k ? ` aria-sort="${BST.dir < 0 ? "descending" : "ascending"}"` : ""}><button type="button" data-sort="${k}">${l}${BST.sort === k ? (BST.dir < 0 ? " ▾" : " ▴") : ""}</button></th>` : `<th class="${c}"><span>${l}</span></th>`).join("");
const tr = (BST.more ? list : list.slice(0, 12)).map(r => { const rr = (r.rng || {})[st], f = r.f10;
return `<tr><td><div class="tpl-w">${starBtn(r.id, r.name)}<a class="tpl" href="#/player/${h(r.id)}">${shot(r.id)}<span><b>${h(r.name)}</b><small>${h(r.team)} ${h(r.opp)}${r.pos ? ` · ${h(r.pos)}` : ""}${r.status ? ` · <em class="q">${h(r.status)}</em>` : ""}</small></span></a></div></td>
<td class="n big">${fx(r[st], 1)}${seen("p" + r.id, st, r[st], r.status)}${LIVE_G.has(String(r.gid)) ? `<small class="pace" data-pace="${h(r.id)}|${h(r.gid)}"></small>` : ""}</td><td class="rbx">${rr ? rg(r, st) : ""}</td>${BSTATS.filter(s => s[0] !== st).map(s => `<td class="n">${fx(r[s[0]], 1)}</td>`).join("")}
<td class="n">${fx(r.min, 0)}</td><td class="n${r.p_play != null && r.p_play < .9 ? " warn" : ""}">${r.p_play != null ? pct(r.p_play) : "–"}</td><td>${spark(r.fl)}</td><td class="n">${f ? `<span class="chp ${f[1] > 1 ? "u" : f[1] < -1 ? "d" : ""}">${f[1] > 0 ? "+" : ""}${fx(f[1], 1)}</span>` : "–"}</td></tr>`; }).join("");
el.innerHTML = `<div class="fbar"><div class="seg" role="group" aria-label="Stat">${BSTATS.map(([k, l]) => `<button type="button" data-stat="${k}" aria-pressed="${BST.stat === k}">${l}</button>`).join("")}</div>
<div class="seg" role="group" aria-label="Game"><button type="button" data-game="all" aria-pressed="${BST.game === "all"}">All games</button>${tonight.map(c => `<button type="button" data-game="${h(c.id)}" aria-pressed="${BST.game === c.id}">${h(c.away)}–${h(c.home)}</button>`).join("")}</div>
<label class="tgl"><input type="checkbox" id="blikely"${BST.likely ? " checked" : ""}> Likely to play</label></div>
${list.length ? `<div class="tw"><table class="dt${BST.all ? "" : " bd-c"}"><caption class="sr">Tonight's player projections, sorted by ${h(BST.sort)}</caption><thead><tr>${th}</tr></thead><tbody>${tr}</tbody></table></div>${list.length > 12 ? `<button type="button" class="bd-all" data-more aria-pressed="${!!BST.more}">${BST.more ? "Show the top 12" : `Show all ${list.length} players`}</button>` : ""}<button type="button" class="bd-all" data-cols aria-pressed="${!!BST.all}">${BST.all ? "Fewer columns" : "All columns: every stat, minutes and last 10"}</button>` : `<p class="tsub">No projections yet for tonight's games. They appear about a day before tip-off.</p>`}`;
};
el.addEventListener("click", e => { const b = e.target.closest("button"); if (!b) return;
if (b.dataset.stat) { BST.stat = BST.sort = b.dataset.stat; BST.dir = -1; } else if (b.dataset.game) BST.game = b.dataset.game; else if (b.dataset.cols != null) BST.all = !BST.all; else if (b.dataset.more != null) BST.more = !BST.more; else if (b.dataset.sort) { BST.dir = BST.sort === b.dataset.sort ? -BST.dir : -1; BST.sort = b.dataset.sort; } else return;
glide(el, draw).then(paceFill); });
el.addEventListener("change", e => { if (e.target.id === "blikely") { BST.likely = e.target.checked; glide(el, draw).then(paceFill); } });
draw();
}
/* the News tab appears once the owner has approved at least one story */
get("news.json").then(n => { if ((n.articles || []).length) document.querySelectorAll("[data-news]").forEach(e => { e.hidden = false; }); }).catch(() => {});

/* Home rail: tonight's five biggest gaps between our number and the bookmaker main line (2026-12-11). Neutral. */
function propsStrip(list) {
  const L = { pts: "points", reb: "rebounds", ast: "assists", tpm: "threes" }, rows = [];
  for (const p of list || []) for (const [k, b] of Object.entries(p.bl || {})) if (L[k] && b[4] != null) rows.push([p, k, b]);
  rows.sort((a, b) => Math.abs(b[2][4] - b[2][0]) - Math.abs(a[2][4] - a[2][0]));
  if (!rows.length) return "";
  return `<section class="panel2 h-props" aria-labelledby="hph"><div class="n-sh"><h2 id="hph" class="h2t">Tonight's props</h2><a class="n-all" href="#/props">All props</a></div>
${rows.slice(0, 5).map(([p, k, b]) => { const g = b[4] - b[0]; return `<a class="kv" href="#/player/${h(p.id)}"><span>${h(p.name)} <span class="tsub">${L[k]} · line ${fx(b[0])}</span></span><b class="num ${g > 0 ? "up" : "dn"}">ours ${fx(b[4])}</b></a>`; }).join("")}
<p class="tsub mt8">Our number against the bookmaker's main line. Predictions, not betting advice.</p></section>`;
}
