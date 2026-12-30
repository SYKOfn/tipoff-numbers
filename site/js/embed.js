/* Tip-Off Numbers: a small card other sites can show in a frame. embed.html#player/ID or #game/ID, optional ?theme=light|dark.
   No cookies, no storage, no tracking. Refreshes itself every 15 minutes. */
"use strict";
const h = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const el = document.getElementById("c"), get = p => fetch("data/" + p, { cache: "no-cache" }).then(r => { if (!r.ok) throw r.status; return r.json(); });
const when = iso => new Intl.DateTimeFormat("en-GB", { weekday: "short", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }).format(new Date(iso));
const hm = iso => new Intl.DateTimeFormat("en-GB", { hour: "2-digit", minute: "2-digit" }).format(new Date(iso));
const theme = new URLSearchParams(location.search).get("theme");
if (theme === "light" || theme === "dark") document.documentElement.dataset.t = theme;
const foot = (path, up) => `<footer><a href="./#/${h(path)}" target="_blank" rel="noopener">Tip-Off Numbers</a><span>Prediction, updated ${h(hm(up))}</span></footer>`;

async function player(id) {
  const [p, meta] = await Promise.all([get(`player/${id}.json`), get("meta.json")]), n = p.next, j = n && n.proj;
  const L = j && !n.out && n.lines && n.lines.pts, near = L && L.length ? L.reduce((a, b) => Math.abs(b.over - .5) < Math.abs(a.over - .5) ? b : a) : null;
  const head = `<div class="top"><div><h1><a href="./#/player/${h(id)}" target="_blank" rel="noopener">${h(p.name)}</a></h1><p class="m">${n && n.tip ? `${h(p.team)} ${n.home ? "vs" : "at"} ${h(n.opp)}, ${h(when(n.tip))}` : h(p.team)}</p></div><img src="https://a.espncdn.com/combiner/i?img=/i/headshots/nba/players/full/${h(id)}.png&w=192&h=140" alt=""></div>`;
  const cell = (l, v) => `<div><dt>${l}</dt><dd>${v == null ? "–" : (+v).toFixed(1)}</dd></div>`;
  el.innerHTML = head + (n && n.out ? `<p class="x">Listed out for the next game.</p>` : j ? `<dl>${cell("Points", j.pts)}${cell("Rebounds", j.reb)}${cell("Assists", j.ast)}${cell("Threes", j.tpm)}</dl>${near ? `<p class="x"><b>${Math.round(near.over * 100)}%</b> chance of ${Math.ceil(near.line)} or more points</p>` : ""}`
    : `<p class="x">No projection yet for the next game.</p>`) + foot(`player/${id}`, meta.updated);
}

async function game(id) {
  const [s, teams, meta] = await Promise.all([get("schedule.json"), get("teams.json"), get("meta.json")]);
  const g = (s.upcoming || []).find(x => String(x.id) === id), T = a => (Array.isArray(teams) ? teams.find(t => t.abbr === a) : teams[a]) || { short: a, logo: "" };
  if (!g || g.win_home == null) { el.innerHTML = `<h1>This game has been played</h1><p class="x"><a href="./#/game/${h(id)}" target="_blank" rel="noopener">See what we said and what happened</a></p>${foot(`game/${id}`, meta.updated)}`; return; }
  const ph = Math.round(g.win_home * 100), sh = Math.round((g.total + g.margin) / 2), sa = Math.round((g.total - g.margin) / 2);
  const row = (a, p, sc) => `<img src="${h(T(a).logo.replace("/i/team", "/combiner/i?img=/i/team"))}&w=96&h=96" alt=""><b>${h(T(a).short)}</b><span class="s">${sc}</span><span class="w${p >= 50 ? " f" : ""}">${p}%</span>`;
  el.innerHTML = `<h1><a href="./#/game/${h(id)}" target="_blank" rel="noopener">${h(T(g.away).short)} at ${h(T(g.home).short)}</a></h1><p class="m">${h(when(g.tip))}, projected score and win chance</p><div class="g">${row(g.away, 100 - ph, sa)}${row(g.home, ph, sh)}</div><div class="b" aria-hidden="true"><i class="${ph < 50 ? "f" : ""}"></i><i class="${ph >= 50 ? "f" : ""}"></i></div>${foot(`game/${id}`, meta.updated)}`;
  const [a, b] = el.querySelectorAll(".b i"); a.style.width = `${100 - ph}%`; b.style.width = `${ph}%`;
}

async function draw() {
  const [kind, id] = location.hash.slice(1).split("/");
  try {
    if (!/^\d{1,12}$/.test(id || "") || !["player", "game"].includes(kind)) throw 0;
    await (kind === "player" ? player : game)(id);
  } catch (e) { if (!el.querySelector("footer")) el.innerHTML = `<h1>Tip-Off Numbers</h1><p class="x">This card isn't available. <a href="./" target="_blank" rel="noopener">Open the site</a></p>`; }
  el.querySelectorAll("img").forEach(i => i.addEventListener("error", () => i.remove()));
}
addEventListener("hashchange", draw);
setInterval(() => { if (!document.hidden) draw(); }, 15 * 60e3);
draw();
