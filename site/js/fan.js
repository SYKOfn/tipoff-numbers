/* Tip-Off Numbers: fan features (2026-12-12), loaded on demand.
   - Your call vs the model: set a win chance before tip-off, scored after the game the way we score ourselves.
   - Changes since your last visit for followed players (projection moves, status changes, teammates ruled out),
     plus optional browser notifications while the site is open.
   - Our biggest misses, and why (#/misses), from accuracy.json "misses" (pipeline/misses.py).
   Calls and snapshots live only in this browser (localStorage). */
"use strict";
(() => {
const LSget = (k, d) => { try { const v = JSON.parse(localStorage.getItem(k) || "null"); return v == null ? d : v; } catch (e) { return d; } };
const LSset = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* private window */ } };
const CALLS = "tipoff-calls", SNAP = "tipoff-snap", NOTE = "tipoff-notify";
/* the scoring rule fans know from forecasting games: 25 minus 100 x (miss)^2. A 50% call scores 0. */
const pts = (p, y) => 25 - 100 * (p - y) ** 2;
const sgn = v => (v > 0 ? "+" : v < 0 ? "−" : "") + Math.abs(v).toFixed(1);

/* ---------- your call ---------- */
window.fanCall = (el, g, res) => {
  const e = g.est || {}, H = g.home, A = g.away, calls = LSget(CALLS, {}), mine = calls[g.id];
  if (e.win_home == null) return;
  const open = !res && new Date(g.tip) > new Date();
  if (!open && !mine) return;
  const box = inner => { el.innerHTML = `<div class="fn-call" role="group" aria-labelledby="fnh"><h3 class="h2t" id="fnh">Your call</h3>${inner}</div>`; };
  if (res && mine) {
    const y = res.home_pts > res.away_pts ? 1 : 0, you = pts(mine.p, y), us = pts(e.win_home, y);
    box(`<p>You gave ${h(H.short)} <b>${pct(mine.p)}</b>, we gave <b>${pct(e.win_home)}</b>. ${h((y ? H : A).short)} won.</p>
<div class="fn-sc"><div><b class="num">${you.toFixed(1)}</b>your points</div><div><b class="num">${us.toFixed(1)}</b>our points</div></div>
<p class="sub small">${you > us ? "You beat the model on this game." : you < us ? "The model beat you on this game." : "A tie."} <a href="#/accuracy">Your record</a></p>`);
    return;
  }
  if (!open) {
    box(`<p>Your call, locked at tip-off: ${h(H.short)} <b>${pct(mine.p)}</b>. Ours: <b>${pct(e.win_home)}</b>. Scored after the final buzzer.</p>`);
    return;
  }
  const v0 = Math.round(((mine && mine.p) || 0.5) * 100);
  box(`<p class="sub">Give your win chance before tip-off. After the game you score points with the same rule we use for ourselves: 25 for a perfect call, 0 for 50%, minus up to 75 for a sure call that misses.</p>
<label class="fn-lab" for="fnr"><span>${h(A.short)} <b id="fna">${100 - v0}%</b></span><span>${h(H.short)} <b id="fnhv">${v0}%</b></span></label>
<input type="range" id="fnr" class="fn-r" min="1" max="99" value="${v0}" aria-label="${h(H.short)} win chance, in percent">
<div class="fn-act"><button type="button" id="fns" class="fn-b">${mine ? "Update my call" : "Lock in my call"}</button><span id="fnm" class="sub small" role="status">${mine ? `Saved: ${h(H.short)} ${pct(mine.p)}. Ours: ${pct(e.win_home)}.` : ""}</span></div>
<p class="sub small">Saved in this browser only. You can change it until tip-off.</p>`);
  const r = el.querySelector("#fnr");
  r.oninput = () => { el.querySelector("#fnhv").textContent = r.value + "%"; el.querySelector("#fna").textContent = (100 - r.value) + "%"; };
  el.querySelector("#fns").onclick = () => {
    if (new Date(g.tip) <= new Date()) { el.querySelector("#fnm").textContent = "Tip-off has passed: calls are closed."; return; }
    const c = LSget(CALLS, {}), p = r.value / 100;
    c[g.id] = { p, tip: g.tip, home: H.abbr, away: A.abbr };
    const keep = Object.entries(c).sort((x, y) => (y[1].tip || "").localeCompare(x[1].tip || "")).slice(0, 200);
    LSset(CALLS, Object.fromEntries(keep));
    el.querySelector("#fns").textContent = "Update my call";
    el.querySelector("#fnm").textContent = `Saved: ${H.short} ${pct(p)}. Ours: ${pct(e.win_home)}.`;
  };
};

