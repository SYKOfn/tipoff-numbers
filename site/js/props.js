/* Props screener (2026-12-11): tonight's books' main lines next to our number, our chance over the line and how
   often each player cleared it in his last 10. Descriptive and neutral: no picks, no betting advice. */
const PR_S = { pts: "Points", reb: "Rebounds", ast: "Assists", tpm: "Threes" };
let PR_ST = "all", PR_SORT = "gap";
async function props() {
  const list = await get("players.json");
  setTitle("Props");
  const rows = [];
  for (const p of list) for (const [k, b] of Object.entries(p.bl || {})) if (PR_S[k] && b[4] != null) rows.push({ p, k, line: b[0], over: b[1], hit: b[2], n: b[3], ours: b[4], gap: b[4] - b[0] });
  const show = rows.filter(r => PR_ST === "all" || r.k === PR_ST).sort((a, b) => PR_SORT === "chance" ? Math.abs(b.over - .5) - Math.abs(a.over - .5) : PR_SORT === "hit" ? Math.abs(b.hit / (b.n || 1) - .5) - Math.abs(a.hit / (a.n || 1) - .5) : Math.abs(b.gap) - Math.abs(a.gap));
  const seg = (id, opts, cur) => `<div class="seg" role="group" aria-label="${id}">${opts.map(([k, l]) => `<button type="button" data-${id}="${k}" aria-pressed="${k === cur}">${l}</button>`).join("")}</div>`;
  app.innerHTML = `<div class="wrap tm-page">${demoBanner()}<h1>Props</h1>
<p class="sub">Tonight's DraftKings main lines next to our number, our chance of going over, and how often each player cleared the line in his last 10 games. Predictions, not betting advice.</p>
<div class="pr-bar">${seg("st", [["all", "All"], ...Object.entries(PR_S)], PR_ST)}${seg("sort", [["gap", "Biggest gap"], ["chance", "Strongest chance"], ["hit", "Most one-sided last 10"]], PR_SORT)}</div>
${show.length ? `<div class="tw" tabindex="0" role="region" aria-label="Tonight's lines"><table class="dt pr-t"><thead><tr><th>Player</th><th>Stat</th><th class="n">Line</th><th class="n">Our number</th><th class="n">Gap</th><th class="n">Our chance over</th><th class="n">Last 10 over</th></tr></thead><tbody>
${show.slice(0, 150).map(r => `<tr><td><a href="#/player/${h(r.p.id)}">${h(r.p.name)}</a> <span class="tsub">${h(r.p.team)} ${r.p.next_home ? "vs" : "at"} ${h(r.p.next_opp || "")}</span></td><td class="pr-st">${PR_S[r.k]}</td><td class="n num" data-l="Line">${fx(r.line)}</td><td class="n num" data-l="Ours">${fx(r.ours)}</td><td data-l="Gap" class="n num ${r.gap > 0 ? "up" : r.gap < 0 ? "dn" : ""}">${r.gap > 0 ? "+" : ""}${fx(r.gap)}</td><td class="n num" data-l="Chance over">${pct(r.over)}</td><td class="n num" data-l="Last 10">${r.hit}/${r.n}</td></tr>`).join("")}</tbody></table></div>
<p class="tsub mt8">${show.length} lines${show.length > 150 ? ", the first 150 shown" : ""}. Gap is our number minus the line. Our chance comes from the same projection; it does not yet beat the bookmakers' own chances on our record page.</p>` : `<p class="empty">No books' lines yet for tonight. They usually appear on the morning of game day.</p>`}</div>`;
  app.querySelector(".pr-bar").onclick = e => { const b = e.target.closest("button"); if (!b) return; if (b.dataset.st) PR_ST = b.dataset.st; if (b.dataset.sort) PR_SORT = b.dataset.sort; props(); };
}
