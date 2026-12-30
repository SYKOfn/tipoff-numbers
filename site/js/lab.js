/* The Lab: analyst tools over the site's own numbers. Loaded only on #/lab. Data from pipeline/lab.py. Every tool keeps
   its settings in the address (#/lab/<tool>/<settings>), so any view can be shared or bookmarked.
   This file: the front page and what the tools share (address state, tooltip, scatter plot, sortable heat table, CSV). */
"use strict";
const LAB_TOOLS = [
  { k: "explore", n: "Player explorer", d: "Any stat against any stat, for every player", src: "js/lab-players.js", run: () => labExplore, big: 1 },
  { k: "season", n: "Season simulator", d: "Play out the rest of the season with your own what-ifs", src: "js/lab-league.js", run: () => labSeason, big: 1 },
  { k: "finder", n: "Game finder", d: "Search every box score since 2017", src: "js/lab-players.js", run: () => labFinder },
  { k: "whatif", n: "What if", d: "Change a player's minutes and see his chances move", src: "js/lab-players.js", run: () => labWhatIf },
  { k: "matchup", n: "Matchup machine", d: "Any two teams, any court, one game or seven", src: "js/lab-league.js", run: () => labMatchup },
  { k: "teams", n: "Team map", d: "Attack against defence, the factors behind it, form over time", src: "js/lab-league.js", run: () => labTeams },
  { k: "lineups", n: "Lineups", d: "Best fives, pairs that work, and teams without a player", src: "js/lab-league.js", run: () => labLineups },
  { k: "defence", n: "Position map", d: "What each team scores and allows by guards, forwards and centres", src: "js/lab-league.js", run: () => labDefence },
  { k: "schedule", n: "Schedule", d: "Two weeks ahead: rest, back-to-backs, difficulty", src: "js/lab-league.js", run: () => labSchedule },
  { k: "injuries", n: "Injuries", d: "Who is out and what each team is missing", src: "js/lab-league.js", run: () => labInjuries },
];
const labCss = () => NEED["lab.css"] || (NEED["lab.css"] = new Promise(r => document.head.appendChild(Object.assign(document.createElement("link"), { rel: "stylesheet", href: "lab.css", onload: r, onerror: r }))));
const labRows = t => t.rows.map(r => Object.fromEntries(t.cols.map((c, i) => [c, r[i]])));
let LAB_P = null;  // players, decoded once per data version
const labPlayers = async () => { const t = await get("lab/players.json"); if (!LAB_P || LAB_P.t !== t) LAB_P = { t, rows: labRows(t) }; return LAB_P.rows; };
const labSave = (tool, o) => {  // settings into the address without a page change; empty values are left out
  const q = new URLSearchParams(Object.entries(o).filter(([, v]) => v !== "" && v != null && v !== false)).toString(), to = `#/lab/${tool}${q ? "/" + q : ""}`;
  if (location.hash !== to) { history.replaceState(null, "", to); LAST_HASH = to; }
};
const seasonLabel = y => `${y - 1}-${String(y).slice(2)}`;
const surname = n => { const p = String(n).split(" "); return p.length > 1 ? (/^(jr\.?|sr\.?|i{2,3}|iv)$/i.test(p[p.length - 1]) ? p.slice(-2).join(" ") : p[p.length - 1]) : n; };
const mean = a => a.reduce((x, y) => x + y, 0) / (a.length || 1);
const median = a => { const s = [...a].sort((x, y) => x - y), m = s.length >> 1; return s.length ? (s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2) : 0; };
const NCDF = z => { const t = 1 / (1 + .2316419 * Math.abs(z)), d = .3989423 * Math.exp(-z * z / 2), p = d * t * (.3193815 + t * (-.3565638 + t * (1.781478 + t * (-1.821256 + t * 1.330274)))); return z > 0 ? 1 - p : p; };

