/* Tip-Off Numbers: Data loading, helpers and the pieces every page uses (team discs, cards, tables).
Plain scripts loaded in order (index.html); they share one global scope, no build step. */
"use strict";
const app = document.getElementById("app");
const EVID = { strong: "strong evidence", moderate: "moderate evidence", weak: "weak evidence", none: "no clear evidence" };
const cache = {};
let version = String(Date.now());
let TEAMS = {};
let META = {};
function get(path) {
if (!cache[path]) {
const ask = () => fetch(`data/${path}?v=${encodeURIComponent(version)}`);
cache[path] = ask().catch(e => navigator.onLine ? new Promise(r => setTimeout(r, 500)).then(ask) : Promise.reject(e)).then(r => {  // a dropped connection gets one more try
if (!r.ok) throw new Error(`${r.status} ${path}`);
return r.json();
}).catch(e => { delete cache[path]; throw e; });  // a failed load is not remembered, so "Try again" can work
}
return cache[path];
}
/* Since you last looked (design 2026-12-19): the numbers shown on the last visit are kept in this browser only, for
   36 hours; a number that has moved past its step since then gets a small arrow with the change */
const SEEN_K = "tn-seen", SEEN_TTL = 36 * 3600e3, SEEN_STEP = { pts: 1, reb: .7, ast: .7, tpm: .4, pra: 1.5, win: .04, total: 2, play: .1 };
let SEEN_PREV = {}, SEEN_NOW = {}, SEEN_HID = 0;
const seenLoad = () => { try { const o = JSON.parse(localStorage.getItem(SEEN_K) || "{}"), t = Date.now(); for (const k in o) if (!Array.isArray(o[k]) || t - o[k][1] > SEEN_TTL) delete o[k]; SEEN_PREV = o; } catch (e) { SEEN_PREV = {}; } };
const seenSave = () => { try { localStorage.setItem(SEEN_K, JSON.stringify({ ...SEEN_PREV, ...SEEN_NOW })); } catch (e) { /* private mode: no memory */ } };
seenLoad();
addEventListener("pagehide", seenSave);
document.addEventListener("visibilitychange", () => {
if (document.visibilityState === "hidden") { seenSave(); SEEN_HID = Date.now(); }
else if (SEEN_HID && Date.now() - SEEN_HID > 20 * 60e3) { seenLoad(); SEEN_NOW = {}; }  // back after a while: a new visit
});
function seen(key, stat, v, why) {
if (v == null || !isFinite(v)) return "";
const k = `${key}:${stat}`, p = SEEN_PREV[k];
SEEN_NOW[k] = [v, Date.now()];
if (!p || Math.abs(v - p[0]) < SEEN_STEP[stat] - 1e-9) return "";
const d = v - p[0], pp = stat === "win" || stat === "play", amt = pp ? String(Math.round(Math.abs(d) * 100)) : Math.abs(d).toFixed(1);
const say = `${d > 0 ? "Up" : "Down"} ${amt}${pp ? " points" : ""} since you last looked${why ? ` (${why})` : ""}`;
return `<span class="chg" title="${h(say)}"><span aria-hidden="true">${d > 0 ? "▲" : "▼"}</span>${amt}<span class="sr"> ${h(say.replace(/^(Up|Down) [0-9.]+( points)?/, d > 0 ? "up" : "down"))}</span></span>`;
}
/* My players (design 2026-12-19): the follow list (extras.js), kept in this browser only; a star in the tables */
const MY_K = "tipoff-follow";
const myPlayers = () => { try { const a = JSON.parse(localStorage.getItem(MY_K) || "[]"); return Array.isArray(a) ? a.map(String) : []; } catch (e) { return []; } };
(() => { const m = location.hash.match(/[?&]my=([\d,]+)/); if (!m) return;  // a "Copy link for another device" link: merge, then tidy the address
  try { localStorage.setItem(MY_K, JSON.stringify([...new Set([...myPlayers(), ...m[1].split(",").filter(Boolean)])].slice(0, 60))); } catch (e) { /* storage full or blocked */ }
  history.replaceState(null, "", location.href.replace(/[?&]my=[\d,]+/, "")); })();
