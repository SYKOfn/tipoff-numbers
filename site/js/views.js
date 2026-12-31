/* Pages other than Tonight (games, game, standings, teams, team, accuracy, about), loaded on first visit to one of them. */
// How sure a record is, in words: t statistic over games (+ = ours ahead); 2 or more either way is the usual bar.
function sureTxt(t, need, unit) {
  if (Math.abs(t) >= 2) return `${t > 0 ? "we are ahead" : "the market is ahead"}, and it is not luck (t ${fx(t, 1)})`;
  return `too close to call yet (t ${fx(t, 1)}${need > 2000 ? "; the gap is too small to prove either way" : need ? `; about ${need.toLocaleString("en-GB")} more ${unit} to know at this gap` : ""})`;
}
function gameCard(c) {
const done = c.home_pts != null, ph = c.win_home, pa = 1 - ph;
const ln = Math.abs(c.margin) < 1 ? "Even" : `${T(c.margin >= 0 ? c.home : c.away).abbr} by ${fx(Math.abs(c.margin), 0)}`;
const right = (side, p) => done ? `<span class="p num ${(side === "home") === (c.home_pts > c.away_pts) ? "" : "sub"}">${side === "home" ? c.home_pts : c.away_pts}</span>` : `<span class="p num">${pct(p)}${side === "home" ? seen("g" + c.id, "win", ph) : ""}</span>`;
const top = done ? `<span class="num">Final</span><span class="num">Estimate: ${ln} <b class="${c.hit ? "ok-t" : "bad-t"}">${c.hit ? "✓" : "✗"}</b></span>`
: `<span class="num">${c.live ? `<span class="live">Live${c.live.home_pts != null ? ` ${c.live.away_pts}-${c.live.home_pts}` : ""}</span>` : tipTime(c.tip)}</span><span class="num">${ln}, total ${fx(c.total, 0)}${seen("g" + c.id, "total", c.total)}</span>`;
return `<a class="gm" href="#/game/${h(c.id)}" data-s="--ga:${teamInk(c.away)};--gh:${teamInk(c.home)}"><div class="top2">${top}</div>
<div class="teams"><div class="tm">${mono(c.away, "sm")}<span class="nm">${h(T(c.away).short)}<span class="rec">${h(c.away_rec || "")}</span></span>${right("away", pa)}</div>
<div class="tm">${mono(c.home, "sm")}<span class="nm">${h(T(c.home).short)}<span class="rec">${h(c.home_rec || "")}</span></span>${right("home", ph)}</div></div>
<div class="split"><span data-s="width:${pa * 100}%;background:${teamInk(c.away)}"></span><span data-s="width:${ph * 100}%;background:${teamInk(c.home)}"></span></div>
${c.story ? `<p class="story2">${h(c.story)}</p>` : (c.tags && c.tags.length ? `<p class="story2">${h(c.tags.map(t => t.label).join(" · "))}</p>` : "")}</a>`;
}
/* ---------------------------------------------------------------- games */
const FILTERS = [["all", "All games", () => true], ["mind", "Strong mental edge", c => Math.abs(c.mind || 0) >= 0.75 || (c.tags || []).some(t => t.ev === "strong" || t.ev === "moderate"), "m"],
["tv", "National TV", c => c.tv], ["close", "Toss-ups (40-60%)", c => c.win_home >= 0.4 && c.win_home <= 0.6], ["fav", "Big favourites (75%+)", c => Math.max(c.win_home, 1 - c.win_home) >= 0.75],
["high", "High totals (232+)", c => c.total >= 232], ["low", "Low totals (under 220)", c => c.total < 220]];
let GFILTER = "all";
async function games(sel) {
const sch = await get("schedule.json");
setTitle("Games");
const fn = (FILTERS.find(f => f[0] === GFILTER) || FILTERS[0])[2];
const all = [...sch.results].reverse().concat(sch.upcoming).filter(fn);
const days = byDay(all);
const keys = [...days.keys()];
const upDay = sch.upcoming.length ? sch.upcoming[0].day : null;
const firstUp = (upDay && keys.find(k => k >= upDay)) || keys[keys.length - 1];
const cur = sel && days.has(sel) ? sel : firstUp;
const i = keys.indexOf(cur);
const win = keys.slice(Math.max(0, i - 3), i + 6);
const list = days.get(cur) || [];
const fbar = `<div class="filters" id="gf">${FILTERS.map(f => `<button class="${f[3] || ""}" data-f="${f[0]}" aria-pressed="${GFILTER === f[0]}">${f[1]}</button>`).join("")}</div>`;
app.innerHTML = `<div class="wrap tn">${demoBanner()}<section class="pb24 tn-hero"><div class="lead"><h1>Games</h1><p class="sub">Our win chance and score for every game, two weeks ahead and three weeks back.</p></div></section>
<nav class="daytabs" aria-label="Days">${i > 3 ? `<a href="#/games/${keys[Math.max(0, i - 7)]}" aria-label="Earlier days">←</a>` : ""}${win.map(k => `<a href="#/games/${k}" aria-current="${k === cur ? "page" : "false"}">${day(k)}</a>`).join("")}${i + 6 < keys.length ? `<a href="#/games/${keys[Math.min(keys.length - 1, i + 7)]}" aria-label="Later days">→</a>` : ""}</nav>
${fbar}
${cur ? `<section class="mt36 tn-sec"><div class="hd"><h2>${h(longDay(cur))}</h2><span class="sub">${list.length} game${list.length === 1 ? "" : "s"}</span></div>
<div class="gm-grid">${list.map(gameCard).join("")}</div></section>` : `<p class="empty">No game matches this filter.</p>`}</div>`;
document.getElementById("gf").onclick = e => { const b = e.target.closest("button"); if (!b) return; GFILTER = b.dataset.f; games(sel); };
}
/* ---------------------------------------------------------------- standings */
async function standings() {
const st = await get("standings.json");
setTitle("Standings");
const mode = LS.get("stMode", "std");
app.innerHTML = `<div class="wrap tm-page">${demoBanner()}<h1>Standings</h1><p class="sub">Who is where in ${h(st.season)}, and each team's playoff chance from playing out the season 4,000 times.</p>
<div class="seg mt12" role="group" aria-label="Columns"><button type="button" data-m="std" aria-pressed="${mode === "std"}">Standard</button><button type="button" data-m="full" aria-pressed="${mode === "full"}">Detailed</button></div>
<div class="st-confs">${["East", "West"].map(cf => `<section><h2>${cf}ern Conference</h2>${standingsTable(st[cf], mode === "full" ? false : "std")}</section>`).join("")}</div>
<div class="legend"><span><i class="bg-up"></i>Playoff spots (1-6)</span><span><i class="bg-body"></i>Play-in (7-10)</span></div>
${mode === "full" ? `<p class="note small">Rating: points better than an average team per game. Form: last five games against what the ratings expected. Wins vs points: wins above what the points scored and allowed predict.</p>` : ""}</div>`;
app.querySelector(".seg").onclick = e => { const b = e.target.closest("button"); if (!b) return; LS.set("stMode", b.dataset.m); standings(); };
}
/* ---------------------------------------------------------------- teams */
async function teams() {
const list = await get("teams.json");
setTitle("Teams");
const div = (cf, dv) => list.filter(t => t.conf === cf && t.div === dv).sort((a, b) => a.name.localeCompare(b.name));
const D = { East: ["Atlantic", "Central", "Southeast"], West: ["Northwest", "Pacific", "Southwest"] };
app.innerHTML = `<div class="wrap tm-page">${demoBanner()}<h1>Teams</h1><p class="sub">Open a team for its roster, form, next games and stories.</p>
<div class="tm-confs">${["East", "West"].map(cf => `<section><h2>${cf}ern Conference</h2>${D[cf].map(dv => `<div class="tm-div"><h3 class="h2t">${dv}</h3><ul>${div(cf, dv).map(t => `<li><a class="tm-row" href="#/team/${t.abbr}">${t.logo ? `<img ${crest(t.logo)} alt="" width="44" height="44" loading="lazy">` : disc(t.abbr, "sm")}<span><b>${h(t.name)}</b><small>${h(t.record)}${t.seed ? ` · ${t.seed}${["th", "st", "nd", "rd"][t.seed % 10 > 3 || [11, 12, 13].includes(t.seed % 100) ? 0 : t.seed % 10]} in the ${cf}` : ""}</small></span><span class="tm-go">Roster, games, news</span></a></li>`).join("")}</ul></div>`).join("")}</section>`).join("")}</div></div>`;
}
function respRow(label, p, help) {
if (!p || !p.n) return `<li><span>${label}<br><small>${help}</small></span><span class="sub">no games</span><span></span></li>`;
const v = p.vs_exp, w = Math.min(50, Math.abs(v) / 8 * 50);
const bar = v >= 0 ? `left:50%;width:${w}%;background:var(--pos)` : `left:${50 - w}%;width:${w}%;background:var(--neg)`;
return `<li><span>${label}<br><small>${help} · ${p.n} game${p.n > 1 ? "s" : ""}${p.n < 15 ? " (small sample)" : ""}</small></span><span class="track"><span data-s="${bar}"></span></span><span class="v ${effCls(v)}">${sgn(v)}</span></li>`;
}
async function team(ab) {
const [t, phs, tnews] = await Promise.all([get(`team/${ab}.json`), get("photos.json").catch(() => ({ photos: {} })), need("js/news.js").then(() => newsFor(a => (a.teams || [a.team]).includes(ab))).catch(() => null)]);
setTitle(t.name);
const col = readable(t.color);
requestAnimationFrame(() => { if (window.nPaint) nPaint(app); }); requestAnimationFrame(() => app.querySelectorAll(".rgrid").forEach(g => { g.style.setProperty("--rbg", g.dataset.bg); g.style.setProperty("--rnum", g.dataset.num); }));
const form = t.form.map(r => `<i class="${r.win ? "W" : "L"}" title="${r.home ? "vs" : "at"} ${h(T(r.opp).short)} ${sgn(r.margin, 0)}">${r.win ? "W" : "L"}</i>`).join("");
const m = t.mind;
const inj = t.injuries.length ? `<ul class="spots">${t.injuries.map(i => `<li><div class="sh"><b>${h(i.name)}</b><span class="pill ${i.weight >= 1 ? "weak" : "none"}">${h(i.status)}</span></div>${i.detail ? `<p>${h(i.detail)}</p>` : ""}</li>`).join("")}</ul>` : `<p class="sub">Nobody listed.</p>`;
const roster = t.roster.length ? `<div class="tscroll"><table><tr><th>Player</th><th class="n">GP</th><th class="n">Min</th><th class="n">Pts</th><th class="n">Reb</th><th class="n">Ast</th><th>Share of production</th></tr>
${t.roster.map(p => `<tr><td>${h(p.name)}</td><td class="n">${p.gp}</td><td class="n">${fx(p.mpg)}</td><td class="n">${fx(p.ppg)}</td><td class="n">${fx(p.rpg)}</td><td class="n">${fx(p.apg)}</td><td>${p.share ? `<span class="share"><span data-s="width:${Math.min(100, p.share * 300)}%"></span></span>${pct(p.share)}` : `<span class="sub">not a current regular</span>`}</td></tr>`).join("")}</table></div>` : `<p class="sub">No box scores yet.</p>`;
app.innerHTML = `<div class="wrap"><section class="thero" data-s="--rbg:${teamSet(t.abbr).bg}">${T(t.abbr).logo ? `<img class="th-c" src="${h(logoDark(T(t.abbr)))}" alt="" decoding="async">` : ""}
<h1>${h(t.name)}</h1><p class="meta">${h(t.conf)}ern Conference · ${h(t.div)}</p>
<div class="facts"><div><b>${h(t.record)}</b>record</div><div><b>${t.seed ?? "–"}</b>seed</div><div><b>${sgn(t.net)}</b>net rating (#${t.net_rank})</div>
<div><b>#${t.off_rank}</b>offence</div><div><b>#${t.def_rank}</b>defence</div><div><b>${t.streak ? (t.streak > 0 ? "W" : "L") + Math.abs(t.streak) : "–"}</b>streak</div></div></section></div>
<div class="wrap">${demoBanner()}
${(() => { const ps = [...(t.players || [])].sort((a, b) => (b.mpg || 0) - (a.mpg || 0)), ts = teamSet(t.abbr);
if (!ps.length) return "";
return `<section class="section"><h2>Roster</h2><div class="rgrid" data-bg="${h(ts.bg)}" data-num="${h(ts.num)}">${ps.map(p => { const ph = (phs.nba || {})[p.id];
return `<article class="rcard"><span class="rnum" aria-hidden="true">${h(p.jersey ?? "")}</span>
<img class="rimg" src="${h(cutout(p.id, ph))}" alt="${h(p.name)}" loading="lazy" data-fb="${h(cutoutErr(p.id))}">
<a class="rname" href="#/player/${h(p.id)}"><b class="num">${h(p.jersey ?? "")}</b><span>${h(p.name)}<small>${h(p.pos || "")}${p.out ? " · out" : p.next_pts != null ? ` · next game ${fx(p.next_pts)} pts` : ""}</small></span></a></article>`; }).join("")}</div></section>`; })()}
${tnews ? newsSection(tnews.list.slice(0, 3), tnews.nba, `${t.short || t.name} news`) : ""}
<p class="tsub mt16"><a href="s/t/${h(ab)}.html">${h(t.name || ab)} playoff chances and projected wins, as a shareable page</a></p>
<section class="grid2">
<div class="panel mind" data-shut data-head="${sgn(m.after_loss && m.after_loss.avg != null ? m.after_loss.avg : 0)} after a loss"><h3>How they respond</h3><p class="sub small">Average points versus what the ratings expected, in each situation over the stored seasons. Descriptive only — small samples are noisy, and the estimates use league-wide effects, not these.</p>
<ul class="resp">${respRow("After a loss", m.after_loss, "next game")}${respRow("After a 20+ point loss", m.after_blowout, "next game")}${respRow("After a win", m.after_win, "next game")}
${respRow("On a back-to-back", m.b2b, "second night")}${respRow("Revenge games", m.revenge, "lost the last meeting")}${respRow("Long road trips", m.road_long, "4th+ straight road game")}</ul>
<p class="sub small mt">Close games (5 points or fewer): <b>${m.close.w}-${m.close.n - m.close.w}</b></p></div>
<div class="panel" data-shut data-head="${t.form.filter(r => r.win).length} of ${t.form.length} won"><h3>Form</h3><p class="sub small">Last ${t.form.length} games, newest right. Confidence: ${sgn(t.confidence)} points a game versus expectation over the last five.</p>
<div class="form">${form}</div>
<ul class="mt12 spots">${t.form.slice(-5).reverse().map(r => `<li><div class="sh"><span>${r.home ? "vs" : "at"} ${h(T(r.opp).short)} · ${day(r.day)}</span><span class="eff ${r.win ? "up" : "down"}">${r.win ? "W" : "L"} ${sgn(r.margin, 0)}</span></div>${r.vs_exp != null ? `<p>${sgn(r.vs_exp)} versus expected margin</p>` : ""}</li>`).join("")}</ul></div>
</section>
${t.upcoming.length ? `<section class="section"><h2>Next games</h2><div class="cards">${t.upcoming.map(fcard).join("")}</div><p class="tsub mt8"><a href="${"webcal://" + location.host + location.pathname.replace(/[^/]*$/, "")}cal/${h(ab)}.ics">Add all ${h(t.short || ab)} games to your calendar</a> (with our win chance, updated daily) · <a href="feeds/${h(ab)}.xml">${h(t.short || ab)} news feed</a></p></section>` : ""}
${t.results.length ? `<section class="section"><h2>Recent results</h2><div class="cards">${t.results.map(fcard).join("")}</div></section>` : ""}
${teamExtras(t)}
<section class="section" id="tpos" hidden></section>
${rotChart(t)}
<section class="section" data-shut data-head="Season averages"><h2>Players <span class="sub">this season</span></h2>${teamPlayers(t)}</section>
<section class="section grid2"><div data-shut data-head="Share of production"><h2>Rotation share</h2>${roster}</div><div data-shut data-head="${t.injuries.length ? `${t.injuries.length} listed` : "nobody"}"><h2 class="body">Injury list</h2><div class="panel">${inj}</div></div></section>
</div>`;
{ const g = app.querySelector(".rgrid"), c = g ? getComputedStyle(g).gridTemplateColumns.split(" ").length : 0; foldList(g, ".rcard", c > 2 ? c * 2 : 6, "players"); }  // full rows only
app.querySelectorAll(".section > .cards").forEach((c, i) => foldList(c, ":scope > *", 3, i ? "results" : "games"));
shut(app.querySelectorAll("[data-shut]"));
const tp = document.getElementById("tpos"); get("dvp.json").then(d => { const o = posTable(d, ab, "attack"), f = posTable(d, ab, "teams"); if (!o && !f) return;
tp.innerHTML = `<h2>By position <span class="sub">last ${d.n} games, rank of 30</span></h2><div class="grid2"><div>${o}</div><div>${f}</div></div><p class="tsub mt8">${POS_NOTE}</p>`; tp.dataset.head = `last ${d.n} games`; shut([tp]); tp.hidden = false; jumpBar("team", true); }).catch(() => {});
}
const POS_NOTE = "1st is the most. Green: among the 12 highest. Red: among the 12 lowest. Positions as ESPN lists them.";
function posTable(d, ab, side) {  // what a team makes (side "attack") or allows (side "teams") by position
const t = (d[side] || {})[ab], nm = h(T(ab).short), at = side === "attack"; if (!t) return "";
const cell = x => x ? `<td class="n ${x[1] <= 12 ? "up" : x[1] >= 19 ? "dn" : ""}">${fx(x[0])} <span class="tsub">${ordn(x[1])}</span></td>` : `<td class="n">–</td>`;
return `<h3 class="h2t">${nm} ${at ? "produce" : "allow"}, a game</h3><div class="tw" tabindex="0" role="region" aria-label="${nm} ${at ? "attack" : "defence"} by position"><table class="dt"><thead><tr><th>${at ? "From" : "To"}</th><th class="n">PTS</th><th class="n">REB</th><th class="n">AST</th><th class="n">3PM</th></tr></thead><tbody>${["G", "F", "C"].map(q => t[q] ? `<tr><td>${MU_N[q]}${at ? `<span class="tsub pshare">${t[q].pts[2]}% of points</span>` : ""}</td>${MU_S.map(([k]) => cell(t[q][k])).join("")}</tr>` : "").join("")}</tbody></table></div>`;
}
function rotChart(t) {
const r = t.rot; if (!r || !(r.players || []).length || !r.grid) return "";
const col = readable(t.color);
return `<section class="section" data-shut data-head="${r.players.length} players"><h2>Who plays when <span class="sub">last ${r.games} games</span></h2><div class="rot"><div class="rot-in">${r.players.map((p, i) => `<div class="rot-r"><span class="rot-n">${h(p.name)} <b class="num">${fx(p.min, 0)}</b></span><span class="rot-g">${(r.grid[i] || []).map((v, k) => `<i data-s="background:${col};opacity:${(0.06 + 0.94 * Math.max(0, Math.min(1, v))).toFixed(2)}"${k && k % 12 === 0 ? ' class="q"' : ""}></i>`).join("")}</span></div>`).join("")}</div></div><p class="sub small">Each cell is one minute of the game; darker means he is on the floor more often. Lines mark the quarters.</p></section>`;
}
function teamPlayers(t) {
const ps = (t.players || []).filter(p => p.gp > 0);
if (!ps.length) return `<p class="sub">No box scores yet.</p>`;
return `<div class="tscroll"><table class="ptable"><tr><th>Player</th><th class="n">GP</th><th class="n">MIN</th><th class="n">PTS</th><th class="n">REB</th><th class="n">AST</th><th class="n">3PM</th><th class="n">STL</th><th class="n">BLK</th><th class="n">TS%</th><th class="n">USG%</th><th class="n">+/-</th><th class="n">Next</th></tr>
${ps.map(p => `<tr class="${p.out ? "out" : ""}"><td class="nm">${shot(p.id)}${plink(p.id, p.name)}<span class="sub">${h(p.pos || "")}</span>${ptags(p)}</td><td class="n">${p.gp}</td><td class="n">${fx(p.mpg)}</td><td class="n hl">${fx(p.ppg)}</td><td class="n">${fx(p.rpg)}</td><td class="n">${fx(p.apg)}</td><td class="n">${fx(p.tpm)}</td><td class="n">${fx(p.spg)}</td><td class="n">${fx(p.bpg)}</td><td class="n">${p.ts == null ? "–" : (p.ts * 100).toFixed(1)}</td><td class="n">${fx(p.usg)}</td><td class="n">${sgn(p.pm)}</td><td class="n">${p.next_pts == null ? "–" : fx(p.next_pts)}</td></tr>`).join("")}</table></div>`;
}
function teamExtras(t) {
const a = t.advanced, o = t.odds, m = t.mood;
const advHtml = a ? `<div class="adv">${[["Pace", a.pace, a.pace_rank, 1, 1, "possessions / game"], ["Off. rating", a.ortg, a.ortg_rank, 1, 1, "points / 100 poss."], ["Def. rating", a.drtg, a.drtg_rank, 1, 1, "allowed / 100 poss."], ["Net rating", a.nrtg, a.nrtg_rank, 1, 1, "per 100 poss."],
["eFG%", a.efg, a.efg_rank, 1, 100, "shooting"], ["Opp. eFG%", a.o_efg, a.o_efg_rank, 1, 100, "allowed"], ["TOV%", a.tov, a.tov_rank, 1, 100, "turnovers / poss."], ["Forced TOV%", a.o_tov, a.o_tov_rank, 1, 100, "opponents"],
["OREB%", a.orb, a.orb_rank, 1, 100, "offensive boards"], ["DREB%", a.drb, a.drb_rank, 1, 100, "defensive boards"], ["FT rate", a.ftr, a.ftr_rank, 2, 1, "FTA per FGA"], ["Opp. FT rate", a.o_ftr, a.o_ftr_rank, 2, 1, "allowed"]]
.map(([l, v, r, d, mu, sub]) => `<div><b>${v == null ? "–" : (v * mu).toFixed(d)}</b>${l} <span class="pill none">#${r ?? "–"}</span><br>${sub}</div>`).join("")}</div>` : `<p class="sub">No box scores yet.</p>`;
const oddsHtml = o ? `<div class="adv">${[["Playoffs", pct(o.playoffs), "incl. play-in wins"], ["Top 6", pct(o.top6), "no play-in"], ["Play-in", pct(o.playin), "seeds 7-10"], ["#1 seed", pct(o.seed1), "in the conference"], ["Projected wins", fx(o.wins), "of 82"]].map(([l, v, sub]) => `<div><b>${v}</b>${l}<br>${sub}</div>`).join("")}</div>` : "";
const moodHtml = m ? `<div class="panel mind"><h3>State of mind ${catTag(m.cat)} <span class="sub small">#${m.rank} of 30</span></h3><ul class="why">${(m.why.length ? m.why : ["nothing unusual"]).map(x => `<li>${h(x)}</li>`).join("")}</ul><p class="sub small">Momentum ${sgn(m.score)} · measured mind edge in the next games ${sgn(m.edge)} pts · <a href="#/mind">Mind ranking</a></p></div>` : "";
return `<section class="section" data-shut data-head="${a ? `attack #${a.ortg_rank}, defence #${a.drtg_rank}` : ""}"><h2>Advanced <span class="sub">this season, league rank in each</span></h2>${advHtml}</section>
${o ? `<section class="section grid2"><div data-shut data-head="${pct(o.playoffs)}"><h2>Playoff chances <span class="sub">4,000 simulations of the rest of the season</span></h2>${oddsHtml}</div><div data-shut data-head="${m ? `#${m.rank} of 30` : ""}"><h2 class="mind">Mind</h2>${moodHtml}</div></section>` : moodHtml}`;
}
/* ---------------------------------------------------------------- game */
function marginChart(e, home, away, actual) {
const W = 420, H = 130, m = e.margin, sd = e.sd_margin, lo = -36, hi = 36;
const x = v => ((v - lo) / (hi - lo)) * W;
const pdf = v => Math.exp(-0.5 * ((v - m) / sd) ** 2);
let ptsH = "", ptsA = "";
for (let v = lo; v <= hi; v += 0.5) {
const y = H - 22 - pdf(v) * (H - 52);
if (v >= 0) ptsH += `${x(v)},${y} `; else ptsA += `${x(v)},${y} `;
}
const base = H - 22;
const ac = readable(T(away).color), hc = readable(T(home).color);
const act = actual != null ? `<line x1="${x(Math.max(lo, Math.min(hi, actual)))}" x2="${x(Math.max(lo, Math.min(hi, actual)))}" y1="4" y2="${base}" stroke="var(--ink)" stroke-width="2" stroke-dasharray="3 3"/><text x="${x(Math.max(lo, Math.min(hi, actual))) + 4}" y="14">actual</text>` : "";
return `<svg class="mchart" viewBox="0 0 ${W} ${H}" role="img" aria-label="Spread of likely margins">
<polygon points="${x(lo)},${base} ${ptsA} ${x(0)},${base}" fill="${ac}" opacity=".75"/>
<polygon points="${x(0)},${base} ${ptsH} ${x(hi)},${base}" fill="${hc}" opacity=".75"/>
<line x1="0" x2="${W}" y1="${base}" y2="${base}" stroke="var(--line)"/>
${[-30, -20, -10, 0, 10, 20, 30].map(v => `<text x="${x(v)}" y="${H - 6}" text-anchor="middle">${v === 0 ? "0" : Math.abs(v)}</text>`).join("")}
<text x="4" y="14">← ${h(T(away).abbr)} wins by</text><text x="${W - 4}" y="14" text-anchor="end">${h(T(home).abbr)} wins by →</text>${act}</svg>`;
}
function gaugeSvg(v) {
const c = Math.max(-4, Math.min(4, v || 0));
const ang = Math.PI * (1 - (c + 4) / 8);
const cx = 100, cy = 92, r = 74;
const px = cx + r * 0.86 * Math.cos(ang), py = cy - r * 0.86 * Math.sin(ang);
const arc = (a0, a1, col) => {
const p0 = [cx + r * Math.cos(a0), cy - r * Math.sin(a0)], p1 = [cx + r * Math.cos(a1), cy - r * Math.sin(a1)];
return `<path d="M${p0[0]} ${p0[1]} A${r} ${r} 0 0 1 ${p1[0]} ${p1[1]}" stroke="${col}" stroke-width="12" fill="none" stroke-linecap="butt"/>`;
};
return `<svg viewBox="0 0 200 112" role="img" aria-label="Mind gauge ${sgn(v)} points">
${arc(Math.PI, Math.PI * 0.62, "var(--neg)")}${arc(Math.PI * 0.62, Math.PI * 0.38, "var(--bar-bg)")}${arc(Math.PI * 0.38, 0, "var(--pos)")}
<line x1="${cx}" y1="${cy}" x2="${px}" y2="${py}" stroke="var(--mind)" stroke-width="3.5" stroke-linecap="round"/><circle cx="${cx}" cy="${cy}" r="6" fill="var(--mind)"/>
<text x="18" y="108">−4</text><text x="176" y="108">+4</text><text class="gv" x="${cx}" y="${cy - 26}" text-anchor="middle">${sgn(v)}</text></svg>`;
}
function spotList(list, layer, teamShort) {
if (!list.length) return `<p class="none-note">${layer === "mind" ? `No psychological spot for the ${h(teamShort)}.` : `Nothing notable for the ${h(teamShort)}.`}</p>`;
return `<ul class="spots">${list.map(s => `<li><div class="sh"><b>${h(s.label)}</b><span class="eff ${effCls(s.pts)}">${sgn(s.pts)} pts</span></div>
<p>${h(s.text)}</p><div class="hist">History: ${s.per == null ? "–" : `${sgn(s.per, 2)} pts ${h(s.means || "")}`} · ${ev(s.evidence)}</div></li>`).join("")}</ul>`;
}
function buildRows(g) {
const e = g.est, H = T(g.home.abbr).abbr, A = T(g.away.abbr).abbr;
const rows = [["Base ratings", "var(--base)", e.base.margin], ["Rest, travel, availability", "var(--body)", e.physical.margin], ["Mood and motivation", "var(--mind)", e.mind.margin], ["Estimate", "var(--ink)", e.margin]];
const scale = Math.max(8, ...rows.map(r => Math.abs(r[2] || 0)));
return `<ul class="build">${rows.map(([lab, col, v]) => {
const w = Math.min(50, Math.abs(v || 0) / scale * 50);
const st = v >= 0 ? `left:50%;width:${w}%` : `left:${50 - w}%;width:${w}%`;
const txt = Math.abs(v || 0) < 0.05 ? "even" : `${v > 0 ? H : A} ${sgn(Math.abs(v))}`;
return `<li><span class="lab"><i data-s="background:${col}"></i>${lab}</span><span class="track"><span data-s="${st};background:${col}"></span></span><span class="v">${txt}</span></li>`;
}).join("")}</ul><div class="ends"><span>← ${h(A)}</span><span>${h(H)} →</span></div>`;
}
function linesList(lines, actual, label) {
return `<ul class="lines">${lines.map(l => {
const cls = actual == null ? "" : ((actual > l.line) === (l.over >= 0.5) ? "hit" : "miss");
return `<li class="${cls}"><span>${label} ${l.line}</span><span class="bar"><span data-s="width:${l.over * 100}%"></span></span><span class="pct">${pct(l.over)}</span></li>`;
}).join("")}</ul>`;
}
function nbAtLeast(k, m, d) {
if (k <= 0) return 1;
m = Math.max(m, 0.01); d = Math.max(d || 1.5, 1.02);
const r = m / (d - 1), q = 1 / d;
let pk = Math.pow(q, r), cdf = pk;
for (let i = 0; i < k - 1; i++) { pk *= (i + r) / (i + 1) * (1 - q); cdf += pk; }
return Math.max(0, 1 - cdf);
}
const ORD = n => { const v = n % 100, sf = (v >= 11 && v <= 13) ? "th" : ({ 1: "st", 2: "nd", 3: "rd" }[n % 10] || "th"); return n === 1 ? "most" : n + sf + "-most"; };
const POSW = { G: "guards", F: "forwards", C: "centres" };
function ctxLine(c, opp) {
if (!c || !(c.l5 || []).length) return "";
return `<div class="ctx">last 5: ${c.l5.map(v => `<b class="num ${v >= c.szn ? "up" : "down"}">${v}</b>`).join(" ")}${c.szn != null ? ` · season <b class="num">${fx(c.szn, 1)}</b>` : ""}${c.vs && opp ? ` · vs ${h(opp)} <b class="num">${fx(c.vs[0], 0)}</b> (${c.vs[1]})` : ""}</div>`;
}
function dvpLine(p, opp) {
const k = String(p.pos || "")[0], d = (T(opp).def_vs_pos || {})[k];
if (!d || d.rank == null) return "";
return `<div class="ctx">${h(opp)} allow the ${ORD(d.rank)} points${d.rank_reb ? `, ${ORD(d.rank_reb)} rebounds and ${ORD(d.rank_ast)} assists` : ""} to ${POSW[k]}</div>`;
}
function withoutNote(g) {
const rows = [];
for (const side of ["away", "home"]) for (const w of ((g.without || {})[side] || [])) {
const m = (w.mates || []).slice(0, 3);
if (m.length) rows.push(`Without <b>${h(w.out)}</b>: ${m.map((x, i) => `${h(x.name)} <b class="num">${fx(x.pts, 1)}</b>${i ? "" : " pts"} (${x.n}${i ? "" : " games"})`).join(", ")}`);
}
return rows.length ? `<div class="wo">${rows.map(r => `<p>${r}</p>`).join("")}</div>` : "";
}
function erf(x) { const s = x < 0 ? -1 : 1; x = Math.abs(x); const t = 1 / (1 + 0.3275911 * x);
return s * (1 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * Math.exp(-x * x)); }
const Phi = z => 0.5 * (1 + erf(z / Math.SQRT2));
console.assert(Math.abs(Phi(0) - 0.5) < 1e-6 && Math.abs(Phi(1.96) - 0.975) < 1e-3, "Phi check");
function wpNow(m, lead, secs) { const r = secs / 2880; return r <= 0 ? (lead > 0 ? 1 : lead < 0 ? 0 : 0.5) : Phi((lead + m * r) / (18.2 * Math.sqrt(r))); }
const LIVEWP = {};
/* one moment of a game: seconds played, and the home team's chance then. Never 0% or 100% while it is still on */
function wpAt(g, q, clock, lead, final) {
const c = secLeft(clock), ot = q > 4, p = wpNow((g.est || {}).margin || 0, lead, final ? 0 : ot ? c : (4 - q) * 720 + c);
return [ot ? 2880 + 300 * (q - 4) - c : q * 720 - c, final ? p : Math.min(.999, Math.max(.001, p))];
}
/* the game so far from the play-by-play, so the line starts at tip-off on the first look */
function wpRecord(g, lg) {
const now = wpAt(g, lg.period, lg.dclock, lg.home.pts - lg.away.pts, lg.final);
LIVEWP[g.id] = lg.plays.filter(p => p.period && p.clock).map(p => wpAt(g, p.period.number, p.clock.displayValue, p.homeScore - p.awayScore)).filter(x => x[0] <= now[0]).sort((x, y) => x[0] - y[0]).concat([now]);
}
function wpChart(g, final) {
const a = LIVEWP[g.id] || []; if (!a.length) return "";
const W = 520, H = 120, mx = Math.max(2880, a[a.length - 1][0]), X = t => 8 + t / mx * (W - 16), Y = p => 8 + (1 - p) * (H - 16), last = a[a.length - 1][1];
const [ca, ch] = teamCols(g.away.abbr, g.home.abbr), lead = last >= 0.5, q = lead ? last : 1 - last;
const pts = a.map(([t, p]) => `${X(t).toFixed(1)},${Y(p).toFixed(1)}`).join(" ");
return `<div class="wp"><div class="wp-n"><span class="num wp-big" data-s="color:${lead ? ch : ca}">${final ? h(lead ? g.home.abbr : g.away.abbr) : q > .99 ? "&gt;99%" : pct(q)}</span> <span>${final ? "won" : `Live: ${h(lead ? g.home.abbr : g.away.abbr)} chance to win`}</span>${(g.est || {}).win_home != null ? ` <span class="tsub">before tip-off ${pct(lead ? g.est.win_home : 1 - g.est.win_home)}</span>` : ""}</div>
<svg viewBox="0 0 ${W} ${H}" class="wp-svg" role="img" aria-label="Live home win chance"><line x1="8" x2="${W - 8}" y1="${Y(.5)}" y2="${Y(.5)}" stroke="currentColor" opacity=".3" stroke-dasharray="4 4"/>${(g.est || {}).win_home != null ? `<line x1="8" x2="${W - 8}" y1="${Y(g.est.win_home).toFixed(1)}" y2="${Y(g.est.win_home).toFixed(1)}" stroke="currentColor" opacity=".55" stroke-dasharray="1 3"><title>Before tip-off</title></line>` : ""}<polyline points="${pts}" fill="none" stroke="${ch}" stroke-width="3"/><text x="10" y="20" font-size="14" fill="${ch}">${h(g.home.abbr)}</text><text x="10" y="${H - 8}" font-size="14" fill="${ca}">${h(g.away.abbr)}</text></svg><p class="sub small">Score, time left and our pre-game margin. Checked on every 2025-26 game: each 10-point band of this chance came true within 3 points.</p></div>`;
}
function livePanel(g, lg) {
wpRecord(g, lg);
const left = paceLeft(lg);
const all = [...((g.players || {}).away || []), ...((g.players || {}).home || [])].filter(p => !p.out && p.min > 8)
.sort((a, b) => b.pts - a.pts).slice(0, 10);
const rows = all.map(p => {
const c = lg.players[String(p.id)] || { pts: 0, reb: 0, ast: 0 }, rem = p.min * left;
const f = s => c[s] + (p[s] / Math.max(p.min, 1)) * rem;
const tgt = Math.max(5 * Math.ceil((c.pts + 1) / 5), 5 * Math.round(f("pts") / 5));
const pr = nbAtLeast(tgt - c.pts, (p.pts / Math.max(p.min, 1)) * rem, (p.disp || {}).pts);
const now = `<tr><td>${h(p.name)}</td><td class="n">${c.pts}-${c.reb}-${c.ast}</td>`, ours = `<td class="n">${fx(p.pts)}</td>`;
return lg.final ? `${now}${ours}</tr>` : `${now}<td class="n hl">${fx(f("pts"), 0)}</td>${ours}<td class="n wd">${fx(f("reb"), 0)}</td><td class="n wd">${fx(f("ast"), 0)}</td><td class="n">${tgt}+: <b>${pct(pr)}</b></td></tr>`;
}).join("");
return `${wpChart(g, lg.final)}<div class="hd"><div><h2>${lg.final ? "How it went" : "Live projections"}</h2><p class="sub2">${lg.final ? "Points-rebounds-assists, and the points we expected before tip-off." : `${h(lg.clock || "")} · Now: points-rebounds-assists. On pace: points so far plus our rate for the minutes left. Ours: points before tip-off.`}</p></div></div>
<div class="tscroll"><table><tr><th>Player</th><th class="n">${lg.final ? "Final" : `Now</th><th class="n">On pace`}</th><th class="n">Ours</th>${lg.final ? "" : `<th class="n wd">Reb on pace</th><th class="n wd">Ast on pace</th><th class="n">Chance</th>`}</tr>${rows}</table></div>`;
}
async function liveTickGame(g) {
const box = document.getElementById("livepj");
if (!box) return stopLive();
try {
const lg = await liveGame(String(g.id));
if (lg.state === "pre") return;
liveSwap(box, livePanel(g, lg));
const sc = document.querySelector("#gslab .sc");  // the score at the top is as old as the last data update until now
if (sc) { sc.textContent = `${lg.away.pts} – ${lg.home.pts}`; const s = sc.nextElementSibling; s.textContent = lg.clock; s.classList.toggle("live", !lg.final); }
if (lg.final) stopLive();
} catch (e) { /* the live feed is optional */ }
}
function topPlayers(g) {
const sec = (side, ab) => {
const r = (g.players[side] || []).filter(p => !p.out && (p.p_play == null || p.p_play >= 0.5)).sort((a, b) => b.pts - a.pts).slice(0, 3), opp = ab === g.home.abbr ? g.away.abbr : g.home.abbr;
return `<div class="panel"><h3>${disc(ab, "sm")} ${h(T(ab).short)}</h3><ul class="spots">${r.map(p => `<li><div class="sh"><span>${plink(p.id, p.name)}</span><span class="num"><span class="pst">${fx(p.pts, 0)} pts ${rg(p, "pts")}</span><span class="pst">${fx(p.reb, 0)} reb ${rg(p, "reb")}</span><span class="pst">${fx(p.ast, 0)} ast ${rg(p, "ast")}</span><span class="pst">${fx(p.tpm, 1)} threes ${rg(p, "tpm")}</span></span></div>${ctxLine(p.ctx, opp)}${dvpLine(p, opp)}</li>`).join("")}</ul></div>`;
};
return g.players ? `<section class="section"><h2>Top projections <span class="sub">small figures: the likely range</span></h2><div class="grid2">${sec("away", g.away.abbr)}${sec("home", g.home.abbr)}</div>${withoutNote(g)}</section>` : "";
}
async function game(id) {
const g = await get(`game/${id}.json`);
const H = g.home.abbr, A = g.away.abbr;
setTitle(`${T(A).short} at ${T(H).short}`);
const e = g.est, res = g.result;
const hc = readable(g.home.color), ac = readable(g.away.color);
const kind = { estimate: Date.parse(g.tip) <= Date.now() ? "Estimate frozen at tip-off" : "Estimate · updates until tip-off", frozen: "Estimate frozen at tip-off", check: "Model check · made after the fact, not in the track record" }[g.kind] || "";
const series = g.stype === 3 && g.home.series ? ` · series ${h(g.home.abbr)} ${h(g.home.series)}` : "";
const sides = g.sides;
const am = res ? res.home_pts - res.away_pts : null, at = res ? res.home_pts + res.away_pts : null;
const scored = res ? `<p class="call"><b>${g.kind === "check" ? "Model check" : "Estimate"}:</b> ${h(T(e.margin >= 0 ? H : A).short)} by ${fx(Math.abs(e.margin))}, total ${fx(e.total, 0)}. <b>Result:</b> ${h(T(am > 0 ? H : A).short)} by ${Math.abs(am)}, total ${at}. Winner ${g.scored.hit ? "✓" : "✗"} · margin miss ${fx(Math.abs(g.scored.err_margin))} · total miss ${fx(Math.abs(g.scored.err_total))}</p>` : "";
const mindCol = (side, ab) => {
const t = g[side];
return `<div class="mindcol"><h3>${disc(ab, "sm")}${h(T(ab).short)}</h3>
<div class="gauge">${gaugeSvg(g.gauge[side])}</div>
<div class="minifacts"><span><b>${t.streak ? (t.streak > 0 ? "W" : "L") + Math.abs(t.streak) : "–"}</b>streak</span><span><b class="${effCls(t.confidence)}">${sgn(t.confidence)}</b>last 5 vs expected</span>${t.series ? `<span><b>${h(t.series)}</b>series</span>` : ""}</div>
${t.form && t.form.length ? `<div class="mb8 form sm">${t.form.map(f => `<i class="${f[0]}" title="${f[0]} ${sgn(f[1], 0)} v ${h(f[2])}">${f[0]}</i>`).join("")}</div>` : ""}
${spotList(sides[side].mind, "mind", T(ab).short)}</div>`;
};
const bodyCol = (side, ab) => {
const t = g[side];
const inj = (t.injuries || []).length ? `<div class="mt8 hist">Injury list: ${t.injuries.map(i => `${h(i.name)} (${h(i.status)})`).join(", ")}</div>` : "";
return `<div><h3>${disc(ab, "sm")} ${h(T(ab).short)}</h3>
<div class="minifacts"><span><b>${t.b2b ? "0" : Math.min(t.rest, 9)}</b>days rest</span><span><b>${(t.km || 0).toLocaleString("en-GB")}</b>km travelled</span><span><b>${pct(t.missing)}</b>production missing</span></div>
${spotList(sides[side].physical, "body", T(ab).short)}${inj}</div>`;
};
const others = Object.entries(e.others || {}).map(([k, o]) => {
const act = res && res.box ? (res.box.home[k] ?? null) + (res.box.away[k] ?? null) : null;
return `<div class="panel"><h3>${h(o.label)}</h3><div class="stat-row"><span class="stat-big">${fx(o.total)}</span><span class="range">${h(T(A).abbr)} ${fx(o.away)} · ${h(T(H).abbr)} ${fx(o.home)}</span>${act != null && !isNaN(act) ? `<span class="actual">actual ${act}</span>` : ""}</div>
${linesList(o.lines, act, "Over")}<p class="sub small mt">Base ratings only.</p></div>`;
}).join("");
const box = res && res.box && res.box.home.fgm != null ? (() => {
const b = res.box, rows = [["FG%", b.away.fgm / b.away.fga * 100, b.home.fgm / b.home.fga * 100, 1], ["3PT made", b.away.tpm, b.home.tpm, 0], ["Rebounds", b.away.reb, b.home.reb, 0], ["Assists", b.away.ast, b.home.ast, 0], ["Turnovers", b.away.tov, b.home.tov, 0], ["Free throws", b.away.ftm, b.home.ftm, 0]];
return `<ul class="cmp">${rows.map(([l, va, vh, d]) => `<li><span class="lab">${l}</span><span class="v">${fx(va, d)}</span><span class="b"><span data-s="flex:${va};background:${ac}"></span><span data-s="flex:${vh};background:${hc}"></span></span><span class="v r">${fx(vh, d)}</span></li>`).join("")}</ul>`;
})() : "";
const tops = res && res.top ? `<div class="grid2">${[["away", A], ["home", H]].map(([s, ab]) => `<div class="panel"><h3>${disc(ab, "xs")} ${h(T(ab).short)} top scorers</h3><ul class="spots">${res.top[s].map(p => `<li><div class="sh"><span>${h(p.name)}</span><span class="num">${p.pts} pts · ${p.reb} reb · ${p.ast} ast</span></div></li>`).join("")}</ul></div>`).join("")}</div>` : "";
const news = g.kind === "estimate" && !g.news ? `<p class="note">Team news is only read for games in the next three days; availability here assumes full squads.</p>` : "";
const storyBits = [];
for (const [side, ab] of [["away", A], ["home", H]]) {
const t = g[side], miss = (t.missing_list || []).map(m => m.name).slice(0, 2);
if (miss.length && (t.missing || 0) >= 0.06) storyBits.push(`the ${T(ab).short} are without ${miss.join(" and ")}`);
if (t.b2b) storyBits.push(`the ${T(ab).short} played last night`);
}
const storyTxt = storyBits.length ? storyBits.slice(0, 3).join("; ") : "";
const big = res ? `<div class="gh-score num">${res.away_pts}<span>–</span>${res.home_pts}</div><p class="gh-sub">Final${res.ot ? ` · ${res.ot > 1 ? res.ot : ""}OT` : ""}</p>`
: g.live ? `<div class="gh-score num">${g.live.away_pts ?? 0}<span>–</span>${g.live.home_pts ?? 0}</div><p class="gh-sub live">${h(g.live.detail || "Live")}</p>`
: `<div class="gh-score num">${tipTime(g.tip)}</div><p class="gh-sub">${g.tip ? new Intl.DateTimeFormat("en-GB", { weekday: "long", day: "numeric", month: "long" }).format(new Date(g.tip)) : day(g.day)}</p>`;
const pa = 1 - e.win_home;
const [cA, cH] = teamCols(A, H);
const lg = ab => T(ab).logo ? `<img ${crest(T(ab).logo)} alt="">` : "";
const mid = res ? `<span class="sc num">${res.away_pts} – ${res.home_pts}</span><small>Final${res.ot ? ` · ${res.ot > 1 ? res.ot : ""}OT` : ""} · we said ${fx(e.away_pts, 0)} – ${fx(e.home_pts, 0)}</small>`
: g.live ? `<span class="sc num">${g.live.away_pts ?? 0} – ${g.live.home_pts ?? 0}</span><small class="live">${h(g.live.detail || "Live")}</small>`
: `<span class="sc num">${fx(e.away_pts, 0)} – ${fx(e.home_pts, 0)}</span><small>projected · ${g.tip ? new Intl.DateTimeFormat("en-GB", { weekday: "short", day: "numeric", month: "short" }).format(new Date(g.tip)) + " " + tipTime(g.tip) : day(g.day)}</small>`;
const meta = [kind, stypeLabel(g.stype) + series.replace(/<[^>]+>/g, ""), g.venue, g.national_tv ? "National TV" : "", g.rivalry ? "Division rivals" : ""].filter(Boolean).map(h).join(" · ");
const sec = (title, html) => html ? `<section class="panel2"><h2 class="h2t">${title}</h2>${html.replace(/<h2[^>]*>.*?<\/h2>/s, "")}</section>` : "";
const TABS = [["ov", "Overview"], ["pl", "Players"], ["mu", "Matchup"], ["rc", "Model and record"]];
app.innerHTML = `<div class="gp"><div class="wrap tn">${demoBanner()}
<section class="slab" id="gslab" data-a="${h(teamSet(A).bg)}" data-h="${h(teamSet(H).bg)}" aria-label="${h(T(A).short)} at ${h(T(H).short)}">
<div class="sl-t">${lg(A)}<div><h1><a href="#/team/${A}">${h(T(A).name || T(A).short)}</a></h1><small>${h(g.away.record || "")}${g.away.seed ? ` · ${h(g.away.conf)} #${g.away.seed}` : ""}</small></div><b class="pctb num">${pct(pa)}</b></div>
<div class="sl-m">${mid}${winBar(pa)}<small>${meta}</small></div>
<div class="sl-t r"><b class="pctb num">${pct(e.win_home)}</b><div><h1><a href="#/team/${H}">${h(T(H).name || T(H).short)}</a></h1><small>${h(g.home.record || "")}${g.home.seed ? ` · ${h(g.home.conf)} #${g.home.seed}` : ""}</small></div>${lg(H)}</div></section>
${storyTxt ? `<p class="tsub">${h(storyTxt.charAt(0).toUpperCase() + storyTxt.slice(1))}.</p>` : ""}${(() => { const f = g.first_est, now = e && e.win_home; if (res || !f || now == null || Math.abs(now - f.win_home) < 0.02) return "";
const fh = now >= 0.5, tm = T(fh ? H : A).short || (fh ? H : A), a0 = fh ? f.win_home : 1 - f.win_home, a1 = fh ? now : 1 - now, t0 = new Date(f.at.replace(/Z$/, ":00Z"));
return `<p class="gchg"><b>What changed:</b> our chance for the ${h(tm)} ${a1 > a0 ? "rose" : "fell"} from ${pct(a0)} (${t0.toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" })}) to <b>${pct(a1)}</b> as injury news and bookmaker prices came in. Details are under Matchup.</p>`; })()}
${!g.result && g.tip && new Date(g.tip) > Date.now() ? `<p class="gcal"><button type="button" class="btn2" data-ics>Add to calendar</button></p>` : ""}<div class="tabs2" role="tablist" aria-label="Game sections">${TABS.map(([k, l], i) => `<button type="button" role="tab" id="t-${k}" aria-controls="p-${k}" aria-selected="${i === 0}">${l}</button>`).join("")}</div>
<div role="tabpanel" id="p-ov" aria-labelledby="t-ov" class="tgrid">${scored}
<div class="tgrid tg2e"><section class="panel2"><h2 class="h2t">Score estimate</h2><div class="teampts"><div>${disc(A, "sm")}<b>${fx(e.away_pts, 0)}</b></div><div>${disc(H, "sm")}<b>${fx(e.home_pts, 0)}</b></div></div>
${marginChart(e, H, A, am)}<p class="sub small">Likely margins (±${fx(e.sd_margin)} points is one standard deviation).</p>
<div class="mt12 stat-row"><span class="sub">Total points</span><span class="stat-big">${fx(e.total, 0)}</span><span class="range" title="The middle 80% of simulated games land in this span.">likely ${fx(e.total - 1.28 * e.sd_total, 0)}–${fx(e.total + 1.28 * e.sd_total, 0)}</span>${at != null ? `<span class="actual">actual ${at}</span>` : ""}</div>
<details class="more mlines"><summary>Margin and total lines</summary><ul class="lines">${e.spread_lines.map(l => `<li class="${am == null ? "" : ((am > l.line) === (l.home_cover >= 0.5) ? "hit" : "miss")}"><span>${h(T(H).abbr)} by ${l.line}+</span><span class="bar"><span data-s="width:${l.home_cover * 100}%"></span></span><span class="pct">${pct(l.home_cover)}</span></li>`).join("")}</ul>${linesList(e.total_lines, at, "Over")}
<p class="sub small mt">Base ${fx(e.base.total, 0)} · rest, travel and injuries ${sgn(e.physical.total)} · mood and motivation ${sgn(e.mind.total)}${e.level_total ? ` · league scoring this season ${sgn(e.level_total)}` : ""}</p></details><div id="fcall"></div></section>
<section class="panel2"><h2 class="h2t">Why</h2>${(() => { const li = r => `<li>${h(r.replace(/, in a game of about \d+ points\./, ", before tonight's adjustments."))}</li>`, bl = g.reasoning.filter(r => /^Bottom line/.test(r)), rest = g.reasoning.filter(r => !/^Bottom line/.test(r)), top = [...bl, ...rest].slice(0, 3), more = [...bl, ...rest].slice(3); return `<ul class="why">${top.map(li).join("")}</ul>${more.length ? `<details class="why-more"><summary>${more.length} more reason${more.length > 1 ? "s" : ""}</summary><ul class="why">${more.map(li).join("")}</ul></details>` : ""}`; })()}</section></div>
${!res && (g.live || new Date(g.tip) <= new Date()) && simStory(g) ? `<details class="sim-pre"><summary>What decides it, from the simulations before tip-off</summary>${simStory(g)}</details>` : simStory(g)}${box ? sec("Box score", box) : ""}${tops ? sec("Top scorers", tops) : ""}${topPlayers(g)}</div>
<div role="tabpanel" id="p-pl" aria-labelledby="t-pl" class="tgrid" hidden>${playersSection(g)}</div>
<div role="tabpanel" id="p-mu" aria-labelledby="t-mu" class="tgrid" hidden>${sec("Player matchups: likely starters paired by role", matchupSection(g))}
<section class="panel2" id="gdvp" hidden></section>
<section class="panel2"><h2 class="h2t">Rest, travel and availability</h2>${news}<div class="body grid2">${bodyCol("away", A)}${bodyCol("home", H)}</div></section>
<section class="panel2"><h2 class="h2t">Mood and motivation</h2><div class="mind grid2">${mindCol("away", A)}${mindCol("home", H)}</div></section>${sec("Head to head: recent meetings", h2hSection(g))}</div>
<div role="tabpanel" id="p-rc" aria-labelledby="t-rc" class="tgrid" hidden><div id="howdoing"></div>${sec("Quarters and halves", quartersSection(g, res))}${sec("Simulations: how tonight could play out", simSection(g))}
<section class="panel2"><h2 class="h2t">How the number was built: points on the margin</h2>${buildRows(g)}
<p class="sub small mt">Win chance with mood and motivation: <b>${pct(Math.max(e.win_home, 1 - e.win_home))}</b> ${h(T(e.win_home >= 0.5 ? H : A).abbr)} · without it: <b>${pct(e.win_home_nomind >= 0.5 ? e.win_home_nomind : 1 - e.win_home_nomind)}</b> ${h(T(e.win_home_nomind >= 0.5 ? H : A).abbr)} · plain averages: <b>${pct(Math.max(e.baseline.win_home, 1 - e.baseline.win_home))}</b> ${h(T(e.baseline.win_home >= 0.5 ? H : A).abbr)}</p></section>
${others ? sec("Other numbers", `<div class="grid">${others}</div>`) : ""}
${g.analyst ? sec("Analyst view", `<p class="call">${h(g.analyst.text || g.analyst.overall || "")}</p>`) : ""}
${g.made_at ? `<p class="tsub">Estimate made ${ago(g.made_at)}.</p>` : ""}</div>
</div></div>`;
{ const gd = document.getElementById("gdvp"); if (gd && !res) get("dvp.json").then(d => { const x = [[A, H], [H, A]].map(([o, f]) => { const p = posTable(d, o, "attack") + posTable(d, f, "teams"); return p && `<div>${p}</div>`; }).join(""); if (!x) return;
gd.innerHTML = `<h2 class="h2t">Attack and defence by position <span class="tsub">last ${d.n} games, rank of 30</span></h2><div class="grid2">${x}</div><p class="tsub mt8">${POS_NOTE} Our projections already account for this.</p>`; gd.hidden = false; }).catch(() => {}); }
need("js/fan.js").then(() => { const x = document.getElementById("fcall"); if (x && window.fanCall) fanCall(x, g, res); }).catch(() => {});
app.querySelectorAll(".ss-e").forEach(x => { x.style.setProperty("--pw", x.dataset.pw + "%"); x.style.setProperty("--c", x.dataset.c); });
{ const sl = document.getElementById("gslab"); sl.style.setProperty("--a", sl.dataset.a); sl.style.setProperty("--h", sl.dataset.h); sizeBars(sl);
const ic = app.querySelector("[data-ics]"); if (ic) ic.onclick = () => icsFile(g);
const tl = app.querySelector(".tabs2"); tl.addEventListener("click", ev => { const b = ev.target.closest("[role=tab]"); if (!b) return;
const all = [...tl.querySelectorAll("[role=tab]")], from = all.findIndex(x => x.getAttribute("aria-selected") === "true"), to = all.indexOf(b);
if (!REDUCED && from >= 0 && from !== to) requestAnimationFrame(() => { const pn = document.getElementById(b.getAttribute("aria-controls")); if (pn) pn.animate([{ transform: `translateX(${to > from ? 28 : -28}px)`, opacity: 0 }, { transform: "none", opacity: 1 }], { duration: 240, easing: "cubic-bezier(.2,.8,.2,1)" }); });
tl.querySelectorAll("[role=tab]").forEach(x => { const on = x === b; x.setAttribute("aria-selected", on); document.getElementById(x.getAttribute("aria-controls")).hidden = !on; }); });
tl.addEventListener("keydown", ev => { if (!["ArrowLeft", "ArrowRight"].includes(ev.key)) return; const t = [...tl.querySelectorAll("[role=tab]")], i = t.findIndex(x => x.getAttribute("aria-selected") === "true"), n = t[(i + (ev.key === "ArrowRight" ? 1 : t.length - 1)) % t.length]; n.click(); n.focus(); }); }
get("accuracy.json").then(a => {  // how chances like this one have done, from the frozen live record
const el = document.getElementById("howdoing"), cal = a && a.live && a.live.calibration, wp = e && e.win_home;
if (!el || !cal || !cal.length || wp == null) return;
const fav = Math.max(wp, 1 - wp), band = cal.filter(b => b.n >= 10).reduce((x, b) => (Math.abs(b.p - fav) < Math.abs(x.p - fav) ? b : x));
const won = Math.round(band.hit * band.n), gv = a.games_vs_pin && a.games_vs_pin.margin;
el.innerHTML = `<section class="panel2"><h2 class="h2t">How chances like this have done</h2>
<p>When we gave the favourite about <b>${pct(band.p)}</b>, it won <b>${won} of ${band.n}</b> games (${pct(band.hit)}). This season we called the winner in <b>${pct(a.live.hit)}</b> of ${a.live.n} games${gv ? `, and our margin was closer than the bookmakers' spread in ${gv.closer} of ${gv.n}` : ""}.</p>
<p class="sub small">Estimates frozen at tip-off and never changed. <a href="#/accuracy">Full record</a></p></section>`;
}).catch(() => {});
if (!res && (g.live || new Date(g.tip) <= new Date())) {  // in play: live projections every 45 seconds
document.getElementById("gslab").insertAdjacentHTML("afterend", `<div><section class="section" id="livepj"><p class="sub">Loading live projections…</p></section></div>`);
liveTickGame(g);
liveTimer = setInterval(() => liveTickGame(g), 45000);
}
}
/* What decides it (2026-12-12): plain buckets from the same pre-game simulations - how it ends, each side's win
   chance when a key player has a big night, and the single most typical run. Shares of runs, not picks. */
function simStory(g) {
const S = g.sim; if (!S || !S.ends) return "";
const H = g.home.abbr, A = g.away.abbr, nm = {};
for (const sd of ["home", "away"]) for (const x of (g.players || {})[sd] || []) nm[x.id] = x.name;
const last = n => (n || "").split(" ").slice(1).join(" ") || n;
const E = S.ends, end = [[`${T(A).short} by 10+`, E.away10, A], [`${T(A).short} by 1–9`, E.away1, A], [`${T(H).short} by 1–9`, E.home1, H], [`${T(H).short} by 10+`, E.home10, H]];
const ends = `<div class="ss-ends">${end.map(([l, p, ab]) => `<div class="ss-e" data-pw="${Math.round(p * 100)}" data-c="${h(teamInk(ab))}"><span>${h(l)}</span><b class="num">${pct(p)}</b><i></i></div>`).join("")}</div>`;
const SL = { pts: "scores", tpm: "makes" }, SU = { pts: "", tpm: " threes" };
const cond = ["away", "home"].map(sd => { const ab = sd === "home" ? H : A, cs = (S.cond || []).filter(c => c.side === sd && nm[c.id] && Math.abs(c.win_if - c.win) >= 0.03).sort((x, y) => Math.abs(y.win_if - y.win) - Math.abs(x.win_if - x.win)).slice(0, 3);
  if (!cs.length) return ""; return `<li><b>${h(T(ab).short)}: ${pct(cs[0].win)} overall</b><ul>${cs.map(c => `<li><b class="num">${pct(c.win_if)}</b> when ${h(last(nm[c.id]))} ${SL[c.stat]} ${c.thr}+${SU[c.stat]} <span class="tsub">(happens in ${pct(c.p)} of runs)</span></li>`).join("")}</ul></li>`; }).join("");
const ty = S.typical, line = r => `<li><a href="#/player/${h(r.id)}">${h(nm[r.id] || "")}</a> <span class="num">${r.pts} pts, ${r.reb} reb, ${r.ast} ast</span></li>`;
const typ = ty && ty.box ? `<div class="ss-ty"><p class="ss-fs num">${h(T(A).short)} ${ty.away} – ${ty.home} ${h(T(H).short)}${ty.ot ? " (OT)" : ""}</p><div class="grid2"><ul class="ss-bx">${ty.box.filter(r => r.side === "away" && nm[r.id]).map(line).join("")}</ul><ul class="ss-bx">${ty.box.filter(r => r.side === "home" && nm[r.id]).map(line).join("")}</ul></div><p class="tsub">One run, the one closest to the middle margin and total. Not a forecast of exact lines; the shares above are the signal.</p></div>` : "";
return `<section class="panel2" id="sstory"><h2 class="h2t">What decides it <span class="tsub">from ${S.n.toLocaleString("en-GB")} simulations before tip-off</span></h2>
<h3 class="ss-h">How it ends</h3>${ends}${cond ? `<h3 class="ss-h">Win chance by what happens</h3><ul class="ss-c">${cond}</ul>` : ""}${typ ? `<h3 class="ss-h">The most typical game</h3>${typ}` : ""}</section>`;
}
function simSection(g) {
const S = g.sim;
if (!S) return "";
const H = g.home.abbr, A = g.away.abbr, aw = 1 - S.home_win;
const fav = S.home_win >= 0.5 ? H : A, dog = fav === H ? A : H;
const bFav = fav === H ? S.blowout_home : S.blowout_away, bDog = fav === H ? S.blowout_away : S.blowout_home;
const story = [
S.close >= 0.33 ? "A tight one in many runs: about a third finish within five points" : `Most runs are settled by more than five points`,
`the ${T(fav).short} pull clear by 15+ in ${pct(bFav)} of them${bDog >= 0.05 ? `, the ${T(dog).short} in ${pct(bDog)}` : ""}`,
S.ot >= 0.04 ? `overtime in about ${Math.round(S.ot * 100)} of every 100` : "",
].filter(Boolean).join("; ") + ".";
const ed = S.margin_hist.edges, ps = S.margin_hist.p, mx = Math.max(...ps);
const lab = i => i === 0 ? `${T(A).abbr} 30+` : i === ps.length - 1 ? `${T(H).abbr} 30+` : (() => { const lo = ed[i - 1], hi = ed[i]; return hi <= 0 ? `${T(A).abbr} ${-hi}–${-lo}` : `${T(H).abbr} ${lo}–${hi}`; })();
const bars = ps.map((p, i) => { const homeSide = i > 0 && ed[i - 1] >= 0; return `<div class="sb" title="${h(lab(i))}: ${pct(p)}"><span data-s="height:${(p / mx) * 100}%;background:${teamInk(homeSide ? H : A)}"></span><em>${i % 2 ? "" : h(lab(i).replace(/^\S+ /, ""))}</em></div>`; }).join("");
const nameOf = {};
for (const side of ["home", "away"]) for (const x of (g.players || {})[side] || []) nameOf[x.id] = { name: x.name, side };
const rows = side => Object.entries(S.players).filter(([id]) => (nameOf[id] || {}).side === side)
.sort((a, b) => b[1].min[1] - a[1].min[1]).slice(0, 7).map(([id, r]) => {
const rng = st => `<b class="num">${fx(r[st][1], 0)}</b> <span class="num">${fx(r[st][0], 0)}–${fx(r[st][2], 0)}</span>`;
const ln = Object.entries(r.lines || {}).map(([st, v]) => `${STATS_SHORT[st] || st} ${v.line}: <b>${pct(v.over)}</b>`).join(" · ");
return `<tr><td><a href="#/player/${h(id)}">${h(nameOf[id].name)}</a>${r.p_play < 0.95 ? ` <span class="chip warn">plays in ${pct(r.p_play)}</span>` : ""}</td><td>${rng("min")}</td><td>${rng("pts")}</td><td>${rng("reb")}</td><td>${rng("ast")}</td><td class="small">${ln || "–"}</td></tr>`;
}).join("");
const tbl = (side, ab) => `<div><h4>${disc(ab, "sm")} ${h(T(ab).short)}</h4><table class="simt"><thead><tr><th>Player</th><th>Minutes</th><th>Points</th><th>Rebounds</th><th>Assists</th><th>Clears the line</th></tr></thead><tbody>${rows(side)}</tbody></table></div>`;
return `<section class="section"><h2>How tonight plays out <span class="sub">${S.n.toLocaleString("en-GB")} simulations of this game before tip-off</span></h2>
<div class="panel">
<p class="sim-story">${h(story)}</p>
<div class="sim-tiles">
<div><p class="k">${h(T(A).short)} win</p><p class="v num">${pct(aw)}</p></div>
<div><p class="k">${h(T(H).short)} win</p><p class="v num">${pct(S.home_win)}</p></div>
<div><p class="k">Within 5 points</p><p class="v num">${pct(S.close)}</p></div>
<div><p class="k">Blowout (15+)</p><p class="v num">${pct(S.blowout_home + S.blowout_away)}</p></div>
<div><p class="k">Overtime</p><p class="v num">${pct(S.ot)}</p></div>
<div><p class="k" title="The middle 80% of simulated games land in this span.">Total, likely span</p><p class="v num">${fx(S.total[0], 0)}–${fx(S.total[2], 0)}</p></div>
</div>
<div class="sim-hist">${bars}</div>
<p class="sub small">Final margins across the runs (left: ${h(T(A).short)} win, right: ${h(T(H).short)} win).</p>
<div class="sim-players">${tbl("away", A)}${tbl("home", H)}</div>
<p class="sub small">Bold: the typical run. After it: the middle 80% of runs. "Clears the line": share of runs above the nearest fixed line under his projection, counting only runs where he plays.</p>
</div></section>`;
}
function matchupSection(g) {
const M = g.matchup;
if (!M || !(M.slots || []).length) return "";
const H = g.home.abbr, A = g.away.abbr;
const v = (x, d = 1) => x === null || x === undefined ? "–" : fx(x, d);
const p3 = x => x ? `${Math.round(x * 100)}%` : "–";
const body = (pl) => {
const s = pl.per36 || {};
return `<div class="mu-p"><p class="mu-n">${plink(pl.id, pl.name)} <span class="sub">${h(pl.pos || "")}</span></p>
<p class="mu-phys small">${[pl.height, pl.weight_lb ? `${Math.round(pl.weight_lb)} lb` : "", pl.age ? `${pl.age} yrs` : "", pl.exp !== null && pl.exp !== undefined ? `${pl.exp} seasons` : ""].filter(Boolean).map(h).join(" · ") || '<span class="sub">size not in yet</span>'}</p>
<p class="mu-load small">Last 7 days: <b>${v(pl.min7, 0)}</b> min in ${v(pl.g7, 0)} games${pl.rest_days === 0 ? ' · <span class="chip warn">played yesterday</span>' : pl.rest_days !== null && pl.rest_days !== undefined ? ` · ${pl.rest_days} days rest` : ""}</p>
<table class="mu-t"><tr><td>PTS</td><td>REB</td><td>AST</td><td>3P%</td><td>TS%</td><td>TOV</td><td>STL+BLK</td></tr>
<tr><td class="num">${v(s.pts)}</td><td class="num">${v(s.reb)}</td><td class="num">${v(s.ast)}</td><td class="num">${p3(pl.p3)}</td><td class="num">${p3(pl.ts)}</td><td class="num">${v(s.tov)}</td><td class="num">${v(pl.stocks36)}</td></tr></table></div>`;
};
const tm = (t, ab) => t ? `${disc(ab, "xs")} ${h(T(ab).short)}: ${[t.height ? `avg ${t.height}` : "", t.weight_lb ? `${Math.round(t.weight_lb)} lb` : "", t.age ? `${fx(t.age, 1)} yrs` : "", `${fx(t.min7, 0)} min last 7 days`, t.p3 ? `3P ${p3(t.p3)}` : ""].filter(Boolean).map(h).join(" · ")}` : "";
return `<section class="section"><h2>Player matchups <span class="sub">likely starters paired by role: size, age, workload and skills</span></h2>
<div class="panel">
<p class="small">${tm(M.teams.away, A)}<br>${tm(M.teams.home, H)}</p>
${M.slots.map(sl => `<div class="mu-row"><div>${body(sl.away)}</div><div class="mu-vs">vs</div><div>${body(sl.home)}</div>
${(sl.edges || []).length ? `<ul class="mu-e small">${sl.edges.map(e => `<li>${h(e)}</li>`).join("")}</ul>` : ""}</div>`).join("")}
<p class="sub small">Per 36 minutes, this season. TS%: points per shot attempt, free throws included. Size and age from ESPN rosters. Pairing is by role (guards, forwards, centers), not a promise of who guards whom.</p>
</div></section>`;
}
function playersSection(g) {
const H = g.home.abbr, A = g.away.abbr;
if (g.players) {
const tbl = (side, ab) => {
const rows = g.players[side] || [];
if (!rows.length) return `<p class="sub">No rotation data yet.</p>`;
const pp = p => p.p_play == null ? 1 : p.p_play;
const ord = [...rows.filter(p => !p.out && pp(p) >= 0.5), ...rows.filter(p => !p.out && pp(p) < 0.5), ...rows.filter(p => p.out)];
const ex = k => rows.filter(p => !p.out).reduce((t, p) => t + (p[k] || 0) * pp(p), 0);
return `<div class="tscroll"><table class="ptable"><tr><th>${disc(ab, "xs")} ${h(T(ab).short)}</th><th class="n">MIN</th><th class="n">PTS</th><th class="n">REB</th><th class="n">AST</th><th class="n">3PM</th><th class="n">STL</th><th class="n">BLK</th><th class="n">PRA</th></tr>
${ord.map((p, i) => p.out ? `<tr class="out"><td class="nm">${plink(p.id, p.name)}<span class="ptag out">${h(p.status || "Out")}</span></td><td class="n" colspan="8">${h(p.detail || "")}</td></tr>`
: `<tr${pp(p) < 0.5 ? ' class="unlikely"' : ""}><td class="nm">${shot(p.id)}${plink(p.id, p.name)}<span class="sub">${h(p.pos || "")}</span>${pp(p) < 0.95 ? `<span class="ptag q">plays ${pct(pp(p))}</span>` : ""}${newsTag(p.news)}${p.status ? `<span class="ptag q">${h(p.status)}</span>` : ""}${p.lineup ? `<span class="ptag${p.lineup === "starting" ? "" : " q"}">${p.lineup === "starting" ? "Starting" : "Not starting"}</span>` : ""}${p.sit ? `<span class="ptag" title="Before any news: how often a key player in this spot sits (measured). Used in the team-strength estimate until the injury report is in.">Sits ${Math.round(p.sit * 100)}% in this spot</span>` : ""}${(p.spots || []).filter(x => ["former_team", "returning", "contract_year", "without", "vs_opp"].includes(x.key) || (x.key === "hot")).map(x => `<span class="ptag" title="${h(x.text)}">${h(x.label)}</span>`).join("")}</td>
<td class="n">${fx(p.min, 0)}</td><td class="n hl">${fx(p.pts)}${rg(p, "pts")}</td><td class="n">${fx(p.reb)}${rg(p, "reb")}</td><td class="n">${fx(p.ast)}${rg(p, "ast")}</td><td class="n">${fx(p.tpm)}</td><td class="n">${fx(p.stl)}</td><td class="n">${fx(p.blk)}</td><td class="n">${fx(p.pra)}</td></tr>`).join("")}
<tr class="ttot"><td class="nm">Team, expected<span class="sub">weighted by chance of playing</span></td><td class="n">${fx(ex("min"), 0)}</td><td class="n hl">${fx(ex("pts"))}</td><td class="n">${fx(ex("reb"))}</td><td class="n">${fx(ex("ast"))}</td><td class="n">${fx(ex("tpm"))}</td><td class="n">${fx(ex("stl"))}</td><td class="n">${fx(ex("blk"))}</td><td class="n">${fx(ex("pra"))}</td></tr></table></div>
<details class="more"><summary>Over/under chances for every player</summary>${rows.filter(p => !p.out && p.lines).map(p => `<h3 class="mt12">${h(p.name)}</h3>${linesBlock(p.lines)}`).join("")}</details>`;
};
return `<section class="section"><h2>Player projections <span class="sub">each line assumes the player plays · ${g.kind === "estimate" ? "updated until tip-off" : "as frozen"}</span></h2><div class="grid2"><div>${tbl("away", A)}</div><div>${tbl("home", H)}</div></div></section>`;
}
if (g.players_actual) {
const tbl = (side, ab) => `<div class="tscroll"><table class="ptable"><tr><th>${disc(ab, "xs")} ${h(T(ab).short)}</th><th class="n">MIN</th><th class="n">PTS</th><th class="n">Proj</th><th class="n">REB</th><th class="n">AST</th><th class="n">3PM</th><th class="n">+/-</th></tr>
${(g.players_actual[side] || []).map(p => `<tr><td class="nm">${shot(p.id)}${plink(p.id, p.name)}<span class="sub">${h(p.pos || "")}</span></td><td class="n">${p.min}</td><td class="n hl">${p.pts}</td><td class="n sub">${p.proj ? fx(p.proj.pts) : "–"}</td><td class="n">${p.reb}</td><td class="n">${p.ast}</td><td class="n">${p.tpm}</td><td class="n">${sgn(p.pm, 0)}</td></tr>`).join("")}</table></div>`;
return `<section class="section"><h2>Players <span class="sub">result, with the model-check projection</span></h2><div class="grid2"><div>${tbl("away", A)}</div><div>${tbl("home", H)}</div></div></section>`;
}
return "";
}
function quartersSection(g, res) {
if (!g.quarters) return "";
const H = T(g.home.abbr).abbr, A = T(g.away.abbr).abbr;
return `<section class="section"><h2>Quarters and halves <span class="sub">from each team's usual scoring by quarter</span></h2><div class="tscroll"><table class="qtable"><tr><th>Period</th><th class="n">${h(A)}</th><th class="n">${h(H)}</th><th class="n">Total</th><th class="n">${h(H)} wins it</th><th>Over chances</th></tr>
${g.quarters.map(q => `<tr><td>${h(q.name)}</td><td class="n">${fx(q.away)}</td><td class="n">${fx(q.home)}</td><td class="n"><b>${fx(q.total)}</b></td><td class="n">${pct(q.win_home)}</td><td class="sub small">${q.lines.map(l => `${l.line}: ${pct(l.over)}`).join(" · ")}</td></tr>`).join("")}</table></div></section>`;
}
function h2hSection(g) {
if (!g.h2h || !g.h2h.length) return "";
return `<section class="section"><h2>Head to head <span class="sub">last ${g.h2h.length} meetings</span></h2><ul class="h2hlist">${g.h2h.map(m => {
const hw = m.home_pts > m.away_pts;
return `<li><span>${m.season === g.season ? `<a href="#/game/${m.id}">${day(m.day)}</a>` : day(m.day)} · ${m.season - 1}-${String(m.season).slice(2)}${m.stype === 3 ? " playoffs" : ""}</span><span>${h(T(m.away).abbr)} <b class="${hw ? "" : "up"}">${m.away_pts}</b> – <b class="${hw ? "up" : ""}">${m.home_pts}</b> ${h(T(m.home).abbr)}</span></li>`;
}).join("")}</ul></section>`;
}
/* ---------------------------------------------------------------- accuracy */
function calibSvg(cal, all) {  // all: chances from 0 to 100% (players); otherwise a favourite's, from 50%
if (!cal || !cal.length) return "";
const lo = all ? 0 : .5, bt = all ? 0 : .3, tk = all ? [0, .25, .5, .75, 1] : [.5, .75, 1], top = Math.max(...cal.map(c => c.n));
const W = 310, H = 230, p = 42, x = v => p + (v - lo) / (1 - lo) * (W - 2 * p), y = v => H - p - (v - bt) / (1 - bt) * (H - 2 * p);
return `<svg class="calib" viewBox="0 0 ${W} ${H}" role="img" aria-label="${h(`What we said and how often it came true: ${cal.map(c => `${pct(c.p)} said, ${pct(c.hit)} came`).join("; ")}`)}"><line x1="${x(lo)}" y1="${y(lo)}" x2="${x(1)}" y2="${y(1)}" stroke="var(--line)" stroke-width="2" stroke-dasharray="4 4"/>
${cal.map(c => `<circle cx="${x(c.p)}" cy="${y(c.hit)}" r="${all ? 3 + 5 * Math.sqrt(c.n / top) : 3 + Math.sqrt(c.n) / 2}" fill="var(--accent)" opacity=".75"><title>${pct(c.p)} said, ${pct(c.hit)} happened (${c.n})</title></circle>`).join("")}
<line x1="${p}" y1="${H - p}" x2="${W - p}" y2="${H - p}" stroke="var(--muted)"/><line x1="${p}" y1="${p}" x2="${p}" y2="${H - p}" stroke="var(--muted)"/>
${tk.map(v => `<text class="ct" x="${x(v)}" y="${H - p + 17}" text-anchor="middle">${pct(v)}</text>`).join("")}
${tk.map(v => `<text class="ct" x="${p - 5}" y="${y(v) + 5}" text-anchor="end">${pct(v)}</text>`).join("")}
<text class="ct" x="${W / 2}" y="${H - 3}" text-anchor="middle">${all ? "the chance we gave" : "favourite's estimated chance"}</text></svg>`;
}
function duel(rows, key, d = 3) {
const vals = rows.map(r => r[1] && r[1][key]).filter(v => v != null);
if (!vals.length) return "";
const mx = Math.max(...vals);  // bars start at zero: a small gap has to look small
return `<div class="duel">${rows.filter(r => r[1] && r[1][key] != null).map(([lab, o, col]) => {
const v = o[key];
const w = mx ? 100 * v / mx : 0;
return `<div class="row"><span>${lab}</span><span class="bar" data-s="width:${w}%;background:${col}"></span><span class="d">${key === "hit" ? pct(v) : fx(v, d)}</span></div>`;
}).join("")}</div>`;
}
function factorTable(f, target) {
const rows = f.filter(r => r.target === target);
return `<div class="tscroll"><table><tr><th>Factor</th><th>Per unit</th><th class="n">Points</th><th class="n">±</th><th class="n">Games</th><th>Evidence</th></tr>
${rows.map(r => `<tr><td><span class="mk" data-s="background:${r.layer === "mind" ? "var(--mind)" : "var(--body)"}"></span>${h(r.label)}</td><td class="sub small">${h(r.means)}</td><td class="n ${effCls(r.pts)}">${sgn(r.pts, 2)}</td><td class="n">${r.se == null ? "–" : fx(r.se, 2)}</td><td class="n">${r.n.toLocaleString("en-GB")}</td><td>${ev(r.evidence)}</td></tr>`).join("")}</table></div>`;
}
/* our player projections against the bookmakers' last lines, scored every night (pipeline/vsmarket.py) */
function vsMarketHtml(v) {
if (!v || !v.n) return "";
const name = { pts: "Points", reb: "Rebounds", ast: "Assists", tpm: "Threes", pra: "Pts+reb+ast" }, R = Object.entries(v.by_stat), N = x => x.toLocaleString("en-US");
const [n, w, ask] = R.reduce((s, [, r]) => r.priced ? [s[0] + r.priced, s[1] + r.priced_wins, s[2] + r.priced * r.need] : s, [0, 0, 0]);  // lines with a stored price
return `<section class="section" id="vs-market"><h2>Player projections vs the bookmakers' line <span class="sub">${N(v.n)} lines, ${v.games} games since ${h(longDay(v.since))}</span></h2>
<div class="rs-sum">
<div class="tile"><p class="k">Average miss</p><p class="v num">${fx(v.mae_ours, 2)} <span class="fs16 sub">vs ${fx(v.mae_line, 2)}</span></p><p class="sub small">ours vs the line's, lower is better</p></div>
<div class="tile"><p class="k">When we disagree with the line</p><p class="v num">${pct(v.lean_wins / v.lean)}</p><p class="sub small">our side came in ${N(v.lean_wins)} of ${N(v.lean)} times</p></div>
${n ? `<div class="tile"><p class="k">Enough for the price?</p><p class="v num ${w > ask ? "up" : ""}">${w > ask ? "Yes" : "No"}</p><p class="sub small">${pct(w / n)} came in, the prices asked for ${pct(ask / n)} (${N(n)} priced lines)</p></div>` : ""}
</div>
<div class="tscroll"><table><tr><th>Stat</th><th class="n">Lines</th><th class="n">Our miss</th><th class="n">Line's miss</th><th class="n">Our side</th>${n ? `<th class="n" title="On lines with a stored price: how often our side came in, and how often the price needed it to">Priced: got / asked</th>` : ""}</tr>
${R.map(([k, r]) => `<tr><td>${name[k] || h(k)}</td><td class="n">${N(r.n)}</td><td class="n ${r.mae_ours < r.mae_line ? "up" : ""}">${fx(r.mae_ours, 2)}</td><td class="n">${fx(r.mae_line, 2)}</td><td class="n">${r.lean ? pct(r.lean_wins / r.lean) : "–"}</td>${n ? `<td class="n">${r.priced ? `${pct(r.priced_wins / r.priced)} / ${pct(r.need)}` : "–"}</td>` : ""}</tr>`).join("")}</table></div>
<p class="note small">Frozen at tip-off, against the last line before it.</p></section>`;
}
/* the chances on player pages, and how often they came true (pipeline/player_record.py) */
function chancesHtml(p) {
const c = p && p.chances, r = p && p.ranges;
if (!c || c.n < 1000) return "";
const N = x => x.toLocaleString("en-US"), big = c.bands.filter(b => b.n >= 300), off = Math.max(...big.map(b => Math.abs(b.hit - b.p))), hi = big[big.length - 1];
return `<section class="section" id="player-chances"><h2>Player chances: said and came <span class="sub">${N(c.n)} chances, ${c.games} games since ${h(longDay(c.since))}</span></h2><div class="grid"><div class="panel">${calibSvg(c.bands, true)}<p class="sub small">On the line: it happened as often as we said.</p></div>
<div class="panel"><h3>${off < 0.02 ? "Under 2 points" : fx(100 * off, 1) + " points"} off at most</h3><p class="sub">What we put at about ${pct(hi.p)} came true ${pct(hi.hit)} of the time (${N(hi.n)} chances).</p>${r ? `<p class="v num fs30">${pct(r.inside)}</p><p class="sub small">of ${N(r.n)} results fell inside the range we gave; we aim for 90%</p>` : ""}</div>
<details class="bands ${innerWidth > 900 ? "panel\" open" : "howto\""}><summary>All ${c.bands.length} bands</summary><table><tr><th class="n">We said</th><th class="n">It came</th><th class="n">Chances</th></tr>${c.bands.map(b => `<tr><td class="n">${pct(b.p)}</td><td class="n">${pct(b.hit)}</td><td class="n">${N(b.n)}</td></tr>`).join("")}</table></details></div></section>`;
}
async function accuracy() {
const a = await get("accuracy.json");
let hp = {};  // which optional parts of the data update are failing (pipeline/health.py)
try { hp = ((await get("health.json")) || {}).parts || {}; } catch (e) { hp = {}; }
const hk = Object.keys(hp);
const healthLine = `<p class="sub small">${hk.length ? "⚠ Not working right now: " + hk.map(k => `${h(k)} (${hp[k].runs} updates in a row)`).join(", ") : "All data feeds working."}</p>`;
setTitle("Track record");
const bt = a.backtest;
let verdict = "";
if (bt && bt.test) {
const d = bt.test.no_mind.brier - bt.test.full.brier;
const dm = bt.test.no_mind.mae_margin - bt.test.full.mae_margin;
verdict = `<p class="verdict"><b>Does mood and motivation help?</b> In the ${bt.test_season - 1}-${String(bt.test_season).slice(2)} test season it ${d > 0.0005 ? "improved" : d < -0.0005 ? "worsened" : "barely changed"} the win-chance score (Brier ${fx(bt.test.no_mind.brier, 4)} → ${fx(bt.test.full.brier, 4)}) and ${dm >= 0 ? "cut" : "added to"} the average margin miss by ${fx(Math.abs(dm), 2)} points. Its factors are sized from past games and shrunk towards zero, so a spot that history doesn't support can't move the estimate much.</p>`;
}
const rowsFor = o => o ? [["Full model", o.full || o, "var(--accent)"], ["Without mood factors", o.no_mind || (o.brier_nomind != null ? { brier: o.brier_nomind, mae_margin: o.mae_m_nomind } : null), "var(--mind)"], ["Base ratings only", o.base_only, "var(--base)"], ["Plain averages", o.plain_average || (o.brier_base != null ? { brier: o.brier_base, mae_margin: o.mae_m_base, mae_total: o.mae_t_base } : null), "var(--v-dim)"]] : [];
const less = (o, k) => { const f = (o.full || o)[k], p = (o.plain_average || {})[k]; return f && p ? `: ${pct(Math.abs(1 - f / p), 1)} ${f < p ? "less" : "more"} error than plain averages` : ", lower is better"; };
const liveO = a.live ? { full: { brier: a.live.brier, hit: a.live.hit, mae_margin: a.live.mae_m, mae_total: a.live.mae_t }, no_mind: { brier: a.live.brier_nomind, mae_margin: a.live.mae_m_nomind }, plain_average: { brier: a.live.brier_base, mae_margin: a.live.mae_m_base, mae_total: a.live.mae_t_base } } : null;
const chkO = a.checks ? { full: { brier: a.checks.brier, hit: a.checks.hit, mae_margin: a.checks.mae_m, mae_total: a.checks.mae_t }, no_mind: { brier: a.checks.brier_nomind, mae_margin: a.checks.mae_m_nomind }, plain_average: { brier: a.checks.brier_base, mae_margin: a.checks.mae_m_base, mae_total: a.checks.mae_t_base } } : null;
const block = (title, o, n, note, cal) => o ? `<section class="section"><h2>${title} <span class="sub">${n} games</span></h2>${note ? `<p class="sub">${note}</p>` : ""}
<div class="grid"><div class="panel"><h3>Win chances</h3><p class="sub small">Win-chance score (Brier)${less(o, "brier")}</p>${duel(rowsFor(o), "brier", 4)}<p class="sub small mt">Winners called (share of games where the favourite won)</p>${o.full && o.full.hit != null ? `<div class="duel"><div class="row"><span>Full model</span><span class="bar" data-s="width:${Math.round(o.full.hit*100)}%;background:var(--accent)"></span><span class="d">${n ? Math.round(o.full.hit * n) + "/" + n + " · " : ""}${pct(o.full.hit)}</span></div></div>` : ""}${o.full && o.no_mind && o.full.brier != null && o.no_mind.brier != null && Math.abs(o.full.brier - o.no_mind.brier) < 0.0015 ? `<p class="sub small mt">Without the mood-and-motivation layer the score is about the same (${fx(o.no_mind.brier, 4)} vs ${fx(o.full.brier, 4)}): that layer has not proven itself yet.</p>` : ""}</div>
<div class="panel"><h3>Margin</h3><p class="sub small">Average miss in points${less(o, "mae_margin")}</p>${duel(rowsFor(o), "mae_margin", 2)}<p class="sub small mt">Total points, average miss${less(o, "mae_total")}</p>${duel(rowsFor(o), "mae_total", 2)}</div>
${cal ? `<div class="panel"><h3>Calibration</h3><p class="sub small">When the favourite was given X%, how often did it win? Dots on the line = honest chances.</p>${calibSvg(cal)}</div>` : ""}</div></section>` : "";
const mplot = a.recent && a.recent.length >= 5 ? `<section class="panel"><h3>Our margins against the real ones</h3><p class="sub small">Each dot is one of the last ${a.recent.length} games: our projected home margin across, the final one up. Green: we called the winner. Dots near the dashed line: we got the margin close.</p><div id="mplot" class="plotbox"></div></section>` : "";
let wk7 = "";
{ const rc = a.recent || [], last = rc.reduce((m, r) => r.day > m ? r.day : m, "");
const cut = last ? new Date(new Date(last + "T12:00:00Z") - 6 * 864e5).toISOString().slice(0, 10) : "", w = rc.filter(r => r.day >= cut);
if (w.length) { const hit = w.filter(r => (r.margin >= 0) === (r.home_pts > r.away_pts)).length, miss = w.reduce((s_, r) => s_ + Math.abs(r.margin - (r.home_pts - r.away_pts)), 0) / w.length;
wk7 = `<section class="mt12 rec-tiles"><div class="tile"><p class="k">Last 7 days · winners called</p><p class="v num">${hit}/${w.length}</p><p class="s">${pct(hit / w.length)} of games scored</p></div><div class="tile"><p class="k">Last 7 days · average score miss</p><p class="v num">${fx(miss, 1)} pts</p><p class="s">margin of the final score</p></div></section>`; } }
const rec = (a.live && a.live.n >= 100 ? a.live : a.checks) || {}, pl_ = a.player_live && a.player_live.points, pt_ = a.players && a.players.track;  // the frozen record once it is long enough
const pm = pl_ && pl_.n >= 1000 ? [pl_.ours, pl_.season] : pt_ ? [pt_.mae_pts, pt_.mae_pts_base] : null;
app.innerHTML = `<div class="pb0 wrap tn"><section class="pb24 tn-hero"><div class="lead"><h1>Track record</h1><p class="sub">How often our predictions came true: every one locked at tip-off, none changed after.</p><p class="sub small">Updated ${h(ago(META.updated))} · Download with results: <a href="data/record.csv" download>every game</a>${a.player_file ? `, <a href="data/player_record.csv" download>all ${a.player_file.rows.toLocaleString("en-US")} player projections</a>` : ""} (CSV)</p>${healthLine}</div></section>
<section class="rec-tiles">
<div class="tile big"><p class="k">Live record · winners called</p>${a.live && a.live.n ? `<p class="v num">${Math.round(a.live.hit * a.live.n)}/${a.live.n}</p><p class="s">${pct(a.live.hit)} · frozen estimates only</p>` : `<p class="fs30 v">Starts tonight</p><p class="s">The first frozen estimates are scored after tonight's games.</p>`}</div>
<div class="tile"><p class="k">Score estimates · average miss</p><p class="v num">${rec.mae_m != null ? fx(rec.mae_m, 1) + " pts" : "–"}</p><p class="s">${rec.mae_m_base != null ? `vs ${fx(rec.mae_m_base, 1)} for plain averages` : "margin of the final score"}</p></div>
<div class="tile"><p class="k">Favourites: said vs won</p><p class="v num">${rec.calibration ? (() => { const c = rec.calibration; const p_ = c.reduce((s_, x) => s_ + x.p * x.n, 0), h_ = c.reduce((s_, x) => s_ + x.hit * x.n, 0), n_ = c.reduce((s_, x) => s_ + x.n, 0); return n_ ? `${pct(p_ / n_)} → ${pct(h_ / n_)}` : "–"; })() : "–"}</p><p class="s">favourites' stated chance → how often they won</p></div>
<div class="tile"><p class="k">Player points miss</p><p class="v num">${pm ? fx(pm[0], 2) : "–"}</p><p class="s">${pm ? `vs ${fx(pm[1], 2)} for season averages` : ""}</p></div>
</section>${wk7}<div id="fanrec"></div><p class="fn-lk"><a href="#/misses">Our biggest misses, and why</a></p></div>
<div class="wrap">${demoBanner()}
<div class="mb12">
${a.live ? block("Live record: the number that counts", liveO, a.live.n, `Estimates frozen at tip-off with only what was known before the game, never changed afterwards.${a.live.n < 150 ? ` With only ${a.live.n} games, luck dominates: any method, even plain averages, can look better or worse than it really is. Judge it after a few hundred games.` : ""}`, a.live.calibration) : `<section><h2>Live record: the number that counts</h2><p class="note">No frozen estimates have been scored yet. The record starts with the first games after the site went live (9 November 2026); nothing is ever added afterwards. Everything below is research: made after the fact and, for the player-based checks, knowing who actually played, so it runs a little better than live estimates can.</p></section>`}
${mplot}
${chancesHtml(a.player_live)}
</div>
<details class="mb12 howto"><summary>Does mood and motivation help?</summary>
${verdict}
</details>
${Object.keys(a.months || {}).length ? `<p class="tsub mb12">Monthly report cards: ${Object.keys(a.months).sort().reverse().filter(m => (a.months[m].n || 0) >= 10).map(m => `<a href="s/r/${h(m)}.html">${new Date(m + "-15").toLocaleString("en-GB", { month: "long", year: "numeric" })}</a>`).join(" · ")}</p>` : ""}<details class="mb12 howto"><summary>How the numbers are made</summary>${a.live && a.live.brier != null && a.live.brier_base != null ? `<p class="c-tx sublede"><b>How big is the edge?</b> Our win chances ${a.live.brier < a.live.brier_base ? "beat" : "do not beat"} plain season averages${a.live.brier < a.live.brier_base ? ", but only slightly" : ""}: win-chance score (Brier) ${fx(a.live.brier, 3)} vs ${fx(a.live.brier_base, 3)} (lower is better).</p>` : ""}
${a.live && a.live.n ? (() => { const c = rec.calibration || [], n_ = c.reduce((s, x) => s + x.n, 0), sp = n_ ? c.reduce((s, x) => s + x.p * x.n, 0) / n_ : 0, sh = n_ ? c.reduce((s, x) => s + x.hit * x.n, 0) / n_ : 0; return `<p class="c-tx sublede">${Math.round(a.live.hit * a.live.n)} of ${a.live.n} winners called (${pct(a.live.hit)}).${n_ ? ` When we made a team the favourite at about ${pct(sp)}, they won ${pct(sh)}${sh > sp ? ": our chances were slightly cautious" : sh < sp - 0.01 ? ": our chances were slightly bold" : ": our chances matched"}.` : ""}</p>`; })() : ""}<p class="sub">The site blends our model with the betting market (details in How it works). Every comparison below scores our model alone.</p>
${(t => t ? `<p>Top 3 tonight: over ${t.pts.n} nights, the night's leader was in our list for ${T3.map(([k, l]) => `${l.toLowerCase()} ${t[k].hits} times (our chances said ${fx(t[k].said, 1)})`).join(", ")}.</p>` : "")(a.top3)}
${(g => g ? `<p>Against the market's last line: our margin was closer in ${g.margin.closer} of ${g.margin.n} games (avg miss ${fx(g.margin.miss, 1)} vs ${fx(g.margin.miss_pin, 1)}), our total in ${g.total.closer} of ${g.total.n} (${fx(g.total.miss, 1)} vs ${fx(g.total.miss_pin, 1)}).</p>` : "")(a.games_vs_pin?.total && a.games_vs_pin)}${(e => e && e.enough ? `<p>Against ESPN's own win chances, both from before tip-off, ${e.n} games: Brier ${fx(e.ours, 4)} ours, ${fx(e.espn, 4)} theirs.${Math.abs(e.t) < 2 ? " Too close to call yet." : ""}</p>` : "")(a.vs_espn)}
</details>
<details class="mb12 howto"><summary>Player projections against the bookmakers' line, scored every night</summary>
${vsMarketHtml(a.vs_market)}
</details>
${(b => b ? (mo => `<details class="mb12 howto"><summary>Our over/under chances against every bookmaker</summary>
<p class="sub small">Each book's last line before tip-off, up to ${h(longDay(b.map(r => r.to || "").sort().pop() || "2026-12-11"))}. Lower is better; 0.693 is a coin flip. Our chances don't beat any bookmaker yet, and this shows by how much.</p>
${(() => { const mx = Math.max(0.005, ...b.map(r => r.ours - r.book_ll)); return `<div class="gapc" role="img" aria-label="How far our chances trail each bookmaker in log loss">${b.map(r => { const gp = r.ours - r.book_ll; return `<div class="gapr"><span>${h(r.name)}</span><svg class="gapb" viewBox="0 0 100 10" preserveAspectRatio="none" aria-hidden="true"><rect width="100" height="10" class="bg"/><rect width="${Math.round(Math.min(Math.abs(gp) / mx, 1) * 100)}" height="10" class="${gp > 0 ? "d" : "u"}"/></svg><b class="num">${gp > 0 ? "+" : ""}${fx(gp, 3)}</b></div>`; }).join("")}<p class="tsub">Bars: our log loss minus the book's (longer red bar = further behind). Table below.</p></div>`; })()}<div class="tscroll"><table><tr><th>Bookmaker</th><th class="n">Lines</th><th class="n">Ours</th>${mo ? `<th class="n">Model alone</th>` : ""}<th class="n">Book</th><th class="n">Ours closer</th><th class="n" title="t statistic over games: 2 or more either way means the gap is not luck">How sure</th></tr>${b.map(r => `<tr><td>${h(r.name)}</td><td class="n">${r.n.toLocaleString("en-GB")}</td><td class="n">${fx(r.ours, 3)}</td>${mo ? `<td class="n">${r.model != null ? fx(r.model, 3) : "–"}</td>` : ""}<td class="n">${fx(r.book_ll, 3)}</td><td class="n">${pct(r.closer)}</td><td class="n">${r.t == null ? "–" : Math.abs(r.t) >= 2 ? (r.t > 0 ? "We're ahead" : "Book ahead") : "Too close"} <span class="sub">t ${fx(r.t, 1)}</span></td></tr>`).join("")}</table></div></details>`)(b.some(r => r.model != null && Math.abs(r.model - r.ours) >= 0.0005)) : "")(a.vs_books)}
<section class="section"><details class="howto"><summary>Research details: how each part of the model is tested</summary>
${a.upgrade ? `<section class="section"><h2>Player-based strength <span class="sub">this season, weights fitted on earlier games only (${a.upgrade.games} games)</span></h2><div class="grid">${[["Winners called", "winners", true, v => pct(v)], ["Brier score", "brier", false, v => fx(v, 4)], ["Log loss", "logloss", false, v => fx(v, 4)], ["Margin miss", "mae_margin", false, v => fx(v, 2)]].map(([l, k, up, f]) => `<div class="panel"><h3>${l}</h3><div class="adv"><div><b>${f(a.upgrade.before[k])}</b>results-based only</div><div><b class="${(up ? a.upgrade.after[k] > a.upgrade.before[k] : a.upgrade.after[k] < a.upgrade.before[k]) ? "up" : "down"}">${f(a.upgrade.after[k])}</b>with player strength</div></div></div>`).join("")}</div>${a.market_blend && a.market_blend.n ? `<p class="sub small mt">Market blend: ${a.market_blend.on ? "on" : "off"} · model ${fx(a.market_blend.brier_model, 4)} vs market ${fx(a.market_blend.brier_market, 4)} vs blend ${fx(a.market_blend.brier_blend, 4)} on ${a.market_blend.n} frozen games${a.market_blend.t != null ? ` · ${sureTxt(a.market_blend.t, a.market_blend.need, "games")}` : ""}</p>` : ""}</section>` : ""}
${a.checks ? block("This season's model checks", chkO, a.checks.n, "Research view. Walk-forward: base ratings from games before each week, factor sizes from earlier seasons, and the players who actually played (a live estimate cannot know late scratches). Made after the fact, so not part of the live record.", a.checks.calibration) : ""}
${bt && bt.test ? block(`Backtest: ${bt.test_season - 1}-${String(bt.test_season).slice(2)} season`, bt.test, bt.test.n, `Settings tuned on ${bt.tune_season - 1}-${String(bt.tune_season).slice(2)}, tested once on the next season, walk-forward by week. Half-life ${bt.tuned.half_life} days, last-season weight ${bt.tuned.carry}.`) : ""}
<section class="section"><h2>What each factor is worth <span class="sub">measured on ${a.effects_games.toLocaleString("en-GB")} games</span></h2>
<p class="sub">Points on the margin for the team in that spot, from one penalised regression of what the base ratings missed on all factors together. ± is the standard error.</p>
${factorTable(a.factors, "margin")}<h3 class="mt24">Effects on total points</h3>${factorTable(a.factors, "total")}</section>
${a.players ? `<section class="section"><h2>Player projections</h2>
${a.players.track ? `<p class="verdict"><b>This season's model checks:</b> projected points missed by <b>${fx(a.players.track.mae_pts, 2)}</b> on average across ${a.players.track.n.toLocaleString("en-GB")} player-games, versus <b>${fx(a.players.track.mae_pts_base, 2)}</b> for the player's season average so far.</p>` : ""}
${(() => {
const lt = a.players.lines_test || {}, r = lt.real || {}, px = lt.proxy || {};
const realHtml = r.n ? `<div class="adv"><div><b>${r.n.toLocaleString("en-GB")}</b>real closing lines tested</div><div><b>${fx(r.brier_model, 4)}</b>model Brier<br>market ${fx(r.brier_market, 4)} · 50/50 blend ${fx(r.brier_blend, 4)}</div>${r.bets ? `<div><b>${r.bets.won}/${r.bets.n}</b>model bets won<br>return ${sgn(r.bets.roi * 100, 1)}% at the opening prices</div><div><b>${r.bets.clv_beat}/${r.bets.clv_n}</b>model bets that beat the close</div>` : ""}</div>`
: `<p class="note">No real prop lines archived yet. With the odds key and ODDS_API_PROPS=1 the site records each game's opening and closing lines, and this test fills in by itself: model vs market chances (Brier score, lower is better), and the return and closing-line value of the bets the model would have made.</p>`;
sizeBars(app);
const pxHtml = Object.keys(px).length ? `<div class="tscroll"><table><tr><th>Stat</th><th class="n">Player-games</th><th class="n">Right side</th><th class="n">When 60%+ sure</th></tr>${Object.entries(px).map(([k, v]) => `<tr><td>${h({ pts: "Points", reb: "Rebounds", ast: "Assists", tpm: "Threes", pra: "Pts+Reb+Ast" }[k] || k)}</td><td class="n">${v.n.toLocaleString("en-GB")}</td><td class="n">${pct(v.hit)}</td><td class="n">${pct(v.strong_hit)} <span class="sub">(${v.strong_n})</span></td></tr>`).join("")}</table></div>` : "";
return `<h3 class="mt16">Against real prop lines</h3>${realHtml}<h3 class="mt16">Against the season-average line (proxy, this season)</h3><p class="sub small">Books anchor main lines on the season average. When the projection disagreed with that line, how often was it on the right side? Break-even at standard prices is about 52.4%.</p>${pxHtml}`;
})()}
${(() => {
const ic = a.players.injury_status || {}, keys = Object.keys(ic);
const lab = { "out": "Out", "ruled out (note)": "Ruled out in the report's note", "doubtful": "Doubtful", "questionable": "Questionable / game-time decision", "day-to-day": "Day-to-day (no more detail)", "probable": "Probable / expected to play" };
return `<h3 class="mt16">Injury report check</h3><p class="sub small">Every run writes down each listed player's status before tip-off; after the game it checks whether he played. From 30 cases on, a status's measured rate replaces the default guess in the projections and in the missing-players factor.</p>` + (keys.length
? `<div class="tscroll"><table><tr><th>Status before tip-off</th><th class="n">Cases</th><th class="n">Played</th><th class="n">Minutes vs usual, when he played</th></tr>${keys.map(k => `<tr><td>${h(lab[k] || k)}</td><td class="n">${ic[k].n}</td><td class="n">${pct(ic[k].play)}</td><td class="n">${ic[k].min_ratio == null ? "–" : pct(ic[k].min_ratio)}</td></tr>`).join("")}</table></div>`
: `<p class="note">The log started on 9 November 2026; the first numbers appear once those games are played.</p>`);
})()}
<p class="mt16 sub">What each player spot is worth, in % of the projection (minutes and points), measured on every stored player-game.</p>
<div class="tscroll"><table><tr><th>Factor</th><th>Means</th><th class="n">Minutes</th><th class="n">Points</th><th class="n">Rebounds</th><th class="n">Assists</th><th>Evidence (points)</th></tr>
${[...new Set(a.players.factors.map(r => r.key))].map(k => { const f = st => a.players.factors.find(r => r.key === k && r.stat === st) || {}; const P = f("pts");
return `<tr><td><span class="mk" data-s="background:${P.layer === "mind" ? "var(--mind)" : "var(--body)"}"></span>${h(P.label)}</td><td class="sub small">${h(P.means)}</td>${["min", "pts", "reb", "ast"].map(st => `<td class="n ${effCls(f(st).pct)}">${f(st).pct == null ? "–" : sgn(f(st).pct) + "%"}</td>`).join("")}<td>${ev(P.evidence || "none")} <span class="sub small">${(P.n || 0).toLocaleString("en-GB")} games${P.applied === false ? " · measured, not applied" : ""}</span></td></tr>`; }).join("")}</table></div><p class="sub small">Applied only where a test on later seasons improved the projections. "Teammates out" is now handled by the minutes model; "Home floor" made projections worse when applied.</p></section>` : ""}
${a.recent && a.recent.length ? `<section class="section"><h2>Latest scored</h2><div class="tscroll"><table><tr><th>Day</th><th>Game</th><th class="n">Estimate</th><th class="n">Result</th></tr>${a.recent.map(r => `<tr><td>${day(r.day)}</td><td><a href="#/game/${r.id}">${h(T(r.away).short)} at ${h(T(r.home).short)}</a></td><td class="n">${h(T(r.margin >= 0 ? r.home : r.away).abbr)} by ${fx(Math.abs(r.margin))}</td><td class="n">${r.away_pts}–${r.home_pts}</td></tr>`).join("")}</table></div></section>` : ""}
</details></section>
</div>`;
need("js/fan.js").then(() => { const x = document.getElementById("fanrec"); if (x && window.fanRecord) fanRecord(x); }).catch(() => {});
{ const e = document.getElementById("mplot"); near(e, () => need("js/charts.js").then(() => marginPlot(e, a.recent)).catch(() => {})); }
}
/* ---------------------------------------------------------------- about */
const ICON = {
data: '<path d="M4 6c0-1.7 3.6-3 8-3s8 1.3 8 3-3.6 3-8 3-8-1.3-8-3Z"/><path d="M4 6v6c0 1.7 3.6 3 8 3s8-1.3 8-3V6"/><path d="M4 12v6c0 1.7 3.6 3 8 3s8-1.3 8-3v-6"/>',
rate: '<path d="M4 20V10"/><path d="M10 20V4"/><path d="M16 20v-7"/><path d="M22 20H2"/>',
adjust: '<circle cx="7" cy="7" r="2.5"/><circle cx="17" cy="17" r="2.5"/><path d="M9.5 7H21M3 17h11.5M3 7h1.5M19.5 17H21"/>',
lock: '<rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>',
team: '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3v18M6 5.5c3 3 3 10 0 13M18 5.5c-3 3-3 10 0 13"/>',
player: '<circle cx="12" cy="7" r="3.5"/><path d="M5 21v-2a5 5 0 0 1 5-5h4a5 5 0 0 1 5 5v2"/>',
who: '<path d="M9 11l3 3 7-7"/><path d="M20 12v7a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h9"/>',
body: '<path d="M12 21s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 11c0 5.6-7 10-7 10Z"/>',
mind: '<path d="M9 18h6M10 21h4"/><path d="M12 3a6 6 0 0 0-4 10.5c.7.7 1 1.5 1 2.5h6c0-1 .3-1.8 1-2.5A6 6 0 0 0 12 3Z"/>',
market: '<path d="M3 17l6-6 4 4 8-8"/><path d="M15 7h6v6"/>',
check: '<path d="M20 6 9 17l-5-5"/>',
clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
};
const ic = (k, size = 22) => `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICON[k]}</svg>`;
async function about() {
const [a, rp] = await Promise.all([get("accuracy.json"), get("replay.json").catch(() => null)]);
setTitle("How it works");
const tuned = META.tuned || {};
const step = (n, k, title, text) => `<div class="hw-step"><div class="hw-n"><span>${n}</span>${ic(k, 20)}</div><h3>${title}</h3><p>${text}</p></div>`;
const card = (k, color, title, line, more) => `<details class="hw-card" data-s="--c:${color}"><summary><span class="hw-ic">${ic(k)}</span><span><b>${title}</b><span class="hw-line">${line}</span></span><span class="hw-plus" aria-hidden="true">+</span></summary><div class="hw-more">${more}</div></details>`;
const spot = (name, what) => `<div class="hw-spot"><b>${name}</b><span>${what}</span></div>`;
const proof = (big, label, note) => `<div class="hw-proof"><p class="v">${big}</p><p class="k">${label}</p><p class="s">${note}</p></div>`;
app.innerHTML = `<div class="wrap tn">${demoBanner()}
<section class="tn-hero"><div class="lead"><p class="eyebrow">How it works</p><h1>From box scores<br>to tonight's chances.</h1>
<p class="sublede">Every game goes through the same four steps. Everything that moves a number has been measured on past games, and the model only keeps an idea when it improves results on games it has never seen.</p></div></section>
<section class="hw-steps" aria-label="The four steps">
${step(1, "data", "Collect", "Every result and box score of the last six seasons, tonight's injury report, starting fives, referee crews, and betting-market lines, refreshed up to every 15 minutes before tip-off.")}
${step(2, "rate", "Rate", "How good each team is from its results, and how good the players who will actually play are, each rated alongside his teammates and opponents.")}
${step(3, "adjust", "Adjust", "Rest, travel, missing players, shooting luck and the psychological spots that have actually mattered in the past, each sized by the data.")}
${step(4, "lock", "Decide", "Blend with the betting market's line, simulate every game thousands of times, then publish the chances and player projections.")}
</section>
<section class="tn-sec"><div class="hd"><div><h2>What goes into a game</h2><p class="sub2">Tap any card for the detail.</p></div></div>
<div class="hw-grid">
${card("team", "#8EC5FF", "Team ratings", "Attack and defence from every result, recent games counting most.",
`<p>For every game: points = league average + home court + the team's attack − the opponent's defence, fitted on all results at once. Recent games count more (half-life ${tuned.half_life ?? "–"} days), last season is discounted (×${tuned.carry ?? "–"}) because rosters change, and every team is pulled towards average until the evidence is there.</p>`)}
${card("player", "#3DF0A5", "Player strength", "The team is the sum of the players who actually play tonight.",
`<p>Each player carries three ratings: a box-score rating, his plus-minus, and an <b>adjusted plus-minus</b> measured alongside his teammates and opponents, so a bench player is not credited for his starters' work. A team's strength is the sum over tonight's players, weighted by expected minutes, so it reacts to injuries, rest days and trades straight away.</p><p>Tested on later seasons it made the win chances clearly better (2025-26: Brier 0.2029 → 0.1996), most of all in the first weeks of a season, when rosters have changed.</p>`)}
${card("who", "#FFB86B", "Who plays", "Injury reports, starting fives and the chance a star sits.",
`<p>Each game's own injury report is read, and its statuses are checked against who really played, so "questionable" means what it has meant in practice. Once ESPN posts the starting fives, a starter plays whatever the report said.</p><p>Earlier in the day a key player with no news still sits about 6% of the time, about 9% on the second night of a back-to-back and about 13% late in the season. Until the news is in, his minutes count at that chance.</p>`)}
${card("body", "#FF8A7A", "Rest and travel", "Back-to-backs, time zones, distance, and who is missing.",
`<p>Back-to-backs and three games in four nights, days of rest, time zones crossed heading east, distance travelled since the last game, and the share of the team's regular production that is missing tonight.</p>`)}
${card("mind", "#B79CFF", "The mind", "Momentum, letdowns, revenge and stakes, sized by what actually happened.",
`<p>Every story basketball people tell becomes a precise condition, and its size comes from what happened in thousands of past games. A story the data doesn't support ends up worth almost nothing. See the spots below.</p>`)}
${card("market", "#5AA9FF", "The market", "The betting market's line, blended in.",
`<p>The market often prices in news the model can't see. On 1,368 past games, a 40% model / 60% market blend of the win chances beat both on their own. From 13 December until we caught it, our win chances went without it, a mistake: on those games the blend would have scored better (Brier 0.2134 against 0.2188).</p><p>For players, a line is read together with its price. On 13,936 results this season that cut our average miss at points, rebounds and assists in both halves of the season. The chance at a line is a quarter ours and three quarters the price's, the mix that came closest to what happened. Points + rebounds + assists also reads its own line, so it can differ a little from the three added up. We don't beat the market's full price yet.</p>`)}
</div></section>
<section class="tn-sec" data-shut data-head="12 spots"><div class="hd"><div><h2>The mental game</h2><p class="sub2">The psychological spots the model checks before every game. Each one's size is measured, not assumed.</p></div></div>
<div class="hw-spots">
${spot("Streak", "a winning or losing run")}${spot("Confidence", "beating or missing expectations lately")}${spot("Bounce-back", "after a heavy defeat")}
${spot("Letdown", "after beating a top team, facing a weak one")}${spot("Revenge", "lost the last meeting")}${spot("Look-ahead", "a big game coming up next")}
${spot("Homecoming", "first game home after a long trip")}${spot("Long road trip", "fourth straight game away")}${spot("Stakes", "a race for a playoff place, or nothing left to play for")}
${spot("Elimination", "one more loss ends the season")}${spot("Former team", "a player facing his old club")}${spot("Hot or cold streak", "a player beating his projection lately")}
</div></section>
<section class="tn-sec"><div class="hd"><div><h2>Proven, not assumed</h2><p class="sub2">Every change is fitted on earlier games and scored on later ones. These are some of the results.</p></div></div>
<div class="hw-proofs">
${a.live ? proof(pct(a.live.hit), "winners called this season", `${a.live.n} games, each frozen at tip-off; 68–70% on full past seasons, where the betting market sits around 68–71%`) : ""}
${(p => p ? proof(fx(p.ours, 2), "points missed per player", `on average over ${p.n.toLocaleString("en-GB")} results, each frozen at tip-off; his plain season average misses by ${fx(p.season, 2)}`) : "")(a.player_live && a.player_live.points)}
${(c => c ? proof(fx(100 * Math.max(...c.bands.map(b => Math.abs(b.p - b.hit))), 1), "points off at most", `${c.n.toLocaleString("en-GB")} player chances since 5 December, in ten groups: what we said against how often it came true`) : "")(a.player_live && a.player_live.chances)}
${rp && rp.kept ? proof(rp.kept.length + rp.rejected.length, "ideas listed below", `${rp.kept.length} kept, ${rp.rejected.length} dropped because they did not predict better`) : ""}
</div></section>
<section class="tn-sec"><div class="hd"><div><h2>A game day</h2><p class="sub2">The same rhythm every game day.</p></div></div>
<ol class="hw-time">
<li><span class="dot"></span><b>All day</b><span>Estimates and prices update as news comes in.</span></li>
<li><span class="dot"></span><b>Every 15 minutes</b><span>Injury news, lineups and projections are refreshed until tip-off.</span></li>
<li><span class="dot"></span><b>Tip-off</b><span>Every estimate is frozen and can never be changed afterwards.</span></li>
<li><span class="dot"></span><b>After the buzzer</b><span>Everything is scored: winners, scores and every player projection, in public on the Track record page.</span></li>
</ol></section>
<section class="ai-s tn-sec duo2">
<div><h2 class="h28">Keeping it honest</h2><ul class="hw-checks">
<li>${ic("check", 18)}<span>Estimates are frozen at tip-off; the public history of the site proves each one existed before the game.</span></li>
<li>${ic("check", 18)}<span>The model is always compared with plain averages and with itself without mood and motivation.</span></li>
<li>${ic("check", 18)}<span>Safety checks run before every update; a bad run never reaches the site.</span></li>
<li>${ic("check", 18)}<span>The live record is the headline number, not the research figures.</span></li></ul></div>
<div><h2 class="h28">Limits</h2><ul class="hw-checks warn">
<li>${ic("clock", 18)}<span>Psychology is noisy: most spots are worth a point or two at most.</span></li>
<li>${ic("clock", 18)}<span>A late scratch after the last refresh isn't in the numbers.</span></li>
<li>${ic("clock", 18)}<span>About 3 in 10 games go against even the best estimate. That is basketball.</span></li>
<li>${ic("clock", 18)}<span>Statistical estimates, not advice. 18+. ${HELP}</span></li></ul></div>
</section>
<section class="tn-sec" id="data" data-shut data-head="7 files"><div class="hd"><div><h2>Open data</h2><p class="sub2">Everything on the site is plain files you can read or reuse. Updated every 15 minutes.</p></div></div>
<ul class="od"><li><a href="data/record.csv">record.csv</a>: every game prediction frozen at tip-off, with the result</li><li><a href="data/player_record.csv">player_record.csv</a>: every player projection frozen at tip-off, with its range, our chance over the last line, and what he did</li><li><a href="data/players.json">players.json</a>: every player's next-game projection and chances</li><li><a href="data/schedule.json">schedule.json</a>: upcoming games with our win chance, and recent results</li><li><code>data/player/ID.json</code>, <code>data/game/ID.json</code>, <code>data/team/ABBR.json</code>: one file per player, game and team</li><li><a href="#/embed">Put a card on your site</a>: a game or player card that updates itself</li><li><code>cal/ABBR.ics</code> and <code>feeds/ABBR.xml</code>: a calendar and a news feed per team</li></ul><p class="tsub">Predictions, not betting advice. Please link back to Tip-Off Numbers if you use them.</p></section>
<section class="tn-sec" id="privacy" data-shut data-head="No cookies, no tracking"><div class="hd"><div><h2>Privacy</h2><p class="sub2">No cookies, no tracking, no ads. Your theme and saved players stay in this browser unless you make a free account (optional, 18+): then we keep your email, handle, name, bio, picture, posts, likes, follows, saved players and calls in the EU with Supabase, our processor, and nothing else. If you sign in with Google, Google shares your email, name and picture with Supabase's sign-in records; we don't use them for anything else. Your handle, name, bio, picture and posts are public. House rules: predictions talk only, no links, bookmakers, betting advice, spam or abuse; anyone signed in can report a post and three reports hide it until we review it. Delete your account, with everything in it, from Your account at any time. Your calls are a game with no prizes and no money: predictions only.</p></div></div>
<ul class="hw-checks"><li>${ic("check", 18)}<span>To show photos, logos and live scores, your browser loads them directly from ESPN (espncdn.com, espn.com), the NBA (cdn.nba.com) and, for credited photos, Wikimedia. Videos play from YouTube's no-cookie player only when you press play. Those sites see your IP address, as with any image on the web.</span></li>
<li>${ic("check", 18)}<span>The site is hosted on GitHub Pages, which keeps standard server logs. We keep no visitor data.</span></li></ul></section>
<details class="hw-deep"><summary>The full technical detail</summary><div class="prose">
<p><b>Margins and totals</b> are treated as normally distributed around the estimate with the spread of past misses (${a.sd_margin ?? "–"} points for margins, ${a.sd_total ?? "–"} for totals); the win chance is the share of that distribution on each side of zero.</p>
<p><b>Factor sizes</b>: the ratings make an out-of-sample prediction for every past game (refit weekly on earlier games only); what they missed is regressed on all factors at once, with a penalty that pulls each towards zero unless the evidence is there. Each gets its size, its uncertainty and a label: strong, moderate, weak or no clear evidence. Current sizes are on the <a href="#/accuracy">Record</a> page.</p>
<p><b>Players</b>: expected minutes (a minutes model fitted on earlier games, scaled so each team's minutes add up to 240) × per-minute production × the opponent, then the measured player effects (hot hand, matchup history, minutes and points without a key teammate, returns, back-to-backs). Over/under chances use a count distribution fitted to each stat.</p>
<!-- tickets and singles paragraphs removed: the site is predictions-only since Nov 2026 -->
<p><b>Quarters, playoff chances, mind ranking</b>: the estimate split by each team's usual share per quarter; the rest of the season simulated 4,000 times with the play-in; and a description of each team's state next to its measured psychological edge.</p>
</div></details>
${testedHtml(rp)}
</div>`;
foldList(app.querySelector(".tested-l"), "li", 6, "ideas");
shut(app.querySelectorAll("[data-shut]"));
}
/* what was tried: kept and rejected ideas, with the replay result that decided each */
function testedHtml(r) {
if (!r || !r.rejected) return "";
const row = (cls, [what, why]) => `<li class="${cls}"><b>${h(what)}</b><span>${h(why)}</span></li>`;
return `<section class="tn-sec tested" aria-labelledby="tested-h"><h2 id="tested-h">What was tried, and what was kept</h2>
<p class="sub">Each rule is written before its test. An idea goes live only when it predicts better on games it has never seen. As of ${h(day(r.updated))}, ${r.kept.length} kept and ${r.rejected.length} dropped:</p>
<ul class="tested-l">${(r.kept || []).map(x => row("kept", x)).join("")}${r.rejected.map(x => row("rej", x)).join("")}</ul>
</section>`;
}
