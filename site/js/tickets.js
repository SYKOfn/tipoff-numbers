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
const oddsOf = id => LS.get(`tipoff.odds.${id}`, null);
/* tickets are shown by probability only: no bookmaker prices on ticket cards (owner's choice, Nov 2026). true brings them back. */
function verdict(p, odds) {
if (!odds || odds <= 1) return { cls: "", txt: "type the Winamax odds" };
const ev = p * odds - 1;
return ev >= 0.02 ? { cls: "up", txt: `Take: ${sgn(ev * 100, 0)}% value` } : ev >= 0 ? { cls: "flat", txt: `Borderline: ${sgn(ev * 100, 1)}%` } : { cls: "down", txt: `Skip: ${sgn(ev * 100, 0)}% value` };
}
function legIndex() {
const t = PAR && PAR.today, m = {};
if (t) [...(t.parlays || []).flatMap(p => p.legs), ...(t.game_tickets || []).flatMap(p => p.legs), ...(t.board || []), ...(t.singles || [])].forEach(l => { m[l.id] = l; });
return m;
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
const tkOf = (t, k) => t && (String(k)[0] === "g" ? (t.game_tickets || [])[+String(k).slice(1)] : (t.parlays || [])[+k]);
/* a chance as a ring: the arc fills to the chance */
function ring(p, size = 40, cls = "") {
const r = size / 2 - 3, c = 2 * Math.PI * r, v = Math.max(0, Math.min(1, p || 0));
return `<svg class="ring ${cls}" viewBox="0 0 ${size} ${size}" width="${size}" height="${size}" aria-hidden="true"><circle cx="${size / 2}" cy="${size / 2}" r="${r}" class="ring-bg"/><circle cx="${size / 2}" cy="${size / 2}" r="${r}" class="ring-fg" stroke-dasharray="${(v * c).toFixed(1)} ${c.toFixed(1)}" transform="rotate(-90 ${size / 2} ${size / 2})"/></svg>`;
}
/* one leg of a game ticket: a single tight line, the details open on tap */
const BETS_KEY = "tipoff.bets";
function recordBet(name, legs, p, combined) {
const odds = legs.map(l => oddsOf(l.id));
const stake = parseFloat((document.getElementById("stake") || {}).value) || null;
const bets = LS.get(BETS_KEY, []);
bets.unshift({ at: new Date().toISOString(), name, p, stake, odds: combined || (odds.every(Boolean) ? odds.reduce((a, b) => a * b, 1) : null),
legs: legs.map((l, i) => ({ id: l.id, desc: legDesc(l), kind: l.kind, line: lineOf(l), side: l.side, team: l.team, game: l.game, p: effP(l), odds: odds[i] })) });
LS.set(BETS_KEY, bets);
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
