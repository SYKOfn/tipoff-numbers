/* Tip-Off Numbers: players you follow, player compare and hot/cold against our projection (plan B6, 2026-12-04).
   Loaded on demand (core.js need()). The follow list lives only in this browser (localStorage). */
"use strict";
(() => {
const css = `.xact{display:flex;gap:8px;flex-wrap:wrap;margin-top:10px}
.xact button,.xact a{font:600 .9rem/1 Inter,sans-serif;padding:9px 14px;border-radius:999px;border:1px solid currentColor;background:none;color:inherit;text-decoration:none;min-height:40px;display:inline-flex;align-items:center;cursor:pointer}
.xact button[aria-pressed="true"]{background:#e2b676;color:#1b1209;border-color:#e2b676}
.xw{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:12px}
.xw a{display:block;padding:12px 14px;border:1px solid var(--line);border-radius:8px;background:var(--card);color:var(--ink);text-decoration:none}
.xw a:hover{border-color:var(--ink)}.xw b{display:block;font-size:1.02rem}.xw .sub{font-size:.85rem}
.xw .xf{display:block;margin-top:8px}.xw .xn{display:flex;gap:14px;margin-top:8px}.xw .xn span{font-size:.8rem;color:var(--muted)}.xw .xn b{font:700 1.3rem/1.1 Oswald,sans-serif}
.xhc{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:14px}
.xhc td.up{color:var(--pos);font-weight:700}.xhc td.dn{color:var(--neg);font-weight:700}
.xcmp-pick{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:14px 0}
.xcmp-pick input{font:inherit;padding:10px 12px;border:1px solid var(--line);border-radius:8px;width:100%;box-sizing:border-box;background:var(--card);color:var(--ink)}
.xcmp th:not(:first-child),.xcmp td:not(:first-child){text-align:right;width:32%}.xcmp td.w{font-weight:700;color:var(--pos)}
.xcmp tr.sec td{font-weight:700;padding-top:14px;border-bottom:2px solid var(--line)}
.xhc .tscroll,.tscroll:has(.xcmp){border:0;background:none;padding:0;box-shadow:none;margin:0}
.xcmp th{font:700 1.05rem/1.25 Oswald,sans-serif}.xcmp th a{color:var(--ink)}
@media (max-width:640px){.xcmp-pick{grid-template-columns:1fr}}`;
if (!document.getElementById("xcss")) document.head.appendChild(Object.assign(document.createElement("style"), { id: "xcss", textContent: css }));

const KEY = "tipoff-follow";
const follows = () => { try { const a = JSON.parse(localStorage.getItem(KEY) || "[]"); return Array.isArray(a) ? a : []; } catch (e) { return []; } };
const save = a => { try { localStorage.setItem(KEY, JSON.stringify(a.slice(0, 30))); } catch (e) { /* private window: not kept */ } };
const when = t => (t ? tipFmt.format(new Date(t)) : "");

/* player page: Follow and Compare buttons */
window.xActions = (el, p) => {
  const draw = () => {
    const on = follows().includes(p.id);
    el.innerHTML = `<div class="xact"><button type="button" aria-pressed="${on}">${on ? "★ In My players" : "☆ Add to My players"}</button><a href="#/compare/${h(p.id)}">Compare with another player</a></div>`;
  };
  el.onclick = e => {
    if (!e.target.closest("button")) return;
    const a = follows(), i = a.indexOf(p.id);
    if (i >= 0) a.splice(i, 1); else a.unshift(p.id);
    save(a); draw();
  };
  draw();
};

/* home: the players you follow, with their next game */
window.xFollowHome = async el => {
  const ids = follows();
  if (!ids.length) return;
  const by = new Map((await get("players.json")).map(p => [p.id, p]));
  const rows = ids.map(i => by.get(i)).filter(Boolean);
  if (!rows.length) return;
  el.innerHTML = `<section class="tn-sec"><h2>My players</h2><div class="xw">${rows.map(p => `<a href="#/player/${h(p.id)}"><b>${h(p.name)}</b>
<span class="sub">${p.out ? `${h(p.status || "Out")} for the next game` : p.next_tip ? `${p.next_home ? "vs" : "at"} ${h(T(p.next_opp).short)}, ${when(p.next_tip)}` : "No game scheduled"}</span>
${p.next_pts != null && !p.out ? `<span class="xn">${[["pts", p.next_pts, "points"], ["reb", p.next_reb, "rebounds"], ["ast", p.next_ast, "assists"]].map(([, v, l]) => `<span><b class="num">${fx(v)}</b> ${l}</span>`).join("")}</span>` : ""}${p.fl ? `<span class="xf">${formBars(p.fl)}</span>` : ""}</a>`).join("")}</div>
<p class="sub small">Saved in this browser only. Add players with the star on their page or in the tables. <button type="button" class="btn2" data-mylink>Copy link for another device</button></p></section>`;
  el.hidden = false;
  const b = el.querySelector("[data-mylink]");
  if (b) b.onclick = async () => { const u = `${location.origin}${location.pathname}#/?my=${ids.join(",")}`; try { await navigator.clipboard.writeText(u); b.textContent = "Link copied"; } catch (e) { prompt("Open this link on your other device", u); } };
};

/* players page: who beats or misses our projection lately */
window.xHotCold = (el, list) => {
  const ok = list.filter(p => p.f10 && p.f10[0] >= 8 && (p.mpg || 0) >= 20 && p.f10[1] != null);
  if (ok.length < 10) return;
  const tbl = (rows, cls) => `<div class="tscroll"><table><tr><th>Player</th><th class="n">Last 10</th><th class="n">Points a game vs ours</th></tr>${rows.map(p => `<tr><td><a href="#/player/${h(p.id)}">${h(p.name)}</a> <span class="sub">${h(lab3(p.team))}</span></td><td class="n">${p.fl ? formBars(p.fl) : `${p.f10[3]} of ${p.f10[0]}`}</td><td class="n ${cls}">${sgn(p.f10[1])}</td></tr>`).join("")}</table></div>`;
  const hot = [...ok].sort((a, b) => b.f10[1] - a.f10[1]).slice(0, 6), cold = [...ok].sort((a, b) => a.f10[1] - b.f10[1]).slice(0, 6);
  el.innerHTML = `<section class="tn-sec"><h2>Beating and missing our numbers <span class="sub">last 10 games</span></h2>
<div class="xhc"><div class="panel"><h3>Above our projection</h3>${tbl(hot, "up")}</div><div class="panel"><h3>Below our projection</h3>${tbl(cold, "dn")}</div></div>
<p class="sub small">Form, not a prediction: recent games are already in our projections, and weighting them more did not help in our tests. Players with 20+ minutes a game.</p></section>`;
};

/* #/compare/:a/:b */
window.comparePage = async (a, b) => {
  setTitle("Compare players");
  const list = await get("players.json");
  const byId = new Map(list.map(p => [p.id, p])), byName = new Map(list.map(p => [p.name.toLowerCase(), p.id]));
  if (!a && !b) { const top = list.filter(p => p.next_pts != null && !p.out).sort((x, y) => y.next_pts - x.next_pts); const t = top.length > 1 ? top : [...list].sort((x, y) => (y.ppg || 0) - (x.ppg || 0)); if (t.length > 1) { a = t[0].id; b = t[1].id; history.replaceState(null, "", `#/compare/${a}/${b}`); } }
  const [pa, pb] = await Promise.all([a, b].map(x => (x && byId.has(x) ? get(`player/${x}.json`).catch(() => null) : null)));
  const pick = (i, p) => `<label><span class="sub small">Player ${i}</span><input id="xc${i}" list="xcl" autocomplete="off" placeholder="Type a name" value="${p ? h(p.name) : ""}"></label>`;
  let body = `<p class="empty">Pick two players to compare them side by side.</p>`;
  if (pa && pb) {
    const L = (p, k) => (p.current || {})[k], N = (p, k) => (p.next && !p.next.out && p.next.proj ? p.next.proj[k] : null);
    const f = p => { const g = (p.log || []).filter(r => r.proj && r.proj.pts != null).slice(0, 10); return g.length ? [g.filter(r => r.pts > r.proj.pts).length, g.length, g.reduce((s, r) => s + r.pts - r.proj.pts, 0) / g.length] : null; };
    const fa = f(pa), fb = f(pb);
    const row = (lab, x, y, fmt = fx, hi = true) => {
      const wa = hi && x != null && y != null && x !== y && (x > y), wb = hi && x != null && y != null && x !== y && !wa;
      return `<tr><td>${lab}</td><td class="n${wa ? " w" : ""}">${x == null ? "–" : fmt(x)}</td><td class="n${wb ? " w" : ""}">${y == null ? "–" : fmt(y)}</td></tr>`;
    };
    const sec = t => `<tr class="sec"><td colspan="3">${t}</td></tr>`;
    const nx = p => (!p.next ? "No game scheduled" : p.next.out ? h(p.next.status || "Out") : `${p.next.home ? "vs" : "at"} ${h(T(p.next.opp).short)}, ${when(p.next.tip)}`);
    const rk = (p, k) => (p.pos_rank && p.pos_rank[k] ? p.pos_rank[k][0] : null);
    const met = new Set((pa.log || []).map(r => r.id));
    const h2h = (pb.log || []).filter(r => met.has(r.id)).slice(0, 5).map(r => [r, pa.log.find(x => x.id === r.id)]);
    body = `<div class="tscroll"><table class="xcmp"><tr><th></th><th><a href="#/player/${h(pa.id)}">${h(pa.name)}</a><br><span class="sub">${h(T(pa.team).short)}, ${h(pa.pos || "")}</span></th><th><a href="#/player/${h(pb.id)}">${h(pb.name)}</a><br><span class="sub">${h(T(pb.team).short)}, ${h(pb.pos || "")}</span></th></tr>
${sec("Next game: our projection")}<tr><td>Game</td><td class="n">${nx(pa)}</td><td class="n">${nx(pb)}</td></tr>
${[["min", "Minutes"], ["pts", "Points"], ["reb", "Rebounds"], ["ast", "Assists"], ["tpm", "Threes"], ["pra", "Pts+Reb+Ast"]].map(([k, l]) => row(l, N(pa, k), N(pb, k))).join("")}
${sec("This season, per game")}${[["gp", "Games", v => v, false], ["mpg", "Minutes"], ["ppg", "Points"], ["rpg", "Rebounds"], ["apg", "Assists"], ["tpm", "Threes"], ["spg", "Steals"], ["bpg", "Blocks"], ["ts", "True shooting", v => (v * 100).toFixed(1) + "%"], ["usg", "Usage", v => fx(v) + "%", false]].map(([k, l, fm, hi]) => row(l, L(pa, k), L(pb, k), fm || fx, hi !== false)).join("")}
${sec("Last 10 games against our projection")}<tr><td>Over our points</td><td class="n">${fa ? `${fa[0]} of ${fa[1]}` : "–"}</td><td class="n">${fb ? `${fb[0]} of ${fb[1]}` : "–"}</td></tr>${row("Points a game vs ours", fa && fa[2], fb && fb[2], v => sgn(v), false)}
${sec("Rank at his position (1 = most)")}${[["pts", "Points"], ["reb", "Rebounds"], ["ast", "Assists"], ["tpm", "Threes"]].map(([k, l]) => row(l, rk(pa, k), rk(pb, k), v => ord(v), false)).join("")}
</table></div>
${h2h.length ? `<h3 class="mt">When they met</h3><div class="tscroll"><table><tr><th>Date</th><th class="n">${h(pa.name)}</th><th class="n">${h(pb.name)}</th></tr>${h2h.map(([rb, ra]) => `<tr><td>${day(rb.day)}</td><td class="n">${ra.pts} pts, ${ra.reb} reb, ${ra.ast} ast</td><td class="n">${rb.pts} pts, ${rb.reb} reb, ${rb.ast} ast</td></tr>`).join("")}</table></div>` : ""}
<p class="sub small mt">Green: the higher number. Form against our projection is not a prediction.</p>`;
  }
  app.innerHTML = `<div class="wrap tn"><section class="pb24 tn-hero"><div class="lead"><h1>Compare players</h1><p class="sub">Two players side by side: this season, their form and what we expect next.</p></div></section>
<section class="section"><div class="xcmp-pick">${pick(1, pa)}${pick(2, pb)}</div><datalist id="xcl">${list.map(p => `<option value="${h(p.name)}">`).join("")}</datalist>${body}</section></div>`;
  app.onchange = e => {
    if (!e.target.matches("#xc1, #xc2")) return;
    const ia = byName.get((document.getElementById("xc1").value || "").trim().toLowerCase()) || "";
    const ib = byName.get((document.getElementById("xc2").value || "").trim().toLowerCase()) || "";
    location.hash = `#/compare/${ia}${ib ? "/" + ib : ""}`;
  };
};
const ord = n => { const v = n % 100; return n + ((v >= 11 && v <= 13) ? "th" : ({ 1: "st", 2: "nd", 3: "rd" }[n % 10] || "th")); };
})();
