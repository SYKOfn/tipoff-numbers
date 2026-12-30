/* Tip-Off Numbers: accounts and the predictions game (docs/plans/2026-12-19-accounts-design.md). Supabase sign-in
   and data through its plain HTTP endpoints (no library). Loaded only on #/account, #/calls and #/leaders. The
   publishable key is public by design; every row is protected by row-level security in the database. */
"use strict";
const SB = { url: "https://ulsbnpkxsfgjzwwjvksf.supabase.co", key: "sb_publishable_i1NC2UL2ntJulQKRCGXb5Q_eF22f8pO" }; // owner's Supabase project URL and publishable key
const AU_K = "tn-auth";
const sbOn = () => !!(SB.url && SB.key);
const auGet = () => { try { return JSON.parse(localStorage.getItem(AU_K)) || null; } catch (e) { return null; } };
const auSet = a => a ? localStorage.setItem(AU_K, JSON.stringify(a)) : localStorage.removeItem(AU_K);
async function auToken() {
  let a = auGet(); if (!a) return null;
  if (Date.now() > a.exp - 60e3) {
    const r = await fetch(`${SB.url}/auth/v1/token?grant_type=refresh_token`, { method: "POST", headers: { apikey: SB.key, "Content-Type": "application/json" }, body: JSON.stringify({ refresh_token: a.refresh }) });
    if (!r.ok) { auSet(null); return null; }
    const j = await r.json(); a = { access: j.access_token, refresh: j.refresh_token, exp: Date.now() + j.expires_in * 1e3, uid: j.user.id, email: j.user.email }; auSet(a);
  }
  return a;
}
async function sb(path, { method = "GET", body, prefer } = {}) {
  const a = await auToken(), hd = { apikey: SB.key, Authorization: `Bearer ${a ? a.access : SB.key}`, "Content-Type": "application/json" };
  if (prefer) hd.Prefer = prefer;
  const r = await fetch(`${SB.url}${path}`, { method, headers: hd, body: body ? JSON.stringify(body) : undefined });
  if (!r.ok) throw new Error((await r.text().catch(() => "")) || r.status);
  const t = await r.text(); return t ? JSON.parse(t) : null;
}
async function authCallback() { // the sign-in link lands on #access_token=...
  const q = new URLSearchParams(location.hash.slice(1));
  if (q.get("access_token")) {
    const u = await fetch(`${SB.url}/auth/v1/user`, { headers: { apikey: SB.key, Authorization: `Bearer ${q.get("access_token")}` } }).then(r => r.json());
    auSet({ access: q.get("access_token"), refresh: q.get("refresh_token"), exp: Date.now() + (+q.get("expires_in") || 3600) * 1e3, uid: u.id, email: u.email });
  }
  history.replaceState(null, "", `${location.pathname}#/account`); route();
}
const BADH = /draftkings|fanduel|betmgm|caesars|pinnacle|winamax|bet365|http|www|casino|tipster|picks?$/i;
const myProfile = async a => (await sb(`/rest/v1/profiles?select=id,handle,created,name,bio,avatar&id=eq.${a.uid}`))[0] || null;
async function syncPrefs(a) { // My players follow you to every device (union of this browser and the account)
  const loc = (() => { try { return JSON.parse(localStorage.getItem(MY_K)) || []; } catch (e) { return []; } })();
  const row = (await sb(`/rest/v1/prefs?select=data&id=eq.${a.uid}`))[0], rem = (row && row.data.follow) || [];
  const all = [...new Set([...loc, ...rem])].slice(0, 60);
  localStorage.setItem(MY_K, JSON.stringify(all));
  await sb("/rest/v1/prefs?on_conflict=id", { method: "POST", body: { id: a.uid, data: { follow: all }, updated: new Date().toISOString() }, prefer: "resolution=merge-duplicates" });
  return all.length;
}
const soon = () => `<div class="wrap pt40 ac"><h1>Your account</h1><p class="sub">Accounts open soon: your calls on tonight's games and lines, scored against the results and against our model, and My players on every device.</p></div>`;
async function accountPage() {
  setTitle("Your account");
  if (!sbOn()) { app.innerHTML = soon(); return; }
  const a = await auToken();
  if (!a) {
    app.innerHTML = `<div class="wrap pt40 ac"><h1>Sign in</h1><p class="sub">Free, no password. Your calls get scored against the results and against our model.</p>
<p class="ac-g" hidden><a class="ac-gb" href="${SB.url}/auth/v1/authorize?provider=google&redirect_to=${encodeURIComponent(location.origin + location.pathname)}">Continue with Google</a></p><p class="ac-or" hidden>or get a sign-in link by email</p>
<form class="ac-f" id="ac-mail"><label for="ac-em">Email</label><input id="ac-em" type="email" required autocomplete="email"><button type="submit">Email me a sign-in link</button></form><p class="ac-msg" role="status"></p>
<p class="ac-small">18+ only. No prizes, no money, predictions only. We store your email, handle and calls in the EU (Supabase). With Google, Google also shares your name and picture with our sign-in records. See <a href="#/about/privacy">privacy</a>.</p></div>`;
    fetch(`${SB.url}/auth/v1/settings`, { headers: { apikey: SB.key } }).then(r => r.json()).then(c => { if (c.external && c.external.google) app.querySelectorAll(".ac-g,.ac-or").forEach(x => x.hidden = false); }).catch(() => {});
    app.querySelector("#ac-mail").onsubmit = async e => {
      e.preventDefault(); const m = app.querySelector(".ac-msg");
      try { await fetch(`${SB.url}/auth/v1/otp?redirect_to=${encodeURIComponent(location.origin + location.pathname)}`, { method: "POST", headers: { apikey: SB.key, "Content-Type": "application/json" }, body: JSON.stringify({ email: app.querySelector("#ac-em").value, create_user: true }) }).then(r => { if (!r.ok) throw 0; }); m.textContent = "Check your inbox and open the link on this device."; }
      catch (err) { m.textContent = "That didn't send. Check the address and try again in a minute."; }
    };
    return;
  }
  const pr = await myProfile(a).catch(() => null);
  if (!pr) {
    app.innerHTML = `<div class="wrap pt40 ac"><h1>Pick your handle</h1><p class="sub">Shown on the leaderboard. 3 to 20 letters, numbers or _.</p>
<form class="ac-f" id="ac-h"><label for="ac-hd">Handle</label><input id="ac-hd" required pattern="[A-Za-z0-9_]{3,20}" maxlength="20" autocomplete="nickname">
<label class="ac-ck"><input type="checkbox" id="ac-18" required> I'm 18 or over</label><button type="submit">Save</button></form><p class="ac-msg" role="status"></p></div>`;
    app.querySelector("#ac-h").onsubmit = async e => {
      e.preventDefault(); const hd = app.querySelector("#ac-hd").value.trim(), m = app.querySelector(".ac-msg");
      if (BADH.test(hd)) { m.textContent = "Pick another handle: no bookmaker names, links or tipster words."; return; }
      try { await sb("/rest/v1/profiles", { method: "POST", body: { id: a.uid, handle: hd, over18: true } }); accountPage(); }
      catch (err) { m.textContent = /duplicate|unique/i.test(err.message) ? "That handle is taken. Try another." : "That didn't save. Try again."; }
    };
    return;
  }
  const n = await syncPrefs(a).catch(() => null);
  await need("js/social.js"); await profileView(pr, a, n);
}

