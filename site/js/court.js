/* Tip-Off Numbers: the shot court on a player page. Tap an area to see his shots from there.
   Data from pipeline/profile.py court(): p.court = {z: {area: [shots, made]}, s: every shot, area by area, two characters each,
   lg: {area: league FG%}}, p.opp.court = {area: [FG% allowed, rank]}. Context only: it does not feed the projections. */
"use strict";
(() => {
const css = `.ct-g{display:grid;grid-template-columns:minmax(0,1.35fr) minmax(220px,1fr);gap:14px 32px;align-items:start;margin-top:12px}
.ct-svg{display:block;width:100%;height:auto;touch-action:manipulation;--ct:#E2580F;--cb:#2F6FD0}
:root[data-theme="dark"] .ct-svg{--ct:#E8602A;--cb:#5B8DEF}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]) .ct-svg{--ct:#E8602A;--cb:#5B8DEF}}
.ct-svg .z{cursor:pointer;outline:none}.ct-svg .z path{stroke:var(--v-bg);stroke-width:3;transition:fill .18s}
.ct-svg .z:hover path{stroke:var(--v-mid)}.ct-svg .hit{fill:transparent;stroke:none}
.ct-svg .ln{fill:none;stroke:var(--v-dim);stroke-width:2;pointer-events:none}
.ct-svg .sel{fill:none;stroke:var(--v-ink);stroke-width:5;pointer-events:none}
.ct-svg .foc{stroke-dasharray:10 7}
.ct-svg text{font:600 19px var(--text);fill:var(--v-ink);text-anchor:middle;pointer-events:none;font-variant-numeric:tabular-nums}
.ct-svg .dots{pointer-events:none}.ct-svg .dots circle{stroke-width:2.5;stroke:var(--v-ink)}.ct-svg .dots .in{fill:var(--v-ink)}.ct-svg .dots .no{fill:none;opacity:.75}
@media (prefers-reduced-motion:no-preference){.ct-svg .dots circle{animation:ctin .22s both}@keyframes ctin{from{opacity:0;transform:scale(.2)}}}
.ct-svg .dots circle{transform-box:fill-box;transform-origin:center}
:root body.gp .ct-r h4{margin:0 0 2px;font:600 17px/1.3 var(--text)}
:root body.gp .ct-r .big{font:600 52px/1.05 var(--display,var(--text));letter-spacing:-.03em;margin:0;font-variant-numeric:tabular-nums}
:root body.gp .ct-r .big small{font:500 15px var(--text);letter-spacing:0;color:var(--v-mid);margin-left:10px}
:root body.gp .ct-r dl{display:grid;grid-template-columns:1fr auto;gap:0;margin:12px 0 0;font-size:14px}
:root body.gp .ct-r :is(dt,dd){margin:0;padding:8px 0;border-top:1px solid var(--v-rule)}.ct-r dt{color:var(--v-mid)}
:root body.gp .ct-r dd{text-align:right;font-weight:600;font-variant-numeric:tabular-nums}
.ct-k{display:inline-block;width:10px;height:10px;border:2px solid var(--v-ink);margin:0 6px 0 0;vertical-align:-1px}:root body.gp .ct-k{border-radius:50%!important}.ct-k.in{background:var(--v-ink)}.ct-ks span+span .ct-k{margin-left:14px}
.ct-t summary{cursor:pointer;min-height:44px;display:flex;align-items:center;font-size:14px;text-decoration:underline;text-underline-offset:4px;text-decoration-color:var(--v-dim)}#ctp h3+.pxt{margin-top:10px}
@media (max-width:760px){.ct-g{grid-template-columns:minmax(0,1fr)}.ct-svg text{font-size:25px}}`;
if (!document.getElementById("ctcss")) { const s = document.createElement("style"); s.id = "ctcss"; s.textContent = css; document.head.appendChild(s); }

/* drawn in tenths of a foot, seen from above with the basket at the top, so his left is on the left */
const Y = y => (y + 5.25) * 10, X = x => x * 10, B = 23.75, AY = Math.sqrt(B * B - 64), CY = Math.sqrt(B * B - 484), LOW = 31;
const P = (...a) => a.map(([x, y], i) => `${i ? "L" : "M"}${X(x).toFixed(1)} ${Y(y).toFixed(1)}`).join("");
const arc = (x, y, sweep) => `A237.5 237.5 0 0 ${sweep} ${X(x)} ${Y(y).toFixed(1)}`, to = (x, y) => `L${X(x)} ${Y(y).toFixed(1)}`;
const RIM = "M250 92.5A40 40 0 1 0 250 12.5A40 40 0 1 0 250 92.5Z";
const Z = {
  rim: ["At the rim", 25, 1.1, RIM],
  pt: ["In the paint", 25, 9, P([17, -5.25], [33, -5.25], [33, 14], [17, 14]) + "Z" + RIM],
  mL: ["Left mid-range", 10.6, 6, P([3, -5.25], [17, -5.25], [17, AY]) + arc(3, CY, 1) + "Z"],
  mC: ["Middle mid-range", 25, 18.2, P([17, 14], [33, 14], [33, AY]) + arc(17, AY, 1) + "Z"],
  mR: ["Right mid-range", 39.4, 6, P([47, -5.25], [33, -5.25], [33, AY]) + arc(47, CY, 0) + "Z"],
  cL: ["Left corner three", 0, 1.5, P([-3, -5.25], [3, -5.25], [3, CY], [-3, CY]) + "Z", -3],
  cR: ["Right corner three", 50, 1.5, P([47, -5.25], [53, -5.25], [53, CY], [47, CY]) + "Z", 46],
  wL: ["Left wing three", 6.2, 21, P([-3, CY], [3, CY]) + arc(17, AY, 0) + to(17, LOW) + to(-3, LOW) + "Z"],
  tC: ["Top three", 25, 27, P([17, AY]) + arc(33, AY, 0) + to(33, LOW) + to(17, LOW) + "Z"],
  wR: ["Right wing three", 43.8, 21, P([53, CY], [47, CY]) + arc(33, AY, 1) + to(33, LOW) + to(53, LOW) + "Z"],
};
const ORDER = ["rim", "pt", "mL", "mC", "mR", "cL", "wL", "tC", "wR", "cR"], three = k => /^[cwt]/.test(k);
/* how many shots until his own number tells as much as the league's (measured on 2026-27: threes hold the most luck) */
const HALF = k => k === "rim" || k === "pt" ? 90 : three(k) ? 300 : 200;
const CH = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_";
const unpack = s => { const out = []; for (let i = 0; i < s.length; i += 2) { const n = CH.indexOf(s[i]) * 64 + CH.indexOf(s[i + 1]), m = n % 2, r = (n - m) / 2; out.push([Math.floor(r / 40), r % 40 - 5, m]); } return out; };
const mix = (v, c) => `color-mix(in srgb,var(${c}) ${Math.round(Math.max(0, Math.min(1, v)) * 62)}%,var(--v-raise))`;
const nth = n => n + (n % 100 > 10 && n % 100 < 14 ? "th" : ["th", "st", "nd", "rd"][n % 10] || "th");

window.courtPanel = (el, p) => {
  const c = p.court, z = c.z, lg = c.lg || {}, o = p.opp && p.opp.court, on = o ? T(p.opp.abbr).short : "", gp = (p.gp && p.gp[0]) || 1;
  const N = Object.values(z).reduce((a, v) => a + v[0], 0), top = Math.max(...Object.values(z).map(v => v[0] / N)), shots = unpack(c.s || "");
  const his = k => z[k] || [0, 0], fg = k => (his(k)[0] ? 100 * his(k)[1] / his(k)[0] : null);
  const at = {}; ORDER.reduce((i, k) => { at[k] = shots.slice(i, i + his(k)[0]); return i + his(k)[0]; }, 0);  // shots come area by area
  let view = "n", cur = ORDER.reduce((a, k) => (his(k)[0] > his(a)[0] ? k : a), "rim");
  const fill = k => { const [n, m] = his(k); if (!n) return "var(--v-panel)"; if (view === "n") return mix(n / N / top, "--ct"); const d = (m + HALF(k) * lg[k] / 100) / (n + HALF(k)) * 100 - lg[k]; return mix(Math.abs(d) / 6, d >= 0 ? "--ct" : "--cb"); };
  const lab = k => (his(k)[0] ? (view === "n" ? `${Math.round(100 * his(k)[0] / N)}%` : `${Math.round(fg(k))}%`) : "0");
  const say = k => `${Z[k][0]}: ${his(k)[0] ? `${his(k)[1]} of ${his(k)[0]} made, ${Math.round(100 * his(k)[0] / N)}% of his shots` : "no shots"}`;
  el.innerHTML = `<h3>Where he shoots</h3><div class="pxt" id="ctv"><button type="button" data-v="n" aria-pressed="true">Share of his shots</button><button type="button" data-v="f" aria-pressed="false">Accuracy</button></div>
<div class="ct-g"><div><svg class="ct-svg" viewBox="-30 0 560 362" role="group" aria-label="Half court seen from above, basket at the top. Ten areas; choose one to see his shots there.">
${ORDER.map(k => `<g class="z" data-z="${k}" role="button" tabindex="0"><path d="${Z[k][3]}" fill-rule="evenodd"/>${Z[k][4] != null ? `<rect class="hit" x="${X(Z[k][4])}" y="0" width="70" height="${Y(CY)}"/>` : ""}</g>`).join("")}
<g class="ln"><path d="${P([3, -5.25], [3, CY]) + arc(47, CY, 0) + to(47, -5.25)}"/><path d="M170 0V192.5H330V0"/><path d="M190 192.5A60 60 0 0 0 310 192.5"/><path d="M220 12.5H280"/><path d="M-30 1H530"/></g>
<path class="sel"/><g class="dots"></g><g class="lbs">${ORDER.map(k => `<text data-l="${k}" x="${X(Z[k][1])}" y="${(Y(Z[k][2]) + 7).toFixed(1)}"></text>`).join("")}</g></svg>
<p class="sub small ct-ks"><span><i class="ct-k in"></i>made</span><span><i class="ct-k"></i>missed</span></p></div><div class="ct-r" aria-live="polite"></div></div>
<details class="ct-t"><summary>See all ten areas as a table</summary><div class="tscroll" tabindex="0" role="region" aria-label="All ten areas"><table><tr><th>Area</th><th class="n">Shots</th><th class="n">Share</th><th class="n">Made</th><th class="n">League</th>${o ? `<th class="n">${h(on)} allow</th>` : ""}</tr>${ORDER.map(k => `<tr><td>${Z[k][0]}</td><td class="n">${his(k)[0]}</td><td class="n">${Math.round(100 * his(k)[0] / N)}%</td><td class="n">${fg(k) == null ? "–" : fx(fg(k)) + "%"}</td><td class="n">${lg[k] == null ? "–" : fx(lg[k]) + "%"}</td>${o ? `<td class="n">${o[k] ? `${fx(o[k][0])}%` : "–"}</td>` : ""}</tr>`).join("")}</table></div></details>
<p class="sub small" id="ctn"></p>`;
  const svg = el.querySelector("svg"), sel = svg.querySelector(".sel"), dotsG = svg.querySelector(".dots"), out = el.querySelector(".ct-r");
  const paint = () => {
    svg.querySelectorAll(".z").forEach(g => { const k = g.dataset.z; g.firstElementChild.style.fill = fill(k); g.setAttribute("aria-label", say(k)); g.setAttribute("aria-pressed", String(k === cur)); });
    svg.querySelectorAll(".lbs text").forEach(t => { t.textContent = t.dataset.l === cur ? "" : lab(t.dataset.l); });
    el.querySelector("#ctn").textContent = (view === "n" ? "Stronger colour: more of his shots come from there. " : "Orange: better than the league from there. Blue: worse. Pale when it could be luck. ") + "This regular season, end-of-quarter heaves left out. Context only: shot areas did not make our projections better in tests.";
  };
  const pick = k => {
    cur = k; const [n, m] = his(k), q = fg(k), l = lg[k], v = three(k) ? 3 : 2;
    sel.setAttribute("d", Z[k][3]);
    const mine = at[k], room = {};
    dotsG.innerHTML = mine.map(([x, y, made], i) => { const id = x + "," + y, j = room[id] = (room[id] || 0) + 1, a = j * 2.4, r = j > 1 ? Math.min(.62, .16 * Math.sqrt(j)) : 0; return `<circle class="${made ? "in" : "no"}" cx="${(X(x + r * Math.cos(a))).toFixed(1)}" cy="${(Y(Math.min(y, LOW - .6) + r * Math.sin(a))).toFixed(1)}" r="${mine.length > 90 ? 3 : 4.2}" data-s="animation-delay:${Math.min(260, i * 5)}ms"/>`; }).join("");
    const luck = n ? 196 * Math.sqrt(l / 100 * (1 - l / 100) / n) : 0;
    out.innerHTML = `<h4>${Z[k][0]}</h4>${n ? `<p class="big">${Math.round(q)}%<small>${m} of ${n} made</small></p><dl><dt>League from there</dt><dd>${fx(l)}%</dd><dt>Luck alone moves his number by</dt><dd>±${Math.round(luck)}</dd>${o && o[k] ? `<dt>${h(on)} allow${p.next ? ", next game" : ""}</dt><dd>${fx(o[k][0])}%, ${o[k][1] === 1 ? "most" : `${nth(o[k][1])} most`}</dd>` : ""}<dt>Share of his shots</dt><dd>${Math.round(100 * n / N)}%</dd><dt>Shots a game</dt><dd>${fx(n / gp)}</dd><dt>Points per shot</dt><dd>${(v * m / n).toFixed(2)}</dd></dl>` : `<p class="big">0<small>shots this season</small></p>`}`;
    paint();
  };
  svg.addEventListener("click", e => { const g = e.target.closest(".z"); if (g) pick(g.dataset.z); });
  svg.addEventListener("keydown", e => { const g = e.target.closest(".z"); if (g && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); pick(g.dataset.z); } });
  svg.addEventListener("focusin", e => { const g = e.target.closest(".z"); if (g && g.matches(":focus-visible")) { sel.setAttribute("d", Z[g.dataset.z][3]); sel.classList.add("foc"); } });
  svg.addEventListener("focusout", () => { sel.classList.remove("foc"); sel.setAttribute("d", Z[cur][3]); });
  el.querySelector("#ctv").onclick = e => { const b = e.target.closest("button"); if (!b) return; view = b.dataset.v; el.querySelectorAll("#ctv button").forEach(x => x.setAttribute("aria-pressed", String(x === b))); paint(); };
  pick(cur);
};
})();