/* ---------- your record (accuracy page) ---------- */
window.fanRecord = async el => {
  const c = LSget(CALLS, {}), past = Object.entries(c).filter(([, v]) => v.tip && new Date(v.tip) < new Date()).slice(0, 60);
  const wrap = inner => { el.innerHTML = `<section class="panel2 fn-rec"><h2 class="h2t">You vs the model</h2>${inner}</section>`; };
  if (!past.length) { wrap(`<p>Make your call on any game page before tip-off. Your record against ours appears here once the games are played.</p><p><a href="#/games">Pick a game</a></p>`); return; }
  const got = await Promise.all(past.map(([id, v]) => get(`game/${id}.json`).then(g => ({ id, v, g })).catch(() => null)));
  const done = got.filter(x => x && x.g && x.g.result && x.g.est);
  if (!done.length) { wrap(`<p>You have ${past.length} call${past.length === 1 ? "" : "s"} waiting for a final score.</p>`); return; }
  let you = 0, us = 0, won = 0;
  const rows = done.map(({ id, v, g }) => {
    const y = g.result.home_pts > g.result.away_pts ? 1 : 0, a = pts(v.p, y), b = pts(g.est.win_home, y);
    you += a; us += b; won += a > b;
    return `<tr><td><a href="#/game/${h(id)}">${h(T(v.away).short)} at ${h(T(v.home).short)}</a></td><td class="n">${pct(v.p)}</td><td class="n">${pct(g.est.win_home)}</td><td class="n">${a.toFixed(1)}</td><td class="n">${b.toFixed(1)}</td></tr>`;
  });
  wrap(`<div class="fn-sc"><div><b class="num">${you.toFixed(0)}</b>your points</div><div><b class="num">${us.toFixed(0)}</b>our points</div><div><b class="num">${won} of ${done.length}</b>games you beat us</div></div>
<p class="sub small">Points per game: 25 minus 100 × (miss)². Home team's win chance shown. Saved in this browser only.</p>
<details><summary>Every call</summary><div class="tw" tabindex="0" role="region" aria-label="Your calls"><table class="dt"><thead><tr><th>Game</th><th class="n">You</th><th class="n">Us</th><th class="n">Your pts</th><th class="n">Our pts</th></tr></thead><tbody>${rows.join("")}</tbody></table></div></details>`);
};

/* ---------- followed players: changes since your last visit ---------- */
const snapOf = (list, ids) => {
  const by = new Map(list.map(p => [p.id, p])), teams = new Set(ids.map(i => (by.get(i) || {}).team).filter(Boolean));
  const p = {}, t = {};
  ids.forEach(i => { const x = by.get(i); if (x) p[i] = { pts: x.next_pts, reb: x.next_reb, ast: x.next_ast, out: !!x.out, st: x.status || "", g: x.next_game }; });
  list.forEach(x => { if (teams.has(x.team) && (x.mpg || 0) >= 24 && x.out) (t[x.team] = t[x.team] || []).push(x.id); });
  return { at: Date.now(), p, t };
};
const diff = (list, ids, old) => {
  const by = new Map(list.map(p => [p.id, p])), out = [];
  if (!old || !old.p) return out;
  ids.forEach(i => {
    const x = by.get(i), o = old.p[i];
    if (!x || !o) return;
    const nm = x.name;
    if (!o.out && x.out) out.push(`${nm} is now listed ${x.status || "out"} for the next game.`);
    else if (o.out && !x.out) out.push(`${nm} is expected to play again.`);
    else if ((x.status || "") !== o.st && x.status) out.push(`${nm}: status now ${x.status}.`);
    if (!x.out && x.next_game === o.g) [["pts", "points", 2], ["reb", "rebounds", 1.5], ["ast", "assists", 1.5]].forEach(([k, l, m]) => {
      const a = o[k], b = x["next_" + k];
      if (a != null && b != null && Math.abs(b - a) >= m) out.push(`${nm}: ${l} projection ${fx(a)} → ${fx(b)} (${sgn(b - a)}).`);
    });
    const was = new Set((old.t || {})[x.team] || []);
    list.filter(y => y.team === x.team && y.id !== i && (y.mpg || 0) >= 24 && y.out && !was.has(y.id))
      .forEach(y => out.push(`${nm}'s teammate ${y.name} is ruled out (${y.status || "out"}).`));
  });
  return [...new Set(out)];
};
let pollT = null;
const notify = msgs => {
  if (!msgs.length || !("Notification" in window) || Notification.permission !== "granted") return;
  const body = msgs.slice(0, 3).join("\n"), opt = { body, icon: "icons/icon-192.png", tag: "tipoff-follow" };
  (navigator.serviceWorker && navigator.serviceWorker.ready ? navigator.serviceWorker.ready.then(r => r.showNotification("Tip-Off Numbers", opt)) : Promise.reject())
    .catch(() => { try { new Notification("Tip-Off Numbers", opt); } catch (e) { /* not allowed */ } });
};
const poll = () => {
  if (pollT) return;
  pollT = setInterval(async () => {
    const ids = LSget("tipoff-follow", []);
    if (!ids.length) return;
    try {
      const list = await (await fetch("data/players.json", { cache: "no-store" })).json(), old = LSget(SNAP, null);
      const msgs = diff(list, ids, old);
      if (msgs.length) { notify(msgs); LSset(SNAP, snapOf(list, ids)); }
    } catch (e) { /* offline: try next time */ }
  }, 5 * 60 * 1000);
};
window.fanAlerts = async anchor => {
  const ids = LSget("tipoff-follow", []);
  if (!ids.length || !anchor) return;
  const list = await get("players.json"), old = LSget(SNAP, null), msgs = diff(list, ids, old);
  LSset(SNAP, snapOf(list, ids));
  const can = "Notification" in window, on = can && Notification.permission === "granted" && LSget(NOTE, false);
  if (on) poll();
  const box = document.createElement("section");
  box.className = "tn-sec fn-al";
  box.setAttribute("aria-labelledby", "fnal");
  box.innerHTML = `<h2 id="fnal">Since your last visit</h2>${msgs.length ? `<ul>${msgs.map(m => `<li>${h(m)}</li>`).join("")}</ul>` : `<p class="sub">No changes for the players you follow${old ? ` since ${h(ago(new Date(old.at).toISOString()))}` : ""}.</p>`}
${can && Notification.permission !== "denied" ? `<p><button type="button" class="fn-b" id="fnn" aria-pressed="${on}">${on ? "Alerts on while this site is open" : "Alert me while this site is open"}</button></p>` : ""}`;
  anchor.insertAdjacentElement("beforebegin", box);
  const b = box.querySelector("#fnn");
  if (b) b.onclick = async () => {
    if (LSget(NOTE, false) && Notification.permission === "granted") { LSset(NOTE, false); clearInterval(pollT); pollT = null; b.setAttribute("aria-pressed", "false"); b.textContent = "Alert me while this site is open"; return; }
    const r = await Notification.requestPermission();
    if (r !== "granted") { b.textContent = "Alerts are blocked in this browser"; b.disabled = true; return; }
    LSset(NOTE, true); poll(); b.setAttribute("aria-pressed", "true"); b.textContent = "Alerts on while this site is open";
  };
};

