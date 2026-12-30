/* Tip-Off Numbers: the line check (#/check, #/check/PLAYER/pts/over/22.5) and My card (#/card). Type a line and a price:
   our chance, the chance that price needs, and where the line sits on the whole curve. Saved lines stay in this browser
   and are scored from the final box score. Predictions, not advice. Loaded only on these two pages. */
"use strict";
(() => {
const ST = [["pts", "Points"], ["reb", "Rebounds"], ["ast", "Assists"], ["tpm", "Threes"], ["pra", "Pts+Reb+Ast"]], LOW = { pts: "points", reb: "rebounds", ast: "assists", tpm: "threes", pra: "pts+reb+ast" };
const KEY = "tipoff-card", card = () => LS.get(KEY, []), keep = a => LS.set(KEY, a.slice(0, 200));
const val = (g, k) => hrVal(g, k);  // js/players.js
/* our published chances: ge[stat] = [n, [chance of n or more, of n+1 or more, ...]] */
const atLeast = (ge, n) => n < ge[0] ? 1 : ge[1][n - ge[0]] ?? 0;
function chance(ge, line, side) {
  const over = atLeast(ge, Math.floor(line) + 1), under = 1 - atLeast(ge, Math.ceil(line)), push = Math.max(0, 1 - over - under);
  return { p: (side === "over" ? over : under) / (1 - push || 1), push };
}
/* prices: decimal 1.91, American -110 or +120, fraction 10/11 */
function price(t) {
  const s = String(t || "").trim().replace(",", ".").replace(/[−–]/, "-"), f = s.match(/^(\d+)\/(\d+)$/), x = parseFloat(s);
  if (f && +f[2]) return 1 + f[1] / f[2];
  if (!/^[+-]?\d+(\.\d+)?$/.test(s)) return null;
  return Math.abs(x) >= 100 ? (x > 0 ? 1 + x / 100 : 1 + 100 / -x) : x > 1 ? x : null;
}
const american = d => d >= 2 ? `+${Math.round((d - 1) * 100)}` : `−${Math.round(100 / (d - 1))}`;
const both = d => `${d.toFixed(2)} (${american(d)})`;
/* the whole curve: one bar for every total, the side being checked in colour */
function curve(ge, line, side, proj, what) {
  const lo = Math.max(0, ge[0] - 1), n = ge[1].length + 1, P = Array.from({ length: n }, (_, i) => Math.max(0, atLeast(ge, lo + i) - atLeast(ge, lo + i + 1))), W = 640 / n, on = k => side === "over" ? k > line : k < line;
  P[n - 1] = Math.min(P[n - 1], P[n - 2] ?? 1);  // the list ends under half a percent: its last bar would hold the whole tail
  const top = Math.max(...P), X = v => (v - lo + .5) * W;
  return `<svg class="ck-c" viewBox="0 0 640 168" role="img" aria-label="Chance of every total. Most likely about ${fx(proj, 0)}; the line is ${line}.">${P.map((p, i) => `<rect class="${on(lo + i) ? "on" : lo + i === line ? "eq" : ""}" x="${(i * W + 1).toFixed(1)}" y="${(140 - 120 * p / top).toFixed(1)}" width="${Math.max(1, W - 2).toFixed(1)}" height="${(120 * p / top).toFixed(1)}" rx="${Math.min(3, W / 4).toFixed(1)}"><title>${lo + i} ${what}: ${(p * 100).toFixed(1)}%</title></rect>`).join("")}
<line x1="${X(line).toFixed(1)}" x2="${X(line).toFixed(1)}" y1="6" y2="146"/><text x="${Math.min(612, Math.max(28, X(line))).toFixed(1)}" y="164" text-anchor="middle">${line}</text>${Math.abs(X(proj) - X(line)) > 90 ? `<text class="dim" x="${X(proj).toFixed(1)}" y="164" text-anchor="middle">we say ${fx(proj)}</text>` : ""}</svg>`;
}
window.checkPage = async (id, st, side, line) => {
  setTitle("Line check");
  const all = await get("players.json"), P = all.filter(p => p.next_pts != null && !p.out).sort((a, b) => b.next_pts - a.next_pts), rec = (await get("accuracy.json").catch(() => ({}))).vs_market || {};
  const mine = myPlayers(), S = { id: (P.find(p => String(p.id) === String(id)) || P.find(p => mine.includes(String(p.id)) && p.bl) || P.find(p => p.bl) || P[0] || {}).id, st: LOW[st] ? st : "pts", side: side === "under" ? "under" : "over", line: +line > 0 ? +line : null, pr: LS.get("checkPrice", "1.91") };
  if (!S.id) { app.innerHTML = `<div class="wrap pt40">${nothing("No games to check", "Projections come back with the next game day.", [["Schedule", "#/games"], ["Track record", "#/accuracy"]])}</div>`; return; }
  app.innerHTML = `<div class="gp"><div class="wrap ck pt40"><div class="tph"><h1>Line check</h1><p>Any line, any price: our chance next to the chance that price needs.</p></div>
<div class="tgrid tg2e"><div><form class="panel2 ck-f"><div class="ck-q"><label for="ckq">Player</label><input id="ckq" type="search" autocomplete="off" role="combobox" aria-expanded="false" aria-controls="ckl" aria-autocomplete="list"><ul id="ckl" role="listbox" aria-label="Players" hidden></ul></div>
<div class="seg" role="group" aria-label="Stat">${ST.map(([k, l]) => `<button type="button" data-k="${k}">${l}</button>`).join("")}</div>
<div class="ck-r"><div class="seg" role="group" aria-label="Side"><button type="button" data-side="over">Over</button><button type="button" data-side="under">Under</button></div>
<div class="hr-line"><button type="button" data-d="-1" aria-label="Lower the line by one">−</button><label><span class="sr">Line</span><input id="ckn" type="text" inputmode="decimal" autocomplete="off"></label><button type="button" data-d="1" aria-label="Raise the line by one">+</button></div></div>
<div class="ck-pr"><label for="ckp">Price you see</label><input id="ckp" type="text" autocomplete="off" value="${h(S.pr)}"><span class="tsub">or −110, or 10/11</span></div></form><section class="panel2 ck-g" id="ckg"></section></div><section class="panel2 ck-o" aria-live="polite" id="cko"></section></div></div></div>`;
  const $ = i => document.getElementById(i), q = $("ckq"), l = $("ckl"), out = $("cko");
  let D = null;
  const who = () => P.find(p => String(p.id) === String(S.id));
  const main = () => { const b = (who().bl || {})[S.st], n = D && D.next && D.next.proj; return b ? b[0] : Math.max(.5, Math.floor((n ? n[S.st] : who().next_pts) - .5) + .5); };
  const draw = () => {
    app.querySelectorAll("[data-k]").forEach(b => b.setAttribute("aria-pressed", b.dataset.k === S.st)); app.querySelectorAll("[data-side]").forEach(b => b.setAttribute("aria-pressed", b.dataset.side === S.side));
    if (S.line == null) S.line = main();
    if (document.activeElement !== $("ckn")) $("ckn").value = S.line;
    if (document.activeElement !== q) q.value = who().name;
    history.replaceState(null, "", `#/check/${S.id}/${S.st}/${S.side}/${S.line}`);
    const p = who(), n = D.next, ge = n && n.ge && n.ge[S.st];
    if (!ge) { out.innerHTML = `<p class="empty">No projection for this one yet. It appears with the next update.</p>`; return; }
    const c = chance(ge, S.line, S.side), d = price(S.pr), need = d && 1 / d, gap = need && Math.round(c.p * 100) - Math.round(need * 100), b = (p.bl || {})[S.st], r = (rec.by_stat || {})[S.st];
    const log = (D.log || []).filter(g => g.min > 0), hit = gs => { const w = gs.filter(g => S.side === "over" ? val(g, S.st) > S.line : val(g, S.st) < S.line).length; return gs.length ? `${w}/${gs.length}` : "–"; }, seas = log.slice(0, (D.current || {}).gp || log.length);
    $("ckg").innerHTML = log.length ? `<h2 class="h2t">Last ${Math.min(15, log.length)} games against ${S.line}</h2>${hrBars(log, S.st, S.line, S.side)}` : ""; $("ckg").hidden = !log.length; hrSize($("ckg"));
    const name = `${S.side === "over" ? "Over" : "Under"} ${S.line} ${LOW[S.st]}`;
    out.innerHTML = `<h2 class="h2t">${h(p.name)}, ${name.toLowerCase()} <span class="tsub">${p.next_home ? "vs" : "at"} ${h(T(p.next_opp).short)} · ${tipTime(p.next_tip)}</span></h2>
<div class="ck-n"><p><b class="num">${pct(c.p)}</b><span>our chance</span></p><p><b class="num">${need ? pct(need) : "–"}</b><span>${need ? "break-even at this price" : "type a price"}</span></p><p class="${gap > 0 ? "up" : gap < 0 ? "dn" : ""}"><b class="num">${gap == null ? "–" : `${gap > 0 ? "+" : gap < 0 ? "−" : ""}${Math.abs(gap)}`}</b><span>gap, per 100 games</span></p></div>
${curve(ge, S.line, S.side, n.proj[S.st], LOW[S.st])}
<div class="hr-grid">${[["Last 10", hit(log.slice(0, 10))], ["This season", hit(seas)], ["Our number", fx(n.proj[S.st])], ["Our fair price", c.p > .01 && c.p < .99 ? both(1 / c.p) : "–"]].map(([k, v]) => `<div class="hr-c"><span class="tsub">${k}</span><b class="num">${v}</b></div>`).join("")}</div>
${c.push > .001 ? `<p class="tsub">Exactly ${S.line} returns the stake: ${pct(c.push)}.</p>` : ""}${b && b[0] !== S.line ? `<p class="tsub">Main line tonight: <button type="button" class="ck-ml" data-main>${fx(b[0])}</button></p>` : ""}
<p class="ck-a"><button type="button" class="ck-s" data-save>${card().some(x => x.i === p.id && x.g === p.next_game && x.st === S.st && x.sd === S.side && x.l === S.line) ? "On My card" : "Save to My card"}</button><a href="#/player/${h(p.id)}">Player page</a><a href="#/card">My card</a></p>
${r && r.lean ? `<p class="tsub">How much is a gap worth? On ${LOW[S.st]}, the side we leaned to came in ${r.lean_wins.toLocaleString("en-US")} of ${r.lean.toLocaleString("en-US")} times (${pct(r.lean_wins / r.lean)}). Small gaps are mostly noise. Predictions, not advice. 18+.</p>` : ""}`;
    S.c = c.p; S.d = d;
  };
  const load = async () => { try { D = await get(`player/${S.id}.json`); } catch (e) { D = {}; } draw(); };
  const list = () => { const t = q.value.trim().toLowerCase(), m = P.filter(p => p.name.toLowerCase().includes(t)).slice(0, 7);
    l.innerHTML = m.map((p, i) => `<li role="option" id="cko${i}" data-id="${h(p.id)}" aria-selected="${!i}">${shot(p.id)}<b>${h(p.name)}</b><span>${h(p.team)} · ${fx(p.next_pts)} pts</span></li>`).join("") || `<li class="empty">No player with a game coming up matches.</li>`;
    l.hidden = false; q.setAttribute("aria-expanded", "true"); q.setAttribute("aria-activedescendant", m.length ? "cko0" : ""); };
  const close = () => { l.hidden = true; q.setAttribute("aria-expanded", "false"); q.removeAttribute("aria-activedescendant"); };
  const pick = i => { S.id = i; S.line = null; close(); q.blur(); load(); };
  q.onfocus = () => { q.select(); }; q.oninput = list;
  q.onkeydown = e => { const L = [...l.querySelectorAll("[data-id]")], a = L.findIndex(x => x.getAttribute("aria-selected") === "true");
    if (e.key === "Escape") { close(); return; }
    if (e.key === "Enter") { e.preventDefault(); if (!l.hidden && L[a]) pick(L[a].dataset.id); return; }
    if (!L.length || !/^Arrow(Up|Down)$/.test(e.key)) return; e.preventDefault(); const b = (a + (e.key === "ArrowDown" ? 1 : -1) + L.length) % L.length;
    L.forEach((x, i) => x.setAttribute("aria-selected", i === b)); q.setAttribute("aria-activedescendant", L[b].id); };
  l.onpointerdown = e => { const x = e.target.closest("[data-id]"); if (x) { e.preventDefault(); pick(x.dataset.id); } };
  q.onblur = () => { close(); q.value = who().name; };
  app.querySelector(".ck-f").onsubmit = e => e.preventDefault();
  $("ckn").oninput = e => { const x = parseFloat(e.target.value.replace(",", ".")); if (x > 0) { S.line = Math.round(x * 2) / 2; draw(); } };
  $("ckp").oninput = e => { S.pr = e.target.value; const d = price(S.pr); e.target.setAttribute("aria-invalid", !!S.pr.trim() && !d); if (d) LS.set("checkPrice", S.pr); draw(); };
  app.querySelector(".ck").onclick = e => { const b = e.target.closest("button"); if (!b || !D) return;
    if (b.dataset.k) { S.st = b.dataset.k; S.line = null; } else if (b.dataset.side) S.side = b.dataset.side; else if (b.dataset.d) S.line = Math.max(.5, S.line + +b.dataset.d); else if ("main" in b.dataset) S.line = main();
    else if ("save" in b.dataset) { const p = who(), a = card(), same = x => x.i === p.id && x.g === p.next_game && x.st === S.st && x.sd === S.side && x.l === S.line;
      if (!a.some(same)) keep([{ i: p.id, n: p.name, t: p.team, o: p.next_opp, hm: !!p.next_home, g: p.next_game, tp: p.next_tip, st: S.st, sd: S.side, l: S.line, d: S.d ? +S.d.toFixed(3) : null, p: +S.c.toFixed(3) }, ...a]); }
    else return;
    draw(); if ("save" in b.dataset) out.querySelector("[data-save]").focus({ preventScroll: true }); };
  await load();
};
/* ---------- My card ---------- */
async function score(a) { // finals fill in the results; r: 1 came in, 0 missed, 2 exactly on the line, 3 did not play
  const open = a.filter(x => x.r == null && Date.parse(x.tp) < Date.now() - 2 * 3600e3);
  if (!open.length) return a;
  const done = new Set(((await get("schedule.json").catch(() => ({}))).results || []).map(g => String(g.id)));
  await Promise.all([...new Set(open.map(x => x.i))].map(async i => {
    const d = await get(`player/${i}.json`).catch(() => null); if (!d) return;
    for (const x of open.filter(y => y.i === i)) { const g = (d.log || []).find(y => String(y.id) === String(x.g));
      if (g && g.min > 0) { x.v = val(g, x.st); x.r = x.v === x.l ? 2 : +(x.sd === "over" ? x.v > x.l : x.v < x.l); } else if (done.has(String(x.g))) x.r = 3; }
  }));
  keep(a); return a;
}
window.cardPage = async () => {
  setTitle("My card");
  const a = await score(card());
  if (!a.length) { app.innerHTML = `<div class="wrap pt40">${nothing("My card is empty", "Check a line and press Save. After the game it is scored here, against our chance and against the price you typed. It stays in this browser: no account needed.", [["Line check", "#/check"], ["Tonight's props", "#/props"]])}</div>`; return; }
  const s = a.filter(x => x.r === 0 || x.r === 1), w = s.filter(x => x.r).length, pr = s.filter(x => x.d), sum = (L, f) => L.reduce((m, x) => m + f(x), 0);
  const res = x => x.r == null ? (Date.parse(x.tp) > Date.now() ? tipTime(x.tp) : "Waiting for the final") : x.r === 3 ? "Did not play" : `${x.v} · ${["missed", "came in", "on the line"][x.r]}`;
  app.innerHTML = `<div class="gp"><div class="wrap ck pt40"><div class="tph"><h1>My card</h1><p>Lines you saved, scored from the final box score. They stay in this browser.</p></div>
${s.length ? `<div class="hr-grid ck-t"><div class="hr-c"><span class="tsub">Came in</span><b class="num">${w} of ${s.length}</b></div><div class="hr-c"><span class="tsub">Our chances said</span><b class="num">${fx(sum(s, x => x.p))}</b></div>${pr.length ? `<div class="hr-c"><span class="tsub">Your prices needed</span><b class="num">${fx(sum(pr, x => 1 / x.d))}${pr.length < s.length ? ` of ${pr.length}` : ""}</b></div>` : ""}</div>` : ""}
<ul class="ck-l">${a.map((x, i) => `<li class="${x.r === 1 ? "ok" : x.r === 0 ? "no" : ""}">${shot(x.i)}<div><a href="#/check/${h(x.i)}/${h(x.st)}/${h(x.sd)}/${x.l}"><b>${h(x.n)}</b> ${x.sd} ${x.l} ${LOW[x.st]}</a><small>${x.hm ? "vs" : "at"} ${h(T(x.o).short)} · we said ${pct(x.p)}${x.d ? ` · price needed ${pct(1 / x.d)}` : ""}</small></div><em class="num">${res(x)}</em><button type="button" data-rm-card="${i}" aria-label="Remove ${h(x.n)} ${x.sd} ${x.l} ${LOW[x.st]}">×</button></li>`).join("")}</ul>
<p class="ck-a"><a class="ck-s" href="#/check">Check another line</a><button type="button" data-csv>Download (CSV)</button></p>${s.length && s.length < 100 ? `<p class="tsub">${s.length} scored line${s.length === 1 ? "" : "s"} say little about skill: luck needs a few hundred to even out.</p>` : ""}</div></div>`;
  app.querySelector(".ck").onclick = e => { const b = e.target.closest("button"); if (!b) return;
    if (b.dataset.rmCard != null) { const n = +b.dataset.rmCard; keep(card().filter((_, i) => i !== n)); cardPage().then(() => { const t = app.querySelectorAll("[data-rm-card]"); (t[Math.min(n, t.length - 1)] || app).focus({ preventScroll: true }); }); return; }
    const csv = ["player,team,opponent,stat,side,line,price,our_chance,tip,result,came_in", ...a.map(x => [`"${x.n}"`, x.t, x.o, x.st, x.sd, x.l, x.d ?? "", x.p, x.tp, x.v ?? "", x.r === 1 ? 1 : x.r === 0 ? 0 : ""].join(","))].join("\n");
    const u = URL.createObjectURL(new Blob([csv], { type: "text/csv" })), k = document.createElement("a"); k.href = u; k.download = "my-card.csv"; k.click(); URL.revokeObjectURL(u); };
};
})();
