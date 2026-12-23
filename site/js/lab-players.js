/* The Lab, player tools: explorer, game finder, what if. Loaded by js/lab.js. */
"use strict";
/* stat: [name, short column name, meaning, digits, unit, 1 = high is good, -1 = low is good, 2 = neither] */
const LP = {
  pts: ["Points", "Pts", "Points a game", 1, "", 1], reb: ["Rebounds", "Reb", "Rebounds a game", 1, "", 1], ast: ["Assists", "Ast", "Assists a game", 1, "", 1],
  tpm: ["Threes made", "3PM", "Threes made a game", 1, "", 1], stl: ["Steals", "Stl", "Steals a game", 1, "", 1], blk: ["Blocks", "Blk", "Blocks a game", 1, "", 1],
  tov: ["Turnovers", "TO", "Turnovers a game", 1, "", -1], min: ["Minutes", "Min", "Minutes a game", 1, "", 2], gp: ["Games", "GP", "Games played", 0, "", 2],
  p36: ["Points per 36 min", "Pts/36", "Points per 36 minutes", 1, "", 1], r36: ["Rebounds per 36 min", "Reb/36", "Rebounds per 36 minutes", 1, "", 1], a36: ["Assists per 36 min", "Ast/36", "Assists per 36 minutes", 1, "", 1],
  ts: ["True shooting", "TS%", "Points per shooting chance, threes and free throws counted", 1, "%", 1], efg: ["Effective FG", "eFG%", "Field-goal percentage with threes worth half a make more", 1, "%", 1],
  fgp: ["Field-goal %", "FG%", "Field-goal percentage", 1, "%", 1], tpp: ["Three-point %", "3P%", "Three-point percentage", 1, "%", 1], ftp: ["Free-throw %", "FT%", "Free-throw percentage", 1, "%", 1],
  fga: ["Shots", "FGA", "Field-goal attempts a game", 1, "", 2], tpa: ["Threes tried", "3PA", "Three-point attempts a game", 1, "", 2], fta: ["Free throws tried", "FTA", "Free-throw attempts a game", 1, "", 1],
  usg: ["Usage", "Usage", "Share of team plays he finishes while on court", 1, "%", 2], astp: ["Assist share", "Ast%", "Share of teammates' baskets he assists", 1, "%", 1], rebp: ["Rebound share", "Reb%", "Share of available rebounds he takes", 1, "%", 1],
  tovp: ["Turnover rate", "TO%", "Turnovers per 100 of his plays", 1, "%", -1], tpr: ["Shots from three", "3P rate", "Share of his shots that are threes", 1, "%", 2], ftr: ["Free-throw rate", "FT rate", "Free throws tried per 100 shots", 1, "", 1],
  rim: ["Shots at the rim", "Rim", "Share of his shots within 4 feet", 1, "%", 2], rimp: ["Finishing at the rim", "Rim%", "Percentage made within 4 feet", 1, "%", 1], midr: ["Midrange shots", "Mid", "Share of his shots from 5 feet out to the arc", 1, "%", 2],
  on: ["Team with him on", "On", "Team points per 100 possessions, for minus against, with him on court", 1, "", 1], off: ["Team with him off", "Off", "The same with him on the bench", 1, "", 2], net: ["On/off swing", "On/off", "Team's margin with him on, minus without him. Depends on teammates; noisy under 500 minutes", 1, "", 1], pm: ["Plus/minus", "+/−", "Average plus/minus", 1, "", 1],
  sd: ["Swing in points", "Swing", "How much his points move from game to game (standard deviation)", 1, "", 2], hi: ["Season high", "High", "Most points in a game", 0, "", 1], dd: ["Double-doubles", "DD", "Games with ten or more in two categories", 0, "", 1], td: ["Triple-doubles", "TD", "Games with ten or more in three categories", 0, "", 1],
  vs: ["Against our projection", "vs ours", "Points above or below our pre-game projection, on average", 1, "", 1], beat: ["Beats our projection", "Beat", "Share of games above our points projection", 0, "%", 1],
  pts10: ["Points, last 10", "Pts", "Points a game, last 10", 1, "", 1], reb10: ["Rebounds, last 10", "Reb", "Rebounds a game, last 10", 1, "", 1], ast10: ["Assists, last 10", "Ast", "Assists a game, last 10", 1, "", 1], min10: ["Minutes, last 10", "Min", "Minutes a game, last 10", 1, "", 2], tpm10: ["Threes, last 10", "3PM", "Threes a game, last 10", 1, "", 1], ts10: ["True shooting, last 10", "TS%", "True shooting, last 10", 1, "%", 1],
  dpts: ["Points trend", "Trend", "Last 10 minus season, points a game (15+ games)", 1, "", 1],
  npts: ["Projected points", "Pts", "Our projection, next game", 1, "", 1], nreb: ["Projected rebounds", "Reb", "Our projection, next game", 1, "", 1], nast: ["Projected assists", "Ast", "Our projection, next game", 1, "", 1], ntpm: ["Projected threes", "3PM", "Our projection, next game", 1, "", 1], nmin: ["Projected minutes", "Min", "Our projection, next game", 1, "", 2],
};
const LP_G = [["Per game", ["pts", "reb", "ast", "tpm", "stl", "blk", "tov", "min", "fga", "tpa", "fta"]], ["Per 36 minutes", ["p36", "r36", "a36"]], ["Shooting", ["ts", "efg", "fgp", "tpp", "ftp", "ftr", "tpr", "rim", "rimp", "midr"]],
  ["Role", ["usg", "astp", "rebp", "tovp"]], ["Impact", ["net", "on", "off", "pm"]], ["Form and consistency", ["dpts", "pts10", "ts10", "min10", "sd", "hi", "dd", "td"]], ["Our projections", ["npts", "nreb", "nast", "ntpm", "nmin", "vs", "beat"]]];