const starBtn = (id, name) => { const on = myPlayers().includes(String(id)); return `<button type="button" class="star" data-star="${h(id)}" aria-pressed="${on}" aria-label="Follow ${h(name)}" title="Follow">${on ? "★" : "☆"}</button>`; };
document.addEventListener("click", e => {
const b = e.target.closest && e.target.closest("[data-star]");
if (!b) return;
e.preventDefault(); e.stopPropagation();
const id = b.dataset.star, a = myPlayers(), i = a.indexOf(id);
if (i >= 0) a.splice(i, 1); else a.unshift(id);
try { localStorage.setItem(MY_K, JSON.stringify(a.slice(0, 30))); } catch (err) { /* private window: not kept */ }
document.querySelectorAll(`[data-star="${CSS.escape(id)}"]`).forEach(x => { x.setAttribute("aria-pressed", i < 0); x.textContent = i < 0 ? "★" : "☆";
if (!matchMedia("(prefers-reduced-motion: reduce)").matches) x.animate([{ transform: "scale(1.35)" }, { transform: "none" }], { duration: 260, easing: "cubic-bezier(.2,.8,.2,1)" }); });
}, true);
/* Add to calendar (design 2026-12-19): an .ics file made in the browser; tip-off in UTC so the phone shows local time */
function icsFile(g) {
const t = new Date(g.tip), z = d => d.toISOString().replace(/[-:]/g, "").replace(/\.\d+/, ""), url = `${location.origin}${location.pathname}#/game/${g.id}`;
const nm = `${T(g.away.abbr).short} at ${T(g.home.abbr).short}`;
const txt = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Tip-Off Numbers//EN", "BEGIN:VEVENT", `UID:game-${g.id}@tipoff-numbers`, `DTSTAMP:${z(new Date())}`,
`DTSTART:${z(t)}`, `DTEND:${z(new Date(+t + 150 * 60e3))}`, `SUMMARY:${nm}`, `DESCRIPTION:Our numbers for this game: ${url}`, `URL:${url}`, "END:VEVENT", "END:VCALENDAR"].join("\r\n");
const a = Object.assign(document.createElement("a"), { href: URL.createObjectURL(new Blob([txt], { type: "text/calendar" })), download: `${g.away.abbr}-at-${g.home.abbr}.ics` });
document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1000);
}
/* scripts loaded on demand, and more.css with the first of them: the home page (news.js included) needs neither */
const NEED = {};
const load = (src, tag, o) => NEED[src] || (NEED[src] = new Promise(r => document.head.appendChild(Object.assign(document.createElement(tag), { ...o, onload: r, onerror: () => { delete NEED[src]; r(); } }))));
function need(src) {
return Promise.all([src !== "js/news.js" && load("more.css", "link", { rel: "stylesheet", href: "more.css" }), load(src, "script", { src })]);
}
/* Long pages open short (2026-12-30). foldList: a list shows its first n and one button for the rest. shut: on a phone the lower
   sections start closed, with their headline number beside the title. What was opened stays open while the page is up. */
