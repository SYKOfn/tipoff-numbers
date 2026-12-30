/* Tip-Off Numbers: the players pages and the mind ranking.
Plain scripts loaded in order (index.html); they share one global scope, no build step. */
"use strict";
const PCOLS = [["gp", "GP", 0], ["mpg", "MIN", 1], ["ppg", "PTS", 1], ["rpg", "REB", 1], ["apg", "AST", 1], ["tpm", "3PM", 1], ["spg", "STL", 1], ["bpg", "BLK", 1], ["ts", "TS%", 3], ["usg", "USG%", 1], ["pm", "+/-", 1], ["next_min", "Proj MIN", 1], ["l5", "Last 5", 1], ["next_pts", "Next game", 1]];
const PSTATE = { sort: "ppg", dir: -1, q: "", team: "", pos: "", min: 3, n: 40 };
const plink = (id, name) => `<a href="#/player/${h(id)}">${h(name)}</a>`;
function newsTag(n) {
if (!n) return "";
const t = n.rest ? "resting (news)" : n.min_cap ? `limit ~${Math.round(n.min_cap)} min (news)` : n.start ? "starting (news)" : n.bench ? "to the bench (news)" : n.returning ? "returning (news)" : "";
return t ? `<span class="ptag news" title="${h(n.quote || "")}">${h(t)}</span>` : "";
}
function ptags(p) {
return newsTag(p.news) + (p.out ? `<span class="ptag out">${h(p.status || "Out")}</span>` : p.status ? `<span class="ptag q">${h(p.status)}</span>` : "")
+ (p.contract_year ? `<span class="ptag" title="Final year of his contract">contract yr</span>` : "")
+ (p.former ? `<span class="ptag" title="Has played for another team in the stored seasons">ex-team</span>` : "");
}
function allPlayersTable(list) {
const render = () => {
const q = PSTATE.q.toLowerCase();
let rows = list.filter(p => (p.gp || 0) >= PSTATE.min && (!PSTATE.team || p.team === PSTATE.team) && (!PSTATE.pos || (p.pos || "").includes(PSTATE.pos)) && (!q || p.name.toLowerCase().includes(q)));
rows.sort((a, b) => ((a[PSTATE.sort] ?? -1e9) - (b[PSTATE.sort] ?? -1e9)) * PSTATE.dir || a.name.localeCompare(b.name));
const head = `<tr><th><span>Player</span></th><th><span>Team</span></th>${PCOLS.map(([k, l]) => `<th class="n"${PSTATE.sort === k ? ` aria-sort="${PSTATE.dir < 0 ? "descending" : "ascending"}"` : ""}><button type="button" data-k="${k}">${l}${PSTATE.sort === k ? (PSTATE.dir < 0 ? " ▾" : " ▴") : ""}</button></th>`).join("")}</tr>`;
const body = rows.slice(0, PSTATE.n).map((p, i) => `<tr class="${p.out ? "out" : ""}"><td><a class="tpl" href="#/player/${h(p.id)}">${shot(p.id)}<span><b>${h(p.name)}</b><small>${h(p.pos || "")}${p.status ? ` · <em class="q">${h(p.status)}</em>` : ""}</small></span></a></td><td>${tlink(p.team)}</td>
${PCOLS.map(([k, , d]) => `<td class="n ${PSTATE.sort === k ? "hl" : ""}">${k === "ts" ? (p[k] == null ? "–" : (p[k] * 100).toFixed(1)) : k === "pm" ? sgn(p[k]) : fx(p[k], d)}</td>`).join("")}</tr>`).join("");
document.getElementById("pn").textContent = `${rows.length} player${rows.length === 1 ? "" : "s"}`;
document.getElementById("ptab").innerHTML = !rows.length ? nothing("No player matches", "Try fewer letters, or clear a filter.", [["Tonight's players", "#/players"]]) : `<div class="tw"><table class="dt"><caption class="sr">Every player this season</caption><thead>${head}</thead><tbody>${body}</tbody></table></div>${rows.length > PSTATE.n ? `<button type="button" class="fold" id="pall">Show all ${rows.length} players</button>` : ""}<p class="mt8 sub small">"Next game" is the projected points for his next game.</p>`;
const pa = document.getElementById("pall"); if (pa) pa.onclick = () => { const n = PSTATE.n; PSTATE.n = 1e3; render(); document.querySelectorAll("#ptab tbody tr")[n].querySelector("a").focus({ preventScroll: true }); };
document.querySelectorAll("#ptab th button").forEach(th => th.onclick = () => { const k = th.dataset.k; PSTATE.dir = PSTATE.sort === k ? -PSTATE.dir : -1; PSTATE.sort = k; render(); });
};
const teams = Object.values(TEAMS).sort((a, b) => a.name.localeCompare(b.name));
document.getElementById("pview").innerHTML = `<div class="toolbar"><input id="pq" type="search" placeholder="Search" value="${h(PSTATE.q)}">
<label class="sr" for="pt">Team</label><select id="pt"><option value="">All teams</option>${teams.map(t => `<option value="${t.abbr}" ${PSTATE.team === t.abbr ? "selected" : ""}>${h(t.name)}</option>`).join("")}</select>
<label class="sr" for="pp">Position</label><select id="pp"><option value="">All positions</option>${["G", "F", "C"].map(x => `<option ${PSTATE.pos === x ? "selected" : ""}>${x}</option>`).join("")}</select>
<label class="sr" for="pm">Games played</label><select id="pm"><option value="1">1+ games</option><option value="3" selected>3+ games</option><option value="10">10+ games</option></select></div><p class="sub small" id="pn" role="status"></p><div id="ptab"></div>`;
document.getElementById("pm").value = String(PSTATE.min);
document.getElementById("pq").oninput = e => { PSTATE.q = e.target.value; render(); };
document.getElementById("pt").onchange = e => { PSTATE.team = e.target.value; render(); };
document.getElementById("pp").onchange = e => { PSTATE.pos = e.target.value; render(); };
document.getElementById("pm").onchange = e => { PSTATE.min = +e.target.value; render(); };
render();
}
const STATW = { pts: "points", reb: "rebounds", ast: "assists", tpm: "threes", pra: "pts+reb+ast" };
function playerCard(p) {
const ink = teamInk(p.team);
return `<article class="pc" data-s="--c:${ink}">
<div class="pc-top">${shot(p.id)}<div class="grow"><a class="pc-name" href="#/player/${h(p.id)}">${h(p.name)}</a>
<span class="sub small">${p.next_home ? "vs" : "at"} ${h(T(p.next_opp).short)} · ${tipTime(p.next_tip)}${p.pos ? ` · ${h(p.pos)}` : ""}</span></div>
${newsTag(p.news)}${p.status ? `<span class="ptag q">${h(p.status)}</span>` : ""}${starBtn(p.id, p.name)}</div>
${p.fl ? `<div class="pc-form"><span>Points vs our projection, last ${p.fl.length}</span>${formBars(p.fl)}</div>` : ""}
<div class="pc-nums">${[["Points", p.next_pts], ["Rebounds", p.next_reb], ["Assists", p.next_ast], ["Threes", p.next_tpm]].map(([k, v]) => `<div><b class="num">${v == null ? "–" : fx(v, 1)}</b><span>${k}</span></div>`).join("")}</div>
${(p.next_best || []).length ? `<div class="pc-legs">${p.next_best.map(b => `<div class="pc-leg"><span>${Math.ceil(b.line)}+ ${STATW[b.stat] || b.stat}</span><b class="num">${pct(b.over)}</b></div>`).join("")}</div>` : ""}
${(p.next_spots || []).length ? `<p class="pc-spots">${p.next_spots.map(h).join(" · ")}</p>` : ""}
</article>`;
}
const TSTATE = { q: "", team: "", sort: "next_pts", n: innerWidth > 760 ? 18 : 10 };
async function playersPage() {
const list = await get("players.json");
setTitle("Players");
const now = Date.now();
const tips = list.filter(p => p.next_tip && !p.out).map(p => p.next_tip).sort();
const firstDay = tips.length ? new Date(tips[0]).getTime() : null;
const tonight = firstDay ? list.filter(p => p.next_tip && !p.out && p.next_pts != null && new Date(p.next_tip).getTime() - firstDay < 20 * 3600e3) : [];
const mode = location.hash.includes("/all") || !tonight.length ? "all" : "tonight";
const teamsTonight = [...new Set(tonight.map(p => p.team))].sort((a, b) => T(a).short.localeCompare(T(b).short));
app.innerHTML = `<div class="gp"><div class="wrap tn">${demoBanner()}<div class="tph"><h1>Players</h1><p>${mode === "tonight" ? `What we expect from the ${tonight.length} players in action tonight, and who is likeliest to reach each number.` : "Every player's season so far, and what we expect in the next game."}</p></div>
<nav class="daytabs" aria-label="View"><a href="#/players" aria-current="${mode === "tonight" ? "page" : "false"}">Tonight</a><a href="#/players/all" aria-current="${mode === "all" ? "page" : "false"}">All players</a></nav>
<div id="pview" class="mt16"></div><div id="xhc" class="mt32"></div></div></div>`;
need("js/extras.js").then(() => { const x = document.getElementById("xhc"); if (x && window.xHotCold) xHotCold(x, list); });
if (mode === "all") { allPlayersTable(list); return; }
const render = () => {
const q = TSTATE.q.toLowerCase();
let rows = tonight.filter(p => (!TSTATE.team || p.team === TSTATE.team) && (!q || p.name.toLowerCase().includes(q)));
const sv = p => (TSTATE.sort === "form" ? (p.f10 && p.f10[1] != null ? p.f10[1] : -99) : (p[TSTATE.sort] ?? -1));
rows.sort((a, b) => sv(b) - sv(a));
document.querySelectorAll("#ts button").forEach(b => b.setAttribute("aria-pressed", b.dataset.sort === TSTATE.sort));
document.getElementById("pcards").innerHTML = rows.slice(0, TSTATE.n).map(playerCard).join("") || `<p class="empty">No player matches.</p>`;
const more = document.getElementById("pmore");
more.hidden = rows.length <= TSTATE.n;
more.textContent = `Show ${Math.min(40, rows.length - TSTATE.n)} more of ${rows.length} players`;
enhance(document.getElementById("pcards"));
};
document.getElementById("pview").innerHTML = `<div class="toolbar"><label class="sr" for="tq">Search tonight's players</label><input id="tq" type="search" placeholder="Search" value="${h(TSTATE.q)}">
<label class="sr" for="tt">Team</label><select id="tt"><option value="">All teams tonight</option>${teamsTonight.map(a => `<option value="${a}" ${TSTATE.team === a ? "selected" : ""}>${h(T(a).name)}</option>`).join("")}</select>
</div><div class="fpills" id="ts" role="group" aria-label="Sort by">${[["next_pts", "Points"], ["next_reb", "Rebounds"], ["next_ast", "Assists"], ["next_tpm", "Threes"], ["form", "Form, last 10"]].map(([k, l]) => `<button type="button" data-sort="${k}" aria-pressed="${TSTATE.sort === k}">${l}</button>`).join("")}</div>
<div class="pc-grid" id="pcards"></div><button type="button" class="fold" id="pmore" hidden></button>`;
document.getElementById("tq").oninput = e => { TSTATE.q = e.target.value; render(); };
document.getElementById("tt").onchange = e => { TSTATE.team = e.target.value; render(); };
document.getElementById("ts").onclick = e => { const b = e.target.closest("button"); if (b) { TSTATE.sort = b.dataset.sort; render(); } };
document.getElementById("pmore").onclick = () => { const n = TSTATE.n; TSTATE.n += 40; render(); document.querySelectorAll("#pcards .pc-name")[n]?.focus({ preventScroll: true }); };
render();
}
function linesBlock(lines, which) {
const keys = which || Object.keys(lines || {});
return `<div class="plines">${keys.filter(k => lines[k]).map(k => `<div><h4>${h({ pts: "Points", reb: "Rebounds", ast: "Assists", tpm: "Threes", pra: "Pts+Reb+Ast" }[k] || k)}</h4>${linesList(lines[k], null, "Over")}</div>`).join("")}</div>`;
}
const RATING_CATS = [["threes", "Three-point shooting", "threes per 36 and 3P%"], ["inside", "Two-point scoring", "twos per 36 and 2P%"], ["ft", "Free throws", "trips per 36 and FT%"], ["reb", "Rebounding", "per 36"], ["play", "Playmaking", "assists per 36 and per turnover"], ["def", "Steals and blocks", "per 36"]];
function ratingsHtml(r) {
return r ? `<section class="section" data-shut data-head="${(([n, v]) => `${n} ${v}`)(RATING_CATS.map(([k, n]) => [n, r[k]]).sort((a, b) => b[1] - a[1])[0])}"><h2>Ratings <span class="sub">last 3 seasons, 25-99</span></h2><p class="sub small">${r.ranked ? "Like 2K: 70 is typical, 90+ is elite" : `Rough: only ${r.min} minutes so far`}.</p><div class="rt">${RATING_CATS.map(([k, n, w]) => `<div><span>${n}<span class="sub">${w}</span></span><i data-s="--w:${r[k]}%"></i><b class="num">${r[k]}</b></div>`).join("")}</div></section>` : "";
}
async function player(id) {
const [p, phs, pnews] = await Promise.all([get(`player/${id}.json`), get("photos.json").catch(() => ({})), need("js/news.js").then(() => newsFor(a => a.player === id || (a.players || []).includes(id))).catch(() => null), window.pxHtml || new Promise(r => document.head.appendChild(Object.assign(document.createElement("script"), { src: "js/duel.js", onload: r, onerror: r })))]);
setTitle(p.name);
const t = T(p.team), col = readable(t.color), c = p.current || {};
const n = p.next;
const ltabs = ["pts", "reb", "ast", "tpm", "pra"];
const nextHtml = n ? `<div class="panel"><h3>Next game<span class="nx">: ${n.home ? "vs" : "at"} <a href="#/team/${n.opp}">${h(T(n.opp).short)}</a> · <a href="#/game/${n.game}">${tip(n.tip)}</a></span></h3>
${n.out ? `<p class="call"><b>${h(n.status || "Out")}</b>${n.detail ? ` — ${h(n.detail)}` : ""}. Not projected to play.</p>` : `
${n.status ? `<p class="call"><b>${h(n.status)}</b>${n.detail ? ` — ${h(n.detail)}` : ""}. ${n.play != null && n.play < 1 ? `Chance he plays: <b>${pct(n.play)}</b>. ` : ""}Projection assumes he plays.</p>` : ""}
<div class="projgrid">${[["min", "Minutes"], ["pts", "Points"], ["reb", "Rebounds"], ["ast", "Assists"], ["tpm", "Threes"], ["pra", "Pts+Reb+Ast"], ["stl", "Steals"], ["blk", "Blocks"], ["tov", "Turnovers"]].map(([k, l]) => `<div><b>${fx(n.proj[k])}</b>${l}</div>`).join("")}</div>
${n.spots && n.spots.length ? `<ul class="spots">${n.spots.map(s => `<li><div class="sh"><b>${h(s.label)}</b><span class="eff ${effCls(s.pct)}">${sgn(s.pct)}% to his points</span></div><p>${h(s.text)}</p><div class="hist">${ev(s.evidence)}</div></li>`).join("")}</ul>` : `<p class="none-note">No special spot for him in this game.</p>`}
${(() => {
const best = Object.entries(n.lines || {}).map(([st, lst]) => { const ok = (lst || []).filter(l => l.over >= 0.6); return ok.length ? { stat: st, ...ok.reduce((a, b) => (b.line > a.line ? b : a)) } : null; }).filter(Boolean);
return best.length ? `<h4 class="mt16 mb8">Likeliest overs</h4><div class="pc-legs">${best.map(b => `<div class="pc-leg"><span>${Math.ceil(b.line)}+ ${STATW[b.stat] || b.stat}</span><b class="num">${pct(b.over)}</b></div>`).join("")}</div>` : "";
})()}`}</div>`
: `<div class="panel"><h3>Next game</h3><p class="sub">Not in a projected rotation for the next two weeks (injury, or too few recent minutes).</p></div>`;
const seasonRows = p.seasons.map(s => `<tr><td>${s.season - 1}-${String(s.season).slice(2)}</td><td>${tlink(s.team)}</td><td class="n">${s.gp}</td><td class="n">${fx(s.mpg)}</td><td class="n">${fx(s.ppg)}</td><td class="n">${fx(s.rpg)}</td><td class="n">${fx(s.apg)}</td><td class="n">${fx(s.tpm)}</td><td class="n">${fx(s.spg)}</td><td class="n">${fx(s.bpg)}</td><td class="n">${s.fg == null ? "–" : (s.fg * 100).toFixed(1)}</td><td class="n">${s.tp == null ? "–" : (s.tp * 100).toFixed(1)}</td><td class="n">${s.ft == null ? "–" : (s.ft * 100).toFixed(1)}</td><td class="n">${s.ts == null ? "–" : (s.ts * 100).toFixed(1)}</td><td class="n">${fx(s.usg)}</td><td class="n">${fx(s.p36)}</td><td class="n">${sgn(s.pm)}</td></tr>`).join("");
const adv = c.gp ? `<div class="adv">${[["TS%", c.ts == null ? "–" : (c.ts * 100).toFixed(1), "true shooting"], ["eFG%", c.efg == null ? "–" : (c.efg * 100).toFixed(1), "effective FG"], ["USG%", fx(c.usg), "plays used on floor"], ["REB%", fx(c.reb_pct), "rebounds grabbed"], ["AST%", fx(c.ast_pct), "team baskets assisted"], ["AST/TO", fx(c.ast_tov, 2), "assists per turnover"], ["Per 36", `${fx(c.p36)}/${fx(c.r36)}/${fx(c.a36)}`, "pts/reb/ast"], ["+/-", sgn(c.pm), "per game on floor"]].map(([l, v, s]) => `<div><b>${v}</b>${l} · ${s}</div>`).join("")}</div>` : "";
const splits = p.splits.length ? `<div class="tscroll"><table><tr><th>Split</th><th class="n">GP</th><th class="n">MIN</th><th class="n">PTS</th><th class="n">REB</th><th class="n">AST</th><th class="n">3PM</th><th class="n">TS%</th></tr>${p.splits.map(s => `<tr><td>${h(s.name)}</td><td class="n">${s.gp}</td><td class="n">${fx(s.mpg)}</td><td class="n">${fx(s.ppg)}</td><td class="n">${fx(s.rpg)}</td><td class="n">${fx(s.apg)}</td><td class="n">${fx(s.tpm)}</td><td class="n">${s.ts == null ? "–" : (s.ts * 100).toFixed(1)}</td></tr>`).join("")}</table></div>` : "";
const vs = p.vs.length ? `<div class="tscroll"><table><tr><th>Opponent</th><th class="n">GP</th><th class="n">PTS</th><th class="n">REB</th><th class="n">AST</th></tr>${p.vs.map(s => `<tr><td>${tlink(s.opp)}</td><td class="n">${s.gp}</td><td class="n">${fx(s.ppg)}</td><td class="n">${fx(s.rpg)}</td><td class="n">${fx(s.apg)}</td></tr>`).join("")}</table></div>` : "";
const glog = `<div class="tscroll"><table class="ptable"><tr><th>Date</th><th>Opp</th><th>Result</th><th class="n">MIN</th><th class="n">PTS</th><th class="n">Proj</th><th class="n">REB</th><th class="n">AST</th><th class="n">3PM</th><th class="n">STL</th><th class="n">BLK</th><th class="n">TO</th><th class="n">FG</th><th class="n">3PT</th><th class="n">FT</th><th class="n">+/-</th></tr>
${p.log.map(r => `<tr><td><a href="#/game/${r.id}">${day(r.day)}</a></td><td>${r.home ? "vs" : "@"} ${h(lab3(r.opp))}</td><td class="${r.win ? "up" : "down"}">${r.win ? "W" : "L"} ${h(r.score)}</td><td class="n">${r.min}</td><td class="n hl">${r.pts}</td><td class="n sub">${r.proj ? fx(r.proj.pts) : "–"}</td><td class="n">${r.reb}</td><td class="n">${r.ast}</td><td class="n">${r.tpm ?? "–"}</td><td class="n">${r.stl ?? "–"}</td><td class="n">${r.blk ?? "–"}</td><td class="n">${r.tov ?? "–"}</td><td class="n">${r.fg ?? "–"}</td><td class="n">${r.tp ?? "–"}</td><td class="n">${r.ft ?? "–"}</td><td class="n">${sgn(r.pm, 0)}</td></tr>`).join("")}</table></div>`;
const np = n && !n.out ? n.proj : null, SW = [["pts", "Points"], ["reb", "Rebounds"], ["ast", "Assists"], ["tpm", "Threes"], ["pra", "PRA"]];
const tiles = (np ? [["Points", fx(np.pts) + seen("p" + p.id, "pts", np.pts, n.status), `season ${fx(c.ppg)}`], ["Rebounds", fx(np.reb) + seen("p" + p.id, "reb", np.reb, n.status), `season ${fx(c.rpg)}`], ["Assists", fx(np.ast) + seen("p" + p.id, "ast", np.ast, n.status), `season ${fx(c.apg)}`], ["Threes", fx(np.tpm) + seen("p" + p.id, "tpm", np.tpm, n.status), `season ${fx(c.tpm)}`], ["Minutes", fx(np.min, 0), `season ${fx(c.mpg)}`], n.p_play != null ? ["Plays", pct(n.p_play) + seen("p" + p.id, "play", n.p_play, n.status), "chance"] : ["PRA", fx(np.pra), "projected"]]
: [["Points", fx(c.ppg), "season"], ["Rebounds", fx(c.rpg), "season"], ["Assists", fx(c.apg), "season"], ["Minutes", fx(c.mpg), "season"], ["True shooting", c.ts == null ? "–" : (c.ts * 100).toFixed(1) + "%", "season"], ["Usage", c.usg == null ? "–" : fx(c.usg) + "%", "season"]]).map(([k, v, sub]) => np && n.why && n.why[WHY_K[k]] ? `<button type="button" class="ptile wy-t" data-why="${WHY_K[k]}"><small>${k}</small><em class="wy-q" aria-hidden="true">?</em><b class="num">${v}</b><span>${sub}</span><span class="sr">: why this number</span></button>` : `<div class="ptile"><small>${k}</small><b class="num">${v}</b><span>${sub}</span></div>`).join("");
app.innerHTML = `<div class="gp"><div class="wrap tn"><section class="slab pslab" id="pslab" data-a="${h(teamInk(p.team))}" data-h="${h(t.alt || teamInk(p.team))}">
${p.id ? `<figure class="phero"><img src="${h(cutout(p.id, (phs.nba || {})[p.id], true))}" alt="${h(p.name)}" data-fb="${h(cutoutErr(p.id, true))}"></figure>` : ""}
${p.jersey != null ? `<span class="pjn" aria-hidden="true">${h(p.jersey)}</span>` : ""}<div class="pid"><h1>${h(p.name)}</h1><small>${h(p.pos || "")} · <a href="#/team/${p.team}">${h(t.name)}</a>${p.jersey != null ? ` · #${h(p.jersey)}` : ""}${p.former.length ? ` · formerly ${p.former.map(x => h(T(x).short)).join(", ")}` : ""}</small>
${n ? `<p class="pnx">Next: ${n.home ? "vs" : "at"} <a href="#/team/${n.opp}">${h(T(n.opp).short)}</a> · <a href="#/game/${n.game}">${tip(n.tip)}</a>${n.status ? ` · <em class="q">${h(n.status)}</em>` : ""}</p>` : ""}<div id="xact"></div></div>
<div class="ptiles">${tiles}</div></section>
<div class="tabs2" role="tablist" aria-label="Stat" id="ptabs">${SW.map(([k, l], i) => `<button type="button" role="tab" data-k="${k}" aria-selected="${i === 0}">${l}</button>`).join("")}</div>
<div class="tgrid tg2p"><section class="panel2"><h2 class="h2t">Last games against our projection <span class="lgd"><i class="u"></i>beat it <i class="d"></i>missed <i class="pj"></i>our number</span></h2><div id="pbars"></div>${p.acc && p.acc.n ? `<p class="tsub">Over ${p.acc.n} games our points number missed him by ${fx(p.acc.pts_mae, 1)} on average${p.acc.rng_hit != null ? `; ${Math.round(p.acc.rng_hit * 100)}% landed in our range` : ""}.</p>` : ""}<h3 class="h2t mt8">This season, game by game</h3><p class="tsub">Green dot: beat our number. Red: missed. Dashed line: our number. Solid line: his 5-game average. Hover or tap a game.</p><div id="pseason" class="plotbox"></div></section>
<section class="panel2"><h2 class="h2t" id="plh">Chance of at least, next game</h2><div id="pladder"></div>${n && n.big && !n.out ? `<p class="mt8 pr-chips">${[["dd", "Double-double"], ["td", "Triple-double"], ["p40", "40+ points"], ["a10", "10+ assists"], ["t5", "5+ threes"], ["fb", "First basket"]].filter(([k]) => n.big[k] >= .02).sort((a, b) => n.big[b[0]] - n.big[a[0]]).map(([k, l]) => `<a class="pr-chip" href="#/nights/${k}">${l} <b class="num">${pct(n.big[k])}</b></a>`).join("")}</p>` : ""}${np ? `<p class="tsub" id="prng"></p>` : ""}<p class="tsub">Predictions, not advice. 18+. ${HELP}</p></section></div><section class="panel2 mt16" id="phr" aria-labelledby="phrh"></section>${n && !n.out ? `<section class="panel2 mt16" id="pmu"></section>` : ""}${floorHtml(p)}${pnews ? newsSection(pnews.list.slice(0, 3), pnews.nba, "Stories about him") : ""}</div></div>
<div class="wrap">${demoBanner()}
<div id="px" data-head="${p.pos_rank && p.pos_rank.pts ? `${ordn(p.pos_rank.pts[0])} in points among ${MU_N[MU_G(p.pos)] || "players"}` : ""}"></div>
${p.story.length ? `<section class="panel2"><h2 class="h2t">Storylines</h2><p>${p.story.map(h).join(" ")}</p></section>` : ""}
<section class="mt" data-shut data-head="${n ? `${n.home ? "vs" : "at"} ${T(n.opp).short}, ${tip(n.tip)}` : ""}">${nextHtml}</section>
${ratingsHtml(p.ratings)}
${adv ? `<section class="section" data-shut data-head="${c.ts == null ? "" : `${(c.ts * 100).toFixed(1)}% true shooting`}"><h2>Advanced <span class="sub">this season</span></h2>${adv}</section>` : ""}
${splits ? `<section class="section grid2"><div data-shut data-head="Home, away, rest"><h2>Splits</h2>${splits}</div><div data-shut data-head="${p.vs.length} teams"><h2>Against each opponent <span class="sub">this season and last</span></h2>${vs}</div></section>` : ""}
<section class="section" data-shut data-head="${p.seasons.length} season${p.seasons.length === 1 ? "" : "s"}"><h2>Season by season</h2><div class="tscroll"><table><tr><th>Season</th><th>Team</th><th class="n">GP</th><th class="n">MIN</th><th class="n">PTS</th><th class="n">REB</th><th class="n">AST</th><th class="n">3PM</th><th class="n">STL</th><th class="n">BLK</th><th class="n">FG%</th><th class="n">3P%</th><th class="n">FT%</th><th class="n">TS%</th><th class="n">USG%</th><th class="n">Pts/36</th><th class="n">+/-</th></tr>${seasonRows}</table></div></section>
<section class="section" data-shut data-head="${p.log.length} games"><h2>Game log</h2>${glog}</section></div>`;
shut(app.querySelectorAll("[data-shut]"));
if (window.nPaint) nPaint(app);
hrPanel(p);
{ const sl = document.getElementById("pslab"); sl.style.setProperty("--a", sl.dataset.a); sl.style.setProperty("--h", sl.dataset.h); { const ts = teamSet(p.team); sl.style.setProperty("--rbg", ts.bg); sl.style.setProperty("--rnum", ts.num); }
const show = k => { const L = SW.find(x => x[0] === k)[1]; document.getElementById("pbars").innerHTML = barsVsLine(p.log, k, L) || `<p class="tsub">No projected games yet.</p>`; { const e = document.getElementById("pseason"); near(e, () => need("js/charts.js").then(() => seasonPlot(e, p.log, k, L))); }
document.getElementById("pladder").innerHTML = ladderHtml(n && n.lines && n.lines[k], k); sizeBars(document.getElementById("pladder"));
const r = np && n.rng && n.rng[k], pr = document.getElementById("prng"); if (pr) pr.textContent = r ? `Likely range ${r[0]}–${r[1]}: about 9 in 10 games land inside.` : ""; };
const tb = document.getElementById("ptabs"); tb.onclick = e => { const b = e.target.closest("[role=tab]"); if (!b) return; tb.querySelectorAll("[role=tab]").forEach(x => x.setAttribute("aria-selected", x === b)); show(b.dataset.k); }; show("pts"); }
{ const mu = document.getElementById("pmu"); if (mu) get("dvp.json").then(d => { const x = muHtml(d, p, n); if (x) { mu.innerHTML = x; sizeBars(mu); } else mu.remove(); }).catch(() => mu.remove()); }
const px = document.getElementById("px"), go = () => { px.innerHTML = pxHtml(p); shut([px]); pxWire(p); };
if (px && window.pxHtml) go();
need("js/extras.js").then(() => { const x = document.getElementById("xact"); if (x && window.xActions) xActions(x, p); });
const ptl = app.querySelector(".ptiles");
if (ptl && np && n.why) ptl.addEventListener("input", e => { const r = e.target.closest("[data-wym]"); if (!r) return; const [r0, m0, t0] = r.dataset.wym.split("|").map(Number), m = +r.value;
  r.parentNode.querySelector("output").textContent = `${m} min: ${fx(Math.max(0, t0 + r0 * (m / m0 - 1)))}`; });  // what-if: his rate x the new minutes, every other step unchanged
if (ptl && np && n.why) ptl.addEventListener("click", e => { const b = e.target.closest("[data-why]"), bk = e.target.closest("[data-why-back]");
if (b) flipCard(ptl, () => { ptl.dataset.front = ptl.innerHTML; ptl.innerHTML = whyHtml(b.dataset.why, n, p); ptl.querySelector("[data-why-back]").focus(); });
else if (bk) { const st = bk.dataset.whyBack; flipCard(ptl, () => { ptl.innerHTML = ptl.dataset.front; delete ptl.dataset.front; const t = ptl.querySelector(`[data-why="${st}"]`); if (t) t.focus(); }); } });
const lt = document.getElementById("ltabs");
if (lt && n && n.lines) lt.onclick = e => { const b = e.target.closest("button"); if (!b) return; lt.querySelectorAll("button").forEach(x => x.setAttribute("aria-pressed", x === b)); document.getElementById("lbox").innerHTML = linesList(n.lines[b.dataset.k], null, "Over"); };
}
/* ---------------------------------------------------------------- mind ranking */
const CATCOL = { Hot: "var(--pos)", Cold: "var(--base)", "Under pressure": "var(--body)", Coasting: "var(--muted)", Steady: "var(--mind)" };
const catTag = c => `<span class="cat ${h(c.split(" ")[0])}">${h(c)}</span>`;
async function mind() {
const rows = await get("mind.json");
setTitle("Mind ranking");
const counts = {};
rows.forEach(r => counts[r.cat] = (counts[r.cat] || 0) + 1);
const mx = Math.max(4, ...rows.map(r => Math.abs(r.score)));
app.innerHTML = `<section class="hero court"><div class="wrap"><h1>Mind ranking</h1><p class="mt8 sub">Which teams are hot, cold or under pressure right now, ranked by momentum, with the measured edge each carries into its next games.</p><p class="mt8 sub small">Mind edge: points per game this team's current mood has been worth, measured on past seasons.</p></div></section>
<div class="wrap">${demoBanner()}
<div class="catsum">${["Hot", "Steady", "Cold", "Under pressure", "Coasting"].map(c => `<div data-s="border-left:4px solid ${CATCOL[c]}"><b>${counts[c] || 0}</b>${c}</div>`).join("")}</div>
<div class="tscroll"><table class="mtable"><tr><th>#</th><th>Team</th><th>State</th><th>Momentum</th><th>Why</th><th class="n" title="Measured edge in the next games">Mind edge &#9660;</th></tr>${[...rows].sort((x, y) => x.rank - y.rank).map(r => {
const w = Math.min(50, Math.abs(r.score) / mx * 50);
const bar = r.score >= 0 ? `left:50%;width:${w}%;background:var(--pos)` : `left:${50 - w}%;width:${w}%;background:var(--neg)`;
return `<tr><td class="n">${r.rank}</td><td>${tlink(r.abbr)}<br><span class="sub small">${h(r.record)}</span><b class="medge num ${effCls(r.edge)}">Edge ${sgn(r.edge)}</b><span class="mwhy">${r.why.length ? r.why.map(x => h(x)).join(" · ") : "nothing unusual"}</span></td><td>${catTag(r.cat)}</td><td class="mw130"><span class="mtrack"><span data-s="${bar}"></span></span><span class="sub small">${sgn(r.score)}</span></td><td class="sub small">${r.why.length ? r.why.map(x => h(x)).join(" · ") : "nothing unusual"}</td><td class="n ${effCls(r.edge)}">${sgn(r.edge)}</td></tr>`;
}).join("")}</table></div>
<details class="mt16 howto"><summary>How to read this ranking</summary><p class="note">Momentum describes; it doesn't predict. Whether hot or cold streaks carry over is measured separately — see "Streak" and "Confidence" on the <a href="#/accuracy">track record</a>.</p></details></div>`;
}