/* ---- controls */
const labSeg = (id, label, opts, cur) => `<div class="seg" role="group" aria-label="${h(label)}" data-seg="${id}">${opts.map(([k, l]) => `<button type="button" data-v="${h(k)}" aria-pressed="${String(k) === String(cur)}">${h(l)}</button>`).join("")}</div>`;
const labSel = (id, label, opts, cur) => `<label class="lb-f"><span>${h(label)}</span><select data-in="${id}">${opts.map(([k, l]) => Array.isArray(l) ? `<optgroup label="${h(k)}">${l.map(([a, b]) => `<option value="${h(a)}"${String(a) === String(cur) ? " selected" : ""}>${h(b)}</option>`).join("")}</optgroup>` : `<option value="${h(k)}"${String(k) === String(cur) ? " selected" : ""}>${h(l)}</option>`).join("")}</select></label>`;
const labRange = (id, label, lo, hi, step, cur, show) => `<label class="lb-f"><span>${h(label)} <output>${h(show(cur))}</output></span><input type="range" data-in="${id}" min="${lo}" max="${hi}" step="${step}" value="${cur}"></label>`;
const labTeamsOpt = first => [["", first], ...Object.values(TEAMS).sort((a, b) => a.name.localeCompare(b.name)).map(t => [t.abbr, t.name])];
/* one listener for every control in a tool: buttons in a .seg and anything with data-in write to S, then redraw */
function labBind(root, S, redraw, live = {}) {
  root.addEventListener("click", e => {
    const b = e.target.closest("[data-seg] button"); if (!b || !root.contains(b)) return;
    const id = b.parentElement.dataset.seg; S[id] = b.dataset.v;
    b.parentElement.querySelectorAll("button").forEach(x => x.setAttribute("aria-pressed", String(x === b)));
    redraw(id);
  });
  let t; const on = e => {
    const i = e.target.closest("[data-in]"); if (!i) return;
    const id = i.dataset.in; S[id] = i.type === "checkbox" ? (i.checked ? "1" : "") : i.value;
    const o = i.closest("label") && i.closest("label").querySelector("output"); if (o && live[id]) o.textContent = live[id](i.value);
    clearTimeout(t); t = setTimeout(() => redraw(id), i.type === "range" ? 16 : i.type === "search" || i.type === "number" ? 180 : 0);
  };
  root.addEventListener("input", on);
}

/* ---- tooltip: one element, text only ever set as text */
const labTip = (() => { let el; return {
  show(x, y, title, lines) {
    if (!el || !el.isConnected) { el = Object.assign(document.createElement("div"), { className: "lb-tip" }); el.setAttribute("aria-hidden", "true"); document.body.appendChild(el); }
    el.replaceChildren(Object.assign(document.createElement("b"), { textContent: title }), ...lines.map(([v, l]) => { const r = document.createElement("span"); r.append(Object.assign(document.createElement("strong"), { textContent: v }), " " + (l || "")); return r; }));
    el.hidden = false; const w = el.offsetWidth, hh = el.offsetHeight;
    el.style.left = Math.max(8, Math.min(innerWidth - w - 8, x + 14)) + "px"; el.style.top = (y + hh + 20 > innerHeight ? y - hh - 12 : y + 14) + "px";
  }, hide() { if (el) el.hidden = true; } }; })();
/* cells and bars: data-tip="title|value label|value label" */
const labTipOn = root => { const f = e => { const c = e.target.closest && e.target.closest("[data-tip]"); if (!c || !root.contains(c)) return labTip.hide();
  const [t, ...l] = c.dataset.tip.split("|"), r = c.getBoundingClientRect(); labTip.show(e.clientX || r.left, e.clientY || r.bottom, t, l.map(s => { const i = s.indexOf(" "); return [s.slice(0, i), s.slice(i + 1)]; })); };
  root.addEventListener("pointermove", f); root.addEventListener("pointerleave", () => labTip.hide()); root.addEventListener("focusin", f); root.addEventListener("focusout", () => labTip.hide()); };