const LP_SETS = { game: ["Per game", ["gp", "min", "pts", "reb", "ast", "tpm", "stl", "blk", "tov", "ts"]], shoot: ["Shooting", ["fga", "ts", "efg", "fgp", "tpp", "tpa", "tpr", "ftp", "ftr", "rim", "rimp", "midr"]], role: ["Role", ["min", "usg", "p36", "r36", "a36", "astp", "rebp", "tovp"]],
  impact: ["Impact", ["min", "net", "on", "off", "pm", "sd", "hi", "dd", "td"]], form: ["Last 10", ["min10", "pts10", "reb10", "ast10", "tpm10", "ts10", "dpts"]], next: ["Next game", ["nmin", "npts", "nreb", "nast", "ntpm", "vs", "beat"]] };
const LP_PRE = [["Volume and efficiency", "usg", "ts"], ["Hot and cold", "pts", "dpts"], ["Playmaking", "astp", "tovp"], ["Impact", "min", "net"], ["Rim pressure", "rim", "ftr"], ["Steady or streaky", "pts", "sd"], ["Beating our projection", "npts", "vs"]];
const lpF = k => v => v == null ? "–" : (["net", "on", "off", "pm", "vs", "dpts"].includes(k) ? sgn(v) : fx(v, LP[k][3])) + LP[k][4];
const POS_N = { G: "Guards", F: "Forwards", C: "Centres" }, POS_C = { G: "b", F: "a", C: "c" };

