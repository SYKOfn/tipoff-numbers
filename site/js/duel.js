/* Tip-Off Numbers: player-page styles and extras, loaded before a player page renders (players.js).
   Data from pipeline/profile.py: gp, pos_rank, zones, absent, opp. Context only: none of it feeds the projections. */
"use strict";
(() => {
const css = `.pxg{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:14px;margin-top:14px}
@media (min-width:700px){.pxg{grid-template-columns:repeat(2,minmax(0,1fr))}}
.pxb{display:flex;align-items:flex-end;gap:6px;height:120px;margin:10px 0 4px}
.pxb div{flex:1;position:relative;border-radius:3px 3px 0 0;min-height:2px}
.pxb .up{background:var(--pos)}.pxb .dn{background:var(--neg)}
.pxb i{position:absolute;left:-2px;right:-2px;height:2px;background:var(--ink)}
.pxb span{position:absolute;bottom:100%;left:0;right:0;text-align:center;font-size:12px}
.pxt{display:flex;gap:6px;flex-wrap:wrap}.pxt button{font:inherit;font-size:.85rem;padding:4px 10px;border-radius:999px;border:1px solid var(--line);background:none;color:var(--ink)}
.pxt button[aria-pressed="true"]{background:var(--ink);color:var(--card)}
.pxl{margin:0;padding-left:20px;line-height:1.7}.pxw{grid-column:1/-1}
.px5{display:flex;gap:6px;flex-wrap:wrap;margin-top:8px}.px5 span{font-size:.85rem;padding:3px 8px;border-radius:6px;border:1px solid var(--line)}
.ph-main{align-items:flex-end}.ph-pic{position:relative;flex:none;width:220px;height:160px;overflow:hidden;border:3px solid #1b1209;background:repeating-linear-gradient(115deg,#ffffff14 0 14px,#0000 14px 28px) var(--ca)}
.ph .ph-pic b.num{position:absolute;right:10px;top:-4px;font:700 104px/1 "Oswald",sans-serif;color:#fff6}
.ph-shot{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:top}
.ph-tiles{grid-template-columns:repeat(6,minmax(0,1fr))}
.pxf{display:flex;flex-wrap:wrap;gap:16px 56px;margin-top:14px}.pxf .k{margin:0 0 6px;font-size:.85rem;color:var(--muted)}.pxf .v{margin:0 0 4px;font:700 40px/1 "Oswald",sans-serif}
.pxf .px5 span{font-size:1.1rem;font-weight:700;min-width:2.6em;text-align:center;padding:6px 8px}
.pxf .px5 .up{color:var(--pos);border-color:currentColor;background:color-mix(in srgb,var(--pos) 12%,transparent)}.pxf .px5 .down{color:var(--neg);border-color:currentColor;background:color-mix(in srgb,var(--neg) 12%,transparent)}
.pxw .tscroll{border:0;background:none;padding:0;box-shadow:none;margin:0}.pxw th,.pxw td{white-space:nowrap}#px .px5 .up{color:var(--pos)}#px .px5 .down{color:var(--neg)}
@media (max-width:640px){.ph-tiles .v{font-size:26px}.ph-pic{width:150px;height:110px}.ph .ph-pic b.num{font-size:72px}.ph-tiles{grid-template-columns:repeat(3,minmax(0,1fr))}}`;
if (!document.getElementById("pxcss")) { const s = document.createElement("style"); s.id = "pxcss"; s.textContent = css; document.head.appendChild(s); }
const POS = { G: "guards", F: "forwards", C: "centres" }, ST = { pts: "Points", reb: "Rebounds", ast: "Assists", tpm: "Threes" };
const ZN = { rim: "Rim, 0-4 ft", short: "5-14 ft", mid: "Mid-range", three: "Three" };
const ord = n => { const v = n % 100; return n + ((v >= 11 && v <= 13) ? "th" : ({ 1: "st", 2: "nd", 3: "rd" }[n % 10] || "th")); };
const avg = a => a.length ? a.reduce((x, y) => x + y, 0) / a.length : null;

function bars(p, k) {
  const g = p.log.filter(r => r.proj && r.proj[k] != null && r[k] != null).slice(0, 10).reverse();
  if (!g.length) return `<p class="sub">No projected games yet.</p>`;
  const mx = Math.max(...g.map(r => Math.max(r[k], r.proj[k])), 1);
  const beat = g.filter(r => r[k] > r.proj[k]).length;
  const v = p.log.map(r => r[k]).filter(x => x != null), l5 = avg(v.slice(0, 5)), pr = avg(v.slice(5, 30));
  return `<div class="pxb" role="img" aria-label="${ST[k]} in his last ${g.length} games against our projection">${g.map(r => `<div class="${r[k] > r.proj[k] ? "up" : "dn"}" data-s="height:${r[k] / mx * 100}%" title="${day(r.day)} vs ${h(lab3(r.opp))}: ${r[k]} (we said ${fx(r.proj[k])})"><span class="num">${r[k]}</span><i data-s="bottom:${r.proj[k] / mx * 120}px"></i></div>`).join("")}</div>
<p class="sub small">Oldest on the left. Line: our projection before the game. Green: he beat it (${beat} of ${g.length}).</p>
${l5 != null && pr != null && v.length > 6 ? `<p>${fx(l5)} ${ST[k].toLowerCase()} a game in his last 5, ${l5 >= pr ? "above" : "below"} the ${fx(pr)} of the ${Math.min(v.length - 5, 25)} before.</p>` : ""}`;
}

function oppHtml(p) {
  const o = p.opp; if (!o) return "";
  const nm = h(T(o.abbr).short), d = o.dvp, ps = POS[(p.pos || "F")[0]] || "his position";
  const vs = (p.vs || []).find(x => x.opp === o.abbr);
  return `<div class="panel"><h3>The matchup: ${p.next.home ? "vs" : "at"} ${nm}</h3>
${d ? `<p>${nm} allow the <b>${ord(d.rank)}</b>-most points, <b>${ord(d.rank_reb)}</b>-most rebounds and <b>${ord(d.rank_ast)}</b>-most assists to ${ps} (${fx(d.pts)} points a game).</p>` : ""}
${vs ? `<p>He averages <b class="num">${fx(vs.ppg)}</b> points, ${fx(vs.rpg)} rebounds and ${fx(vs.apg)} assists against them (${vs.gp} games, this season and last).</p>` : ""}
${o.rest != null ? `<p>${nm}: ${o.rest} day${o.rest === 1 ? "" : "s"} of rest, ${o.g8} game${o.g8 === 1 ? "" : "s"} in the last 8 days.</p>` : ""}
${o.last5.length ? `<p class="sub small mt">Last ${o.last5.length} for the ${nm}</p><div class="px5">${o.last5.map(([dd, op, hm, a, b]) => `<span class="${a > b ? "up" : "down"}">${a > b ? "W" : "L"} ${a}-${b} ${hm ? "vs" : "@"} ${h(lab3(op))}</span>`).join("")}</div>` : ""}
<p class="sub small mt">Context only: in our tests, defence against a position did not make projections more accurate.</p></div>`;
}

function zonesHtml(p) {
  const z = p.zones, o = p.opp; if (p.court) return `<div class="panel pxw" id="ctp"></div>`; if (!z) return "";
  const oz = o && o.zones, nm = o ? h(T(o.abbr).short) : "";
  return `<div class="panel pxw"><h3>Where he shoots</h3><div class="tscroll"><table><tr><th>Zone</th><th class="n">Shots</th><th class="n">His FG%</th>${oz ? `<th class="n">${nm} allow</th>` : ""}<th class="n">League</th></tr>
${["rim", "short", "mid", "three"].filter(k => z[k]).map(k => `<tr><td>${ZN[k]}</td><td class="n">${fx(z[k][0])}</td><td class="n">${fx(z[k][1])}%</td>${oz ? `<td class="n">${oz[k] ? `${fx(oz[k][0])}% <span class="sub">(${ord(oz[k][1])} highest)</span>` : "–"}</td>` : ""}<td class="n">${o && o.lg[k] != null ? fx(o.lg[k]) + "%" : "–"}</td></tr>`).join("")}</table></div>
<p class="sub small">Shots a game and field-goal % by distance, from ESPN play-by-play, this regular season.</p></div>`;
}

window.pxHtml = p => {
  const pr = p.pos_rank, ps = POS[(p.pos || "F")[0]] || "players", n = p.next, q = n && !n.out && n.proj;
  const glance = [
    p.gp ? `Played <b class="num">${p.gp[0]}</b> of his team's ${p.gp[1]} games` : "",
    pr ? `Among ${pr.pts[1]} ${ps}: ${Object.keys(ST).filter(k => pr[k]).map(k => `<b>${ord(pr[k][0])}</b> in ${ST[k].toLowerCase()}`).join(", ")}` : "",
    q ? `Next game: ${fx(q.pts + q.ast)} pts+ast, ${fx(q.pts + q.reb)} pts+reb, ${fx(q.reb + q.ast)} reb+ast projected` : "",
    p.absent && p.absent.length ? `Out for his team: ${p.absent.map(([a, b]) => `${h(a)} (${fx(b)} pts)`).join(", ")}` : ""
  ].filter(Boolean);
  return `<section class="section"><h2>Close-up <span class="sub">this season</span></h2>
${glance.length ? `<ul class="pxl">${glance.map(x => `<li>${x}</li>`).join("")}</ul>` : ""}
<div class="pxg"><div class="panel"><h3>Last 10 games against our projection</h3><div class="pxt" id="pxt">${Object.keys(ST).map((k, i) => `<button data-k="${k}" aria-pressed="${i === 0}">${ST[k]}</button>`).join("")}</div><div id="pxbars">${bars(p, "pts")}</div></div>
${oppHtml(p)}${zonesHtml(p)}</div></section>`;
};
window.pxWire = p => {
  const ct = document.getElementById("ctp");
  if (ct) need("js/court.js").then(() => courtPanel(ct, p)).catch(() => { ct.outerHTML = zonesHtml({ ...p, court: null }); });
  const t = document.getElementById("pxt");
  if (t) t.onclick = e => { const b = e.target.closest("button"); if (!b) return; t.querySelectorAll("button").forEach(x => x.setAttribute("aria-pressed", x === b)); document.getElementById("pxbars").innerHTML = bars(p, b.dataset.k); };
};
})();
