/* The Lab, league tools: season simulator, matchup machine, team map, lineups, defence map, schedule, injuries.
   Loaded by js/lab.js. The simulator repeats the method of model/extras.py playoff_odds in the browser. */
"use strict";
const TT = {
  net: ["Net rating", "Net", "Points per 100 possessions, for minus against", 1], ortg: ["Attack", "Attack", "Points scored per 100 possessions", 1], drtg: ["Defence", "Defence", "Points allowed per 100 possessions", -1], pace: ["Pace", "Pace", "Possessions per 48 minutes", 2],
  efg: ["Shooting (eFG%)", "eFG%", "Field-goal percentage with threes worth half a make more", 1], tov: ["Turnovers", "TO%", "Turnovers per 100 possessions", -1], orb: ["Offensive rebounds", "Reb%", "Share of own misses rebounded", 1], ftr: ["Free throws made per 100 shots", "FT rate", "Free throws made per 100 shots", 1],
  tpar: ["Shots from three", "3P rate", "Share of shots that are threes", 2], tpp: ["Three-point %", "3P%", "Three-point percentage", 1], ast: ["Assisted baskets", "Ast%", "Share of baskets that were assisted", 2],
  d_efg: ["Shooting allowed (eFG%)", "Opp eFG%", "What opponents shoot", -1], d_tov: ["Turnovers forced", "Opp TO%", "Opponent turnovers per 100 possessions", 1], d_orb: ["Offensive rebounds allowed", "Opp reb%", "Share of their own misses opponents rebound", -1], d_ftr: ["Free throws allowed", "Opp FT", "Opponent free throws made per 100 shots", -1], d_tpar: ["Threes allowed", "Opp 3P rate", "Share of opponent shots that are threes", 2], d_tpp: ["Three-point % allowed", "Opp 3P%", "Mostly luck over short spells", -1],
};
const labTeam = (ab, name) => `<span class="lb-n">${disc(ab, "xs")}<a href="#/team/${h(ab)}">${h(name ? T(ab).name : T(ab).short)}</a></span>`;
const labRec = (core, upto) => { const w = {}; Object.keys(TEAMS).forEach(t => { w[t] = [0, 0]; }); core.games.forEach(g => { if (!g[7] || (upto && g[1] > upto)) return; w[g[4] > g[5] ? g[2] : g[3]][0]++; w[g[4] > g[5] ? g[3] : g[2]][1]++; }); return w; };