async function labExplore(el, q) {
  const all = await labPlayers();
  const S = Object.assign({ x: "usg", y: "ts", pos: "", team: "", min: "20", set: "game", p: "", q: "", s: "", d: "" }, q);
  if (!LP[S.x]) S.x = "usg"; if (!LP[S.y]) S.y = "ts"; if (!LP_SETS[S.set]) S.set = "game";
  const opts = LP_G.map(([g, ks]) => [g, ks.map(k => [k, LP[k][0]])]);
  el.innerHTML = `<p class="lb-lead">Put any two stats against each other and see who stands out.</p><div class="lb-chips" aria-label="Ready-made views">${LP_PRE.map(([n, x, y]) => `<button type="button" class="lb-b" data-pre="${x},${y}">${h(n)}</button>`).join("")}</div>
<div class="lb-bar">${labSel("x", "Across", opts, S.x)}${labSel("y", "Up", opts, S.y)}${labSel("pos", "Position", [["", "All positions"], ...Object.entries(POS_N)], S.pos)}${labSel("team", "Team", labTeamsOpt("All teams"), S.team)}
<label class="lb-f"><span>Find a player</span><input type="search" data-in="q" list="lb-pl" value="${h(S.q)}" placeholder="Name" autocomplete="off"></label>${labRange("min", "Minutes a game, at least", 0, 34, 2, S.min, v => v)}</div>
<datalist id="lb-pl">${all.map(p => `<option value="${h(p.name)}"></option>`).join("")}</datalist>
<div class="lb-2"><div><div id="lx"></div><p class="lb-key">${Object.entries(POS_N).map(([k, n]) => `<span><i class="k-${POS_C[k]}"></i>${n}</span>`).join("")}<span>Dashed lines: the middle player</span></p></div><aside class="lb-side" id="lc" aria-label="Selected player"></aside></div>
<h2>Every player</h2><div class="lb-bar">${labSeg("set", "Columns", Object.entries(LP_SETS).map(([k, v]) => [k, v[0]]), S.set)}</div><div id="lt"></div>`;
  const $ = id => el.querySelector("#" + id);
  const pool = () => all.filter(p => p.min >= +S.min && p.gp >= 5 && (!S.pos || p.pos === S.pos) && (!S.team || p.team === S.team));
  const pick = id => { S.p = id; card(); chart(); save(); };
  const save = () => labSave("explore", { ...S, q: "", min: S.min === "20" ? "" : S.min, set: S.set === "game" ? "" : S.set });
  function chart() {
    const [xk, yk] = [S.x, S.y], rows = pool().filter(p => p[xk] != null && p[yk] != null), f = v => +v.toFixed(2);
    labScatter($("lx"), { pts: rows.map(p => ({ id: p.id, x: p[xk], y: p[yk], label: surname(p.name), name: p.name, cls: POS_C[p.pos] || "a", on: p.id === S.p, tip: [[lpF(xk)(p[xk]), LP[xk][0].toLowerCase()], [lpF(yk)(p[yk]), LP[yk][0].toLowerCase()], [p.team, `${POS_N[p.pos] ? POS_N[p.pos].slice(0, -1).toLowerCase() : ""}, ${p.gp} games`]] })),
      xl: LP[xk][0], yl: LP[yk][0], invY: LP[yk][5] === -1, f: v => f(v) + LP[xk][4].replace("%", LP[yk][4] === "%" ? "%" : ""), alt: `${LP[yk][0]} against ${LP[xk][0]} for ${rows.length} players. The table below holds every value.`, pick });
  }
  function card() {
    const p = all.find(x => x.id === S.p) || [...pool()].sort((a, b) => b.pts - a.pts)[0]; if (!p) { $("lc").innerHTML = ""; return; }
    S.p = p.id; const reg = all.filter(x => x.min >= 12 && x.gp >= 5), peers = reg.filter(x => x.pos === p.pos), show = ["p36", "ts", "usg", "a36", "tovp", "r36", "stl", "blk", "net"];
    const bar = k => { const r = pctRank(peers.map(x => x[k]), LP[k][5] === -1)(p[k]); return `<span>${h(LP[k][0].replace(" per 36 min", " per 36"))}</span><i data-tip="${h(LP[k][0])}|${h(lpF(k)(p[k]))} his number|${r == null ? "–" : Math.round(r * 100)} percentile among ${(POS_N[p.pos] || "").toLowerCase()}"><b class="${r != null && r < .4 ? "lo" : ""}" data-s="width:${r == null ? 0 : Math.max(2, Math.round(r * 100))}%"></b></i><em>${h(lpF(k)(p[k]))}</em>`; };
    const F = ["p36", "r36", "a36", "ts", "usg", "tpr", "rim", "ftr", "astp", "rebp", "blk", "stl"], Z = F.map(k => { const v = reg.map(x => x[k] ?? 0), m = mean(v), s = Math.sqrt(mean(v.map(a => (a - m) ** 2))) || 1; return [k, m, s]; });
    const vec = x => Z.map(([k, m, s]) => ((x[k] ?? 0) - m) / s), a = vec(p), sim = reg.filter(x => x !== p).map(x => { const b = vec(x); return { x, d: Math.sqrt(mean(a.map((v, i) => (v - b[i]) ** 2))) }; }).sort((u, v) => u.d - v.d).slice(0, 5);
    $("lc").innerHTML = `<div class="lb-who"><img src="${h(cutoutErr(p.id))}" alt="" width="126" height="92" loading="lazy"><div><b>${h(p.name)}</b><span>${h(T(p.team).name)}, ${fx(p.pts)} points in ${fx(p.min)} minutes</span></div></div>
<p class="lb-pb">${show.map(bar).join("")}</p><p class="tsub mt8">Bars: rank among ${(POS_N[p.pos] || "players").toLowerCase()} with 12+ minutes. Full is best.</p>
<p class="lb-links"><a href="#/player/${h(p.id)}">His page</a>${p.npts != null ? `<a href="#/lab/whatif/p=${h(p.id)}">What if</a>` : ""}<a href="#/lab/finder/p=${encodeURIComponent(p.name)}">His games</a></p>
<h2 class="mt22">Plays most like</h2><ul class="lb-sim">${sim.map(({ x }) => `<li><button type="button" data-pick="${h(x.id)}"><span>${h(x.name)}</span><span class="tsub">${h(x.team)}, ${fx(x.pts)} pts</span></button></li>`).join("")}</ul>`;
  }
  function list() {
    const rows = pool();
    labTable($("lt"), { rows, label: "Players", sort: S.s && LP[S.s] ? S.s : LP_SETS[S.set][1].includes("pts") ? "pts" : LP_SETS[S.set][1][1], dir: S.d === "1" ? 1 : -1, limit: 40, mark: r => r.id === S.p, csv: "players", csvCols: [["name", "player"], ["team", "team"], ["pos", "position"], ...Object.keys(LP).map(k => [k, LP[k][0]])],
      onsort: (k, d) => { S.s = k; S.d = d; save(); }, note: "Colour shows the rank among the players listed: orange best, blue worst.",
      cols: [{ k: "name", l: "Player", txt: 1, html: r => `<span class="lb-n">${disc(r.team, "xs")}<a href="#/player/${h(r.id)}">${h(r.name)}</a></span>` }, ...LP_SETS[S.set][1].map(k => ({ k, l: LP[k][1], t: LP[k][2], f: lpF(k), heat: LP[k][5] === 2 ? 0 : LP[k][5] }))] });
  }
  labTipOn(el);
  el.addEventListener("click", e => { const b = e.target.closest("[data-pre],[data-pick]"); if (!b) return; if (b.dataset.pick) return pick(b.dataset.pick);
    [S.x, S.y] = b.dataset.pre.split(","); el.querySelector('[data-in="x"]').value = S.x; el.querySelector('[data-in="y"]').value = S.y; chart(); save(); });
  labBind(el, S, id => {
    if (id === "q") { const w = fold(S.q).trim(), p = w.length > 1 && (all.find(x => fold(x.name) === w) || all.filter(x => fold(x.name).includes(w)).sort((a, b) => b.min - a.min)[0]); if (p) { if (p.min < +S.min) { S.min = String(Math.floor(p.min / 2) * 2); const r = el.querySelector('[data-in="min"]'); r.value = S.min; r.closest("label").querySelector("output").textContent = S.min; list(); } pick(p.id); } return; }
    if (id === "set") { S.s = ""; S.d = ""; return list(), save(); }
    if (id === "team" || id === "pos") S.p = "";
    chart(); card(); if (!["x", "y"].includes(id)) list(); save();
  }, { min: v => v });
  card(); chart(); list();
  labOnResize(el, chart);
}