/* ---------- our biggest misses, and why ---------- */
const CAUSE = { scratch: "Late scratch", minutes: "Minutes", fouls: "Foul trouble", blowout: "Blowout", shooting: "Scoring, normal minutes" };
window.missesPage = async () => {
  const a = await get("accuracy.json"), m = a.misses || {}, nights = m.nights || [];
  setTitle("Our biggest misses");
  const tot = Object.values(m.causes || {}).reduce((s, v) => s + v, 0);
  const why = tot ? `<section class="panel2"><h2 class="h2t">Why the biggest player misses happened</h2><p class="sub small">The ${tot} largest points misses of the last ${nights.length} nights, by cause.</p>
<div class="fn-cz">${Object.entries(m.causes).sort((x, y) => y[1] - x[1]).map(([k, v]) => `<div class="fn-czr" data-pw="${Math.round(100 * v / tot)}"><span>${h(CAUSE[k] || k)}</span><i></i><b class="num">${v}</b></div>`).join("")}</div></section>` : "";
  const night = n => `<section class="panel2"><h2 class="h2t">${h(longDay(n.day))}</h2>
${n.games.length ? `<h3 class="fn-h3">Games</h3><ul class="fn-gl">${n.games.map(g => { const fav = g.win_home >= 0.5 ? g.home : g.away, fp = Math.max(g.win_home, 1 - g.win_home);
  return `<li><a href="#/game/${h(g.id)}">${h(T(g.away).short)} ${g.away_pts}, ${h(T(g.home).short)} ${g.home_pts}</a>: ${g.wrong ? `<b class="fn-x">wrong winner</b>, we gave ${h(T(fav).short)} ${pct(fp)}` : `right winner, margin off by ${fx(g.miss)}`}.</li>`; }).join("")}</ul>` : ""}
${n.players.length ? `<h3 class="fn-h3">Players, points</h3><div class="tw" tabindex="0" role="region" aria-label="Player misses ${h(n.day)}"><table class="dt"><thead><tr><th><span>Player</span></th>${["Ours", "Actual", "Miss"].map(x => `<th class="n"><span>${x}</span></th>`).join("")}<th><span>Cause</span></th></tr></thead><tbody>
${n.players.map(p => `<tr><td class="nm"><a href="#/player/${h(p.id)}">${h(p.name)}</a> <span class="tsub">${h(p.team)}</span></td><td class="n">${fx(p.proj)}</td><td class="n">${p.pts}</td><td class="n ${p.err > 0 ? "up" : "dn"}">${sgn(p.err)}</td><td><b>${h(CAUSE[p.cause] || p.cause)}</b> <span class="tsub">${h(p.why)}</span></td></tr>`).join("")}</tbody></table></div>` : ""}</section>`;
  app.innerHTML = `<div class="wrap tn pt40"><div class="tph"><h1>Our biggest misses</h1><p>Every night, the games and players we got most wrong, and what the box score says happened. The misses count in full in every score. <a href="#/accuracy">Full record</a></p></div>
${nights.length ? `${why}<div class="fn-ns">${nights.map(night).join("")}</div>` : `<p class="empty">The first nights appear after the next data update.</p>`}</div>`;
  app.querySelectorAll(".fn-czr").forEach(x => x.style.setProperty("--pw", x.dataset.pw + "%"));
  if (innerWidth <= 760) foldList(app.querySelector(".fn-ns"), ":scope > section", 3, "nights");
};
})();