const OPENED = new Set();
function foldList(box, sel, n, what) {
if (!box) return;
const all = [...box.querySelectorAll(sel)], k = location.hash + what, old = box.nextElementSibling;
if (old && old.matches(".fold")) old.remove();
if (all.length < n + 3 || OPENED.has(k)) return;
all.slice(n).forEach(e => { e.hidden = true; });
const b = Object.assign(document.createElement("button"), { type: "button", className: "fold", textContent: `Show all ${all.length} ${what}` });
b.onclick = () => { OPENED.add(k); all.forEach(e => { e.hidden = false; }); b.remove(); const t = (all[n].matches("a,button") && all[n]) || all[n].querySelector("a,button") || Object.assign(all[n], { tabIndex: -1 }); t.focus({ preventScroll: true }); };
box.after(b);
}
/* a page with nothing to show says why, and where to go next */
const nothing = (title, why, links, big) => `<div class="none">${big ? `<p class="none-n num">${big}</p>` : ""}<h1>${title}</h1><p>${why}</p><p class="none-a">${links.map(([t, u]) => u ? `<a href="${u}">${t}</a>` : `<button type="button" data-again>${t}</button>`).join("")}</p></div>`;
function shut(list) {
if (innerWidth > 760) return;
for (const s of list) {
const t = s.querySelector("h2,h3"); if (!t || s.closest("details")) continue;
const d = document.createElement("details"), m = document.createElement("summary"), k = location.hash + t.textContent;
d.className = "shut"; d.open = OPENED.has(k); d.ontoggle = () => OPENED[d.open ? "add" : "delete"](k);
m.append(t); if (s.dataset.head) m.insertAdjacentHTML("beforeend", `<span class="tsub">${h(s.dataset.head)}</span>`);
d.append(...s.childNodes); d.prepend(m); s.append(d);
}
}
/* ---------------------------------------------------------------- helpers */
const h = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const STATS_SHORT = { pts: "PTS", reb: "REB", ast: "AST", pra: "PRA" };
const pct = p => (p == null ? "–" : `${Math.round(p * 100)}%`);
const fx = (x, d = 1) => (x == null ? "–" : Number(x).toFixed(d));
/* form bars: points minus our projection in recent games, oldest first (green above, red below) */
const formBars = fl => (!fl || !fl.length ? "" : `<span class="fbars" role="img" aria-label="Beat our points projection in ${fl.filter(v => v > 0).length} of the last ${fl.length} games">${fl.map(v => `<i class="${v > 0 ? "up" : v < 0 ? "dn" : ""}" data-s="height:${Math.min(100, 18 + Math.abs(v) * 7)}%"></i>`).join("")}</span>`);
const sgn = (x, d = 1) => (x == null ? "–" : `${x > 0 ? "+" : x < 0 ? "−" : "±"}${Math.abs(Number(x)).toFixed(d)}`);
const half = x => (Math.round(x * 2) / 2).toFixed(1);
const fmt = o => new Intl.DateTimeFormat("en-GB", o);
const tipFmt = fmt({ weekday: "short", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
const timeFmt = fmt({ hour: "2-digit", minute: "2-digit" });
const dayFmt = new Intl.DateTimeFormat("en-GB", { weekday: "short", day: "numeric", month: "short", timeZone: "UTC" });
const longDayFmt = new Intl.DateTimeFormat("en-GB", { weekday: "long", day: "numeric", month: "long", timeZone: "UTC" });
const asDay = d => new Date(d + "T12:00:00Z");
const tip = iso => (iso ? tipFmt.format(new Date(iso)) : "");
const tm = iso => (iso ? timeFmt.format(new Date(iso)) : "");
const day = d => (d ? dayFmt.format(asDay(d)) : "");
const longDay = d => (d ? longDayFmt.format(asDay(d)) : "");
const lab3 = ab => ({ UTAH: "UTA", GS: "GSW", SA: "SAS", NO: "NOP", NY: "NYK", WSH: "WAS" })[ab] || ab;
const T = ab => TEAMS[ab] || { abbr: ab, short: ab, name: ab, color: "#555", alt: "#999" };
function ago(iso) {
if (!iso) return "at an unknown time";  // the small file with the update time did not load
const m = Math.round((Date.now() - new Date(iso)) / 60000);
if (m < 60) return `${Math.max(m, 1)} min ago`;
if (m < 48 * 60) return `${Math.round(m / 60)} h ago`;
return day(iso.slice(0, 10));
}
/* dark mode: the reader's choice (data-theme on <html>) or else the system setting */
const isDark = () => { const t = document.documentElement.dataset.theme; return t ? t === "dark" : matchMedia("(prefers-color-scheme: dark)").matches; };
function readable(hex) {
const n = parseInt(String(hex || "#555").slice(1), 16);
const r = (n >> 16) & 255, g = (n >> 8) & 255, b = n & 255, y = 0.299 * r + 0.587 * g + 0.114 * b;
if (isDark()) return y < 110 ? `rgb(${[r, g, b].map(v => Math.round(v + (255 - v) * 0.55)).join(",")})` : hex;  // lift dark team colours
return y > 200 ? "#3a3f4a" : hex;
}
function disc(ab, size = "sm") {
const t = T(ab);
if (t.logo) return `<span class="disc logo ${size}" data-s="--tc:${teamInk(ab)}"><img ${crest(logoDark(t))} alt="" loading="lazy" decoding="async"></span>`;
return `<span class="disc ${size}" data-s="background:${readable(t.color)}">${h(ab)}</span>`;
}
const tlink = ab => `<a class="tlink" href="#/team/${h(ab)}">${disc(ab, "xs")}<span>${h(T(ab).short)}</span></a>`;
const ev = e => `<span class="pill ${h(e)}">${h(EVID[e] || e)}</span>`;
const effCls = x => (x > 0.05 ? "up" : x < -0.05 ? "down" : "flat");
const fav = c => (c.margin >= 0 ? c.home : c.away);
function spreadTxt(c) {
const f = fav(c);
return `${T(f).abbr} −${half(Math.abs(c.margin))}`;
}
function mindTxt(c) {
if (c.mind == null || Math.abs(c.mind) < 0.05) return "even";
return `${sgn(Math.abs(c.mind))} ${T(c.mind > 0 ? c.home : c.away).abbr}`;
}
function stypeLabel(s) { return s === 3 ? "Playoffs" : s === 5 ? "Play-in" : "Regular season"; }
function demoBanner() {
return META.mode === "demo"
? `<p class="banner demo">Preview with a simulated league: teams are real, every game, score, player and injury is invented. Real data appears once the site runs on GitHub with the ESPN feed.</p>` : "";
}
function setTitle(t) { document.title = t ? `${t} · Tip-Off Numbers` : "Tip-Off Numbers"; }
/* ---------------------------------------------------------------- pieces */
function fcard(c) {
const done = c.home_pts != null;
const live = c.live;
const rows = [["away", c.away, c.away_rec, 1 - c.win_home, c.away_pts], ["home", c.home, c.home_rec, c.win_home, c.home_pts]];
const winner = done ? (c.home_pts > c.away_pts ? c.home : c.away) : null;
const top = done
? `<span>${day(c.day)} · Final${c.ot ? ` (${c.ot > 1 ? c.ot : ""}OT)` : ""}</span><span class="res-hit ${c.hit ? "y" : "n"}">${c.kind === "frozen" ? "estimate" : "model check"} ${c.hit ? "✓" : "✗"}</span>`
: live ? `<span class="live">Live · ${h(live.detail || "")}</span><span>${h(stypeLabel(c.stype))}</span>`
: `<span>${tip(c.tip)}</span><span>${c.tv ? `<span class="chip tv">National TV</span>` : ""}</span>`;
const team = ([side, ab, rec, p, pts]) => {
const lead = !done && p >= 0.5;
const cls = done ? (ab === winner ? "w" : "l") : "";
const right = done ? `<span class="pp">${pts}</span>` : live ? `<span class="pp">${live[side + "_pts"] ?? ""}</span>` : `<span class="pp ${lead ? "lead" : ""}">${pct(p)}</span>`;
return `<div class="fc-team ${cls}">${disc(ab, "sm")}<span class="nm">${h(T(ab).short)}<small>${h(rec || "")}</small></span>${right}</div>`;
};
const tags = (c.tags || []).map(t => `<span class="chip">${h(T(t.team).abbr)} · ${h(t.label)}</span>`).join("");
return `<a class="fcard" href="#/game/${h(c.id)}" data-s="--hc:${readable(T(c.home).color)};--ac:${readable(T(c.away).color)}">
<div class="fc-top">${top}</div>${rows.map(team).join("")}
<div class="fc-exp"><div><b>${done ? `${T(fav(c)).abbr} ${pct(Math.max(c.win_home, 1 - c.win_home))}` : spreadTxt(c)}</b>${done ? "estimate" : "spread est."}</div>
<div><b>${fx(c.total, 0)}</b>total est.</div><div><b class="m">${mindTxt(c)}</b>mind edge</div></div>
${tags ? `<div class="fc-tags">${tags}</div>` : ""}</a>`;
}
function byDay(cards) {
const m = new Map();
for (const c of cards) { if (!m.has(c.day)) m.set(c.day, []); m.get(c.day).push(c); }
return m;
}
function standingsTable(rows, short = false) {
if (short === "std") {
const hd = `<tr><th></th><th>Team</th><th class="n">W</th><th class="n">L</th><th class="n" title="Games behind the leader">Behind</th><th class="n">Last 10</th><th class="n">Streak</th><th class="n" title="Projected wins from 4,000 simulations">Proj. wins</th><th>Playoff chance</th></tr>`;
const bd = rows.map(r => `<tr class="z-${r.zone}${r.seed === 6 || r.seed === 10 ? " cut" : ""}"><td class="pos">${r.seed}</td><td>${tlink(r.abbr)}</td><td class="n">${r.w}</td><td class="n">${r.l}</td><td class="n">${r.gb ? fx(r.gb, 1) : "–"}</td><td class="n">${r.l10}</td><td class="n">${h(r.streak)}</td><td class="n">${r.odds ? fx(r.odds.wins, 0) : "–"}</td><td>${r.odds ? `<span class="oddsbar"><span data-s="width:${r.odds.playoffs * 100}%"></span></span>${pct(r.odds.playoffs)}` : "–"}</td></tr>`).join("");
return `<div class="tscroll"><table class="st-std">${hd}${bd}</table></div>`;
}
const cols = short
? `<tr><th></th><th>Team</th><th class="n">W</th><th class="n">L</th><th class="n">GB</th><th class="n">Net</th><th class="n">Playoffs</th></tr>`
: `<tr><th></th><th>Team</th><th class="n">W</th><th class="n">L</th><th class="n">Pct</th><th class="n">GB</th><th class="n">Home</th><th class="n">Away</th><th class="n">Conf</th><th class="n">L10</th><th class="n">Strk</th><th class="n">Pt diff</th><th class="n" title="Wins above what point differential predicts">Wins vs points</th><th class="n" title="Rating: points better than an average team per game">Rating</th><th class="n" title="Last 5 games versus expectation">Form</th><th class="n" title="Projected wins">Proj W</th><th title="Chance to make the playoffs (incl. via the play-in)">Playoffs</th><th class="n" title="Chance of a top-6 seed">Top 6</th></tr>`;
const body = rows.map(r => {
const cut = r.seed === 6 || r.seed === 10 ? " cut" : "";
const base = `<td class="pos">${r.seed}</td><td>${tlink(r.abbr)}</td><td class="n">${r.w}</td><td class="n">${r.l}</td>`;
const rest = short
? `<td class="n">${r.gb ? fx(r.gb, 1) : "–"}</td><td class="n">${sgn(r.net)}</td><td class="n">${r.odds ? pct(r.odds.playoffs) : "–"}</td>`
: `<td class="n">${fx(r.pct, 3).replace(/^0/, "")}</td><td class="n">${r.gb ? fx(r.gb, 1) : "–"}</td><td class="n">${r.home}</td><td class="n">${r.away}</td><td class="n">${r.conf}</td><td class="n">${r.l10}</td><td class="n">${r.streak}</td><td class="n">${sgn(r.pd)}</td><td class="n">${sgn(Math.round((r.w - (r.w + r.l) * (.5 + .033 * r.pd)) * 10) / 10)}</td><td class="n">${sgn(r.net)}</td><td class="n ${effCls(r.confidence)}">${sgn(r.confidence)}</td><td class="n">${r.odds ? fx(r.odds.wins, 0) : "–"}</td><td>${r.odds ? `<span class="oddsbar"><span data-s="width:${r.odds.playoffs * 100}%"></span></span>${pct(r.odds.playoffs)}` : "–"}</td><td class="n">${r.odds ? pct(r.odds.top6) : "–"}</td>`;
return `<tr class="z-${r.zone}${cut}">${base}${rest}</tr>`;
}).join("");
return `<div class="tscroll"><table>${cols}${body}</table></div>`;
}

/* ---------------------------------------------------------------- shared: browser storage, live game polling */
const LS = {
get(k, d) { try { const v = localStorage.getItem(k); return v == null ? d : JSON.parse(v); } catch (e) { return d; } },
set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* storage unavailable */ } },
};
let liveTimer = null;
/* our chance as 20 dots ("about 13 in 20"): counted outcomes read better than a bare percentage */
const dots = (p, n = 20) => { const k = Math.max(0, Math.min(n, Math.round(p * n))); return `<span class="dots" role="img" aria-label="About ${k} in ${n}">${"<i class=on></i>".repeat(k)}${"<i></i>".repeat(n - k)}</span>`; };
/* seconds on ESPN's clock: "5:48", but "45.2" in the last minute */
const secLeft = c => String(c || 0).split(":").reduce((t, x) => t * 60 + +x, 0);
/* share of the game still to play, from ESPN's period and clock (overtime counts its own 5 minutes) */
const paceLeft = lg => { if (lg.final) return 0; const clk = secLeft(lg.dclock) / 60;
return lg.period <= 4 ? Math.max(0, 48 - ((lg.period - 1) * 12 + (12 - clk))) / 48 : Math.max(0, clk) / 48; };
/* on pace for (design 2026-12-19): what he has now plus our pre-game rate for the share of his minutes still to come */
const paceFor = (p, st, lg) => { const c = (lg.players || {})[String(p.id)] || {}; return (c[st] || 0) + (p[st] || 0) * paceLeft(lg); };
function stopLive() { clearInterval(liveTimer); liveTimer = null; }
async function liveGame(gid) {
const j = await fetch(`https://site.api.espn.com/apis/site/v2/sports/basketball/nba/summary?event=${encodeURIComponent(gid)}`).then(r => r.json());
const comp = j.header.competitions[0], st = comp.status.type;
const side = k => comp.competitors.find(c => c.homeAway === k) || {};
const g = { state: st.state, final: st.completed, clock: st.shortDetail, period: comp.status.period || 1, dclock: comp.status.displayClock || "12:00", plays: j.plays || [], players: {},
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
/* ---- terminal kit (2026-12-05): small SVG charts and the game ticker */
const spark = (fl, w = 84, hh = 22) => {
if (!fl || !fl.length) return "";
const n = fl.length, bw = w / n, m = Math.max(8, ...fl.map(Math.abs)), up = fl.filter(v => v > 0).length;
return `<svg class="spark" viewBox="0 0 ${w} ${hh}" width="${w}" height="${hh}" role="img" aria-label="Beat our projection in ${up} of the last ${n} games"><line x1="0" x2="${w}" y1="${hh / 2}" y2="${hh / 2}"/>${fl.map((v, i) => `<rect x="${(i * bw + 1).toFixed(1)}" y="${(hh / 2 - Math.max(v, 0) / m * hh / 2).toFixed(1)}" width="${(bw - 2).toFixed(1)}" height="${Math.max(Math.abs(v) / m * hh / 2, 1).toFixed(1)}" class="${v > 0 ? "u" : "d"}"/>`).join("")}</svg>`;
};
const winBar = pa => `<span class="wbar"><i data-w="${Math.round(pa * 100)}"></i></span>`;
const sizeBars = root => root.querySelectorAll("[data-w]").forEach(e => { e.style.width = e.dataset.w + "%"; });
async function ticker() {
const el = document.getElementById("ticker");
if (!el) return;
try {
const sch = await get("schedule.json"), up = (sch.upcoming || []).slice(0, 14);
const fin = (sch.results || []).filter(c => c.home_pts != null && c.day === (sch.results[0] || {}).day).slice(0, 8);
if (!up.length && !fin.length) { el.hidden = true; return; }
const t = iso => new Date(iso).toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit", hour12: false });
const lg = ab => T(ab).logo ? `<img ${crest(T(ab).logo)} alt="" width="16" height="16" loading="lazy">` : "";
const fv = c => c.win_home >= .5 ? c.home : c.away;
el.innerHTML = fin.map(c => `<a class="tk fin" href="#/game/${h(c.id)}" data-a="${h(T(c.away).color)}" data-h="${h(T(c.home).color)}" aria-label="Final: ${h(T(c.away).short)} ${c.away_pts}, ${h(T(c.home).short)} ${c.home_pts}. We gave ${h(T(fv(c)).short)} ${pct(Math.max(c.win_home, 1 - c.win_home))}: ${c.hit ? "called right" : "missed"}"><span>${lg(c.away)}${h(c.away)}<b class="num">${c.away_pts}</b></span><span>${lg(c.home)}${h(c.home)}<b class="num">${c.home_pts}</b></span><em class="${c.hit ? "ok" : "no"}">${c.hit ? "Called" : "Missed"}</em></a>`).join("") + up.map(c => `<a class="tk" href="#/game/${h(c.id)}" data-a="${h(T(c.away).color)}" data-h="${h(T(c.home).color)}" aria-label="${h(T(c.away).short)} at ${h(T(c.home).short)}, ${pct(1 - c.win_home)} to ${pct(c.win_home)}"><span>${lg(c.away)}${h(c.away)}<b class="num">${pct(1 - c.win_home)}</b></span><span>${lg(c.home)}${h(c.home)}<b class="num">${pct(c.win_home)}</b></span><em>${c.day === up[0].day ? t(c.tip) : new Date(c.tip).toLocaleDateString("en-GB", { weekday: "short" })}</em></a>`).join("");
el.querySelectorAll(".tk").forEach(a => { a.style.setProperty("--a", a.dataset.a); a.style.setProperty("--h", a.dataset.h); });
} catch (e) { el.hidden = !el.innerHTML; }
}
const barsVsLine = (log, st, label) => {
const g = log.filter(x => x.proj && x.proj[st] != null && x[st] != null).slice(0, 15).reverse();
if (!g.length) return "";
const w = 640, hh = 190, n = g.length, bw = w / n, top = Math.max(...g.map(x => Math.max(x[st], x.proj[st]))) * 1.15 || 1, sy = v => hh - 18 - v / top * (hh - 34);
const beat = g.slice(-10).filter(x => x[st] > x.proj[st]).length;
return `<svg class="bvl" viewBox="0 0 ${w} ${hh}" role="img" aria-label="${label}: last ${n} games against our projection; beat it in ${beat} of the last ${Math.min(10, n)}">${g.map((x, i) => { const v = x[st], pj = x.proj[st], X = i * bw, yl = sy(pj) < sy(v) && sy(v) - sy(pj) < 20 ? sy(pj) - 5 : sy(v) - 4;  // the result never sits under our line
return `<rect class="${v > pj ? "u" : "d"}" x="${(X + 4).toFixed(0)}" y="${sy(v).toFixed(0)}" width="${Math.max(bw - 8, 2).toFixed(0)}" height="${Math.max(hh - 18 - sy(v), 1).toFixed(0)}" rx="3"/><text x="${(X + bw / 2).toFixed(0)}" y="${yl.toFixed(0)}" class="bl">${fx(v, 0)}</text><line class="pj" x1="${(X + 2).toFixed(0)}" x2="${(X + bw - 2).toFixed(0)}" y1="${sy(pj).toFixed(0)}" y2="${sy(pj).toFixed(0)}"/><text x="${(X + bw / 2).toFixed(0)}" y="${hh - 4}" class="ax">${h(x.opp)}</text>`; }).join("")}</svg><p class="tsub">Beat our projection in ${beat} of the last ${Math.min(10, n)} games.</p>`;
};
const ladderHtml = (lines, st) => (lines || []).length ? lines.map(l => `<div class="ldr"><span>${Math.ceil(l.line)}+</span><span class="lb"><i data-w="${Math.round(l.over * 100)}"></i></span><b class="num">${pct(l.over)}</b></div>`).join("") : `<p class="tsub">No projection for the next game.</p>`;

/* free Wikimedia Commons photos (pipeline/photos.py): always shown with author and licence */
/* official cutout in the current team kit: NBA.com 1040x760 when we know the NBA id, else ESPN 600x436 */
const cutoutErr = (id, big) => { const f = `/i/headshots/nba/players/full/${encodeURIComponent(id)}.png`; return "https://a.espncdn.com" + (big ? f : `/combiner/i?img=${f}&w=350&h=254`); };
const cutout = (id, nba, big) => nba ? `https://cdn.nba.com/headshots/nba/latest/${big && innerWidth > 700 ? "1040x760" : "520x380"}/${encodeURIComponent(nba)}.png` : cutoutErr(id, big);
/* run fn when el is about to come on screen: a chart further down brings its 158 KB of code only then */
const near = (el, fn) => { if (!el) return; if (el._io) el._io.disconnect(); el._io = new IntersectionObserver(es => { if (es.some(e => e.isIntersecting)) { el._io.disconnect(); fn(); } }, { rootMargin: "300px" }); el._io.observe(el); };
// Image fallbacks without inline handlers (the CSP blocks those): data-fb = second source, then removed; data-rm = removed.
// Responsible-gambling help line (plan W2): neutral, shown where player chances are listed.
const HELP = `If betting stops being fun, free help: <a href="https://www.jugarbien.es" rel="noopener">jugarbien.es</a> (Spain), <a href="https://www.ncpgambling.org/help-treatment/" rel="noopener">1-800-GAMBLER</a> (US).`;
document.addEventListener("error", e => {
  const t = e.target;
  if (!(t instanceof HTMLImageElement)) return;
  if (t.dataset.fb && !t.dataset.f) { t.dataset.f = 1; t.src = t.dataset.fb; } else if (t.dataset.fb || t.hasAttribute("data-rm")) t.remove();
}, true);
const credit = ph => ph ? `<a class="pcred" href="${h(ph.page)}" target="_blank" rel="noopener">Photo: ${h(ph.by)}, ${h(ph.lic)}</a>` : "";
function teamSet(ab) {
const t = T(ab), lum = c => { const f = v => { v /= 255; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; }, n = parseInt((c || "#555555").slice(1), 16); return .2126 * f(n >> 16) + .7152 * f(n >> 8 & 255) + .0722 * f(n & 255); };
let bg = t.color || "#33415C", n = parseInt(bg.slice(1), 16), r = n >> 16, g = n >> 8 & 255, b = n & 255;
for (let i = 0; i < 14 && 1.05 / (lum("#" + ((1 << 24) + (r << 16) + (g << 8) + b).toString(16).slice(1)) + .05) < 4.6; i++) { r = r * .88 | 0; g = g * .88 | 0; b = b * .88 | 0; }
bg = "#" + ((1 << 24) + (r << 16) + (g << 8) + b).toString(16).slice(1);
const a = t.alt || "#FFFFFF", k = (Math.max(lum(a), lum(bg)) + .05) / (Math.min(lum(a), lum(bg)) + .05);
return { bg, num: k >= 1.6 ? a : "rgba(255,255,255,.22)" };
}
const shot = id => id ? `<img class="hs" src="https://a.espncdn.com/combiner/i?img=/i/headshots/nba/players/full/${h(id)}.png&w=96&h=70" alt="" loading="lazy" data-rm>` : "";

const logoDark = t => t.logo ? t.logo.replace("/500/", "/500-dark/") : null;
/* a crest at the size it is shown, from ESPN's own resizer (6 KB, the full file is 60); the full file steps in if that fails */
const logoAt = (u, n = 96) => u ? u.replace("/i/team", "/combiner/i?img=/i/team") + `&w=${n}&h=${n}` : "";
const crest = (u, n) => `src="${h(logoAt(u, n))}" data-fb="${h(u)}"`;
const monoText = bg => { const n = parseInt(bg.slice(1), 16), f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; };
const L = 0.2126 * f(n >> 16 & 255) + 0.7152 * f(n >> 8 & 255) + 0.0722 * f(n & 255); return (L + 0.05) / 0.05 > 1.05 / (L + 0.05) ? "#0A0B0F" : "#fff"; };
const mono = (ab, cls = "") => { const t = T(ab), bg = teamInk(ab), lg = logoDark(t);
return lg ? `<span class="mono lg ${cls}" data-s="--tc:${bg}" title="${h(t.name || t.abbr)}"><img ${crest(lg)} alt="${h(t.abbr)}" loading="lazy" decoding="async"></span>`
: `<span class="mono ${cls}" data-s="background:${bg};color:${monoText(bg)}">${h(t.abbr)}</span>`; };
