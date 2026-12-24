/* Tip-Off Numbers: Big nights. Tonight's chance of the game's first basket, a double-double, a triple-double, 40 points,
   10 assists or 5 threes. Data and tests: pipeline/nights.py (nights.json). Loaded only on #/nights. */
"use strict";
(() => {
const css = `.nt-seg{margin:14px 0 0}
.nt-top{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:1px;background:var(--v-rule);border:1px solid var(--v-rule);margin:20px 0 0;padding:0;list-style:none}
.nt-top li{position:relative;background:var(--v-panel);overflow:hidden;min-height:236px;display:flex;flex-direction:column;justify-content:flex-end;isolation:isolate}
.nt-top img{position:absolute;right:-6%;bottom:0;height:88%;width:auto;max-width:none;z-index:-1;-webkit-mask:linear-gradient(90deg,transparent 0,#000 46%);mask:linear-gradient(90deg,transparent 0,#000 46%)}
.nt-top li>div{padding:16px 0 16px 18px;max-width:54%}
:root body.gp .nt-h h1+.sub{margin-top:8px}
:root body.gp .nt-top .p{font:600 clamp(48px,6vw,76px)/.95 var(--display,var(--text));letter-spacing:-.045em;margin:0 0 10px;font-variant-numeric:tabular-nums}
:root body.gp .nt-top li:first-child .p{color:var(--v-hot)}
:root body.gp .nt-top a{font:600 17px/1.25 var(--text)}.nt-top small{display:block;color:var(--v-mid);font-size:13px;line-height:1.45;margin-top:4px}
.nt-l{list-style:none;margin:8px 0 0;padding:0}
.nt-l li{display:grid;grid-template-columns:46px minmax(0,1.3fr) minmax(150px,1fr) 118px 64px;gap:14px;align-items:center;min-height:58px;border-bottom:1px solid var(--v-rule)}
.nt-l .hs{width:46px;height:34px;object-fit:cover;object-position:top}.nt-l small{display:block;color:var(--v-mid);font-size:13px}
:root body.gp .nt-l a{font-weight:600}.nt-l b{font:600 22px var(--text);text-align:right;font-variant-numeric:tabular-nums}
.nt-g{border-top:1px solid var(--v-rule);margin-top:26px;padding-top:14px}
:root body.gp .nt-g h2{margin:0;font-size:20px;display:flex;flex-wrap:wrap;gap:4px 14px;align-items:baseline}.nt-g h2 small{font:500 13px var(--text);color:var(--v-mid);letter-spacing:0}
.nt-b{display:grid;grid-template-columns:1fr 1fr;gap:0 2px;margin-top:10px}
.nt-b ol{list-style:none;margin:0;padding:0}.nt-b li{display:grid;align-items:center;gap:12px;min-height:46px}
.nt-b .a li{grid-template-columns:minmax(0,1fr) 46% }.nt-b .h li{grid-template-columns:46% minmax(0,1fr)}
.nt-b .a{text-align:right}.nt-b .nm small{display:block;color:var(--v-mid);font-size:12px}:root body.gp .nt-b .nm a{font-weight:600}
.nt-bar{display:flex;align-items:center;gap:8px;height:30px}.nt-b .a .nt-bar{flex-direction:row-reverse}
.nt-bar i{display:block;height:100%;background:var(--v-dim);opacity:.55}.nt-bar.on i{background:var(--v-hot);opacity:1}
.nt-bar b{font:600 15px var(--text);font-variant-numeric:tabular-nums}
@media (prefers-reduced-motion:no-preference){.nt-bar i{animation:ntg .45s cubic-bezier(.2,.8,.2,1) both}.nt-b .a i{transform-origin:right}.nt-b .h i{transform-origin:left}@keyframes ntg{from{transform:scaleX(0)}}}
.nt-t{margin-top:30px;max-width:720px}
@media (max-width:760px){
.nt-top{grid-template-columns:minmax(0,1fr)}.nt-top li{min-height:148px}.nt-top li>div{max-width:62%;padding:14px 16px}.nt-top img{height:100%;right:-2%}
:root body.gp .nt-top .p{font-size:46px;margin-bottom:6px}
.nt-l li{grid-template-columns:46px minmax(0,1fr) auto;gap:0 12px;padding:8px 0}.nt-l .dots{display:none}.nt-l .s{display:none}
.nt-b .a li,.nt-b .h li{grid-template-columns:minmax(0,1fr);gap:4px;padding:8px 0}.nt-b .h .nt-bar{order:2}
.nt-b .nm{display:flex;gap:8px;align-items:baseline;padding:0 8px}.nt-b .a .nm{flex-direction:row-reverse}.nt-b .nm small{white-space:nowrap}.nt-bar{height:22px}}`;
if (!document.getElementById("ntcss")) document.head.appendChild(Object.assign(document.createElement("style"), { id: "ntcss", textContent: css }));

const WHAT = { fb: "makes the game's first shot from the floor", dd: "gets 10 or more in two of points, rebounds and assists", td: "gets 10 or more points, rebounds and assists",
  p40: "scores 40 or more", a10: "gets 10 or more assists", t5: "makes 5 or more threes" };
const NOUN = { dd: ["points", "rebounds", "assists"], td: ["points", "rebounds", "assists"], p40: ["points"], a10: ["assists"], t5: ["threes"] };
const one = p => (p >= .5 ? `${Math.round(p * 10)} in 10` : `1 in ${Math.round(1 / p)}`);
const ch = p => (p < .095 ? `${(p * 100).toFixed(1)}%` : pct(p));
const last = n => { const w = String(n).split(" "); return /^(jr\.?|sr\.?|i{2,3}|iv)$/i.test(w[w.length - 1]) && w.length > 2 ? w.slice(-2).join(" ") : w[w.length - 1]; };
const vs = r => `${lab3(r.team)} ${r.home ? "vs" : "at"} ${lab3(r.opp)}`;
const seen = (r, k) => (r.seen && r.seen[1] ? (k === "fb" ? `${r.seen[0]} of ${r.seen[1]} starts` : `${r.seen[0]} of ${r.seen[1]} games`) : "0 games");
const maybe = r => (r.play != null && r.play < .95 ? ` <span class="ptag q">plays ${pct(r.play)}</span>` : "");

const board = (c, nba) => {
  if (!c.rows.length) return `<p class="empty">Nobody tonight is above 1 in 100.</p>`;
  const proj = r => r.proj.map((v, i) => `${fx(v, r.proj.length > 1 ? 0 : 1)}`).join(" / ") + (r.proj.length > 1 ? "" : ` ${NOUN[c.k][0]}`);
  return `<ol class="nt-top" aria-label="Most likely">${c.rows.slice(0, 3).map(r => `<li><img src="${h(cutout(r.id, nba[r.id]))}" alt="" decoding="async" data-fb="${h(cutoutErr(r.id))}"><div><p class="p">${ch(r.p)}</p><a href="#/player/${h(r.id)}">${h(r.name)}</a><small>${h(vs(r))}${maybe(r)}</small><small>About ${one(r.p)}</small><small>${seen(r, c.k)} this season</small></div></li>`).join("")}</ol>
<ol class="nt-l" start="4" aria-label="The rest">${c.rows.slice(3).map(r => `<li>${shot(r.id) || "<span></span>"}<span><a href="#/player/${h(r.id)}">${h(r.name)}</a>${maybe(r)}<small>${h(vs(r))}, projected ${h(proj(r))}</small></span>${dots(r.p)}<small class="s">${seen(r, c.k)}</small><b>${ch(r.p)}</b></li>`).join("")}</ol>`;
};

const tipoff = d => {
  if (!d.games.length) return `<p class="empty">No starting fives to work with yet. They appear once tonight's games have projections.</p>`;
  return d.games.map(g => {
    const all = [...g.fb.home, ...g.fb.away], top = Math.max(...all.map(r => r.p));
    const col = (s, cls) => `<ol class="${cls}" aria-label="${h(T(g[s]).name)}">${g.fb[s].map(r => {
      const nm = `<span class="nm"><a href="#/player/${h(r.id)}">${h(innerWidth > 760 ? r.name : last(r.name))}</a><small>${innerWidth > 760 ? seen(r, "fb") : (r.seen || []).join("/")}</small></span>`;
      const bar = `<span class="nt-bar${r.p === top ? " on" : ""}"><i data-s="width:${(66 * r.p / top).toFixed(1)}%"></i><b>${ch(r.p)}</b></span>`;
      return `<li>${cls === "a" ? nm + bar : bar + nm}</li>`; }).join("")}</ol>`;
    return `<section class="nt-g"><h2><a href="#/game/${h(g.gid)}">${h(T(g.away).short)} at ${h(T(g.home).short)}</a><small>${h(tip(g.tip))}, ${g.listed ? "starters confirmed" : "expected starters"}</small></h2><div class="nt-b">${col("away", "a")}${col("home", "h")}</div></section>`;
  }).join("");
};

const proof = (d, c) => {
  const t = d.test[c.k], r = (d.rec || {})[c.k], live = r && r[2] >= 200;
  return `<section class="nt-t"><h2 class="h2t">How good are these?</h2><p class="pxt">${c.k === "fb"
    ? `The first basket is mostly luck. In ${t[2].toLocaleString("en-GB")} games from 2025-26 that the model never saw, our top name scored first ${t[1]}% of the time; a blind guess gets 10%.`
    : `Tested on ${t[2].toLocaleString("en-GB")} player games from 2025-26 that the model never saw: we said ${t[0]}% on average and ${t[1]}% came true. It beat going by his own season rate.`}${live
    ? ` Since we began publishing them: ${pct(r[0] / r[2])} said, ${pct(r[1] / r[2])} came true (${r[2].toLocaleString("en-GB")} chances).` : ""}</p>
<p class="tsub">Every chance assumes he ${c.k === "fb" ? "starts" : "plays"}. 25+ points, 30+ points and 10+ rebounds missed our test, so they aren't here. Predictions, not betting advice. 18+. ${HELP}</p></section>`;
};

window.nightsPage = async k => {
  const [d, ph] = await Promise.all([get("nights.json").catch(() => null), get("photos.json").catch(() => ({}))]);
  if (!d || !d.cats.length) { setTitle("Big nights"); app.innerHTML = `<div class="gp"><div class="wrap tm-page nt-h"><h1>Big nights</h1><p class="sub">No chances yet for the next game day. They appear with the next update, within 3 hours.</p></div></div>`; return; }
  const c = d.cats.find(x => x.k === k) || d.cats[0];
  setTitle(c.k === "fb" ? "First basket chances tonight" : `${c.n} chances tonight`);
  app.innerHTML = `<div class="wrap tm-page nt-h">${demoBanner()}<h1>Big nights</h1><p class="sub">The chance of a rare night for every player on ${h(longDay(d.day))}: first basket, double-double, triple-double, 40 points.</p>
<div class="seg nt-seg" role="group" aria-label="Which big night">${d.cats.map(x => `<button type="button" data-k="${x.k}" aria-pressed="${x === c}">${h(x.n)}</button>`).join("")}</div>
<p class="tsub mt8">The chance he ${WHAT[c.k]}.${c.k === "fb" ? " Beside each name: how often he has done it this season." : ""}</p>
<div id="ntb">${c.k === "fb" ? tipoff(d) : board(c, ph.nba || {})}</div>${proof(d, c)}</div>`;
  app.querySelector(".nt-seg").addEventListener("click", e => {
    const b = e.target.closest("button[data-k]"); if (!b || b.dataset.k === c.k) return;
    history.replaceState(null, "", `#/nights/${b.dataset.k}`); LAST_HASH = location.hash;
    const x = app.querySelector(".nt-seg").scrollLeft;
    glide(app, () => nightsPage(b.dataset.k).then(() => { const s = app.querySelector(".nt-seg"); s.scrollLeft = x; s.querySelector(`[data-k="${b.dataset.k}"]`).focus({ preventScroll: true }); }));
  });
};
})();