/* ================================================================ game finder */
const GF = { pts: "Points", reb: "Rebounds", ast: "Assists", tpm: "Threes made", stl: "Steals", blk: "Blocks", pra: "Points + rebounds + assists", stk: "Steals + blocks", tens: "Categories with 10+", min: "Minutes", fgm: "Field goals made", fga: "Field goals tried", fgp: "Field-goal %", tpa: "Threes tried", tpp: "Three-point %", ftm: "Free throws made", fta: "Free throws tried", ts: "True shooting %", oreb: "Offensive rebounds", tov: "Turnovers", pf: "Fouls", pm: "Plus/minus", gs: "Game score" };
const GF_EX = [["40-point games", "pts.ge.40"], ["Triple-doubles", "tens.ge.3"], ["20 points, 20 rebounds", "pts.ge.20,reb.ge.20"], ["8+ threes", "tpm.ge.8"], ["5+ steals", "stl.ge.5"], ["30 points on 70% shooting", "pts.ge.30,fgp.ge.70"], ["15 assists, 1 turnover at most", "ast.ge.15,tov.le.1"]];
const GF_LOG = {};
async function gfLoad(y) {
  const j = await get(`lab/log_${y}.json`); if (GF_LOG[y] && GF_LOG[y].j === j) return GF_LOG[y].rows;
  const c = j.cols, n = c.g.length, rows = new Array(n);
  for (let i = 0; i < n; i++) {
    const r = { y }, G = j.games[c.g[i]], P = j.players[c.p[i]], hm = c.h[i];
    for (const k of ["starter", "min", "pts", "reb", "ast", "tpm", "tpa", "fgm", "fga", "ftm", "fta", "oreb", "stl", "blk", "tov", "pf", "pm"]) r[k] = c[k][i];
    r.gid = G[0]; r.day = G[1]; r.team = hm ? G[2] : G[3]; r.opp = hm ? G[3] : G[2]; r.home = hm; r.us = hm ? G[4] : G[5]; r.them = hm ? G[5] : G[4]; r.po = G[6] === 3 ? 1 : 0; r.id = P[0]; r.name = P[1]; r.pos = P[2];
    r.pra = r.pts + r.reb + r.ast; r.stk = r.stl + r.blk; r.tens = (r.pts >= 10) + (r.reb >= 10) + (r.ast >= 10) + (r.stl >= 10) + (r.blk >= 10);
    r.fgp = r.fga ? 100 * r.fgm / r.fga : null; r.tpp = r.tpa ? 100 * r.tpm / r.tpa : null; const a = 2 * (r.fga + .44 * r.fta); r.ts = a ? 100 * r.pts / a : null;
    r.gs = r.pts + .4 * r.fgm - .7 * r.fga - .4 * (r.fta - r.ftm) + .7 * r.oreb + .3 * (r.reb - r.oreb) + r.stl + .7 * r.ast + .7 * r.blk - .4 * r.pf - r.tov;
    rows[i] = r;
  }
  GF_LOG[y] = { j, rows }; return rows;
}
async function labFinder(el, q) {
  const seasons = await get("lab/seasons.json"), now = Math.max(...seasons);
  const S = Object.assign({ c: "pts.ge.40", y: String(now), mode: "games", p: "", team: "", opp: "", at: "", role: "", res: "", po: "" }, q);
  if (q.p && !q.c) S.c = "";
  const conds = () => S.c.split(",").filter(Boolean).map(s => { const [k, o, v] = [s.split(".")[0], s.split(".")[1], s.split(".").slice(2).join(".")]; return [k, o, +v]; }).filter(x => GF[x[0]]);
  const sel = (id, label, o) => labSel(id, label, o, S[id]);
  el.innerHTML = `<p class="lb-lead">Set the numbers and get every game that matches, back to 2017.</p><div class="lb-chips" aria-label="Example searches">${GF_EX.map(([n, c]) => `<button type="button" class="lb-b" data-ex="${c}">${h(n)}</button>`).join("")}</div>
<div id="gc" role="group" aria-label="Conditions"></div>
<div class="lb-bar mt16"><label class="lb-f"><span>Player</span><input type="search" data-in="p" list="gf-pl" value="${h(S.p)}" placeholder="Anyone" autocomplete="off"></label><datalist id="gf-pl"></datalist>
${sel("y", "Season", [...seasons].sort((a, b) => b - a).map(y => [y, seasonLabel(y)]).concat([["5", "Last 5 seasons"], ["all", "Since 2017-18"]]))}</div><details class="lb-more"${innerWidth > 700 || S.team || S.opp || S.at || S.role || S.res || S.po ? " open" : ""}><summary>More filters</summary><div class="lb-bar">${sel("team", "Team", labTeamsOpt("Any team"))}${sel("opp", "Against", labTeamsOpt("Any team"))}${sel("at", "Where", [["", "Home or away"], ["h", "Home"], ["a", "Away"]])}${sel("role", "Role", [["", "Starter or bench"], ["s", "Started"], ["b", "Off the bench"]])}${sel("res", "Result", [["", "Win or loss"], ["w", "Won"], ["l", "Lost"]])}${sel("po", "Stage", [["", "All games"], ["r", "Regular season"], ["p", "Playoffs"]])}</div></details>
<div class="lb-bar">${labSeg("mode", "Show", [["games", "Games"], ["players", "Who does it most"], ["streaks", "Longest streaks"]], S.mode)}</div><div id="gr" aria-live="polite"></div>`;
  const $ = id => el.querySelector("#" + id);
  const drawConds = () => { const c = conds(); $("gc").innerHTML = c.map(([k, o, v], i) => `<div class="lb-cond"><select data-c="${i}" data-f="0" aria-label="Stat, condition ${i + 1}">${Object.entries(GF).map(([a, b]) => `<option value="${a}"${a === k ? " selected" : ""}>${h(b)}</option>`).join("")}</select><select data-c="${i}" data-f="1" aria-label="At least or at most"><option value="ge"${o === "ge" ? " selected" : ""}>at least</option><option value="le"${o === "le" ? " selected" : ""}>at most</option></select><input type="number" data-c="${i}" data-f="2" value="${v}" step="any" aria-label="Number"><button type="button" class="lb-b" data-rm="${i}" aria-label="Remove condition ${i + 1}">Remove</button></div>`).join("") + `<button type="button" class="lb-b" data-add>Add a condition</button>`; };
  const save = () => labSave("finder", { ...S, y: S.y === String(now) ? "" : S.y, mode: S.mode === "games" ? "" : S.mode });
  let run = 0;
  async function go() {
    const me = ++run, ys = S.y === "all" ? seasons : S.y === "5" ? seasons.filter(y => y > now - 5) : [+S.y], fresh = ys.filter(y => !GF_LOG[y]).length;
    if (fresh > 1) $("gr").innerHTML = `<p class="loading">Loading ${fresh} seasons of box scores…</p>`;
    const L = (await Promise.all(ys.map(gfLoad))).flat(); if (me !== run || !el.isConnected) return;
    const dl = $("gf-pl"); if (dl.dataset.y !== S.y) { dl.dataset.y = S.y; dl.innerHTML = [...new Set(L.map(r => r.name))].sort().map(n => `<option value="${h(n)}"></option>`).join(""); }
    const c = conds(), w = fold(S.p).trim(), names = w ? new Set([...new Set(L.map(r => r.name))].filter(n => fold(n) === w)) : null, part = w && !names.size;
    const base = L.filter(r => (!w || (part ? fold(r.name).includes(w) : names.has(r.name))) && (!S.team || r.team === S.team) && (!S.opp || r.opp === S.opp) && (!S.at || (S.at === "h") === !!r.home) && (!S.role || (S.role === "s") === !!r.starter) && (!S.res || (S.res === "w") === (r.us > r.them)) && (!S.po || (S.po === "p") === !!r.po));
    const fit = r => c.every(([k, o, v]) => r[k] != null && (o === "ge" ? r[k] >= v : r[k] <= v)), hit = base.filter(fit), won = hit.filter(r => r.us > r.them).length, who = new Set(hit.map(r => r.id));
    const key = c[0] ? c[0][0] : "pts", lead = `<div class="lb-big"><div><b>${hit.length.toLocaleString("en-US")}</b>${hit.length === 1 ? "game" : "games"}</div><div><b>${who.size}</b>${who.size === 1 ? "player" : "players"}</div><div><b>${hit.length ? Math.round(100 * won / hit.length) + "%" : "–"}</b>of them won</div><div><b>${base.length ? (hit.length / base.length < .001 && hit.length ? "<0.1%" : (100 * hit.length / base.length).toFixed(1) + "%") : "–"}</b>of all games in this search</div></div><div id="gt"></div>`;
    $("gr").innerHTML = lead;
    if (!hit.length) { $("gt").innerHTML = `<p class="empty">No game fits. Loosen a number or widen the seasons.</p>`; return save(); }
    const pl = r => `<span class="lb-n">${disc(r.team, "xs")}<a href="#/player/${h(r.id)}">${h(r.name)}</a></span>`, num = (k, l, t, x = {}) => ({ k, l, t, ...x });
    if (S.mode === "games") {
      const extra = c.map(x => x[0]).filter(k => !["min", "pts", "reb", "ast", "stl", "blk", "tpm", "tov"].includes(k)), dg = k => ["fgp", "tpp", "ts", "gs"].includes(k) ? v => fx(v) : null;
      labTable($("gt"), { rows: hit, label: "Matching games", sort: key, limit: 40, csv: "games", csvCols: [["name", "player"], ["team", "team"], ["opp", "opponent"], ["day", "date"], ...["min", "pts", "reb", "ast", "tpm", "tpa", "fgm", "fga", "ftm", "fta", "oreb", "stl", "blk", "tov", "pf", "pm"].map(k => [k, k])],
        cols: [{ k: "name", l: "Player", txt: 1, html: pl }, { k: "day", l: "Date", txt: 1, html: r => r.y === now ? `<a href="#/game/${h(r.gid)}">${h(day(r.day))}</a>` : h(new Date(r.day + "T12:00Z").toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" })) }, { k: "opp", l: "Game", txt: 1, html: r => `${r.home ? "vs" : "at"} ${h(r.opp)} <span class="tsub">${r.us > r.them ? "W" : "L"} ${r.us}–${r.them}</span>` },
          ...extra.map(k => num(k, GF[k], GF[k], { f: dg(k) || undefined })), num("min", "Min"), num("pts", "Pts"), num("reb", "Reb"), num("ast", "Ast"), num("stl", "Stl"), num("blk", "Blk"), num("tpm", "3PM", "", { html: r => `${r.tpm}<span class="tsub">/${r.tpa}</span>` }), num("fgm", "FG", "", { html: r => `${r.fgm}<span class="tsub">/${r.fga}</span>` }), num("ftm", "FT", "", { html: r => `${r.ftm}<span class="tsub">/${r.fta}</span>` }), num("tov", "TO"), num("pm", "+/−", "", { f: v => sgn(v, 0) })] });
    } else {
      const by = new Map(); for (const r of base) { let b = by.get(r.id); if (!b) by.set(r.id, b = { id: r.id, name: r.name, rows: [] }); b.rows.push(r); }
      const out = [];
      for (const b of by.values()) {
        b.rows.sort((a, z) => a.day < z.day ? -1 : 1); const last = b.rows[b.rows.length - 1]; let cur = 0, best = 0, bs = null, be = null, st = null, n = 0, lastHit = null;
        for (const r of b.rows) { if (fit(r)) { n++; lastHit = r.day; if (!cur) st = r.day; cur++; if (cur > best) { best = cur; bs = st; be = r.day; } } else cur = 0; }
        if (n) out.push({ id: b.id, name: b.name, team: last.team, n, gp: b.rows.length, rate: 100 * n / b.rows.length, best, bs, be, now: last.y === now ? cur : 0, lastHit });
      }
      const d2 = d => new Date(d + "T12:00Z").toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "2-digit" });
      labTable($("gt"), { rows: out, label: S.mode === "players" ? "Players by number of games" : "Streaks", sort: S.mode === "players" ? "n" : "best", limit: 40, csv: S.mode,
        note: S.mode === "streaks" ? "Consecutive games he played that fit the search. Running now counts up to his last game this season." : "", cols: [{ k: "name", l: "Player", txt: 1, html: pl }, ...(S.mode === "players" ? [num("n", "Times"), num("gp", "Games played"), num("rate", "Share", "Share of his games", { f: v => fx(v) + "%", heat: 1 }), { k: "lastHit", l: "Last time", txt: 1, f: d2 }] : [num("best", "Longest"), { k: "bs", l: "From", txt: 1, f: d2 }, { k: "be", l: "To", txt: 1, f: d2 }, num("now", "Running now", "Length of the streak he is on", { heat: 1 }), num("n", "Times in all")])] });
    }
    save();
  }
  el.addEventListener("click", e => { const b = e.target.closest("[data-ex],[data-rm],[data-add]"); if (!b) return; const c = S.c.split(",").filter(Boolean);
    if (b.dataset.ex) { S.c = b.dataset.ex; } else if (b.dataset.rm) { c.splice(+b.dataset.rm, 1); S.c = c.join(","); } else { const u = conds().map(x => x[0]), k = ["pts", "reb", "ast", "tpm", "stl"].find(x => !u.includes(x)) || "min"; S.c = [...c, `${k}.ge.10`].join(","); } drawConds(); go(); });
  let t; el.addEventListener("input", e => { const i = e.target.closest("[data-c]"); if (!i) return; const c = conds(), x = c[+i.dataset.c]; x[+i.dataset.f] = i.dataset.f === "2" ? (parseFloat(i.value) || 0) : i.value; S.c = c.map(a => a.join(".")).join(","); clearTimeout(t); t = setTimeout(go, 200); });
  labBind(el, S, go); drawConds(); await go();
}