/* ---- colour for heat: 0..1, orange = high or best, blue = low or worst, nothing in the middle */
const heat = p => { if (p == null || isNaN(p)) return ""; const d = Math.round((Math.max(0, Math.min(1, p)) - .5) * 116); return Math.abs(d) < 5 ? "" : `background:color-mix(in srgb,var(--lb-${d > 0 ? "a" : "b"}) ${Math.abs(d)}%,transparent)`; };
const pctRank = (vals, inv) => { const s = vals.filter(v => v != null).sort((a, b) => a - b), n = s.length; return v => { if (v == null || n < 2) return null; let lo = 0, hi = n; while (lo < hi) { const m = (lo + hi) >> 1; s[m] < v ? lo = m + 1 : hi = m; } let up = lo; while (up < n && s[up] === v) up++; const p = (lo + up - 1) / 2 / (n - 1); return inv ? 1 - p : p; }; };

const labOnResize = (el, f) => { let w = el.clientWidth, t; const ro = new ResizeObserver(() => { if (!el.isConnected) return ro.disconnect(); if (Math.abs(el.clientWidth - w) < 8) return; w = el.clientWidth; clearTimeout(t); t = setTimeout(f, 120); }); ro.observe(el); };

/* ---- axis steps */
function labTicks(lo, hi, n = 6) {
  const s0 = (hi - lo) / n, m = 10 ** Math.floor(Math.log10(s0 || 1)), s = [1, 2, 2.5, 5, 10].map(k => k * m).find(k => k >= s0) || m * 10, out = [];
  for (let v = Math.ceil(lo / s) * s; v <= hi + 1e-9; v += s) out.push(+v.toFixed(6));
  return out;
}