/* Matchup panel (2026-12-05): what tonight's opponent allows to his position, recent players at that position against
   it next to the books' main line, and our chance of going over tonight's main line. Descriptive: the projection
   already accounts for the opponent. */
const MU_G = pos => { const q = String(pos || "").toUpperCase(); return q.startsWith("C") ? "C" : q.includes("F") ? "F" : q.includes("G") ? "G" : null; };
const MU_N = { G: "guards", F: "forwards", C: "centres" }, MU_S = [["pts", "Points"], ["reb", "Rebounds"], ["ast", "Assists"], ["tpm", "Threes"]];
const MU_W = { pts: 0.96, reb: 0.95, ast: 0.92, tpm: 0.93 };  // the attack's weight, the rest is the defence's: measured on 60,594 team-positions (backtest/posweight.py)
const muLab = s => s >= 0.85 ? ["Very strong", "up"] : s >= 0.65 ? ["Strong", "up"] : s >= 0.35 ? ["Average", "mu"] : s >= 0.15 ? ["Weak", "dn"] : ["Very weak", "dn"];
const muCol = rk => rk <= 12 ? "up" : rk <= 18 ? "mu" : "dn";
/* His team's attack from a position and this opponent's defence of it, in one: the share of all 900 team pairs it beats. */
function muBoth(d, tm, op, g, k) {
  const m = d.mu = d.mu || {}, c = m[g + k] = m[g + k] || muPairs(d, g, k), v = c.w * c.a[tm] + (1 - c.w) * c.f[op];
  return isNaN(v) ? null : c.all.filter(y => y < v).length / c.all.length;
}
function muPairs(d, g, k) {
  const zs = side => { const e = Object.entries(d[side]).filter(([, v]) => v[g] && v[g][k]).map(([t, v]) => [t, v[g][k][0]]), m = e.reduce((a, x) => a + x[1], 0) / e.length, sd = Math.sqrt(e.reduce((a, x) => a + (x[1] - m) ** 2, 0) / e.length) || 1; return Object.fromEntries(e.map(([t, v]) => [t, (v - m) / sd])); };
  const a = zs("attack"), f = zs("teams"), w = MU_W[k];
  return { a, f, w, all: Object.values(a).flatMap(x => Object.values(f).map(y => w * x + (1 - w) * y)) };
}
const ordn = k => k + (k % 100 >= 11 && k % 100 <= 13 ? "th" : ["th", "st", "nd", "rd"][k % 10] || "th");
/* With and without teammates (2026-12-30): his per-36 numbers in the minutes each main teammate sits, against the minutes
   they share. From who was on the floor, this season and last, same team. Description only (pipeline/floor.py). */