/* ================================================================ what if: the same chances as the player pages, with the inputs open */
function nbPmf(mu, d, n) { mu = Math.max(mu, .05); d = Math.max(d, 1.02); const r = mu / (d - 1), q = 1 / d, out = new Float64Array(n); let p = Math.exp(r * Math.log(q)); for (let k = 0; k < n; k++) { out[k] = p; p *= (k + r) / (k + 1) * (1 - q); } return out; }
/* one stat's chances: mu = shown projection, disp = spread, with the tested shape (model/players.py chance_shape) */
function labPmf(st, mu, disp, n = 90) {
  const d = disp[st] || 1.5, c = (disp.ch || {})[st]; if (!c) return nbPmf(mu, d, n);
  const [a, b, pi, rho] = c, m = mu * a, dd = 1 + (d - 1) * b, top = m / (1 - pi + pi * rho), A = nbPmf(top, dd, n); if (!pi) return A;
  const B = nbPmf(top * rho, dd, n); return A.map((v, i) => (1 - pi) * v + pi * B[i]);
}
const WI = { pts: "Points", reb: "Rebounds", ast: "Assists", tpm: "Threes", pra: "Pts + reb + ast" };
async function labWhatIf(el, q) {
  const all = (await labPlayers()).filter(p => p.npts != null && p.nmin >= 8).sort((a, b) => b.npts - a.npts);
  if (!all.length) { el.innerHTML = `<p class="empty">No projections right now. They return with the next games on the schedule.</p>`; return; }
  const S = Object.assign({ p: all[0].id, m: "", v: "100", st: "pts", k: "", b: "" }, q); if (!all.some(p => p.id === S.p)) S.p = all[0].id; if (!WI[S.st]) S.st = "pts";
  const po = [...all].sort((a, b) => a.name.localeCompare(b.name)).map(p => [p.id, `${p.name}, ${p.team}`]);
  el.innerHTML = `<p class="lb-lead">Change a player's minutes or his share of the shots, and see every chance move.</p><div class="lb-bar">${labSel("p", "Player", po, S.p)}<span id="wm"></span>${labRange("v", "Shots against normal", 60, 150, 5, S.v, v => v + "%")}<button type="button" class="lb-b" data-reset>Back to our projection</button></div><div class="lb-2"><div id="wl"></div><aside class="lb-side" id="wr" aria-label="Every stat"></aside></div>`;
  const $ = id => el.querySelector("#" + id); let P, N;
  const load = async () => { P = all.find(p => p.id === S.p); const j = await get(`player/${S.p}.json`); N = j.next || {}; N.log = (j.log || []).filter(g => g.min); if (S.m === "" || isNaN(+S.m)) S.m = String(N.proj.min); $("wm").innerHTML = labRange("m", "Minutes", 4, 48, .5, S.m, v => fx(v)); };
  const mus = (pr, min, vol) => { const f = min / Math.max(pr.min, 1), o = {}; for (const s of ["pts", "reb", "ast", "tpm"]) o[s] = pr[s] * f * (s === "pts" || s === "tpm" ? vol : 1); o.pra = pr.pra * f + (o.pts - pr.pts * f); return o; };
  const tail = (pm, k) => { let s = 0; for (let i = 0; i < k; i++) s += pm[i]; return Math.max(0, 1 - s); };
  let n = 80;
  function frame() {  // rebuilt only when the player or the stat changes
    const st = S.st; n = st === "pra" ? 100 : st === "pts" ? 80 : 32; const nm = WI[st].toLowerCase();
    if (S.k === "" || +S.k >= n) S.k = String(Math.max(1, Math.round(N.proj[st])));
    $("wl").innerHTML = `<div class="lb-bar">${labSeg("st", "Stat", Object.entries(WI), st)}</div><div class="lb-hero" id="wo" aria-live="polite"></div><div id="wd"></div><div class="lb-bar mt12">${labRange("k", `At least this many ${nm}`, 1, Math.max(+S.k + 5, Math.min(n - 1, Math.ceil(N.proj[st] * 2.4 + 5))), 1, S.k, v => v)}</div><p class="tsub" id="wn"></p>
<h2>Who gets more?</h2><div class="lb-bar">${labSel("b", "Against", [["", "Choose a player"], ...po.filter(x => x[0] !== S.p)], S.b)}</div><div id="wh"></div>`;
  }
  async function draw() {
    const disp = N.disp || { pts: 3.2, reb: 1.45, ast: 1.32, tpm: 1.22, pra: 3.3 }, st = S.st, base = N.proj, now = mus(base, +S.m, +S.v / 100), nm = WI[st].toLowerCase();
    const p0 = labPmf(st, base[st], disp, n), p1 = labPmf(st, now[st], disp, n), k = +S.k, c0 = tail(p0, k), c1 = tail(p1, k);
    let hi = n; while (hi > 6 && p0[hi - 1] < .0015 && p1[hi - 1] < .0015) hi--; hi = Math.max(hi, k + 2);
    const W = Math.max(300, $("wd").clientWidth), H = 250, bw = (W - 8) / hi, mx = Math.max(...p1, ...p0), y = v => (H - 26) * v / mx, val = g => st === "pra" ? (g.pts || 0) + (g.reb || 0) + (g.ast || 0) : g[st], lg = N.log.slice(0, 20), hit = lg.filter(g => (val(g) ?? -1) >= k).length;
    const step = [1, 2, 5, 10, 20].find(s => s * bw > 26) || 20;
    $("wo").innerHTML = `<b>${pct(c1)}</b><span>chance of ${k}+ ${h(nm)} for ${h(P.name)}${Math.abs(c1 - c0) >= .005 ? `, ${c1 > c0 ? "up" : "down"} from ${pct(c0)}` : ""}</span>`;
    $("wd").innerHTML = `<svg class="lb-dist" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="Chance of each number of ${h(nm)}. ${k} or more: ${pct(c1)}.">${Array.from({ length: hi }, (_, i) => { const a = Math.max(1, y(p1[i])); return `<g data-k="${i}" data-tip="${i} ${h(nm)}|${(100 * p1[i]).toFixed(1)}% exactly ${i}|${pct(tail(p1, i))} ${i} or more"><rect x="${(4 + i * bw).toFixed(1)}" y="0" width="${bw.toFixed(1)}" height="${H - 22}" class="hit"/><rect x="${(5 + i * bw).toFixed(1)}" y="${(H - 24 - a).toFixed(1)}" width="${Math.max(1, bw - 2).toFixed(1)}" height="${a.toFixed(1)}" class="${i >= k ? "a" : ""}"/></g>${i % step ? "" : `<text x="${(4 + (i + .5) * bw).toFixed(1)}" y="${H - 6}" text-anchor="middle">${i}</text>`}`; }).join("")}</svg>`;
    $("wn").textContent = `${lg.length >= 5 ? `He reached ${k} in ${hit} of his last ${lg.length} games. ` : ""}Click a bar to set the number. Predictions, not betting advice.`;
    $("wr").innerHTML = `<h2>Every stat</h2><table class="lb-stats"><thead><tr><th scope="col">Stat</th><th scope="col">Ours</th><th scope="col">Now</th><th scope="col">Middle 80%</th></tr></thead><tbody>${Object.entries(WI).map(([s, l]) => { const pm = labPmf(s, now[s], disp, 110); let c = 0, a = null, b = null; for (let i = 0; i < 110 && b == null; i++) { c += pm[i]; if (a == null && c >= .1) a = i; if (c >= .9) b = i; } return `<tr><td><button type="button" data-st="${s}">${h(l)}</button></td><td>${fx(base[s])}</td><td><b>${fx(now[s])}</b></td><td>${a}–${b}</td></tr>`; }).join("")}</tbody></table>
<p class="tsub mt8">${h(P.team)} ${N.home ? "vs" : "at"} ${h(N.opp)}, ${h(tip(N.tip))}. Our projection has him at ${fx(base.min)} minutes.</p><p class="lb-links"><a href="#/player/${h(P.id)}">His page</a><a href="#/game/${h(N.game)}">The game</a></p>`;
    labSave("whatif", { ...S, m: +S.m === N.proj.min ? "" : S.m, v: S.v === "100" ? "" : S.v, st: st === "pts" ? "" : st });
    if (S.b) duel(p1);
  }
  async function duel(pa) {
    const b = all.find(p => p.id === S.b), j = await get(`player/${S.b}.json`), nb = j.next || {}; if (!b || !nb.proj || !$("wh")) return;
    const pb = labPmf(S.st, nb.proj[S.st], nb.disp || { [S.st]: 1.5 }, pa.length); let win = 0, tie = 0, cb = 0; for (let i = 0; i < pa.length; i++) { win += pa[i] * cb; tie += pa[i] * pb[i]; cb += pb[i]; } const lose = Math.max(0, 1 - win - tie), pc = v => Math.round(v * 100);
    $("wh").innerHTML = `<div class="lb-split" role="img" aria-label="${h(P.name)} ${pc(win)}%, level ${pc(tie)}%, ${h(b.name)} ${pc(lose)}%"><i data-s="width:${win * 100}%"></i><i class="t" data-s="width:${tie * 100}%"></i><i class="b" data-s="width:${lose * 100}%"></i></div><p class="lb-key"><span><i class="k-a"></i>${h(P.name)} ${pc(win)}%</span><span><i class="k-z"></i>Level ${pc(tie)}%</span><span><i class="k-b"></i>${h(b.name)} ${pc(lose)}%</span></p><p class="tsub mt8">Next game for each, treated as unrelated.</p>`;
  }
  labTipOn(el);
  el.addEventListener("click", e => { const g = e.target.closest("[data-k]"), b = e.target.closest("[data-st],[data-reset]"); if (g && g.tagName === "g") { S.k = g.dataset.k === "0" ? "1" : g.dataset.k; const r = el.querySelector('[data-in="k"]'); r.value = S.k; r.closest("label").querySelector("output").textContent = S.k; return draw(); } if (!b) return;
    if (b.dataset.st) { S.st = b.dataset.st; S.k = ""; frame(); } else { S.m = String(N.proj.min); S.v = "100"; for (const [i, v] of [["m", S.m], ["v", "100"]]) { const r = el.querySelector(`[data-in="${i}"]`); r.value = v; r.closest("label").querySelector("output").textContent = i === "m" ? fx(v) : v + "%"; } } draw(); });
  labBind(el, S, async id => {
    if (id === "p") { S.m = ""; S.k = ""; if (S.b === S.p) S.b = ""; await load(); frame(); }
    if (id === "st") { S.k = ""; frame(); const b = el.querySelector('[data-seg="st"] [aria-pressed="true"]'); if (b) b.focus({ preventScroll: true }); }
    if (id === "b" && !S.b) $("wh").innerHTML = "";
    draw();
  }, { m: v => fx(v), v: v => v + "%", k: v => v });
  await load(); frame(); await draw(); labOnResize(el, draw);
}