const fAgoC = t => { const d = new Date(t), m = Math.round((Date.now() - d) / 6e4); return m < 60 ? `${Math.max(m, 1)}m` : m < 1440 ? `${Math.round(m / 60)}h` : d.toLocaleDateString("en-GB", { day: "numeric", month: "short" }); };
const MIN_LB = 20;
const ST_N = { pts: "points", reb: "rebounds", ast: "assists", tpm: "threes" };
async function callsPage() {
  setTitle("Your calls");
  if (!sbOn()) { app.innerHTML = soon(); return; }
  const a = await auToken();
  if (!a || !(await myProfile(a).catch(() => null))) { location.hash = "#/account"; return; }
  const [sc, pl, mine] = await Promise.all([get("schedule.json"), get("players.json"), sb("/rest/v1/calls?select=game_id,market,side,hit,model_hit,made_at")]);
  const now = Date.now(), games = (sc.upcoming || []).filter(g => new Date(g.tip) > now && new Date(g.tip) - now < 36 * 3600e3);
  const M = Object.fromEntries(mine.map(c => [`${c.game_id}|${c.market}`, c.side]));
  const done = mine.filter(c => c.hit !== null), hits = done.filter(c => c.hit).length, mh = done.filter(c => c.model_hit).length;
  const btn = (gid, mk, side, lab) => `<button type="button" data-cg="${gid}" data-cm="${h(mk)}" data-cs="${side}" aria-pressed="${M[`${gid}|${mk}`] === side}">${h(lab)}</button>`;
  const lines = g => pl.filter(p => p.next_game === g.id).flatMap(p => (typeof p.next_best === "string" ? [] : p.next_best || []).filter(b => ST_N[b.stat]).map(b => ({ p, b }))).slice(0, 8);
  const days = [...new Set(mine.map(c => c.made_at.slice(0, 10)))].sort().reverse(), today = new Date().toISOString().slice(0, 10);
  let streak = 0, grace = 1, cur = new Date(today);
  if (days[0] !== today) cur.setUTCDate(cur.getUTCDate() - 1); // today not made yet doesn't break it
  for (let i = 0; i < 400; i++) { const d = cur.toISOString().slice(0, 10); if (days.includes(d)) streak++; else if (grace-- > 0 && streak) { /* one missed day is forgiven */ } else break; cur.setUTCDate(cur.getUTCDate() - 1); }
  const lastDay = (sc.results || []).map(g => g.day).sort().pop(), lastIds = new Set((sc.results || []).filter(g => g.day === lastDay).map(g => g.id));
  const ln = done.filter(c => lastIds.has(c.game_id)), lnH = ln.filter(c => c.hit).length, lnM = ln.filter(c => c.model_hit).length;
  const toLb = Math.min(done.length, MIN_LB), allIn = games.length && games.every(g => M[`${g.id}|win`]);
  const rec = done.length ? `${hits} of ${done.length} right (${Math.round(100 * hits / done.length)}%). Our model, on the same calls: ${mh}.` : "Pick before tip-off. Calls lock at tip and get scored after the final.";
  app.innerHTML = `<div class="wrap pt40 ac"><h1>Your calls</h1><p class="sub">${rec} <a href="#/leaders">Leaderboard</a> · <a href="#/account">Your profile</a></p>
${ln.length ? `<p class="ac-last"><b>Last night: ${lnH} of ${ln.length} right.</b> Our model on the same calls: ${lnM} of ${ln.length}.</p>` : ""}
<div class="ac-prog">${streak ? `<p><b>${streak}-day run</b> of making calls. One missed day doesn't end it.</p>` : ""}
${done.length < MIN_LB ? `<p>${toLb} of ${MIN_LB} scored calls to join the leaderboard</p>${dots(toLb / MIN_LB, MIN_LB)}` : `<p>On the leaderboard: ${done.length} scored calls.</p>`}
${done.length ? `<button type="button" class="ac-share" data-fshare="${h(location.origin + location.pathname + "#/leaders")}" data-ftxt="${h(`My calls on Tip-Off Numbers: ${hits} of ${done.length} right. Their model on the same calls: ${mh}.`)}">Share my record</button>` : ""}</div>
${allIn ? `<p class="ac-done"><b>Done for tonight.</b> Every winner is called. Results land here after the finals.</p>` : ""}
${games.length ? games.map(g => `<section class="ac-g"><h2>${h(T(g.away).short)} at ${h(T(g.home).short)} <time datetime="${h(g.tip)}">${new Date(g.tip).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}</time></h2>
<div class="ac-pair">${btn(g.id, "win", "away", `${T(g.away).short} win`)}${btn(g.id, "win", "home", `${T(g.home).short} win`)}</div>
<div class="ac-lines">${lines(g).map(({ p, b }) => { const mk = `${p.id}|${b.stat}|${b.line}`; return `<div class="ac-line"><span>${h(p.name)} ${b.line} ${ST_N[b.stat]}</span><div class="ac-pair">${btn(g.id, mk, "over", "Over")}${btn(g.id, mk, "under", "Under")}</div></div>`; }).join("")}</div></section>`).join("") : `<p class="empty">No games before tip-off right now. Check back before tonight's slate.</p>`}</div>`;
  app.querySelectorAll(".ac-lines").forEach((l, i) => foldList(l, ".ac-line", 2, `lines, ${T(games[i].away).short} at ${T(games[i].home).short}`));
  app.querySelectorAll("[data-cg]").forEach(b => b.onclick = async () => {
    const gid = b.dataset.cg, mk = b.dataset.cm, sd = b.dataset.cs, was = M[`${gid}|${mk}`];
    try {
      if (was) await sb(`/rest/v1/calls?game_id=eq.${gid}&market=eq.${encodeURIComponent(mk)}`, { method: "DELETE" });
      if (was !== sd) await sb("/rest/v1/calls", { method: "POST", body: { game_id: gid, market: mk, side: sd } });
      M[`${gid}|${mk}`] = was === sd ? undefined : sd;
      b.parentNode.querySelectorAll("button").forEach(x => x.setAttribute("aria-pressed", M[`${gid}|${mk}`] === x.dataset.cs));
    } catch (err) { b.textContent = "Locked"; b.disabled = true; }
  });
}
async function leadersPage() {
  setTitle("Leaderboard");
  const [d, a] = await Promise.all([get("leaders.json").catch(() => null), get("accuracy.json").catch(() => ({}))]), L = a.live;
  const tb = rows => rows && rows.length ? `<table class="ac-t"><thead><tr><th>#</th><th>Handle</th><th>Right</th><th>Calls</th><th>Our model</th></tr></thead><tbody>${rows.map((r, i) => `<tr><td>${i + 1}</td><td>@${h(r.handle)}</td><td>${Math.round(r.rate * 100)}%</td><td>${r.calls}</td><td>${Math.round(100 * r.model_hits / r.calls)}%</td></tr>`).join("")}</tbody></table>` : `<p class="empty">Nobody has 20 scored calls yet.</p>`;
  if (!(d && ((d.month || []).length || (d.season || []).length))) { app.innerHTML = `<div class="wrap pt40 ac">${nothing("The number to beat", `Our model has called ${Math.round(L ? L.hit * L.n : 0)} of ${L ? L.n : 0} winners this season. The board opens when the first person has 20 scored calls. No prizes, just the record.`, [["Make your calls", "#/calls"], ["Our track record", "#/accuracy"]], L ? pct(L.hit) : "")}</div>`; return; }
  app.innerHTML = `<div class="wrap pt40 ac"><h1>Leaderboard</h1><p class="sub">Share of calls that came true, from 20 calls up, next to how our model did on the same calls. No prizes, just the record.</p>
<h2>Last 30 days</h2>${tb(d && d.month)}<h2>Season</h2>${tb(d && d.season)}</div>`;
}
document.addEventListener("click", async e => {
  const b = e.target.closest("[data-fshare]"); if (!b) return;  // every Share button of the community pages (feed, post, profile, calls)
  const d = { title: "Tip-Off Numbers", text: b.dataset.ftxt, url: b.dataset.fshare };
  try { if (navigator.share) await navigator.share(d); else { await navigator.clipboard.writeText(`${d.text} ${d.url}`); b.textContent = "Copied"; } } catch (err) { /* closed */ }
});