/* ================================================================ season simulator */
const SIM_N = 4000;
function mulberry(a) { return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
const NORM = (() => { let a = null; return () => { if (a) return a; const r = mulberry(7), n = 1 << 16; a = new Float32Array(n); for (let i = 0; i < n; i += 2) { const u = Math.sqrt(-2 * Math.log(1 - r())), v = 6.2831853 * r(); a[i] = u * Math.cos(v); a[i + 1] = u * Math.sin(v); } return a; }; })();
/* adj: {team: points added to its rating}; lock: {game id: winner}. Returns per-team counts and, per game, how the playoffs move with the result */
function simSeason(core, adj, lock, watch) {
  const ids = Object.keys(core.rating), n = ids.length, ix = Object.fromEntries(ids.map((t, i) => [t, i])), Z = NORM(), R = mulberry(2027), rec = labRec(core);
  const base = ids.map(t => core.rating[t][0] + (adj[t] || 0)), w0 = ids.map(t => rec[t][0]), G = core.rest, m = G.length, hi = new Int16Array(m), ai = new Int16Array(m), lk = new Int8Array(m), wt = new Int16Array(m).fill(-1);
  G.forEach((g, i) => { hi[i] = ix[g[2]]; ai[i] = ix[g[3]]; lk[i] = lock[g[0]] === g[2] ? 1 : lock[g[0]] === g[3] ? -1 : 0; }); watch.forEach((id, j) => { const i = G.findIndex(g => g[0] === id); if (i >= 0) wt[i] = j; });
  const conf = ["East", "West"].map(c => ids.map((t, i) => i).filter(i => T(ids[i]).conf === c)), res = ids.map(() => ({ w: 0, top6: 0, po: 0, s1: 0, title: 0, final: 0, pick1: 0, top5: 0, lot: 0, seed: new Uint32Array(16), hist: new Uint32Array(83) }));
  const W = watch.map(id => G.findIndex(g => g[0] === id)), sw = watch.map(() => new Float64Array(6));  // home wins, home in | home won, home in | lost, away in | home won, away in | lost
  const s = new Float64Array(n), w = new Float64Array(n), key = new Float64Array(n), hw = new Uint8Array(watch.length), inn = new Uint8Array(n);
  let z = 0; const nz = () => { z = (z + 1) & 65535; return Z[z]; }, beat = (a, b, home) => s[a] - s[b] + home + core.sd * nz() > 0;
  const series = (a, b) => { let x = 0, y = 0; for (let g = 0; x < 4 && y < 4; g++) beat(a, b, (g === 0 || g === 1 || g === 4 || g === 6) ? core.home : -core.home) ? x++ : y++; return x === 4 ? a : b; };
  for (let k = 0; k < SIM_N; k++) {
    z = (R() * 65536) | 0;
    for (let i = 0; i < n; i++) { s[i] = base[i] + core.drift * nz(); w[i] = w0[i]; }
    z = (R() * 65536) | 0;
    for (let i = 0; i < m; i++) { const h1 = lk[i] ? lk[i] > 0 : beat(hi[i], ai[i], core.home); w[h1 ? hi[i] : ai[i]]++; if (wt[i] >= 0) hw[wt[i]] = h1; }
    for (let i = 0; i < n; i++) { key[i] = w[i] + R() * 1e-3; inn[i] = 0; res[i].w += w[i]; res[i].hist[w[i]]++; }
    const champs = [], balls = new Float64Array(n), out = [];
    for (const c of conf) {
      const o = [...c].sort((a, b) => key[b] - key[a]); o.forEach((i, q) => { res[i].seed[q + 1]++; if (q < 6) res[i].top6++; }); res[o[0]].s1++;
      const [a, b, c9, d] = o.slice(6, 10), w78 = beat(a, b, core.home) ? a : b, l78 = w78 === a ? b : a, w910 = beat(c9, d, core.home) ? c9 : d, w8 = beat(l78, w910, core.home) ? l78 : w910;
      const f = [...o.slice(0, 6), w78, w8]; f.forEach(i => { inn[i] = 1; res[i].po++; });
      balls[l78] = 1; balls[c9] = 2; balls[d] = 2; o.slice(10).forEach(i => out.push(i));
      const rk = i => f.indexOf(i), sr = (x, y) => rk(x) < rk(y) ? series(x, y) : series(y, x), q1 = sr(sr(f[0], f[7]), sr(f[3], f[4])), q2 = sr(sr(f[1], f[6]), sr(f[2], f[5])), ch = sr(q1, q2); champs.push(ch); res[ch].final++;
    }
    res[key[champs[0]] >= key[champs[1]] ? series(champs[0], champs[1]) : series(champs[1], champs[0])].title++;
    /* 2027 lottery: 16 teams, 37 balls. Bottom three 2 each, the next seven 3, seeds 9 and 10 two, the 7-8 losers one */
    out.sort((a, b) => key[a] - key[b]).forEach((i, q) => { balls[i] = q < 3 ? 2 : 3; });
    let left = 37; for (let p = 0; p < 5; p++) { let u = R() * left, j = 0; for (; j < n; j++) { if (!balls[j]) continue; u -= balls[j]; if (u <= 0) break; } j = Math.min(j, n - 1); if (!balls[j]) j = balls.findIndex(x => x > 0); if (!p) res[j].pick1++; res[j].top5++; left -= balls[j]; balls[j] = 0; }
    watch.forEach((_, j) => { const q = sw[j], a = hi[W[j]], b = ai[W[j]]; if (hw[j]) { q[0]++; q[1] += inn[a]; q[3] += inn[b]; } else { q[2] += inn[a]; q[4] += inn[b]; } });
  }
  return { ids, res: Object.fromEntries(ids.map((t, i) => [t, res[i]])), swing: Object.fromEntries(watch.map((id, j) => { const q = sw[j], hN = q[0], aN = SIM_N - hN; return [id, { p: hN / SIM_N, home: hN && aN ? q[1] / hN - q[2] / aN : 0, away: hN && aN ? q[4] / aN - q[3] / hN : 0 }]; })) };
}
async function labSeason(el, q) {
  const core = await get("lab/core.json"), S = Object.assign({ adj: "", lock: "", t: "", v: "po" }, q);
  const parse = s => Object.fromEntries(String(s).split(",").filter(Boolean).map(x => { const i = x.indexOf("."); return [x.slice(0, i), x.slice(i + 1)]; }));
  let adj = Object.fromEntries(Object.entries(parse(S.adj)).map(([k, v]) => [k, +v]).filter(([k, v]) => TEAMS[k] && v)), lock = parse(S.lock);
  const next = core.rest.slice().sort((a, b) => a[1] < b[1] ? -1 : 1), d0 = next.length ? next[0][1] : "", soon = next.filter(g => g[1] <= new Date(Date.parse(d0) + 7 * 864e5).toISOString().slice(0, 10)), watch = soon.map(g => g[0]);
  if (!next.length) { el.innerHTML = `<p class="empty">The regular season is over. The simulator returns with next season's schedule.</p>`; return; }
  const rec = labRec(core), base = simSeason(core, {}, {}, watch); let now = base;
  const share = (r, k) => k === "w" ? r.w / SIM_N : r[k] / SIM_N, VIEW = { po: ["Playoffs", [["w", "Wins"], ["top6", "Top 6"], ["po", "Playoffs"], ["s1", "1 seed"]]], ti: ["Title", [["w", "Wins"], ["po", "Playoffs"], ["final", "Finals"], ["title", "Title"]]], lo: ["Draft lottery", [["w", "Wins"], ["po", "Playoffs"], ["top5", "Top-5 pick"], ["pick1", "First pick"]]] };
  if (!VIEW[S.v]) S.v = "po";
  el.innerHTML = `<p class="lb-lead">Change a team or decide a game, and see the playoff odds move: the ${core.rest.length} games left, played ${SIM_N.toLocaleString("en-US")} times.</p>
<div class="lb-bar">${labSeg("v", "Odds", Object.entries(VIEW).map(([k, v]) => [k, v[0]]), S.v)}<button type="button" class="lb-b" data-reset>Clear my changes</button></div><div class="lb-conf" id="sc"></div>
<p class="tsub mt8">Rating: points per game against an average team; use − for a long injury, + for a trade or a return. Small figures show the change you made. Ties are broken at random. Title odds use the same ratings all the way, with no extra playoff adjustment. The lottery follows the NBA's new 2027 rules; traded picks and limits on repeat winners are not applied.</p>
<div id="st"></div><h2>Decide the next week</h2><p class="tsub lb-m14">Tap a winner. “At stake” is how far the result moves both teams' playoff chances, added together.</p><div class="lb-gm" id="sg"></div>`;
  const $ = id => el.querySelector("#" + id);
  function tables() {
    const cols = VIEW[S.v][1], dl = (t, k) => { const d = share(now.res[t], k) - share(base.res[t], k), v = k === "w" ? d : d * 100; return Math.abs(v) < (k === "w" ? .15 : 1.5) ? "" : `<span class="lb-dl">${sgn(v, k === "w" ? 1 : 0)}</span>`; };
    const PH = innerWidth < 700, RH = `<th scope="col" class="n"><span>Rating</span></th>`, RC = (t, a) => `<td class="n"><span class="lb-adj"><button type="button" data-a="${t},-1" aria-label="${h(T(t).short)} one point worse">−</button><output class="${a ? "" : "z"}" aria-label="${h(T(t).short)} rating">${sgn(core.rating[t][0] + a)}</output><button type="button" data-a="${t},1" aria-label="${h(T(t).short)} one point better">+</button></span></td>`;
    $("sc").innerHTML = ["East", "West"].map(c => { const ts = now.ids.filter(t => T(t).conf === c).sort((a, b) => now.res[b].w - now.res[a].w);
      return `<div class="lb-tw full" tabindex="0" role="region" aria-label="${c}ern Conference odds"><table class="dt lb-t"><thead><tr><th scope="col"><button type="button" tabindex="-1">${c}</button></th>${PH ? "" : RH}${cols.map(([, l]) => `<th scope="col" class="n"><span>${l}</span></th>`).join("")}${PH ? RH : ""}</tr></thead><tbody>${ts.map(t => { const a = adj[t] || 0;
        return `<tr${t === S.t ? ' class="mk"' : ""}><th scope="row"><span class="lb-n">${disc(t, "xs")}<button type="button" class="lb-tn" data-t="${t}" aria-label="${h(T(t).name)}: details">${h(T(t).short)}</button><span class="tsub">${rec[t].join("–")}</span></span></th>${PH ? "" : RC(t, a)}${cols.map(([k]) => { const v = share(now.res[t], k); return k === "w" ? `<td class="n">${fx(v)}${dl(t, k)}</td>` : `<td class="n lb-cell" data-s="--w:${Math.round(v * 100)}%"><span>${v > 0 && v < .01 ? "<1%" : v > .99 && v < 1 ? ">99%" : pct(v)}${dl(t, k)}</span></td>`; }).join("")}${PH ? RC(t, a) : ""}</tr>`; }).join("")}</tbody></table></div>`; }).join("");
  }
  function one() {
    if (!S.t || !now.res[S.t]) { $("st").innerHTML = ""; return; }
    const r = now.res[S.t], b0 = base.res[S.t], hs = [...r.hist], lo = Math.max(0, hs.findIndex(v => v > SIM_N * .002) - 1), hi = 83 - [...hs].reverse().findIndex(v => v > SIM_N * .002), wd = Math.max(300, ($("st").clientWidth - 40) / (innerWidth > 1000 ? 2 : 1)), HH = 190;
    const bars = (vals, labs, cls, unit) => { const mx = Math.max(...vals) || 1, bw = wd / vals.length, sk = Math.ceil(24 / bw); return `<svg class="lb-dist" viewBox="0 0 ${wd} ${HH}" role="img" aria-label="${unit}">${vals.map((v, i) => `<g data-tip="${labs[i]} ${unit}|${(100 * v / SIM_N).toFixed(1)}% of seasons"><rect x="${(i * bw).toFixed(1)}" y="0" width="${bw.toFixed(1)}" height="${HH - 20}" class="hit"/><rect x="${(i * bw + 1).toFixed(1)}" y="${(HH - 22 - (HH - 40) * v / mx).toFixed(1)}" width="${Math.max(1, Math.min(24, bw - 2)).toFixed(1)}" height="${((HH - 40) * v / mx).toFixed(1)}" class="${cls(i)}"/></g>${i % sk ? "" : `<text x="${(i * bw + Math.min(26, bw) / 2).toFixed(1)}" y="${HH - 5}" text-anchor="middle">${labs[i]}</text>`}`).join("")}</svg>`; };
    const mid = Math.round(r.w / SIM_N);
    $("st").innerHTML = `<h2>${h(T(S.t).name)}</h2><div class="lb-conf"><div><p class="tsub lb-m6">Final wins: ${mid} on average${Math.abs(r.w - b0.w) / SIM_N > .15 ? `, ${fx(b0.w / SIM_N)} before your changes` : ""}</p>${bars(hs.slice(lo, hi), hs.slice(lo, hi).map((_, i) => lo + i), i => lo + i === mid ? "a" : "", "wins")}</div><div><p class="tsub lb-m6">Finish in the ${h(T(S.t).conf)}: 1 to 6 go straight to the playoffs, 7 to 10 to the play-in</p>${bars([...r.seed].slice(1), Array.from({ length: 15 }, (_, i) => i + 1), i => i < 6 ? "a" : i < 10 ? "b" : "", "seed")}</div></div>`;
  }
  function week() {
    const by = {}; soon.forEach(g => (by[g[1]] = by[g[1]] || []).push(g)); const st = g => { const s = now.swing[g[0]]; return s ? Math.max(0, s.home) + Math.max(0, s.away) : 0; };
    $("sg").innerHTML = soon.slice().sort((a, b) => a[1] < b[1] ? -1 : a[1] > b[1] ? 1 : st(b) - st(a)).map(g => { const p = NCDF((core.rating[g[2]][0] + (adj[g[2]] || 0) - core.rating[g[3]][0] - (adj[g[3]] || 0) + core.home) / core.sd), l = lock[g[0]], b = (t, v) => `<button type="button" data-g="${h(g[0])}" data-w="${t}" aria-pressed="${l === t}">${disc(t, "xs")}${h(T(t).short)}<em>${l ? (l === t ? "wins" : "") : pct(v)}</em></button>`;
      return `<div><p><span>${h(day(g[1]))}</span><span>${l ? "decided by you" : `at stake ${(st(g) * 100).toFixed(0)} pts`}</span></p><div class="pk">${b(g[3], 1 - p)}${b(g[2], p)}</div></div>`; }).join(""); foldList($("sg"), ":scope > div", 6, "games");
  }
  const run = () => { now = Object.keys(adj).length || Object.keys(lock).length ? simSeason(core, adj, lock, watch) : base; S.adj = Object.entries(adj).map(([k, v]) => `${k}.${v}`).join(","); S.lock = Object.entries(lock).map(([k, v]) => `${k}.${v}`).join(","); draw(); };
  const draw = () => { tables(); one(); week(); labSave("season", { ...S, v: S.v === "po" ? "" : S.v }); };
  labTipOn(el);
  el.addEventListener("click", e => { const b = e.target.closest("button"); if (!b) return; const sel = b.dataset.a ? `[data-a="${b.dataset.a}"]` : b.dataset.t ? `[data-t="${b.dataset.t}"]` : b.dataset.g ? `[data-g="${b.dataset.g}"][data-w="${b.dataset.w}"]` : "";
    if (b.dataset.a) { const [t, d] = b.dataset.a.split(","), v = Math.max(-15, Math.min(15, (adj[t] || 0) + +d)); if (v) adj[t] = v; else delete adj[t]; run(); }
    else if (b.dataset.t) { S.t = S.t === b.dataset.t ? "" : b.dataset.t; draw(); if (S.t) $("st").scrollIntoView({ block: "nearest", behavior: REDUCED ? "auto" : "smooth" }); }
    else if (b.dataset.g) { if (lock[b.dataset.g] === b.dataset.w) delete lock[b.dataset.g]; else lock[b.dataset.g] = b.dataset.w; run(); }
    else if (b.dataset.reset != null) { adj = {}; lock = {}; run(); } if (sel) { const n = el.querySelector(sel); if (n) n.focus({ preventScroll: true }); } });
  labBind(el, S, () => { tables(); labSave("season", { ...S, v: S.v === "po" ? "" : S.v }); });
  run();
}

/* ================================================================ matchup machine */
async function labMatchup(el, q) {
  const core = await get("lab/core.json"), ids = Object.keys(core.rating), top = ids.slice().sort((a, b) => core.rating[b][0] - core.rating[a][0]), S = Object.assign({ a: top[0], b: top[1], at: "a" }, q);
  if (!TEAMS[S.a]) S.a = top[0]; if (!TEAMS[S.b] || S.b === S.a) S.b = top.find(t => t !== S.a);
  const lg = mean(core.games.map(g => (g[4] + g[5]) / 2)), rk = k => { const inv = TT[k][3] === -1, s = ids.slice().sort((a, b) => (core.teams[b].all[k] - core.teams[a].all[k]) * (inv ? -1 : 1)); return t => s.indexOf(t) + 1; };
  const opt = Object.values(TEAMS).sort((a, b) => a.name.localeCompare(b.name)).map(t => [t.abbr, t.name]);
  el.innerHTML = `<p class="lb-lead">Our win chance for any two teams on any court. Season ratings only: no injuries, rest or travel.</p><div class="lb-bar">${labSel("a", "First team", opt, S.a)}${labSel("b", "Second team", opt, S.b)}<span id="mc"></span><button type="button" class="lb-b" data-swap>Swap</button></div><div id="mo"></div>`;
  const $ = id => el.querySelector("#" + id);
  function draw() {
    const { a, b } = S, R = core.rating, e = S.at === "a" ? core.home : S.at === "b" ? -core.home : 0, m = R[a][0] - R[b][0] + e, p = NCDF(m / core.sd), p1 = NCDF((R[a][0] - R[b][0] + core.home) / core.sd), p2 = NCDF((R[a][0] - R[b][0] - core.home) / core.sd);
    $("mc").innerHTML = `<label class="lb-f"><span>Court</span><select data-in="at">${[["a", `${T(a).short} at home`], ["n", "Neutral"], ["b", `${T(b).short} at home`]].map(([k, l]) => `<option value="${k}"${k === S.at ? " selected" : ""}>${h(l)}</option>`).join("")}</select></label>`;
    /* seven games, 2-2-1-1-1, first team with home court when it is "at home" */
    const homeA = S.at !== "b", seq = [1, 1, 0, 0, 1, 0, 1].map(x => S.at === "n" ? null : (x === 1) === homeA), pg = seq.map(x => x == null ? NCDF((R[a][0] - R[b][0]) / core.sd) : x ? p1 : p2), dp = { "0,0": 1 }, fin = {};
    for (let g = 0; g < 7; g++) for (const [k, v] of Object.entries(dp)) { const [x, y] = k.split(",").map(Number); if (x + y !== g || x === 4 || y === 4) continue; for (const [nx, ny, pr] of [[x + 1, y, pg[g]], [x, y + 1, 1 - pg[g]]]) { const t = `${nx},${ny}`; if (nx === 4 || ny === 4) fin[t] = (fin[t] || 0) + v * pr; else dp[t] = (dp[t] || 0) + v * pr; } }
    const win7 = [0, 1, 2, 3].reduce((s, y) => s + (fin[`4,${y}`] || 0), 0), tot = [R[a][1] - R[b][2] + lg + e / 2, R[b][1] - R[a][2] + lg - e / 2], W0 = Math.max(300, $("mo").clientWidth), H = 180, X = v => (v + 45) / 90 * W0, Y = v => (H - 26) * (1 - Math.exp(-v * v / 2) * .94), pt = [];
    for (let i = -45; i <= 45; i += 1.5) pt.push([i, X(i), Y((i - m) / core.sd)]);
    const area = f => { const s = pt.filter(q => f(q[0])); return s.length ? `M${s[0][1]},${H - 26}${s.map(q => `L${q[1].toFixed(1)},${q[2].toFixed(1)}`).join("")}L${s[s.length - 1][1]},${H - 26}Z` : ""; };
    const met = core.games.filter(g => (g[2] === a && g[3] === b) || (g[2] === b && g[3] === a)), to = core.rest.filter(g => (g[2] === a && g[3] === b) || (g[2] === b && g[3] === a));
    const F = [["ortg", "drtg", "Points per 100 possessions"], ["efg", "d_efg", "Shooting (eFG%)"], ["tov", "d_tov", "Turnovers"], ["orb", "d_orb", "Offensive rebounds"], ["ftr", "d_ftr", "Free throws"]], side = (o, d) => `<table class="lb-stats"><thead><tr><th scope="col">${h(T(o).short)} attack against ${h(T(d).short)} defence</th><th scope="col">Makes</th><th scope="col">Allows</th></tr></thead><tbody>${F.map(([x, y, l]) => `<tr><td>${l}</td><td>${fx(core.teams[o].all[x])} <span class="tsub">#${rk(x)(o)}</span></td><td>${fx(core.teams[d].all[y])} <span class="tsub">#${rk(y)(d)}</span></td></tr>`).join("")}</tbody></table>`;
    $("mo").innerHTML = `<div class="lb-hero">${disc(p >= .5 ? a : b, "lg")}<b>${pct(Math.max(p, 1 - p))}</b><span>${h(T(p >= .5 ? a : b).name)} win${Math.abs(m) >= .5 ? `, by ${fx(Math.abs(m))} on average` : ", a coin flip"}. Typical score ${Math.round(tot[p >= .5 ? 0 : 1])}–${Math.round(tot[p >= .5 ? 1 : 0])}.</span></div>
<svg class="lb-dist" viewBox="0 0 ${W0} ${H}" width="${W0}" height="${H}" role="img" aria-label="Spread of possible margins. ${h(T(a).short)} win ${pct(p)}, ${h(T(b).short)} win ${pct(1 - p)}."><path d="${area(v => v <= 0)}" class="pb"/><path d="${area(v => v >= 0)}" class="pa"/><line class="ax" x1="0" x2="${W0}" y1="${H - 26}" y2="${H - 26}"/>${[-30, -20, -10, 0, 10, 20, 30].map(v => `<text x="${X(v)}" y="${H - 8}" text-anchor="middle">${v ? (v > 0 ? `${T(a).abbr} by ${v}` : W0 < 600 && v !== -20 ? "" : `${T(b).abbr} by ${-v}`) : "level"}</text>`).filter((s, i) => W0 >= 600 || [1, 3, 5].includes(i)).join("")}</svg>
<div class="lb-big"><div><b>${pct(p)}</b>${h(T(a).short)}, one game</div><div><b>${pct(1 - p)}</b>${h(T(b).short)}, one game</div><div><b>${pct(win7)}</b>${h(T(a).short)}, best of seven</div><div><b>${pct(1 - win7)}</b>${h(T(b).short)}, best of seven</div></div>
<div class="lb-conf"><div>${side(a, b)}</div><div>${side(b, a)}</div></div><p class="tsub mt8"># is the league rank, 1 is best for that team.</p>
<h2>This season</h2>${met.length || to.length ? `<table class="lb-stats"><tbody>${met.map(g => `<tr><td><a href="#/game/${h(g[0])}">${h(day(g[1]))}</a></td><td>${h(T(g[3]).short)} ${g[5]}</td><td>${h(T(g[2]).short)} ${g[4]}</td></tr>`).join("")}${to.map(g => `<tr><td>${h(day(g[1]))}</td><td>${h(T(g[3]).short)} at ${h(T(g[2]).short)}</td><td>to play</td></tr>`).join("")}</tbody></table>` : `<p class="empty">They do not meet in the regular season.</p>`}`;
    labSave("matchup", { ...S, at: S.at === "a" ? "" : S.at });
  }
  el.addEventListener("click", e => { if (!e.target.closest("[data-swap]")) return; [S.a, S.b] = [S.b, S.a]; for (const k of ["a", "b"]) el.querySelector(`[data-in="${k}"]`).value = S[k]; draw(); });
  labBind(el, S, id => { if (S.a === S.b) { const o = id === "a" ? "b" : "a"; S[o] = top.find(t => t !== S[id]); el.querySelector(`[data-in="${o}"]`).value = S[o]; } draw(); });
  draw(); labOnResize(el, draw);
}

/* ================================================================ team map */
/* lines of equal net rating on the attack-defence map, clipped to the plotted range (same 6% margin as labScatter) */
function isoLines(D) {
  const rg = k => { const v = D.map(d => d[k]), lo = Math.min(...v), hi = Math.max(...v), p = (hi - lo || 1) * .06; return [lo - p, hi + p]; }, [x0, x1] = rg("ortg"), [y0, y1] = rg("drtg"), e = 1e-6;
  return [-15, -10, -5, 0, 5, 10, 15].map(n => { const p = [[x0, x0 - n], [x1, x1 - n], [y0 + n, y0], [y1 + n, y1]].filter(([x, y]) => x >= x0 - e && x <= x1 + e && y >= y0 - e && y <= y1 + e).sort((a, b) => a[0] - b[0]); return p.length > 1 && p[p.length - 1][0] - p[0][0] > e ? { a: p[0], b: p[p.length - 1], label: sgn(n, 0) } : null; }).filter(Boolean);
}
async function labTeams(el, q) {
  const core = await get("lab/core.json"), ids = Object.keys(core.teams), S = Object.assign({ x: "ortg", y: "drtg", w: "all", set: "net", t: "", u: "" }, q), WN = { all: "Season", l10: "Last 10", home: "Home", away: "Away" };
  if (!TT[S.x]) S.x = "ortg"; if (!TT[S.y]) S.y = "drtg"; if (!WN[S.w]) S.w = "all";
  const net0 = ids.slice().sort((a, b) => core.teams[b].all.net - core.teams[a].all.net); if (!TEAMS[S.t]) S.t = net0[0];
  const opts = [["Attack", ["ortg", "efg", "tov", "orb", "ftr", "tpar", "tpp", "ast"]], ["Defence", ["drtg", "d_efg", "d_tov", "d_orb", "d_ftr", "d_tpar", "d_tpp"]], ["Overall", ["net", "pace"]]].map(([g, k]) => [g, k.map(x => [x, TT[x][0]])]), SETS = { net: ["Overview", ["w", "net", "ortg", "drtg", "pace"]], off: ["Attack", ["ortg", "efg", "tov", "orb", "ftr", "tpar", "tpp", "ast"]], def: ["Defence", ["drtg", "d_efg", "d_tov", "d_orb", "d_ftr", "d_tpar", "d_tpp"]] };
  el.innerHTML = `<p class="lb-lead">How good each team is in attack and defence, and the four things that decide it.</p><div class="lb-bar">${labSeg("w", "Games", Object.entries(WN), S.w)}</div><div class="lb-bar">${labSel("x", "Across", opts, S.x)}${labSel("y", "Up", opts, S.y)}</div><div id="tx"></div><p class="tsub mt8" id="tn"></p>
<h2>Form over the season</h2><div class="lb-bar">${labSel("t", "Team", labTeamsOpt("Choose").slice(1), S.t)}${labSel("u", "Against", labTeamsOpt("Nobody"), S.u)}</div><div id="tl"></div><h2>All 30 teams</h2><div class="lb-bar">${labSeg("set", "Columns", Object.entries(SETS).map(([k, v]) => [k, v[0]]), S.set)}</div><div id="tt"></div>`;
  const $ = id => el.querySelector("#" + id), D = t => core.teams[t][S.w] || {}, PC = k => /^(d_)?(efg|tpar|tpp|orb)$|^ast$/.test(k) ? "%" : "", ff = k => v => v == null ? "–" : (k === "net" ? sgn(v) : fx(v)) + PC(k);
  function map() {
    const nr = S.x === "ortg" && S.y === "drtg", img = t => logoAt((isDark() && logoDark(T(t))) || T(t).logo);
    labScatter($("tx"), { pts: ids.filter(t => D(t)[S.x] != null && D(t)[S.y] != null).map(t => ({ id: t, x: D(t)[S.x], y: D(t)[S.y], label: T(t).short, name: T(t).name, img: img(t), tip: [[ff(S.x)(D(t)[S.x]), TT[S.x][0]], [ff(S.y)(D(t)[S.y]), TT[S.y][0]], [`${D(t).w}–${D(t).l}`, WN[S.w].toLowerCase()]] })), xl: TT[S.x][0], yl: TT[S.y][0], invY: TT[S.y][3] === -1, f: v => +v.toFixed(1), noNames: 1, alt: `${TT[S.y][0]} against ${TT[S.x][0]} for the 30 teams. The table below holds every value.`, pick: t => { location.hash = `#/team/${t}`; },
      iso: nr ? isoLines(ids.map(t => D(t)).filter(d => d.ortg != null)) : null });
    $("tn").textContent = `${TT[S.y][3] === -1 ? "Up is better: the scale is turned over because low is good. " : ""}${nr ? "Slanted lines join teams with the same net rating. " : ""}Dashed lines: the middle team. Garbage time included.`;
  }
  function line() {
    const run = t => { const g = core.games.filter(x => (x[2] === t || x[3] === t) && x[6]), out = []; for (let i = 9; i < g.length; i++) { const s = g.slice(i - 9, i + 1); out.push([i + 1, 100 * s.reduce((a, x) => a + (x[2] === t ? x[4] - x[5] : x[5] - x[4]), 0) / s.reduce((a, x) => a + x[6], 0), g[i][1]]); } return out; };
    const all = ids.map(t => [t, run(t)]).filter(x => x[1].length > 1), box = $("tl"); if (all.length < 2) { box.innerHTML = `<p class="empty">Needs at least 11 games per team.</p>`; return; }
    const w = Math.max(300, box.clientWidth), H = 300, L = 40, Rr = 96, v = all.flatMap(x => x[1].map(p => p[1])), lo = Math.min(...v), hi = Math.max(...v), n0 = 10, n1 = Math.max(...all.map(x => x[1][x[1].length - 1][0])), X = g => L + (g - n0) / (n1 - n0 || 1) * (w - L - Rr), Y = z => 12 + (hi - z) / (hi - lo) * (H - 46), pick = [S.t, S.u].filter(Boolean), d = s => s.map((p, i) => `${i ? "L" : "M"}${X(p[0]).toFixed(1)},${Y(p[1]).toFixed(1)}`).join("");
    const lab = pick.map(t => { const s = (all.find(x => x[0] === t) || [0, []])[1]; return s.length ? { t, x: X(s[s.length - 1][0]) + 8, y: Y(s[s.length - 1][1]) + 4 } : null; }).filter(Boolean); if (lab.length === 2 && Math.abs(lab[0].y - lab[1].y) < 15) { const u = lab[0].y <= lab[1].y ? 0 : 1; lab[u].y -= 8; lab[1 - u].y += 8; }
    box.innerHTML = `<svg class="lb-dist" viewBox="0 0 ${w} ${H}" width="${w}" height="${H}" role="img" aria-label="Net rating over ten games at a time, ${pick.map(t => T(t).name).join(" and ")} against the league">${labTicks(lo, hi, 5).map(t => `<line class="ax" x1="${L}" x2="${w - Rr}" y1="${Y(t)}" y2="${Y(t)}"/><text x="${L - 6}" y="${Y(t) + 4}" text-anchor="end">${sgn(t, 0)}</text>`).join("")}${labTicks(n0, n1, 6).map(t => `<text x="${X(t)}" y="${H - 6}" text-anchor="middle">${t === n0 ? "Game 10" : t}</text>`).join("")}${all.filter(x => !pick.includes(x[0])).map(x => `<path d="${d(x[1])}" class="oth"/>`).join("")}${pick.map((t, i) => { const s = all.find(x => x[0] === t); return s ? `<path d="${d(s[1])}" class="${i ? "on2" : "on"}"/>` : ""; }).join("")}${lab.map(l => `<text x="${l.x}" y="${l.y}" class="who">${h(T(l.t).short)}</text>`).join("")}<line id="tcx" y1="12" y2="${H - 34}" visibility="hidden" class="cur"/></svg><p class="tsub">Net rating over the last ten games, after each game. Grey: the other teams.</p>`;
    const svg = box.firstElementChild, cx = svg.querySelector("#tcx");
    svg.addEventListener("pointermove", e => { const r = svg.getBoundingClientRect(), g = Math.max(n0, Math.min(n1, Math.round(n0 + ((e.clientX - r.left) * w / r.width - L) / (w - L - Rr) * (n1 - n0)))); cx.setAttribute("x1", X(g)); cx.setAttribute("x2", X(g)); cx.setAttribute("visibility", "visible"); labTip.show(e.clientX, e.clientY, `After game ${g}`, pick.map(t => { const p = (all.find(x => x[0] === t) || [0, []])[1].find(p => p[0] === g); return [p ? sgn(p[1]) : "–", T(t).short]; })); });
    svg.addEventListener("pointerleave", () => { labTip.hide(); cx.setAttribute("visibility", "hidden"); });
  }
  const list = () => labTable($("tt"), { rows: ids.map(t => ({ id: t, name: T(t).name, ...D(t) })), label: "Team rates", sort: SETS[S.set][1].includes("net") ? "net" : SETS[S.set][1][0], dir: S.set === "def" ? 1 : -1, limit: 30, csv: `teams-${S.w}`, csvCols: [["name", "team"], ["gp", "games"], ["w", "wins"], ["l", "losses"], ...Object.keys(TT).map(k => [k, TT[k][0]])], note: "Orange is best, blue is worst.", cols: [{ k: "name", l: "Team", txt: 1, html: r => labTeam(r.id) }, ...SETS[S.set][1].map(k => k === "w" ? { k, l: "Record", html: r => `${r.w}–${r.l}`, s: r => r.w / Math.max(1, r.gp) } : { k, l: TT[k][1], t: TT[k][2], f: ff(k), heat: TT[k][3] === 2 ? 0 : TT[k][3] })] });
  const save = () => labSave("teams", { ...S, w: S.w === "all" ? "" : S.w, set: S.set === "net" ? "" : S.set });
  labBind(el, S, id => { if (["x", "y", "w"].includes(id)) map(); if (["t", "u"].includes(id)) line(); if (["set", "w"].includes(id)) list(); save(); });
  map(); line(); list(); labOnResize(el, () => { map(); line(); });
}

/* ================================================================ lineups */
async function labLineups(el, q) {
  const [lu, ps] = await Promise.all([get("lab/lineups.json"), labPlayers()]), S = Object.assign({ t: "", v: "units", m: "" }, q), nm = Object.fromEntries(ps.map(p => [p.id, p])), seen = {}; ps.forEach(p => { const k = p.team + surname(p.name); seen[k] = (seen[k] || 0) + 1; }); const N = id => { const p = nm[id]; if (!p) return "Former player"; const s = surname(p.name); return seen[p.team + s] > 1 ? `${p.name[0]}. ${s}` : s; };
  const V = { units: "Fives", pairs: "Pairs", on: "On and off" }; if (!V[S.v]) S.v = "units";
  el.innerHTML = `<p class="lb-lead">Which fives and pairs work best, in points per 100 possessions. Luck is how far the net number can be off by chance, 19 times in 20.</p><div class="lb-bar">${labSel("t", "Team", labTeamsOpt("All teams"), S.t)}${labSeg("v", "Show", Object.entries(V), S.v)}${labRange("m", "Minutes together, at least", 10, 600, 10, 100, v => v)}</div><div id="lu"></div>`;
  const $ = id => el.querySelector("#" + id), ts = () => S.t && lu.teams[S.t] ? [S.t] : Object.keys(lu.teams), rate = [{ k: "min", l: "Minutes" }, { k: "o", l: "Attack", t: "Points scored per 100 possessions", heat: 1, f: v => fx(v) }, { k: "d", l: "Defence", t: "Points allowed per 100 possessions", heat: -1, f: v => fx(v) }, { k: "n", l: "Net", heat: 1, f: v => sgn(v) }, { k: "luck", l: "Luck", t: "How far the net number can be off by chance alone, 19 times in 20", s: r => luck(r.min), f: v => "±" + Math.round(v) }];
  /* one possession is worth 1.11 points with a spread of about 1.17, a team has about 100 in 48 minutes, and net compares two teams */
  const luck = m => 1.96 * 100 * 1.17 * Math.SQRT2 / Math.sqrt(m * 100 / 48), auto = () => S.v === "units" ? (S.t ? 30 : 100) : S.v === "pairs" ? (S.t ? 60 : 200) : S.t ? 100 : 300;
  const so = {};
  function draw(id) {
    if (id === "v" || id === "t") S.m = "";
    const m = S.m === "" ? auto() : +S.m, sl = el.querySelector('[data-in="m"]'); if (S.m === "") { sl.value = m; sl.closest("label").querySelector("output").textContent = m; }
    sl.closest("label").firstElementChild.firstChild.textContent = S.v === "on" ? "Minutes on court, at least " : "Minutes together, at least ";
    if (S.v === "units") { const rows = ts().flatMap(t => lu.teams[t].units.map(u => ({ t, ids: u[0], name: u[0].map(N).join(", "), min: u[1], o: u[2], d: u[3], n: u[2] - u[3] }))).filter(r => r.min >= m);
      labTable($("lu"), { rows, label: "Five-man lineups", sort: (so[S.v] || ["n"])[0], dir: (so[S.v] || [0, -1])[1], onsort: (k, d) => { so[S.v] = [k, d]; }, limit: 40, csv: "lineups", csvCols: [["t", "team"], ["name", "players"], ["min", "minutes"], ["o", "scored"], ["d", "allowed"], ["n", "net"]], note: rows.length ? "" : `No five has played ${m} minutes together. Lower the minutes.`, cols: [{ k: "name", l: "Five players", txt: 1, html: r => `<span class="lb-n">${disc(r.t, "xs")}<span class="lb-five">${h(r.name)}</span></span>` }, ...rate] }); }
    else if (S.v === "on") { const rows = ts().flatMap(t => Object.entries(lu.teams[t].on).map(([id, v]) => ({ t, id, name: nm[id] ? nm[id].name : "Former player", min: v[0], on: v[1] - v[2], off: v[4] - v[5], n: v[1] - v[2] - v[4] + v[5], o: v[1] - v[4], d: v[2] - v[5] }))).filter(r => r.min >= m);
      labTable($("lu"), { rows, label: "On and off court", sort: (so[S.v] || ["n"])[0], dir: (so[S.v] || [0, -1])[1], onsort: (k, d) => { so[S.v] = [k, d]; }, limit: 40, csv: "on-off", csvCols: [["t", "team"], ["name", "player"], ["min", "minutes"], ["on", "net on"], ["off", "net off"], ["n", "swing"]], note: "Swing: the team's margin with him, minus without him. It also measures who he plays with and who replaces him.", cols: [{ k: "name", l: "Player", txt: 1, html: r => `<span class="lb-n">${disc(r.t, "xs")}${nm[r.id] ? `<a href="#/player/${h(r.id)}">${h(r.name)}</a>` : h(r.name)}</span>` }, { k: "min", l: "Minutes" }, { k: "on", l: "With him", f: v => sgn(v) }, { k: "off", l: "Without", f: v => sgn(v) }, { k: "n", l: "Swing", heat: 1, f: v => sgn(v) }, { k: "o", l: "Attack", t: "Change in points scored per 100", heat: 1, f: v => sgn(v) }, { k: "d", l: "Defence", t: "Change in points allowed per 100, minus is better", heat: -1, f: v => sgn(v) }] }); }
    else if (!S.t) { const rows = Object.keys(lu.teams).flatMap(t => lu.teams[t].pairs.map(p => ({ t, name: `${N(p[0])}, ${N(p[1])}`, min: p[2], o: p[3], d: p[4], n: p[3] - p[4] })));
      labTable($("lu"), { rows: rows.filter(r => r.min >= m), label: "Pairs", sort: (so[S.v] || ["n"])[0], dir: (so[S.v] || [0, -1])[1], onsort: (k, d) => { so[S.v] = [k, d]; }, limit: 40, csv: "pairs", note: "Choose a team to see its pairs as a grid.", cols: [{ k: "name", l: "Pair", txt: 1, html: r => `<span class="lb-n">${disc(r.t, "xs")}${h(r.name)}</span>` }, ...rate] }); }
    else { const L = lu.teams[S.t], mn = {}; L.pairs.forEach(p => { mn[p[0]] = (mn[p[0]] || 0) + p[2]; mn[p[1]] = (mn[p[1]] || 0) + p[2]; }); const top = Object.keys(mn).sort((a, b) => mn[b] - mn[a]).slice(0, 11), P = {}; L.pairs.forEach(p => { P[p[0] + p[1]] = P[p[1] + p[0]] = p; });
      $("lu").innerHTML = `<div class="lb-tw full" tabindex="0" role="region" aria-label="Pairs grid"><table class="lb-g"><thead><tr><td class="no"></td>${top.map(i => `<th scope="col">${h(N(i))}</th>`).join("")}</tr></thead><tbody>${top.map(a => `<tr><th scope="row">${h(N(a))}</th>${top.map(b => { const p = P[a + b]; if (a === b) return `<td class="no"></td>`; if (!p || p[2] < m) return `<td class="no">·</td>`; const n = p[3] - p[4]; return `<td data-s="${heat(.5 + n / 40)}" data-tip="${h(N(a))} and ${h(N(b))}|${sgn(n)} net per 100, luck ±${Math.round(luck(p[2]))}|${Math.round(p[2])} minutes together|${fx(p[3])} scored, ${fx(p[4])} allowed">${sgn(n, 0)}</td>`; }).join("")}</tr>`).join("")}</tbody></table></div><p class="tsub mt8">Net points per 100 possessions with both on court. Orange: the team wins those minutes. A dot: under ${Math.max(m, lu.min_pair)} minutes together.</p>`; }
    labSave("lineups", { ...S, v: S.v === "units" ? "" : S.v });
  }
  labTipOn(el); labBind(el, S, draw, { m: v => v }); draw();
}

/* ================================================================ defence map */
async function labDefence(el, q) {
  const [dvp, sch] = await Promise.all([get("dvp.json"), get("schedule.json")]), ST = { pts: "Points", reb: "Rebounds", ast: "Assists", tpm: "Threes" }, PO = { G: "Guards", F: "Forwards", C: "Centres" }, S = Object.assign({ v: "pos", st: "pts", p: "G", o: "", w: "d" }, q), ids = Object.keys(dvp.teams), W = { d: "Allows", a: "Makes", s: "Share of its total" };
  if (!dvp.attack || !W[S.w]) S.w = "d";
  const d0 = ((sch.upcoming || [])[0] || {}).day, opp = {}; (sch.upcoming || []).filter(g => g.day === d0).forEach(g => { opp[g.home] = g.away; opp[g.away] = g.home; });
  el.innerHTML = `<p class="lb-lead">What each team allows, or makes, at every position, last ${h(dvp.n)} games: orange the most, blue the least. So few games hold a lot of luck. Positions as ESPN lists them.</p><div class="lb-bar">${dvp.attack ? labSeg("w", "Show", Object.entries(W), S.w) : ""}${labSeg("v", "Compare", [["pos", "One stat, all positions"], ["st", "One position, all stats"]], S.v)}<span id="dc"></span><label class="lb-f lb-ck"><input type="checkbox" data-in="o"${S.o ? " checked" : ""}><span>Playing next only</span></label></div><div id="dg"></div>`;
  const $ = id => el.querySelector("#" + id);
  const ctl = () => { $("dc").innerHTML = S.v === "pos" ? labSeg("st", "Stat", Object.entries(ST), S.st) : labSeg("p", "Position", Object.entries(PO), S.p); };
  function draw() {
    const cols = S.v === "pos" ? Object.keys(PO).map(p => [p, S.st, PO[p]]) : Object.keys(ST).map(s => [S.p, s, ST[s]]), src = S.w === "d" ? dvp.teams : dvp.attack, ix = S.w === "s" ? 2 : 0, u = ix ? "%" : "", val = (t, [p, s]) => (((src[t] || {})[p] || {})[s] || [])[ix], av = cols.map(c => mean(ids.map(t => val(t, c)).filter(v => v != null)));
    const rows = ids.filter(t => !S.o || opp[t]).map(t => ({ id: t, name: T(t).name, opp: opp[t] || "", ...Object.fromEntries(cols.map((c, i) => ["c" + i, val(t, c)])), sum: cols.reduce((a, c, i) => a + (val(t, c) - av[i]) / (av[i] || 1), 0) }));
    labTable($("dg"), { rows, label: `${W[S.w]}, by position`, sort: "c0", limit: 30, csv: S.w === "d" ? "defence" : "attack", cols: [{ k: "name", l: "Team", txt: 1, html: r => labTeam(r.id) }, ...cols.map((c, i) => ({ k: "c" + i, l: c[2], heat: 1, html: r => r["c" + i] == null ? "–" : `${fx(r["c" + i], ix ? 0 : 1)}${u} <span class="tsub">${sgn(r["c" + i] - av[i], ix ? 0 : 1)}</span>` })), { k: "opp", l: `Next, ${day(d0)}`, txt: 1, html: r => r.opp ? labTeam(r.opp) : `<span class="tsub">–</span>` }], note: "Small figures: against the league average." });
    labSave("defence", { ...S, v: S.v === "pos" ? "" : S.v, w: S.w === "d" ? "" : S.w });
  }
  labBind(el, S, id => { if (id === "v") ctl(); draw(); }); ctl(); draw();
}

/* ================================================================ schedule */
async function labSchedule(el, q) {
  const core = await get("lab/core.json"), S = Object.assign({ s: "gp" }, q), rest = core.rest, d0 = rest.map(g => g[1]).sort()[0]; if (!d0) { el.innerHTML = `<p class="empty">No games left to play.</p>`; return; }
  const plus = (d, n) => new Date(Date.parse(d + "T12:00Z") + n * 864e5).toISOString().slice(0, 10), days = Array.from({ length: 14 }, (_, i) => plus(d0, i)), R = core.rating, last = {}; core.games.forEach(g => { last[g[2]] = last[g[3]] = g[1]; });
  const rows = Object.keys(R).map(t => { const g = rest.filter(x => x[2] === t || x[3] === t).sort((a, b) => a[1] < b[1] ? -1 : 1), on = new Set(g.map(x => x[1]).concat(last[t])), hard = xs => xs.length ? mean(xs.map(x => (x[2] === t ? R[x[3]][0] - core.home : R[x[2]][0] + core.home))) : null, w = g.filter(x => x[1] <= days[13]), p = x => { const m = R[x[2]][0] - R[x[3]][0] + core.home, q1 = NCDF(m / core.sd); return x[2] === t ? q1 : 1 - q1; };
    return { t, name: T(t).name, by: Object.fromEntries(w.map(x => [x[1], { o: x[2] === t ? x[3] : x[2], home: x[2] === t, p: p(x), b2b: on.has(plus(x[1], -1)), id: x[0] }])), gp: w.length, b2b: w.filter(x => on.has(plus(x[1], -1))).length, home: w.filter(x => x[2] === t).length, hard: hard(w), all: hard(g), left: g.length, b2bAll: g.filter(x => on.has(plus(x[1], -1))).length }; });
  const SRT = { gp: ["Most games", (a, b) => b.gp - a.gp || b.hard - a.hard], hard: ["Hardest two weeks", (a, b) => b.hard - a.hard], all: ["Hardest rest of season", (a, b) => b.all - a.all], b2b: ["Most back-to-backs", (a, b) => b.b2b - a.b2b], name: ["A to Z", (a, b) => a.name.localeCompare(b.name)] }; if (!SRT[S.s]) S.s = "gp";
  el.innerHTML = `<p class="lb-lead">Every team's next two weeks: orange a likely win, blue an unlikely one, outlined on the second night of a back-to-back.</p><div class="lb-bar">${labSeg("s", "Order", Object.entries(SRT).map(([k, v]) => [k, v[0]]), S.s)}</div><div id="sch"></div>`;
  const draw = () => { const mx = pctRank(rows.map(r => r.hard)), ma = pctRank(rows.map(r => r.all));
    el.querySelector("#sch").innerHTML = `<div class="lb-tw full" tabindex="0" role="region" aria-label="Next 14 days by team"><table class="lb-g"><thead><tr><th scope="col" class="tl">Team</th>${days.map(d => { const x = new Date(d + "T12:00Z"); return `<th scope="col">${x.toLocaleDateString("en-GB", { weekday: "short", timeZone: "UTC" })}<br>${x.getUTCDate()}</th>`; }).join("")}<th scope="col">Games</th><th scope="col">Home</th><th scope="col">B2B</th><th scope="col">Next two<br>weeks</th><th scope="col">Rest of<br>season</th></tr></thead><tbody>${[...rows].sort(SRT[S.s][1]).map(r => `<tr><th scope="row">${labTeam(r.t)}</th>${days.map(d => { const g = r.by[d]; return g ? `<td class="${g.b2b ? "b2b" : ""}" data-s="${heat(g.p)}" data-tip="${h(T(r.t).short)} ${g.home ? "vs" : "at"} ${h(T(g.o).name)}|${pct(g.p)} to win${g.b2b ? "|2nd night in a row" : ""}">${g.home ? "" : "at "}${h(lab3(g.o))}</td>` : `<td class="no"></td>`; }).join("")}<td>${r.gp}</td><td>${r.home}</td><td>${r.b2b}</td><td data-s="${heat(mx(r.hard))}">${sgn(r.hard)}</td><td data-s="${heat(ma(r.all))}">${sgn(r.all)}</td></tr>`).join("")}</tbody></table></div><p class="tsub mt8">B2B: second nights of back-to-backs. Last two columns: average rating of the teams faced, home court counted. Plus is harder; orange marks the hardest.</p>`; labSave("schedule", { s: S.s === "gp" ? "" : S.s }); };
  labTipOn(el); labBind(el, S, draw); draw();
}

/* ================================================================ injuries */
async function labInjuries(el, q) {
  const [inj, core] = await Promise.all([get("lab/injuries.json"), get("lab/core.json")]), S = Object.assign({ v: "", s: "min" }, q), rows = labRows(inj), next = {}; core.rest.slice().sort((a, b) => a[1] < b[1] ? -1 : 1).forEach(g => { for (const [t, o] of [[g[2], g[3]], [g[3], g[2]]]) if (!next[t]) next[t] = [g[1], o, t === g[2], g[0]]; });
  el.innerHTML = `<p class="lb-lead">Who is out or in doubt on every team${inj.as_of ? `, checked ${h(ago(inj.as_of))}` : ""}. The teams missing the most minutes come first.</p><div class="lb-bar">${labSeg("v", "Show", [["", "Everyone"], ["out", "Out"], ["q", "In doubt"]], S.v)}${labSeg("s", "Order", [["min", "Minutes missing"], ["az", "A to Z"]], S.s)}</div><div class="lb-inj" id="ij"></div>`;
  const isOut = x => /^out/i.test(x.status || ""), back = x => { if (!x.returns) return ""; const d = Math.round((Date.parse(x.returns) - Date.now()) / 864e5); return d > 120 ? "long-term" : d <= 1 ? "return date has come" : `expected ${day(x.returns)}`; };
  const draw = () => { const by = {}; rows.filter(x => !S.v || (S.v === "out") === isOut(x)).forEach(x => (by[x.team] = by[x.team] || []).push(x)); const lost = t => by[t].filter(isOut).reduce((a, x) => a + (x.min || 0), 0);
    el.querySelector("#ij").innerHTML = Object.keys(by).sort((a, b) => S.s === "az" ? T(a).name.localeCompare(T(b).name) : lost(b) - lost(a)).map(t => `<section><h2>${labTeam(t, 1)}<span>${lost(t) ? `${Math.round(lost(t))} min out` : ""}</span></h2><ul>${by[t].map(x => `<li><a href="#/player/${h(x.id)}">${h(x.name)}</a><span class="s ${isOut(x) ? "o" : ""}">${h(x.status || "Listed")}</span><small>${[x.detail && h(x.detail), x.min != null && `${fx(x.min)} min, ${fx(x.pts)} pts a game`, back(x)].filter(Boolean).join(" · ")}</small></li>`).join("")}</ul>${next[t] ? `<p class="tsub mt8">Next: <a href="#/game/${h(next[t][3])}">${h(day(next[t][0]))} ${next[t][2] ? "vs" : "at"} ${h(T(next[t][1]).short)}</a></p>` : ""}</section>`).join("") || `<p class="empty">Nobody fits.</p>`; foldList(el.querySelector("#ij"), "section", 8, "teams"); labSave("injuries", { v: S.v, s: S.s === "min" ? "" : S.s }); };
  labBind(el, S, draw); draw();
}