function floorHtml(p) {
  const f = p.floor; if (!f || !(f.mates || []).length) return "";
  const cell = (off, on, mk) => `<td class="n"><b class="num">${fx(off)}</b> <span class="tsub${mk > 0 ? " fup" : mk < 0 ? " fdn" : ""}">${sgn(off - on)}</span></td>`;
  return `<section class="panel2 mt16" id="pfl"><h2 class="h2t">With a teammate off the floor <span class="lgd">per 36 minutes, since ${f.since - 1}-${String(f.since).slice(2)}</span></h2>
<div class="tw" tabindex="0" role="region" aria-label="His numbers with each teammate off the floor"><table class="dt"><thead><tr><th>Teammate sitting</th><th class="n">Min</th><th class="n">PTS</th><th class="n">REB</th><th class="n">AST</th></tr></thead><tbody>
${f.mates.map(([nm, id, out, on, off, a, b, mk]) => `<tr><td>${plink(id, nm)}${out ? ` <span class="pill weak">out</span>` : ""}</td><td class="n num">${off}</td>${b.map((v, i) => cell(v, a[i], (mk || [])[i])).join("")}</tr>`).join("")}</tbody></table></div>
<p class="tsub mt8">Small figure: change from the minutes they share. Coloured: bigger than chance. Gaps shrink: about a third usually repeats.</p></section>`;
}
function muHtml(d, p, n) {
  const g = MU_G(p.pos), tm = d && d.teams && d.teams[n.opp], dv = tm && g && tm[g];
  if (!dv) return "";
  const bl = n.bl || {}, opp = T(n.opp).short, own = T(p.team).short, at = ((d.attack || {})[p.team] || {})[g];
  const bar = (who, v, rk) => `<span class="mu2"><span>${who}</span><span class="mub"><i class="${muCol(rk)}" data-w="${Math.round((31 - rk) / 30 * 100)}"></i></span><b class="num">${fx(v)}</b><span class="tsub">${ordn(rk)}</span></span>`;
  const rows = MU_S.filter(([k]) => dv[k]).map(([k, l]) => {
    const b = bl[k], x = at && at[k], [lab, c] = x ? muLab(muBoth(d, p.team, n.opp, g, k)) : ["", "mu"];
    return `<div class="mur"><div class="muh"><span class="mus">${l}</span>${x ? `<span class="tsub">${x[2]}% of the team's ${l.toLowerCase()}</span>` : ""}<b class="mul ${c}">${lab}</b></div>
${x ? bar(`${h(own)} make`, x[0], x[1]) : ""}${bar(`${h(opp)} allow`, dv[k][0], dv[k][1])}${b ? `<span class="muc">Over ${fx(b[0])}: <b>${pct(b[1])}</b></span>` : ""}</div>`; }).join("");
  const rec = ((d.recent || {})[n.opp] || {})[g] || [], cell = (v, ln) => ln == null ? `<td class="n">${v}</td>` : `<td class="n ${v > ln ? "up" : "dn"}">${v > ln ? "▲" : "▼"} ${v} <span class="tsub">${fx(ln)}</span></td>`;
  const tbl = rec.length ? `<h3 class="h2t mt16">Recent ${MU_N[g]} against ${h(opp)} <span class="tsub">result, then the books' line</span></h3><div class="tw" tabindex="0" role="region" aria-label="Recent ${MU_N[g]} against ${h(opp)}"><table class="dt"><thead><tr><th>Player</th><th>Date</th><th class="n">PTS</th><th class="n">REB</th><th class="n">AST</th><th class="n">3PM</th></tr></thead><tbody>
${rec.map(r => `<tr><td class="nm">${h(r[0])} <span class="tsub">${h(lab3(r[1]))}</span></td><td>${day(r[2])}</td>${cell(r[3], r[7].pts)}${cell(r[4], r[7].reb)}${cell(r[5], r[7].ast)}${cell(r[6], r[7].tpm)}</tr>`).join("")}</tbody></table></div>` : "";
  return `<h2 class="h2t">Matchup: ${at ? `${h(own)} ${MU_N[g]} against the ${h(opp)}` : `${h(opp)} against ${MU_N[g]}`} <span class="tsub">a game, last ${d.n}, rank of 30</span></h2>${rows}${tbl}
<p class="tsub mt8">How the matchup looks, not a prediction: our projection already accounts for both teams.${at ? ` The word is about 95% his team's side and 5% the opponent's, which is how much each has counted since 2017.` : ""} The chance is ours of going over the books' main line tonight.</p>`;
}

/* Hit rate against any line (2026-12-11): how often he cleared a line in his last 5 and 10 games, this season and
   against tonight's opponent. Starts at the books' main line when there is one, else just under our projection. */
/* his last 15 results against a line, as bars (also used by the line check) */
const hrVal = (g, k) => k === "pra" ? (g.pts || 0) + (g.reb || 0) + (g.ast || 0) : g[k];
function hrBars(games, st, line, side) {
  const g = games.slice(0, 15).reverse(), top = Math.max(line, ...g.map(x => hrVal(x, st) || 0)) * 1.15 || 1, up = y => side === "under" ? y < line : y > line;
  return `<div class="hr-ch" role="img" aria-label="Last ${g.length} games against ${fx(line)}: ${g.filter(x => up(hrVal(x, st))).length} ${side || "over"}">
<i class="hr-ln" data-y="${Math.round(line / top * 100)}"></i>${g.map(x => { const y = hrVal(x, st) || 0;
    return `<div class="hr-b"><b class="num">${y}</b><i class="${up(y) ? "up" : "dn"}" data-y="${Math.max(2, Math.round(y / top * 100))}"></i><span class="tsub">${h(lab3(x.opp))}</span></div>`; }).join("")}</div>`;
}
const hrSize = el => { el.querySelectorAll(".hr-bar i").forEach(i => i.style.setProperty("--w", i.dataset.w + "%")); el.querySelectorAll(".hr-ch [data-y]").forEach(i => i.style.setProperty("--y", i.dataset.y)); };
const HR_S = [["pts", "Points"], ["reb", "Rebounds"], ["ast", "Assists"], ["tpm", "Threes"], ["pra", "PRA"]];
function hrPanel(p) {
  const el = document.getElementById("phr"); if (!el) return;
  const n = p.next || {}, bl = n.bl || {}, all = (p.log || []).filter(g => g.min > 0), season = all.slice(0, (p.current || {}).gp || all.length);
  if (!season.length) { el.remove(); return; }
  const v = hrVal;
  const start = k => bl[k] ? bl[k][0] : Math.max(0.5, Math.floor(((n.proj || {})[k] ?? season.slice(0, 10).reduce((s, g) => s + (v(g, k) || 0), 0) / Math.min(10, season.length)) - 0.5) + 0.5);
  let st = HR_S.some(x => x[0] === LS.get("hrStat")) ? LS.get("hrStat") : "pts", line = start(st), mate = "all";
  const mates = (p.mates || []).map(([nm, miss]) => [nm, new Set(miss.map(String))]);
  const pool = () => { if (mate === "all") return season; const [w, i] = mate.split("-"), m = mates[+i]; return m ? season.filter(g => m[1].has(String(g.id)) === (w === "w")) : season; };
  const chip = (lab, gs) => { const c = gs.filter(g => v(g, st) > line).length, t = gs.length; return `<div class="hr-c"><span class="tsub">${lab}</span><b class="num">${t ? `${c}/${t}` : "–"}</b><span class="hr-bar"><i data-w="${t ? Math.round(c / t * 100) : 0}"></i></span><span class="tsub">${t ? pct(c / t) : "no games"}</span></div>`; };
  const bars = () => hrBars(pool(), st, line);
  const draw = () => {
    const ps = pool(), vs = n.opp ? ps.filter(g => g.opp === n.opp) : [], b = bl[st];
    el.innerHTML = `<h2 class="h2t" id="phrh">Hit rate against a line</h2>
<div class="seg" role="group" aria-label="Stat">${HR_S.map(([k, l]) => `<button type="button" data-k="${k}" aria-pressed="${k === st}">${l}</button>`).join("")}</div>
<div class="hr-line"><button type="button" data-d="-1" aria-label="Lower the line by one">−</button><label>Over <input id="hrl" type="text" inputmode="decimal" autocomplete="off" value="${line}"></label><button type="button" data-d="1" aria-label="Raise the line by one">+</button>
${b ? `<span class="tsub">Bookmaker's main line tonight: ${fx(b[0])}${b[2] != null && b[2] !== b[0] ? ` (opened ${fx(b[2])})` : ""}${line === b[0] ? ` · our chance over it <b>${pct(b[1])}</b>` : ""}</span>` : `<span class="tsub">No books' line yet for tonight</span>`}</div>
${mates.length ? `<label class="hr-m">Games <select id="hrm"><option value="all">All games</option>${mates.map(([nm, ms], i) => `<option value="w-${i}"${mate === `w-${i}` ? " selected" : ""}>Without ${h(nm)} (${season.filter(g => ms.has(String(g.id))).length})</option><option value="a-${i}"${mate === `a-${i}` ? " selected" : ""}>With ${h(nm)}</option>`).join("")}</select></label>` : ""}
${ps.length ? bars() : `<p class="empty">No games he played in this group.</p>`}<div class="hr-grid" aria-live="polite">${chip("Last 5", ps.slice(0, 5))}${chip("Last 10", ps.slice(0, 10))}${chip("Last 20", ps.slice(0, 20))}${chip("This season", ps)}${n.opp ? chip(`Against ${T(n.opp).short || n.opp}`, vs) : ""}</div>
<p class="tsub mt8">Games he played, newest first. Past results, not a prediction; our projection already uses them.${n.ge ? ` <a href="#/check/${h(p.id)}/${st}/over/${line}">Check a price for this line</a>` : ""}</p>`;
    hrSize(el);
  };
  el.addEventListener("click", e => { const b = e.target.closest("button"); if (!b) return;
    if (b.dataset.k) { st = b.dataset.k; LS.set("hrStat", st); line = start(st); } else if (b.dataset.d) line = Math.max(0.5, line + +b.dataset.d);
    draw(); });
  el.addEventListener("change", e => { if (e.target.id === "hrm") { mate = e.target.value; draw(); document.getElementById("hrm").focus(); return; } if (e.target.id === "hrl") { const x = parseFloat(e.target.value.replace(",", ".")); if (x >= 0) { line = x; draw(); document.getElementById("hrl").focus(); } } });
  draw();
}

/* "Why this number" (design 2026-12-19): tap a projection and the card turns over to show how it is built, step by
   step; the steps add up to the published number (pipeline/run.py _why) */
const WHY_K = { Points: "pts", Rebounds: "reb", Assists: "ast", Threes: "tpm" };
const WHY_N = { pts: "points", reb: "rebounds", ast: "assists", tpm: "threes" };
async function flipCard(el, swap) {
if (matchMedia("(prefers-reduced-motion: reduce)").matches || !el.animate) { swap(); return; }
const done = (an, ms) => Promise.race([an.finished, new Promise(r => setTimeout(r, ms))]);  // never stuck if animations are paused
const out = el.animate([{ transform: "perspective(1000px) rotateY(0deg)" }, { transform: "perspective(1000px) rotateY(88deg)" }], { duration: 150, easing: "cubic-bezier(.4,0,1,1)", fill: "forwards" });
await done(out, 250);
swap(); out.cancel();
await done(el.animate([{ transform: "perspective(1000px) rotateY(-88deg)" }, { transform: "perspective(1000px) rotateY(0deg)" }], { duration: 210, easing: "cubic-bezier(0,0,.2,1)" }), 320);
}
function whyHtml(st, n, p) {
const v = n.why[st], tot = n.proj[st], opp = T(n.opp).short || n.opp;
const L = ["His per-minute rate × expected minutes", `Opponent (${opp})`, "Teammates out", "Recent form", "Back-to-back and other", "Injury report and team minutes", "Bookmakers' line"];
let run = 0;
const steps = v.map((x, i) => { const a = run; run += x; return [i, x, a, run]; }).filter(([i, x]) => i === 0 || Math.abs(x) >= 0.05);
const mx = Math.max(tot, ...steps.map(s => Math.max(s[2], s[3]))) || 1, c = x => (Math.max(0, x) / mx * 100).toFixed(1);
const rows = steps.map(([i, x, a, b], j) => `<div class="wy-r"><span>${h(L[i])}</span><span class="wy-b" aria-hidden="true"><i class="${i && x < 0 ? "neg" : ""}" data-s="left:${c(Math.min(a, b))}%;width:${(c(Math.max(a, b)) - c(Math.min(a, b))).toFixed(1)}%;animation-delay:${j * 45}ms"></i></span><b class="num">${i ? (x > 0 ? "+" : "−") + fx(Math.abs(x)) : fx(x)}</b></div>`).join("");
return `<div class="wy" role="group" aria-labelledby="wyh"><h3 id="wyh">Why ${fx(tot)} ${WHY_N[st]}</h3>${rows}<div class="wy-r wy-tot"><span>Our projection</span><span></span><b class="num">${fx(tot)}</b></div>
${v[0] > 0 && n.proj.min > 0 ? `<label class="wy-m">What if he plays <input type="range" min="0" max="48" step="1" value="${Math.round(n.proj.min)}" data-wym="${v[0]}|${n.proj.min}|${tot}"> <output class="num">${Math.round(n.proj.min)} min: ${fx(tot)}</output><small class="tsub">What-if only, not our published number.</small></label>` : ""}
<p class="tsub">Each step starts where the last one ended. Predictions, not advice.</p><button type="button" class="btn2" data-why-back="${st}">Back to the numbers</button></div>`;
}
