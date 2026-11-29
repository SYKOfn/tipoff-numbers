/* Tip-Off Numbers: Tickets: the daily game tickets, your bets, the public record, live legs, the Tickets page sections.
   Plain scripts loaded in order (index.html); they share one global scope, no build step. */
"use strict";

/* ---------------------------------------------------------------- daily parlay */
const KIND = { ml: "Winner", spread: "Handicap", total: "Total", team_total: "Team total", prop: "Player" };
const LS = {
  get(k, d) { try { const v = localStorage.getItem(k); return v == null ? d : JSON.parse(v); } catch (e) { return d; } },
  set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* storage unavailable */ } },
};
let PAR = null;
/* line edits: the chance at whatever line Winamax lists */
function ncdf(x) { const t = 1 / (1 + 0.2316419 * Math.abs(x)), d = 0.3989423 * Math.exp(-x * x / 2); const p = d * t * (0.3193815 + t * (-0.3565638 + t * (1.781478 + t * (-1.821256 + t * 1.330274)))); return x > 0 ? 1 - p : p; }
const lgt = p => Math.log(Math.max(p, 1e-6) / Math.max(1 - p, 1e-6)), sgm = x => 1 / (1 + Math.exp(-x));
const lineOf = l => { const v = LS.get(`tipoff.line.${l.id}`, null); return v == null ? l.line : v; };
/* player counts: negative binomial, mean mu, variance mu x dispersion (as on the server) */
function nbOver(L, mu, disp) {
  mu = Math.max(mu, 0.05); const d = Math.max(disp, 1.02), kMax = Math.floor(L);
  if (kMax < 0) return 1;
  const r = mu / (d - 1), q = 1 / d; let pk = Math.exp(r * Math.log(q)), cdf = pk;
  for (let k = 0; k < kMax; k++) { pk *= (k + r) / (k + 1) * (1 - q); cdf += pk; }
  return Math.min(1, Math.max(0, 1 - cdf));
}
function effP(l) {
  const L = lineOf(l);
  if (!l.dist || L == null || L === l.line) return l.p;
  const d = l.dist;
  let pm;
  if (l.kind === "spread") pm = ncdf((d.mu + L) / d.sd);
  else { const po = d.d ? nbOver(L, d.mu, d.d) : 1 - ncdf((L - d.mu) / d.sd); pm = l.side === "under" ? 1 - po : po; }
  const o = oddsOf(l.id);
  return o ? sgm(0.5 * lgt(sgm(d.model * lgt(pm))) + 0.5 * lgt(1 / (o * 1.05))) : sgm(d.alone * lgt(pm));
}
const STATN = { pts: "points", reb: "rebounds", ast: "assists", tpm: "threes", pra: "pts+reb+ast" };
function legDesc(l) {
  const L = lineOf(l);
  if (l.kind === "prop") return l.side === "over" && Number.isFinite(+L) ? `${l.player_name} ${Math.ceil(+L)}+ ${STATN[l.stat] || l.stat}` : `${l.player_name} ${l.side} ${fx(L)} ${STATN[l.stat] || l.stat}`;
  if (l.kind === "total") return `${l.side === "over" ? "Over" : "Under"} ${fx(L)} points`;
  if (l.kind === "spread") return `${T(l.team).short} ${L > 0 ? "+" : ""}${fx(L)} handicap`;
  if (l.kind === "ml") return `${T(l.team).short} to win`;
  if (l.kind === "team_total") return `${T(l.team).short} ${l.side} ${fx(l.line)} team points`;
  return l.desc;
}
const matchTeams = l => l.matchup.split(" at ");
const oddsOf = id => LS.get(`tipoff.odds.${id}`, null);
/* tickets are shown by probability only: no bookmaker prices on ticket cards (owner's choice, Nov 2026). true brings them back. */
const TICKET_PRICES = false;
function verdict(p, odds) {
  if (!odds || odds <= 1) return { cls: "", txt: "type the Winamax odds" };
  const ev = p * odds - 1;
  return ev >= 0.02 ? { cls: "up", txt: `Take: ${sgn(ev * 100, 0)}% value` } : ev >= 0 ? { cls: "flat", txt: `Borderline: ${sgn(ev * 100, 1)}%` } : { cls: "down", txt: `Skip: ${sgn(ev * 100, 0)}% value` };
}
function oddsCell(l) {
  const o = oddsOf(l.id), v = verdict(effP(l), o);
  const line = l.dist && l.line != null ? `<input class="linein" type="number" inputmode="decimal" step="0.5" value="${lineOf(l)}" data-leg="${l.id}" title="Type the line Winamax shows" aria-label="Winamax line">` : "";
  return `<span class="oddsbox"><span class="ins">${line}<input class="oddsin" type="number" inputmode="decimal" step="0.01" min="1.01" placeholder="Winamax odds" value="${o ?? ""}" data-leg="${l.id}" aria-label="Winamax odds for ${h(legDesc(l))}"></span><span class="vd ${v.cls}" data-vd="${l.id}">${v.txt}</span></span>`;
}
function legIndex() {
  const t = PAR && PAR.today, m = {};
  if (t) [...(t.parlays || []).flatMap(p => p.legs), ...(t.game_tickets || []).flatMap(p => p.legs), ...(t.board || []), ...(t.singles || [])].forEach(l => { m[l.id] = l; });
  return m;
}
function legRow(l, i) {
  const res = l.result ? ` ${l.result}` : "";
  const bookName = b => ({ winamax_fr: "Winamax", pinnacle: "Pinnacle" }[b] || b);
  const mkt = l.price && !l.price_est ? `${bookName(l.book || "market")} ${fx(l.price, 2)}${l.edge != null ? ` (${sgn(l.edge * 100, 0)}% value)` : ""}` : (l.price_est ? `check line ${fx(l.line)}` : "no market price");
  const clv = l.clv ? ` · CLV ${l.clv.p != null ? sgn(l.clv.p * 100, 1) + " pts of chance" : sgn(l.clv.pts) + " pts of line"}` : "";
  return `<li class="${res.trim()}"><span class="no">${i + 1}</span>
    <span class="d"><span class="kind ${l.kind}">${KIND[l.kind] || l.kind}</span><b data-d="${l.id}">${h(legDesc(l))}</b><span class="mflag ${l.mind_flag}">${l.mind_flag === "with" ? "mind with it" : l.mind_flag === "against" ? "mind against" : "mind neutral"}</span>
    <span class="sub"><a href="#/game/${h(l.game)}">${h(T(matchTeams(l)[0]).short)} at ${h(T(matchTeams(l)[1]).short)}</a> · ${tip(l.tip)}<span class="tech"> · ${h(l.note || "")}${TICKET_PRICES ? ` · market: ${h(mkt)}${clv}` : ""}</span>${l.result ? ` · <b class="${l.result === "hit" ? "up" : l.result === "miss" ? "down" : ""}">${l.result}</b>` : ""}${l.story ? `<br><span class="story">${h(l.story)}</span>` : ""}${l.alert ? `<br><b class="down">⚠ ${h(l.alert)}</b>` : ""}${l.swap ? `<br>Suggested swap: <b>${h(l.swap.desc)}</b> (${h(l.swap.matchup || "")}, ${pct(l.swap.p)})` : ""}</span></span>
    <span class="cwrap">${TICKET_PRICES && l.wmx ? `<span class="c"><b>${fx(l.wmx, 2)}</b><span>Winamax ${l.wmx_real ? "odds" : "expected"} · value ${sgn(l.ev * 100, 0)}%</span></span>` : ""}<span class="c"><b data-p="${l.id}">${pct(effP(l))}</b><span>chance</span></span><span class="c"><b data-f="${l.id}">${fx(1 / effP(l), 2)}</b><span data-m="${l.id}">${TICKET_PRICES ? `fair · take ≥ ${fx(1.05 / effP(l), 2)}` : "fair odds"}</span></span></span>${TICKET_PRICES ? oddsCell(l) : ""}</li>`;
}
function jointOf(legs) {
  const lifts = (PAR && PAR.today && PAR.today.lifts) || {};
  let p = 1;
  legs.forEach(l => { p *= effP(l); });
  for (let i = 0; i < legs.length; i++) for (let j = i + 1; j < legs.length; j++) {
    const a = legs[i].id, b = legs[j].id;
    p *= lifts[`${a}|${b}`] || lifts[`${b}|${a}`] || 1;
  }
  return Math.min(p, Math.min(...legs.map(effP)));
}
function untilText(iso) {
  const ms = new Date(iso) - Date.now();
  if (!(ms > 0)) return "any minute now";
  const m = Math.round(ms / 60000), hh = Math.floor(m / 60);
  return `in ${hh ? `${hh} h ` : ""}${m % 60} min`;
}
function tickClocks() { document.querySelectorAll(".lockin[data-at]").forEach(x => { x.textContent = untilText(x.dataset.at); }); }
setInterval(tickClocks, 30000);
document.addEventListener("input", e => {
  const tk = e.target.closest && e.target.closest(".tkodds[data-tk]");
  if (!tk || !(PAR && PAR.today && PAR.today.parlays)) return;
  const pr = tkOf(PAR.today, tk.dataset.tk), v = parseFloat(tk.value);
  LS.set(tkKey(pr), v > 1 ? v : null);
  document.querySelectorAll(`[data-tkv="${tk.dataset.tk}"]`).forEach(el => { el.innerHTML = tkVerdict(pr); });
});
const tkKey = pr => `tipoff.tk.${(PAR && PAR.today && PAR.today.day) || ""}.${pr.name}`;
const tkP = pr => pr.p * pr.legs.reduce((a, l) => a * effP(l) / l.p, 1);
function tkVerdict(pr) {
  const o = LS.get(tkKey(pr), null), p = tkP(pr), worth = 1.05 / p;
  if (!o) return `<span class="tk-hint">Type the combined odds Winamax shows for this ticket. It's worth placing at <b>${fx(worth, 2)}</b> or more.</span>`;
  const ev = p * o - 1;
  if (o >= worth) return `<span class="tk-v up"><b>Place</b> Winamax pays ${fx(o, 2)}, at or above the ${fx(worth, 2)} needed (fair ${fx(1 / p, 2)} plus a 5% safety margin): about ${sgn(ev * 100, 0)}% in your favour.</span>`;
  if (ev >= 0) return `<span class="tk-v flat"><b>Borderline</b> Winamax pays ${fx(o, 2)}: above the fair ${fx(1 / p, 2)} but below the ${fx(worth, 2)} with the safety margin. Too thin an edge to rely on.</span>`;
  return `<span class="tk-v down"><b>Skip</b> Winamax pays ${fx(o, 2)}, less than the ${fx(1 / p, 2)} this ticket is worth: the bookmaker's margin takes ${Math.round(-ev * 100)}% of your stake on average. Look for better odds or skip it.</span>`;
}
function tkBox(pr, idx) {
  if (pr.result) return "";
  const o = LS.get(tkKey(pr), null);
  return `<div class="tkbox"><label>Winamax combined odds <input class="tkodds" type="number" inputmode="decimal" step="0.01" min="1.01" placeholder="e.g. ${fx(1.1 / tkP(pr), 2)}" value="${o ?? ""}" data-tk="${idx}"></label><div class="tkv" data-tkv="${idx}">${tkVerdict(pr)}</div></div>`;
}
function ticketText(pr) {
  return `${pr.name} — Tip-Off Numbers\n` + (pr.story ? `${pr.story}\n` : "") + pr.legs.map((l, i) => `${i + 1}. ${legDesc(l)} (${T(matchTeams(l)[0]).abbr} @ ${T(matchTeams(l)[1]).abbr}) — ${pct(l.p)}${TICKET_PRICES ? `, take at ${fx(l.min_odds, 2)}+` : ""}${l.story ? `\n   ${l.story}` : ""}`).join("\n")
    + `\nAll legs: ${pct(pr.p)} · fair combined odds ${fx(pr.fair, 2)}${TICKET_PRICES ? ` · worth it at ${fx(pr.min_odds, 2)}+` : ""}${TICKET_PRICES && pr.winamax_est ? ` · Winamax usually about ${fx(pr.winamax_est, 2)}` : ""}`;
}
const tkOf = (t, k) => t && (String(k)[0] === "g" ? (t.game_tickets || [])[+String(k).slice(1)] : (t.parlays || [])[+k]);
/* a chance as a ring: the arc fills to the chance */
function ring(p, size = 40, cls = "") {
  const r = size / 2 - 3, c = 2 * Math.PI * r, v = Math.max(0, Math.min(1, p || 0));
  return `<svg class="ring ${cls}" viewBox="0 0 ${size} ${size}" width="${size}" height="${size}" aria-hidden="true"><circle cx="${size / 2}" cy="${size / 2}" r="${r}" class="ring-bg"/><circle cx="${size / 2}" cy="${size / 2}" r="${r}" class="ring-fg" stroke-dasharray="${(v * c).toFixed(1)} ${c.toFixed(1)}" transform="rotate(-90 ${size / 2} ${size / 2})"/></svg>`;
}
/* one leg of a game ticket: a single tight line, the details open on tap */
function slipLeg(l, i) {
  const p = effP(l), mark = l.result === "hit" ? `<span class="sl-res up" aria-label="landed">✓</span>` : l.result === "miss" ? `<span class="sl-res down" aria-label="missed">✗</span>` : "";
  const odds = TICKET_PRICES && l.wmx ? `<b>${fx(l.wmx, 2)}</b><span>${l.wmx_real ? "Winamax" : "Winamax est."}</span>` : `<b data-f="${l.id}">${fx(1 / p, 2)}</b><span>fair</span>`;
  const team = l.team ? T(l.team).short : "";
  const mind = l.mind_flag === "with" ? `<span class="sl-tag with">mind with it</span>` : l.mind_flag === "against" ? `<span class="sl-tag against">mind against</span>` : "";
  return `<li class="sl ${l.result || ""}" data-lid="${l.id}" style="--i:${i}"><details><summary>
      <span class="sl-p">${ring(p, 42)}<b data-p="${l.id}">${pct(p)}</b></span>
      <span class="sl-d"><b data-d="${l.id}">${h(legDesc(l))}</b><span class="sl-m">${KIND[l.kind] || l.kind}${team ? ` · ${h(team)}` : ""}${mind}</span><span class="sl-live" data-live="${l.id}" hidden></span></span>
      <span class="sl-o">${odds}</span>${mark}<span class="sl-chev" aria-hidden="true"></span></summary>
    <div class="sl-x">
      <dl class="sl-nums"><div><dt>Chance</dt><dd data-p="${l.id}">${pct(p)}</dd></div><div><dt>Fair odds</dt><dd data-f="${l.id}">${fx(1 / p, 2)}</dd></div>${TICKET_PRICES ? `<div><dt>Take at</dt><dd data-m="${l.id}">fair · take ≥ ${fx(1.05 / p, 2)}</dd></div>` : ""}${TICKET_PRICES && l.wmx ? `<div><dt>Value at Winamax</dt><dd class="${l.ev >= 0 ? "up" : "down"}">${sgn(l.ev * 100, 0)}%</dd></div>` : ""}</dl>
      ${l.note ? `<p class="sl-note">${h(l.note)}</p>` : ""}${l.story ? `<p class="story">${h(l.story)}</p>` : ""}${l.alert ? `<p class="down"><b>⚠ ${h(l.alert)}</b></p>` : ""}
      <p class="sl-game"><a href="#/game/${h(l.game)}">${h(T(matchTeams(l)[0]).short)} at ${h(T(matchTeams(l)[1]).short)}</a> · ${tip(l.tip)}</p>
      ${TICKET_PRICES ? oddsCell(l) : ""}
    </div></details></li>`;
}
function gameTicket(pr, i) {
  const sc = pr.scenarios || {}, lab = { close: "Close game (6 pts or less)", normal: "Normal margin", blowout: "Blowout (15+)", home_wins: "Home team wins", away_wins: "Away team wins", overtime: "Overtime" };
  const rows = Object.entries(lab).filter(([k]) => sc[k]).map(([k, t]) => `<li><span>${t}</span><span class="bar"><span style="width:${Math.round(sc[k].lands * 100)}%"></span></span><b>${pct(sc[k].lands)}</b><span class="sub">${pct(sc[k].share)} of games</span></li>`).join("");
  const [aw, hm] = String(pr.name || "").split(" at ");
  const tipAt = pr.legs[0] && pr.legs[0].tip;
  const res = pr.result ? `<span class="slip-stamp ${pr.result === "hit" ? "up" : pr.result === "miss" ? "down" : ""}">${pr.result === "hit" ? "Landed" : pr.result === "miss" ? "Missed" : "Void · stake back"}</span>` : "";
  const today = PAR && PAR.today, draft = today && today.locked === false && today.game_tickets && today.game_tickets.includes(pr);
  const draftTag = draft ? `<span class="slip-draft">Draft · final at ${tipTime(today.lock_at)}</span>` : "";
  return `<article class="slip" data-tilt${pr.result ? "" : ` data-game="${h(pr.game)}" data-tip="${h(tipAt || "")}"`}>
    <header class="slip-head">
      <div class="slip-teams">${aw && hm ? `${disc(aw, "sm")}<span class="slip-at">at</span>${disc(hm, "sm")}` : ""}<div><h3>${aw && hm ? `${h(T(aw).short)} <i>at</i> ${h(T(hm).short)}` : h(pr.name)}</h3><p>${tipAt ? tip(tipAt) + " · " : ""}${pr.n_legs} legs<span class="long">, priced together on 20,000 simulated games</span></p></div></div>
      ${draftTag}<span class="slip-live" role="status" aria-live="polite" hidden></span><div class="slip-chance">${ring(tkP(pr), 74, "big")}<div><b>${pct(tkP(pr))}</b><span>chance</span></div></div>${res}
    </header>
    <div class="perf" aria-hidden="true"></div>
    <ol class="slip-legs">${pr.legs.map(slipLeg).join("")}</ol>
    ${rows ? `<details class="slip-sc"><summary>How it lands in each kind of game</summary><ul>${rows}</ul></details>` : ""}
    <div class="perf" aria-hidden="true"></div>
    <footer class="slip-foot">
      <div class="slip-figs"><div><span>Chance all ${pr.n_legs} land</span><b>${pct(tkP(pr))}</b></div><div><span>Fair odds</span><b>${fx(pr.fair, 2)}</b></div>${TICKET_PRICES ? `<div class="go"><span>Place at</span><b>${fx(pr.min_odds, 2)}+</b></div>` : ""}${TICKET_PRICES && pr.winamax_est ? `<div><span>Winamax usually</span><b>≈ ${fx(pr.winamax_est, 2)}</b></div>` : ""}</div>
    </footer>
    ${draft ? `<div class="slip-bar slip-wait"><p>This ticket can still change until ${tipTime(today.lock_at)}, when the model picks the final legs with the latest injury news. Record and share it once it's locked.</p></div>` : `<div class="slip-bar"><span class="slip-bar-name">${aw && hm ? `${h(T(aw).short)} at ${h(T(hm).short)}` : h(pr.name)}</span>${TICKET_PRICES ? tkBox(pr, "g" + i) : ""}
      <div class="slip-acts"><button class="copybtn" data-copy="${h(ticketText(pr))}">Copy</button>${PAR && PAR.today && PAR.today.day && pr.game ? `<button class="copybtn" data-share="t/${h(PAR.today.day)}-${h(pr.game)}.html" data-title="${h(pr.name)}">Share</button>` : ""}<button class="copybtn primary" data-record="g${i}">Record as my bet</button></div></div>`}
  </article>`;
}
const BETS_KEY = "tipoff.bets";
function recordBet(name, legs, p, combined) {
  const odds = legs.map(l => oddsOf(l.id));
  const stake = parseFloat((document.getElementById("stake") || {}).value) || null;
  const bets = LS.get(BETS_KEY, []);
  bets.unshift({ at: new Date().toISOString(), name, p, stake, odds: combined || (odds.every(Boolean) ? odds.reduce((a, b) => a * b, 1) : null),
    legs: legs.map((l, i) => ({ id: l.id, desc: legDesc(l), kind: l.kind, line: lineOf(l), side: l.side, team: l.team, game: l.game, p: effP(l), odds: odds[i] })) });
  LS.set(BETS_KEY, bets);
}
function tallyHist(hist) {
  const z = () => ({ n: 0, hits: 0, exp: 0, legs: 0, leg_hits: 0, leg_exp: 0 });
  const out = { game: z(), single: z() };
  (hist || []).forEach(d => {
    (d.game_tickets || []).filter(t => t.result === "hit" || t.result === "miss").forEach(t => {
      const a = out.game; a.n++; a.hits += t.result === "hit"; a.exp += t.p;
      t.legs.filter(l => l.result === "hit" || l.result === "miss").forEach(l => { a.legs++; a.leg_hits += l.result === "hit"; a.leg_exp += l.p; });
    });
    (d.singles || []).filter(l => l.result === "hit" || l.result === "miss").forEach(l => { const a = out.single; a.n++; a.hits += l.result === "hit"; a.exp += l.p; });
  });
  return out;
}
function recStrip(par) {
  const hist = (par && par.history) || [], last = hist.find(d => (d.game_tickets || []).some(t => t.result));
  const all = tallyHist(hist).game;
  if (!all.n) return "";
  const lt = last ? last.game_tickets.filter(t => t.result) : [];
  return `<section class="rec-strip" aria-label="Our record">
    ${last ? `<div><span>${h(longDay(last.day))}</span><b>${lt.filter(t => t.result === "hit").length} of ${lt.length}</b><em>game tickets landed</em></div>` : ""}
    <div><span>All game tickets so far</span><b>${all.hits} of ${all.n}</b><em>landed · we said ${fx(all.exp, 1)}</em></div>
    <div><span>Legs</span><b>${pct(all.leg_hits / Math.max(all.legs, 1))}</b><em>landed · we said ${pct(all.leg_exp / Math.max(all.legs, 1))}</em></div>
    <a class="pill-btn" href="#/results">Every ticket, every result</a></section>`;
}
/* the replay of two past seasons: what the tickets would have done, and what they would have paid */
let liveTimer = null;
const LIVE_NAME = { pts: "pts", reb: "reb", ast: "ast", tpm: "threes", pra: "pts+reb+ast" };
function stopLive() { clearInterval(liveTimer); liveTimer = null; }
function startLive() { stopLive(); if (app.querySelector(".slip[data-game]")) { liveTick(); liveTimer = setInterval(liveTick, 45000); } }
async function liveGame(gid) {
  const j = await fetch(`https://site.api.espn.com/apis/site/v2/sports/basketball/nba/summary?event=${encodeURIComponent(gid)}`).then(r => r.json());
  const comp = j.header.competitions[0], st = comp.status.type;
  const side = k => comp.competitors.find(c => c.homeAway === k) || {};
  const g = { state: st.state, final: st.completed, clock: st.shortDetail, period: comp.status.period || 1, dclock: comp.status.displayClock || "12:00", players: {},
              home: { abbr: side("home").team.abbreviation, pts: +side("home").score || 0 }, away: { abbr: side("away").team.abbreviation, pts: +side("away").score || 0 } };
  for (const tm of (j.boxscore && j.boxscore.players) || []) for (const blk of tm.statistics || []) for (const a of blk.athletes || []) {
    const v = a.stats || [];
    if (!v.length) continue;
    const r = { min: +v[0] || 0, pts: +v[1] || 0, reb: +v[5] || 0, ast: +v[6] || 0, tpm: +String(v[3] || "0").split("-")[0] || 0 };
    r.pra = r.pts + r.reb + r.ast;
    g.players[String(a.athlete.id)] = r;
  }
  return g;
}
function liveLeg(l, g) {
  const fin = g.final, mine = l.team === g.home.abbr ? g.home : g.away, opp = l.team === g.home.abbr ? g.away : g.home;
  const over = l.side !== "under", L = l.kind === "prop" ? lineOf(l) : l.line;
  if (l.kind === "prop") {
    const r = g.players[String(l.player)];
    if (!r) return { state: fin ? "void" : "live", txt: fin ? "did not play" : "not on the floor yet" };
    const v = r[l.stat] ?? 0, ok = over ? v > L : v < L;
    return { state: over ? (ok ? "hit" : fin ? "miss" : "live") : (!ok ? "miss" : fin ? "hit" : "live"), txt: `${v} ${LIVE_NAME[l.stat] || l.stat} · needs ${over ? Math.floor(L) + 1 : "under " + L}`, prog: Math.min(1, v / Math.max(L + 0.5, 1)) };
  }
  if (l.kind === "ml") { const d = mine.pts - opp.pts; return { state: fin ? (d > 0 ? "hit" : "miss") : "live", txt: `${mine.abbr} ${mine.pts}-${opp.pts}` }; }
  if (l.kind === "spread") { const d = mine.pts - opp.pts + L; return { state: fin ? (d > 0 ? "hit" : d < 0 ? "miss" : "void") : "live", txt: `${mine.abbr} ${mine.pts}-${opp.pts}, covering by ${fx(d, 1)}` }; }
  if (l.kind === "total" || l.kind === "team_total") {
    const t = l.kind === "total" ? g.home.pts + g.away.pts : mine.pts, ok = over ? t > L : t < L;
    return { state: over ? (ok ? "hit" : fin ? "miss" : "live") : (!ok ? "miss" : fin ? "hit" : "live"), txt: `${t} points · line ${fx(L, 1)}`, prog: Math.min(1, t / L) };
  }
  return { state: "live", txt: "" };
}
async function liveTick() {
  if (document.hidden) return;
  const slips = [...app.querySelectorAll(".slip[data-game]")];
  if (!slips.length) return stopLive();
  const idx = legIndex(), now = Date.now();
  for (const slip of slips) {
    const tipAt = Date.parse(slip.dataset.tip || "");
    if (!(tipAt <= now + 60000) || slip.dataset.done) continue;
    let g;
    try { g = await liveGame(slip.dataset.game); } catch (e) { continue; }
    if (g.state === "pre") continue;
    let hit = 0, miss = 0, n = 0;
    slip.querySelectorAll(".sl[data-lid]").forEach(li => {
      const l = idx[li.dataset.lid]; if (!l) return;
      const r = liveLeg(l, g), el = li.querySelector("[data-live]");
      n++; hit += r.state === "hit" || r.state === "void"; miss += r.state === "miss";
      li.classList.remove("hit", "miss", "inplay"); li.classList.add(r.state === "void" || r.state === "live" ? "inplay" : r.state);
      if (el) { el.hidden = false; el.innerHTML = `<i style="--prog:${r.prog ?? (r.state === "hit" ? 1 : 0)}"></i>${h(r.txt)}`; }
    });
    const head = slip.querySelector(".slip-live");
    if (head) { head.hidden = false; head.className = `slip-live ${miss ? "down" : hit === n ? "up" : ""}`;
      head.textContent = miss ? `Lost · ${g.clock}` : hit === n ? (g.final ? "Landed" : `All ${n} in · ${g.clock}`) : `${hit} of ${n} in · ${g.clock}`; }
    if (g.final) slip.dataset.done = "1";
  }
}

/* share a ticket: the phone's share sheet, or the link copied (the link opens as a picture of the slip) */
document.addEventListener("click", async e => {
  const b = e.target.closest && e.target.closest("[data-share]");
  if (!b) return;
  const url = new URL(b.dataset.share, location.href.split("#")[0]).href;
  try {
    if (navigator.share) await navigator.share({ title: b.dataset.title || "Tip-Off Numbers ticket", url });
    else { await navigator.clipboard.writeText(url); b.textContent = "Link copied"; setTimeout(() => { b.textContent = "Share"; }, 2000); }
  } catch (err) { /* share sheet closed */ }
});

