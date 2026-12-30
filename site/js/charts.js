/* Tip-Off Numbers: Observable Plot charts (ISC licence, self-hosted in js/vendor), loaded only on the Record and
   Player pages. Colours come from the site's theme tokens at draw time. */
"use strict";
const plotReady = () => need("js/vendor/d3.min.js").then(() => need("js/vendor/plot.min.js")).then(() => window.Plot);
const tok = k => getComputedStyle(document.documentElement).getPropertyValue(k).trim();
/* Plot labels its <g> groups with aria-label, which axe rejects; keep one label on the chart itself */
const plotFix = svg => { svg.querySelectorAll("g[aria-label]").forEach(g => g.removeAttribute("aria-label")); svg.setAttribute("role", "img"); return svg; };
const plotBase = el => ({ width: Math.max(300, el.clientWidth || 640), style: { background: "transparent", color: tok("--mu"), fontSize: "12px", fontFamily: "Inter, sans-serif" } });
/* Player page: every game this season, his 5-game average, and our number before each game */
async function seasonPlot(el, log, st, label) {
  const g = log.filter(x => x.min && x[st] != null).slice().reverse();
  if (g.length < 5 || !(await plotReady())) { el.innerHTML = ""; return; }
  const d = g.map((x, i) => ({ i: i + 1, day: x.day, opp: x.opp, v: x[st], p: x.proj ? x.proj[st] : null,
    avg: g.slice(Math.max(0, i - 4), i + 1).reduce((s, y) => s + y[st], 0) / Math.min(5, i + 1) }));
  const up = tok("--up"), dn = tok("--dn"), br = tok("--brf") || tok("--accent"), tx = tok("--tx");
  el.replaceChildren(plotFix(Plot.plot({ ...plotBase(el), height: 220, marginLeft: 36, ariaLabel: `${label}: every game this season against our number`,
    x: { label: "Game this season", ticks: 8 }, y: { grid: true, label: label },
    marks: [Plot.line(d.filter(x => x.p != null), { x: "i", y: "p", stroke: br, strokeWidth: 2, strokeDasharray: "4 3" }),
      Plot.line(d, { x: "i", y: "avg", stroke: tx, strokeWidth: 2, curve: "monotone-x" }),
      Plot.dot(d, { x: "i", y: "v", r: 3.5, fill: x => x.p == null ? tok("--mu") : x.v > x.p ? up : dn,
        title: x => `${x.day} vs ${x.opp}: ${x.v}${x.p != null ? ` (ours ${x.p.toFixed(1)})` : ""}` }),
      Plot.tip(d, Plot.pointerX({ x: "i", y: "v", title: x => `${x.day} vs ${x.opp}\n${label}: ${x.v}${x.p != null ? `\nOurs: ${x.p.toFixed(1)}` : ""}\n5-game average: ${x.avg.toFixed(1)}` }))] })));
}
/* Record page: our projected margin against the real one, last 40 games */
async function marginPlot(el, recent) {
  const d = (recent || []).filter(r => r.home_pts != null && r.margin != null).map(r => ({ ...r, real: r.home_pts - r.away_pts, ok: (r.win_home >= .5) === (r.home_pts > r.away_pts) }));
  if (d.length < 5 || !(await plotReady())) { el.innerHTML = ""; return; }
  const m = Math.max(...d.map(r => Math.max(Math.abs(r.real), Math.abs(r.margin)))) + 2;
  el.replaceChildren(plotFix(Plot.plot({ ...plotBase(el), height: 300, aspectRatio: 1, marginLeft: 40, marginBottom: 44, ariaLabel: `Our projected home margin against the final margin, last ${d.length} games`,
    x: { domain: [-m, m], label: "Our projected home margin", grid: true }, y: { domain: [-m, m], label: "Final home margin", grid: true },
    marks: [Plot.ruleX([0], { stroke: tok("--line") }), Plot.ruleY([0], { stroke: tok("--line") }),
      Plot.line([[-m, -m], [m, m]], { stroke: tok("--mu"), strokeDasharray: "4 4" }),
      Plot.dot(d, { x: "margin", y: "real", r: 4.5, fill: r => r.ok ? tok("--up") : tok("--dn"), fillOpacity: .85 }),
      Plot.tip(d, Plot.pointer({ x: "margin", y: "real", title: r => `${r.away} at ${r.home}, ${r.day}\nOurs: ${r.margin > 0 ? "+" : ""}${r.margin} home\nFinal: ${r.away_pts}–${r.home_pts}` }))] })));
}
