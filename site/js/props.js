/* Props screener: tonight's bookmaker main lines next to our number, our chance over the line, how often each player
   cleared it (last 5, 10, 20, season, against tonight's opponent), how the line moved since it opened, and a matchup
   grade from his team's attack by position and tonight's defence of it (muBoth in players.js). Descriptive and neutral: no picks, no betting advice. */
const PR_S = { pts: "Points", reb: "Rebounds", ast: "Assists", tpm: "Threes" };
const PR_F = { st: "all", sort: "gap", game: "", q: "", mo: "", top: "", n: 20 };  // n: rows shown before "Show all"
const PR_G = s => s == null ? "" : { "Very strong": "A", Strong: "B", Average: "C", Weak: "D", "Very weak": "F" }[muLab(s)[0]];
const PR_POS = { G: "guards", F: "forwards", C: "centres" };
async function props() {
  const [list, dvp] = await Promise.all([get("players.json"), get("dvp.json").catch(() => null)]);
  setTitle("Props");
  const rows = [];
  for (const p of list) for (const [k, b] of Object.entries(p.bl || {})) {
    if (!PR_S[k] || b[4] == null) continue;
    const ps = (p.pos || "").charAt(0), dv = dvp && dvp.teams && dvp.teams[p.next_opp] && dvp.teams[p.next_opp][ps], at = dvp && dvp.attack && dvp.attack[p.team] && dvp.attack[p.team][ps];
    const mu = dv && dv[k] && at && at[k] ? muBoth(dvp, p.team, p.next_opp, ps, k) : null, hr = (c, n) => n ? c / n : null;
    const game = p.next_home ? `${p.next_opp} at ${p.team}` : `${p.team} at ${p.next_opp}`;
    rows.push({ p, k, line: b[0], over: b[1], ours: b[4], gap: b[4] - b[0], game, mu, grade: PR_G(mu), at: at && at[k], dv: dv && dv[k], pos: PR_POS[ps],
      w: [[b[5], b[6]], [b[2], b[3]], [b[7], b[8]], [b[9], b[10]], [b[11], b[12]], [b[14], b[15]], [b[16], b[17]]], r10: hr(b[2], b[3]), open: b[13], mate: b[18], rec: [b[19], b[20]] });
  }
  const games = [...new Set(rows.map(r => r.game))].sort(), MY = new Set(myPlayers());
  if (PR_F.game && !games.includes(PR_F.game)) PR_F.game = "";
  const q = PR_F.q.trim().toLowerCase();
  const show = rows.filter(r => (PR_F.st === "all" || r.k === PR_F.st) && (!PR_F.game || r.game === PR_F.game) && (!PR_F.mo || r.mate)
    && (!q || r.p.name.toLowerCase().includes(q) || r.p.team.toLowerCase() === q || (T(r.p.team).short || "").toLowerCase().includes(q)))
    .sort((a, b) => PR_F.sort === "chance" ? Math.abs(b.over - .5) - Math.abs(a.over - .5)
      : PR_F.sort === "hit" ? Math.abs((b.r10 ?? .5) - .5) - Math.abs((a.r10 ?? .5) - .5)
      : PR_F.sort === "rec" ? (b.rec[1] ? b.rec[0] / b.rec[1] : -1) - (a.rec[1] ? a.rec[0] / a.rec[1] : -1)
      : PR_F.sort === "mu" ? (b.mu ?? -1) - (a.mu ?? -1)
      : PR_F.sort === "move" ? Math.abs((b.open != null ? b.line - b.open : 0)) - Math.abs((a.open != null ? a.line - a.open : 0))
      : Math.abs(b.gap) - Math.abs(a.gap));
  if (MY.size) show.sort((a, b) => MY.has(String(b.p.id)) - MY.has(String(a.p.id)));  // My players first
  const seg = (id, opts, cur) => `<div class="seg" role="group" aria-label="${id === "st" ? "Stat" : "Sort by"}">${opts.map(([k, l]) => `<button type="button" data-${id}="${k}" aria-pressed="${k === cur}">${l}</button>`).join("")}</div>`;
  const hit = ([c, n]) => n ? `<span class="pr-h ${c / n >= .7 ? "hi" : c / n <= .3 ? "lo" : ""}">${c}/${n}</span>` : `<span class="tsub">–</span>`;
  const mv = r => r.open == null || r.open === r.line ? `<span class="tsub">–</span>` : `<span class="num">${r.line > r.open ? "▲" : "▼"} from ${fx(r.open)}</span>`;
  const chips = [PR_F.st !== "all" && ["st", PR_S[PR_F.st]], PR_F.game && ["game", PR_F.game], q && ["q", `“${PR_F.q.trim()}”`]].filter(Boolean);
  app.innerHTML = `<div class="wrap tm-page">${demoBanner()}<h1>Props</h1>
<p class="sub">Tonight's lines, our number and our chance that each goes over. Tap a line to check the price you see. Predictions, not advice.${META.injuries_as_of ? ` Injuries checked ${new Date(META.injuries_as_of).toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" })}.` : ""}</p>
${(() => {
  const tips = list.filter(p => p.next_tip && p.next_best && !/out|doubtful/i.test(p.status || "")).map(p => p.next_tip).sort();
  if (!tips.length) return "";
  const day = tips[0].slice(0, 10), cut = new Date(Date.parse(tips[0]) + 18 * 3600e3).toISOString();
  const pool = list.filter(p => p.next_tip && p.next_tip <= cut && !/out|doubtful/i.test(p.status || ""));
  const steady = pool.flatMap(p => (p.next_steady || []).map(b => ({ p, ...b, line: b.k - .5 }))).sort((a, b) => b.over - a.over || b.k - a.k).slice(0, 10);
  const sd = PR_F.top === "steady" && steady.length > 0;
  const top = sd ? steady : pool
    .flatMap(p => (p.next_best || []).filter(b => ["pts", "reb", "ast", "tpm"].includes(b.stat)).map(b => ({ p, ...b }))).sort((a, b) => b.over - a.over || b.line - a.line).slice(0, 10);
  return top.length ? `<section class="pr-top" aria-labelledby="prt"><h2 id="prt" class="h2t">Most likely tonight</h2>
${steady.length ? `<div class="seg pr-ts" role="group" aria-label="Which list"><button type="button" data-top="" aria-pressed="${!sd}">Our strongest</button><button type="button" data-top="steady" aria-pressed="${sd}">Steady</button></div>` : ""}
${sd ? `<p class="tsub">Cleared in at least 18 of his last 20 games, and our chance agrees within 5 points. 4 to 29 December: 797 lines like these, 95% came true.</p>` : `<p class="tsub">The highest total we give each player at least a 60% chance of reaching: tonight's ten surest. Their prices are short for the same reason.</p>`}
<ol class="pr-tl">${top.map(t => `<li><span><a href="#/player/${h(t.p.id)}">${h(t.p.name)}</a> <span class="tsub">${h(t.p.team)} ${t.p.next_home ? "vs" : "at"} ${h(t.p.next_opp || "")}</span>${sd ? ` <span class="tsub pr-l20">${t.hits} of last 20</span>` : ""}</span><b class="num">${Math.ceil(t.line)}+ ${h((PR_S[t.stat] || t.stat).toLowerCase())}</b><span class="num pr-tp">${pct(t.over)}</span></li>`).join("")}</ol></section>` : "";
})()}
<div class="pr-bar">${seg("st", [["all", "All"], ...Object.entries(PR_S)], PR_F.st)}
<label class="pr-sel">Game <select id="prg"><option value="">All games</option>${games.map(g => `<option${g === PR_F.game ? " selected" : ""}>${h(g)}</option>`).join("")}</select></label>
<label class="pr-sel">Player or team <input id="prq" type="search" value="${h(PR_F.q)}" placeholder="e.g. Tatum or BOS" autocomplete="off"></label></div>
<div class="pr-bar">${seg("sort", [["gap", "Biggest gap"], ["chance", "Strongest chance"], ["hit", "Most one-sided last 10"], ["mu", "Strongest matchup"], ["move", "Line moved most"], ["rec", "Our best record"]], PR_F.sort)}<button type="button" class="pr-chip" data-mo aria-pressed="${!!PR_F.mo}">Teammate out tonight</button></div>
${chips.length ? `<div class="pr-chips" aria-label="Active filters">${chips.map(([k, l]) => `<button type="button" class="pr-chip" data-x="${k}" aria-label="Remove filter ${h(l)}">${h(l)} ✕</button>`).join("")}<button type="button" class="pr-chip clr" data-x="all">Clear all</button><span class="tsub">${show.length} of ${rows.length} lines</span></div>` : ""}
${show.length ? `<div class="tw pr-w" tabindex="0" role="region" aria-label="Tonight's lines"><table class="dt pr-t"><thead><tr><th>Player</th><th>Stat</th><th class="n">Line</th><th class="n">Moved</th><th class="n">Ours</th><th class="n">Gap</th><th class="n">Chance over</th><th class="n" title="What his team makes from his position and what tonight's opponent allows to it, last 15 games: A very strong, F very weak. About 95% his team's side, as each has counted since 2017. Already in our number">Matchup</th><th class="n">L5</th><th class="n">L10</th><th class="n">L20</th><th class="n">Season</th><th class="n">Vs opp</th><th class="n" title="Games over the line at tonight's venue, home or away">Venue</th><th class="n" title="Games over the line when the teammate who is out tonight also missed">Mate out</th><th class="n" title="In how many of his last games our number was closer to the result than his previous-10-game average">Our record</th></tr></thead><tbody>
${show.slice(0, PR_F.n).map(r => `<tr><td><div class="tpl-w">${starBtn(r.p.id, r.p.name)}<a class="tpl" href="#/player/${h(r.p.id)}">${shot(r.p.id)}<span><b>${h(r.p.name)}</b><small>${h(r.p.team)} ${r.p.next_home ? "vs" : "at"} ${h(r.p.next_opp || "")}</small></span></a></div></td><td class="pr-st">${PR_S[r.k]}</td><td class="n num" data-l="Line"><a class="pr-ln" href="#/check/${h(r.p.id)}/${r.k}/${r.ours < r.line ? "under" : "over"}/${r.line}" aria-label="Check ${h(r.p.name)} ${fx(r.line)} ${h(PR_S[r.k].toLowerCase())}">${fx(r.line)}</a></td><td class="n" data-l="Moved">${mv(r)}</td><td class="n num" data-l="Ours">${fx(r.ours)}</td><td data-l="Gap" class="n num ${r.gap > 0 ? "up" : r.gap < 0 ? "dn" : ""}">${r.gap > 0 ? "+" : ""}${fx(r.gap)}</td><td class="n num" data-l="Over">${pct(r.over)}</td><td class="n" data-l="Matchup">${r.grade ? `<span class="pr-g g${r.grade}" title="${h(r.p.team)} make ${fx(r.at[0])} ${h(PR_S[r.k].toLowerCase())} a game from ${h(r.pos)}, ${ordn(r.at[1])} most of 30. ${h(r.p.next_opp)} allow ${fx(r.dv[0])} to them, ${ordn(r.dv[1])} most">${r.grade}</span>` : `<span class="tsub">–</span>`}</td>${r.w.map((x, i) => `<td class="n" data-l="${["L5", "L10", "L20", "Season", "Vs " + (r.p.next_opp || "opp"), r.p.next_home ? "Home" : "Away", r.mate ? "No " + r.mate.replace(/^\S+ /, "") : "Mate out"][i]}"${i === 6 && r.mate ? ` title="Games he played while ${h(r.mate)} was out"` : ""}>${i === 6 && !r.mate ? `<span class="tsub">–</span>` : hit(x)}</td>`).join("")}<td class="n" data-l="Our record">${r.rec[1] ? `<span class="num" title="Our number was closer than his 10-game average in ${r.rec[0]} of his last ${r.rec[1]} games">${r.rec[0]}/${r.rec[1]}</span>` : `<span class="tsub">–</span>`}</td></tr>`).join("")}</tbody></table></div>
${show.length > PR_F.n ? `<button type="button" class="fold" id="prn">Show all ${show.length} lines</button>` : ""}<p class="tsub mt8">Hit counts: games over tonight's line. Chance over: a quarter our model, three quarters the line's price. Our chances don't beat the bookmakers' yet (see the record page).</p><p class="tsub">Predictions, not advice. 18+. ${HELP}</p>` : `<p class="empty">${rows.length ? "No lines match these filters." : "No books' lines yet for tonight. They usually appear on the morning of game day."}</p>`}</div>`;
  if (innerWidth <= 760) foldList(app.querySelector(".pr-tl"), "li", 3, "of tonight's most likely");
  const redraw = () => props().then(() => { const f = document.getElementById(redraw.focus); if (f) { f.focus(); if (f.type === "search") f.setSelectionRange(f.value.length, f.value.length); } });
  app.querySelector(".pr-ts")?.addEventListener("click", e => { const b = e.target.closest("button[data-top]"); if (!b) return; PR_F.top = b.dataset.top; redraw.focus = null; glide(app, redraw); });
  app.querySelectorAll(".pr-bar, .pr-chips").forEach(el => el.addEventListener("click", e => { const b = e.target.closest("button"); if (!b) return;
    if (b.dataset.mo != null) PR_F.mo = PR_F.mo ? "" : "1"; else if (b.dataset.st) PR_F.st = b.dataset.st; else if (b.dataset.sort) PR_F.sort = b.dataset.sort;
    else if (b.dataset.x) { if (b.dataset.x === "all") Object.assign(PR_F, { st: "all", game: "", q: "", mo: "" }); else PR_F[b.dataset.x] = b.dataset.x === "st" ? "all" : ""; }
    else return; redraw.focus = null; glide(app, redraw); }));
  document.getElementById("prg").onchange = e => { PR_F.game = e.target.value; redraw.focus = "prg"; redraw(); };
  const pn = document.getElementById("prn"); if (pn) pn.onclick = () => { const n = PR_F.n; PR_F.n = 1e3; redraw.focus = null; redraw().then(() => app.querySelectorAll(".pr-t tbody tr")[n]?.querySelector("a").focus({ preventScroll: true })); };
  let tq; document.getElementById("prq").oninput = e => { clearTimeout(tq); tq = setTimeout(() => { PR_F.q = e.target.value; redraw.focus = "prq"; redraw(); }, 250); };
}