/* ---- scatter plot: nearest point on hover, medians, names only where they fit */
function labScatter(el, o) {
  const W = Math.max(300, el.clientWidth), sm = W < 600, H = Math.round(Math.max(330, Math.min(600, W * (sm ? (o.pts.some(p => p.img) ? 1.2 : .95) : .58)))), I = sm ? 10 : 13, M = { l: 50, r: 16, t: 14, b: 44 };
  const xs = o.pts.map(p => p.x), ys = o.pts.map(p => p.y), pad = a => { const lo = Math.min(...a), hi = Math.max(...a), p = (hi - lo || 1) * .06; return [lo - p, hi + p]; };
  if (!o.pts.length) { el.innerHTML = `<p class="empty">Nobody fits these filters. Lower the minutes or clear the team.</p>`; return; }
  const [x0, x1] = pad(xs), [y0, y1] = pad(ys), X = v => M.l + (v - x0) / (x1 - x0) * (W - M.l - M.r), Y0 = v => (v - y0) / (y1 - y0) * (H - M.t - M.b), Y = v => o.invY ? M.t + Y0(v) : H - M.b - Y0(v);
  const f = o.f || (v => String(+v.toFixed(2))), mx = median(xs), my = median(ys), big = o.pts.length <= 40, R = o.r || (big ? 7 : 4.5);
  const P = o.pts.map(p => ({ ...p, cx: X(p.x), cy: Y(p.y) }));
  const sx = (x1 - x0) / 4, sy = (y1 - y0) / 4, far = p => Math.hypot((p.x - mx) / sx, (p.y - my) / sy), boxes = P.map(p => { const k = p.img ? I + 1 : 3; return [p.cx - k, p.cy - k, p.cx + k, p.cy + k]; }), names = [];
  /* slanted guide lines: each label sits on its own line, where no logo is */
  const iso = (o.iso || []).map(l => {
    const [ax, ay, bx, by] = [X(l.a[0]), Y(l.a[1]), X(l.b[0]), Y(l.b[1])], w = l.label.length * 6.6 + 8;
    let at = null;
    for (const k of [.96, .9, .04, .1, .82, .18, .74, .26, .66, .34, .5]) { const cx = ax + (bx - ax) * k, cy = ay + (by - ay) * k, b = [cx - w / 2, cy - 8, cx + w / 2, cy + 8]; if (b[0] < M.l + 2 || b[2] > W - M.r || b[1] < M.t + 12 || b[3] > H - M.b - 3 || boxes.some(c => c[0] < b[2] && c[2] > b[0] && c[1] < b[3] && c[3] > b[1])) continue; boxes.push(b); at = [cx, cy]; break; }
    return `<line class="iso" x1="${ax.toFixed(1)}" y1="${ay.toFixed(1)}" x2="${bx.toFixed(1)}" y2="${by.toFixed(1)}"/>${at ? `<text class="isot" x="${at[0].toFixed(1)}" y="${(at[1] + 4).toFixed(1)}" text-anchor="middle">${h(l.label)}</text>` : ""}`;
  }).join("");
  if (!o.noNames) for (const p of [...P].sort((a, b) => (!!b.on - !!a.on) || far(b) - far(a)).slice(0, W < 600 ? 30 : 90)) {
    if (names.length >= (W < 600 ? 9 : 24) && !p.on) break;
    const w = p.label.length * 6.6 + 4;
    for (const [dx, dy, a] of [[R + 4, 4, "start"], [-R - 4, 4, "end"], [0, -R - 5, "middle"], [0, R + 14, "middle"]]) {
      const l = a === "start" ? p.cx + dx : a === "end" ? p.cx + dx - w : p.cx - w / 2, b = [l, p.cy + dy - 11, l + w, p.cy + dy + 2];
      if (b[0] < M.l || b[2] > W - 2 || b[1] < 0 || b[3] > H - M.b) continue;
      if (boxes.some(c => c[0] < b[2] && c[2] > b[0] && c[1] < b[3] && c[3] > b[1])) continue;
      boxes.push(b); names.push(`<text x="${(p.cx + dx).toFixed(1)}" y="${(p.cy + dy).toFixed(1)}" text-anchor="${a}"${p.on ? ' class="on"' : ""}>${h(p.label)}</text>`); break;
    }
  }
  const dot = p => p.img ? `<image href="${h(p.img)}" x="${(p.cx - I).toFixed(1)}" y="${(p.cy - I).toFixed(1)}" width="${2 * I}" height="${2 * I}"${p.dim ? ' opacity=".3"' : ""}/>` : `<circle cx="${p.cx.toFixed(1)}" cy="${p.cy.toFixed(1)}" r="${p.on ? R + 2.5 : R}" class="${p.cls || ""}${p.on ? " on" : ""}${p.dim ? " dim" : ""}"/>`;
  el.innerHTML = `<svg class="lb-sc" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="${h(o.alt)}">
<g class="gr">${labTicks(x0, x1, W < 600 ? 4 : 8).map(t => `<line x1="${X(t)}" x2="${X(t)}" y1="${M.t}" y2="${H - M.b}"/><text x="${X(t)}" y="${H - M.b + 17}" text-anchor="middle">${h(f(t))}</text>`).join("")}${labTicks(y0, y1, 6).map(t => `<line x1="${M.l}" x2="${W - M.r}" y1="${Y(t)}" y2="${Y(t)}"/><text x="${M.l - 8}" y="${Y(t) + 4}" text-anchor="end">${h(f(t))}</text>`).join("")}</g>
<g>${iso}</g><g class="md"><line x1="${X(mx)}" x2="${X(mx)}" y1="${M.t}" y2="${H - M.b}"/><line x1="${M.l}" x2="${W - M.r}" y1="${Y(my)}" y2="${Y(my)}"/></g>
<text class="ax" x="${W - M.r}" y="${H - 6}" text-anchor="end">${h(o.xl)} →</text><text class="ax" x="${M.l}" y="${M.t - 2}" >↑ ${h(o.yl)}</text>
<g class="pt">${[...P].sort((a, b) => !!a.on - !!b.on).map(dot).join("")}</g><g class="nm">${names.join("")}</g><circle class="ring" r="${R + 6}" visibility="hidden"/></svg>`;
  const svg = el.firstElementChild, ring = svg.querySelector(".ring");
  const near = e => { const r = svg.getBoundingClientRect(), k = W / r.width, x = (e.clientX - r.left) * k, y = (e.clientY - r.top) * k; let b = null, d = 34; for (const p of P) { const q = Math.hypot(p.cx - x, p.cy - y); if (q < d) { d = q; b = p; } } return b; };
  svg.addEventListener("pointermove", e => { const p = near(e); svg.style.cursor = p && o.pick ? "pointer" : ""; if (!p) { labTip.hide(); ring.setAttribute("visibility", "hidden"); return; } ring.setAttribute("cx", p.cx); ring.setAttribute("cy", p.cy); ring.setAttribute("visibility", "visible"); labTip.show(e.clientX, e.clientY, p.name || p.label, p.tip || []); });
  svg.addEventListener("pointerleave", () => { labTip.hide(); ring.setAttribute("visibility", "hidden"); });
  if (o.pick) svg.addEventListener("click", e => { const p = near(e); if (p) { labTip.hide(); o.pick(p.id); } });
}

/* ---- sortable table. cols: {k, l, t (what it means), f (format), s (sort value), html, heat: 1 high is good, -1 low is good, 2 plain high/low} */
function labTable(el, o) {
  const st = { k: o.sort, d: o.dir || -1, n: o.limit || 50 };
  const val = (r, c) => c.s ? c.s(r) : r[c.k];
  const draw = () => {
    const c0 = o.cols.find(c => c.k === st.k) || o.cols[1];
    const rows = [...o.rows].sort((a, b) => { const x = val(a, c0), y = val(b, c0); if (x == null || y == null) return (x == null) - (y == null); return typeof x === "string" ? st.d * -x.localeCompare(y) * -1 : st.d * (x - y); });
    const ht = Object.fromEntries(o.cols.filter(c => c.heat).map(c => [c.k, pctRank(o.rows.map(r => val(r, c)), c.heat === -1)]));
    el.innerHTML = `<div class="lb-tw" tabindex="0" role="region" aria-label="${h(o.label)}"><table class="dt lb-t"><thead><tr>${o.cols.map(c => `<th scope="col" class="${c.txt ? "" : "n"}"${c === c0 ? ` aria-sort="${st.d < 0 ? "descending" : "ascending"}"` : ""}><button type="button" data-k="${h(c.k)}"${c.t ? ` title="${h(c.t)}"` : ""}>${h(c.l)}${c === c0 ? (st.d < 0 ? " ↓" : " ↑") : ""}</button></th>`).join("")}</tr></thead>
<tbody>${rows.slice(0, st.n).map(r => `<tr${o.mark && o.mark(r) ? ' class="mk"' : ""}>${o.cols.map((c, i) => { const v = val(r, c), s = ht[c.k] ? heat(ht[c.k](v)) : "", body = c.html ? c.html(r) : v == null ? "–" : c.f ? c.f(v, r) : h(v); return i ? `<td class="${c.txt ? "" : "n"}"${s ? ` data-s="${s}"` : ""}>${body}</td>` : `<th scope="row">${body}</th>`; }).join("")}</tr>`).join("")}</tbody></table></div>
<p class="tsub lb-c">${rows.length > st.n ? `<button type="button" class="lb-b" data-more>Show all ${rows.length}</button> ` : ""}${o.csv ? `<button type="button" class="lb-b" data-csv>Download (CSV)</button> ` : ""}${o.note || ""}</p>`;
  };
  el.onclick = e => {
    const b = e.target.closest("button"); if (!b) return;
    if (b.dataset.k) { const c = o.cols.find(x => x.k === b.dataset.k); if (st.k === c.k) st.d = -st.d; else { st.k = c.k; st.d = c.txt || c.heat === -1 ? 1 : -1; } if (o.onsort) o.onsort(st.k, st.d); draw(); const n = el.querySelector(`[data-k="${CSS.escape(c.k)}"]`); if (n) n.focus({ preventScroll: true }); }
    else if (b.dataset.more != null) { st.n = 1e9; draw(); }
    else if (b.dataset.csv != null) labCsv(o.csv, o.csvCols || o.cols.map(c => [c.k, c.csv || c.l]), o.rows);
    else if (o.click) o.click(b);
  };
  draw();
}
function labCsv(name, cols, rows) {
  const q = v => { const s = v == null ? "" : String(v); return /[",\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s; };
  const txt = [cols.map(c => q(c[1])).join(","), ...rows.map(r => cols.map(c => q(r[c[0]])).join(","))].join("\n");
  const a = Object.assign(document.createElement("a"), { href: URL.createObjectURL(new Blob([txt], { type: "text/csv" })), download: `tipoff-numbers-${name}.csv` });
  a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 5e3);
}

/* ---- pages */
async function labPage(tool, qs) {
  await labCss();
  const t = LAB_TOOLS.find(x => x.k === tool);
  if (!t) return labHome();
  setTitle(t.n);
  await need(t.src);
  app.innerHTML = `<div class="wrap tm-page labpg"><nav class="lb-nav" aria-label="Lab tools"><a href="#/lab">Lab</a>${LAB_TOOLS.map(x => `<a href="#/lab/${x.k}"${x === t ? ' aria-current="page"' : ""}>${h(x.n)}</a>`).join("")}</nav><h1>${h(t.n)}</h1><div id="lab"></div></div>`;
  const cur = app.querySelector(".lb-nav [aria-current]"), nav = cur.parentElement; nav.scrollLeft = cur.offsetLeft - nav.clientWidth / 2 + cur.offsetWidth / 2;
  await t.run()(document.getElementById("lab"), Object.fromEntries(new URLSearchParams(qs || "")));
}
async function labHome() {
  setTitle("Lab");
  const [ps, core, inj, st, dvp] = await Promise.all([labPlayers(), get("lab/core.json"), get("lab/injuries.json"), get("standings.json"), get("dvp.json").catch(() => null)]);
  const reg = ps.filter(p => p.min >= 24 && p.gp >= 8), box = ps.reduce((a, p) => a + p.gp, 0), sc = (v, lo, hi, a, b) => a + (v - lo) / (hi - lo || 1) * (b - a), ext = a => [Math.min(...a), Math.max(...a)];
  const mini = (w, hh, s) => `<svg viewBox="0 0 ${w} ${hh}" aria-hidden="true" preserveAspectRatio="xMidYMid meet">${s}</svg>`;
  const [u0, u1] = ext(reg.map(p => p.usg)), [t0, t1] = ext(reg.map(p => p.ts)), lead = [...reg].sort((a, b) => b.pts - a.pts).slice(0, 5);
  /* a name goes on whichever side of its dot is clear; with no clear side it is left out */
  const at = reg.map(p => [sc(p.usg, u0, u1, 14, 540), sc(p.ts, t0, t1, 198, 14)]), put = [];
  const names = lead.map(p => {
    const x = sc(p.usg, u0, u1, 14, 540), y = sc(p.ts, t0, t1, 198, 14), n = surname(p.name), w = n.length * 7.6 + 4;
    for (const [l, tx, a] of [[x + 7, x + 8, ""], [x - 7 - w, x - 8, ' text-anchor="end"']]) {
      const b = [l, y - 9, l + w, y + 9];
      if (l < 2 || b[2] > 558 || at.some(([cx, cy]) => cx > b[0] - 3 && cx < b[2] + 3 && cy > b[1] - 2 && cy < b[3] + 2) || put.some(c => c[0] < b[2] && c[2] > b[0] && c[1] < b[3] && c[3] > b[1])) continue;
      put.push(b); return `<text x="${tx.toFixed(1)}" y="${(y + 4).toFixed(1)}"${a}>${h(n)}</text>`;
    }
    return "";
  }).join("");
  const tr = Object.entries(core.teams).map(([ab, t]) => ({ ab, ...t.all })), [o0, o1] = ext(tr.map(t => t.ortg)), [d0, d1] = ext(tr.map(t => t.drtg));
  const race = ["East", "West"].flatMap(c => st[c].map(r => ({ ab: r.abbr, p: (r.odds || {}).playoffs, w: (r.odds || {}).wins }))).filter(r => r.p > .04 && r.p < .985).sort((a, b) => b.p - a.p);
  const out = labRows(inj).filter(x => /out|doubt/i.test(x.status || "")), mins = {}; out.forEach(x => { mins[x.team] = (mins[x.team] || 0) + (x.min || 0); });
  const days = [...new Set(core.rest.map(g => g[1]))].sort().slice(0, 14), some = ["BOS", "NY", "OKC", "DEN", "LAL", "SA", "GS"];
  const star = lead[0] || ps[0], np = star && star.npts ? star.npts : 25, bars = Array.from({ length: 30 }, (_, i) => { const x = i * 2, z = (x - np) / (np * .33); return Math.exp(-z * z / 2) * (1 + .15 * z); });
  const pic = {
    explore: mini(560, 210, reg.map(p => `<circle cx="${sc(p.usg, u0, u1, 14, 540).toFixed(1)}" cy="${sc(p.ts, t0, t1, 198, 14).toFixed(1)}" r="4" class="${lead.includes(p) ? "a" : "z"}"/>`).join("") + names),
    season: `<div class="lb-race">${race.slice(0, 8).map(r => `<span>${disc(r.ab, "xs")}<i><b data-s="width:${Math.round(r.p * 100)}%"></b></i><em>${pct(r.p)}</em></span>`).join("")}</div>`,
    finder: `<p class="lb-q"><b>${box.toLocaleString("en-US")}</b> box scores this season<br><b>${Math.max(...ps.map(p => p.hi))}</b> the most points in one</p>`,
    whatif: mini(260, 90, bars.map((v, i) => `<rect x="${4 + i * 8.4}" y="${(86 - v * 74).toFixed(1)}" width="6.4" height="${(v * 74).toFixed(1)}" class="${i * 2 >= np + 4 ? "a" : "z"}"/>`).join("")),
    matchup: `<div class="lb-vs">${disc("BOS", "lg")}<b>or</b>${disc("OKC", "lg")}</div>`,
    teams: mini(260, 90, tr.map(t => `<image href="${h(logoAt(T(t.ab).logo))}" x="${(sc(t.ortg, o0, o1, 4, 238)).toFixed(1)}" y="${sc(t.drtg, d0, d1, 0, 72).toFixed(1)}" width="17" height="17"/>`).join("")),
    lineups: mini(260, 90, Array.from({ length: 5 }, (_, i) => Array.from({ length: 9 }, (_, j) => `<rect x="${4 + j * 28.4}" y="${2 + i * 17.4}" width="26.4" height="15.4" class="${["z", "a2", "b2", "a", "z", "b", "a2"][(i * 5 + j * 3) % 7]}"/>`).join("")).join("")),
    defence: dvp ? mini(260, 90, Object.keys(dvp.teams).slice(0, 27).map((ab, i) => { const v = dvp.teams[ab].G && dvp.teams[ab].G.pts; return `<rect x="${4 + (i % 9) * 28.4}" y="${2 + Math.floor(i / 9) * 29}" width="26.4" height="27" class="${!v ? "z" : v[1] <= 8 ? "a" : v[1] <= 14 ? "a2" : v[1] >= 24 ? "b" : v[1] >= 18 ? "b2" : "z"}"/>`; }).join("")) : "",
    schedule: mini(260, 90, some.slice(0, 5).map((ab, i) => days.map((d, j) => `<rect x="${4 + j * 18.2}" y="${2 + i * 17.4}" width="16" height="15.4" class="${core.rest.some(g => g[1] === d && (g[2] === ab || g[3] === ab)) ? "a2" : "e"}"/>`).join("")).join("")),
    injuries: `<p class="lb-q"><b>${out.length}</b> players out or doubtful<br><b>${Object.entries(mins).sort((a, b) => b[1] - a[1]).slice(0, 1).map(([t, m]) => `${h(T(t).short)}`).join("")}</b> missing the most minutes</p>`,
  };
  app.innerHTML = `<div class="wrap tm-page labpg"><h1>Lab</h1><p class="sub">Ten tools to question every number on this site. Each view has its own link, so you can share what you find.</p>
<div class="lb-home">${LAB_TOOLS.map(t => `<a class="lb-card${t.big ? " w2" : ""}" href="#/lab/${t.k}"><span class="lb-pic">${pic[t.k] || ""}</span><b>${h(t.n)}</b><span class="lb-d">${h(t.d)}</span></a>`).join("")}</div></div>`;
}
