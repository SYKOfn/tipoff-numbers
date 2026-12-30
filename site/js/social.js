/* Tip-Off Numbers: the social layer (owner, 2026-12-20: "post in the feed, edit my picture, like X"). Posts (280
   characters), replies, likes, follows, user profiles, profile editing with a picture, notifications, report and
   delete. House rules (no links, bookmakers or betting advice; rate limits; 3 reports hide a post) are enforced in
   the database (docs/plans/accounts_social.sql); the checks here only give a friendlier message first. Needs
   account.js (sb, auToken, SB). */
"use strict";
const S_RULE = /(https?:\/\/|www\.|\.(com|net|io|gg|me|bet)\b|t\.me|discord|promo ?code|bonus|bet ?on\b|lock of|take the (over|under)|hammer|parlay|sportsbook|draftkings|fanduel|betmgm|caesars|pinnacle|winamax|bet365|stake\.com|\bodds\b|\bunits?\b)/i;
const S_SEL = "id,text,created,parent_id,user_id,profiles(handle,name,avatar)";
let S_ME = null; // {id, handle, name, avatar} when signed in with a profile
async function sMe() {
  if (S_ME || !sbOn()) return S_ME;
  const a = await auToken(); if (!a) return null;
  S_ME = (await sb(`/rest/v1/profiles?select=id,handle,name,bio,avatar,created&id=eq.${a.uid}`).catch(() => []))[0] || null;
  return S_ME;
}
const sAv = (p, cls = "f-av") => p && p.avatar ? `<img class="${cls}" src="${h(p.avatar)}" alt="" loading="lazy">` : `<span class="${cls} px-ini" aria-hidden="true">${h(((p && (p.name || p.handle)) || "?")[0].toUpperCase())}</span>`;
const sTxt = t => h(t).replace(/(^|\s)@([A-Za-z0-9_]{3,20})\b/g, '$1<a href="#/u/$2">@$2</a>');
async function sCounts(ps) { // likes and replies for a page of posts, and which ones I liked
  if (!ps.length) return;
  const ids = ps.map(p => p.id).join(","), [lk, rp] = await Promise.all([sb(`/rest/v1/likes?select=post_id,user_id&post_id=in.(${ids})`).catch(() => []), sb(`/rest/v1/posts?select=parent_id&parent_id=in.(${ids})`).catch(() => [])]);
  for (const p of ps) { p.nl = lk.filter(l => l.post_id === p.id).length; p.mine = !!(S_ME && lk.some(l => l.post_id === p.id && l.user_id === S_ME.id)); p.nr = rp.filter(r => r.parent_id === p.id).length; }
}
async function sPosts(q) { const ps = await sb(`/rest/v1/posts?select=${S_SEL}&order=created.desc&limit=60${q}`).catch(() => []); await sCounts(ps); return ps; }
function sPost(p) {
  const u = p.profiles || {}, own = S_ME && p.user_id === S_ME.id, url = `${location.origin}${location.pathname}#/post/${p.id}`;
  return `<li class="f-post" data-pid="${p.id}">${`<a href="#/u/${h(u.handle)}" aria-label="@${h(u.handle)}">${sAv(u)}</a>`}<div class="f-body">
<p class="f-meta"><a class="s-who" href="#/u/${h(u.handle)}"><b>${h(u.name || u.handle)}</b></a><span>@${h(u.handle)} · <a href="#/post/${p.id}"><time datetime="${h(p.created)}">${fAgoC(p.created)}</time></a></span></p>
<p class="f-txt">${sTxt(p.text)}</p>
<div class="f-act"><a href="#/post/${p.id}" aria-label="Reply">Reply${p.nr ? ` ${p.nr}` : ""}</a><button type="button" data-like="${p.id}" aria-pressed="${!!p.mine}">${p.mine ? "Liked" : "Like"}${p.nl ? ` ${p.nl}` : ""}</button><button type="button" data-fshare="${h(url)}" data-ftxt="${h(`@${u.handle}: ${p.text}`)}">Share</button>${own ? `<button type="button" data-sdel="${p.id}">Delete</button>` : S_ME ? `<button type="button" data-srep="${p.id}">Report</button>` : ""}</div></div></li>`;
}
function sComposer(parent = null) {
  if (!S_ME) return `<p class="s-in"><a href="#/account">Sign in</a> to post. Free, 18+.</p>`;
  return `<form class="s-comp" data-parent="${parent || ""}">${sAv(S_ME)}<div><label class="sr" for="s-t${parent || ""}">${parent ? "Your reply" : "Your post"}</label>
<textarea id="s-t${parent || ""}" maxlength="280" rows="2" placeholder="${parent ? "Post your reply" : "What's your read on tonight?"}" required></textarea>
<div class="s-bar"><span class="s-n" aria-live="polite">280</span><button type="submit">${parent ? "Reply" : "Post"}</button></div><p class="s-msg" role="status"></p>
<p class="ac-small">Predictions talk only: no links, bookmakers or betting advice.</p></div></form>`;
}
const sErr = m => /house rules/.test(m) ? "That breaks the house rules: no links, bookmakers or betting advice." : /slow down/.test(m) ? "Slow down: one post every 20 seconds." : /daily limit/.test(m) ? "That's today's limit of 30 posts." : "That didn't post. Try again.";
document.addEventListener("input", e => { const t = e.target.closest(".s-comp textarea"); if (t) t.closest(".s-comp").querySelector(".s-n").textContent = 280 - t.value.length; });
document.addEventListener("submit", async e => {
  const f = e.target.closest(".s-comp"); if (!f) return; e.preventDefault();
  const t = f.querySelector("textarea"), m = f.querySelector(".s-msg"), txt = t.value.trim(), parent = f.dataset.parent ? +f.dataset.parent : null;
  if (!txt) return; if (S_RULE.test(txt)) { m.textContent = sErr("house rules"); return; }
  f.querySelector("button").disabled = true;
  try { await sb("/rest/v1/posts", { method: "POST", body: { text: txt, parent_id: parent } }); t.value = ""; m.textContent = "Posted."; route(); }
  catch (err) { m.textContent = sErr(err.message); } finally { f.querySelector("button").disabled = false; }
});
document.addEventListener("click", async e => {
  const lk = e.target.closest("[data-like]"), dl = e.target.closest("[data-sdel]"), rp = e.target.closest("[data-srep]"), fo = e.target.closest("[data-sfollow]");
  if (lk) {
    if (!S_ME) { location.hash = "#/account"; return; }
    const id = +lk.dataset.like, on = lk.getAttribute("aria-pressed") === "true", n = (+(lk.textContent.match(/\d+/) || [0])[0]) + (on ? -1 : 1);
    try { if (on) await sb(`/rest/v1/likes?post_id=eq.${id}&user_id=eq.${S_ME.id}`, { method: "DELETE" }); else await sb("/rest/v1/likes", { method: "POST", body: { post_id: id } });
      lk.setAttribute("aria-pressed", !on); lk.textContent = `${on ? "Like" : "Liked"}${n ? ` ${n}` : ""}`; } catch (err) { /* keep */ }
  } else if (dl) {
    if (!confirm("Delete this post? This can't be undone.")) return;
    try { await sb(`/rest/v1/posts?id=eq.${+dl.dataset.sdel}`, { method: "DELETE" }); dl.closest(".f-post").remove(); } catch (err) { /* keep */ }
  } else if (rp) {
    const why = prompt("Why are you reporting this post? (spam, abuse, betting tips, other)"); if (why === null) return;
    try { await sb("/rest/v1/reports", { method: "POST", body: { post_id: +rp.dataset.srep, reason: why.slice(0, 200) } }); rp.textContent = "Reported"; rp.disabled = true; } catch (err) { rp.textContent = "Reported"; rp.disabled = true; }
  } else if (fo) {
    if (!S_ME) { location.hash = "#/account"; return; }
    const id = fo.dataset.sfollow, on = fo.getAttribute("aria-pressed") === "true";
    try { if (on) await sb(`/rest/v1/follows?follower=eq.${S_ME.id}&followee=eq.${id}`, { method: "DELETE" }); else await sb("/rest/v1/follows", { method: "POST", body: { followee: id } });
      fo.setAttribute("aria-pressed", !on); fo.textContent = on ? "Follow" : "Following"; } catch (err) { /* keep */ }
  }
});
async function postPage(id) {
  setTitle("Post"); await sMe();
  const [p] = await sPosts(`&id=eq.${+id}`), rs = p ? (await sb(`/rest/v1/posts?select=${S_SEL}&parent_id=eq.${+id}&order=created.asc&limit=200`).catch(() => [])) : [];
  await sCounts(rs);
  app.innerHTML = `<div class="wrap pt40 f-wrap"><p><a href="#/feed">Back to the feed</a></p>${p ? `<ol class="f-list s-main">${sPost(p)}</ol>${sComposer(p.id)}<ol class="f-list">${rs.map(sPost).join("")}</ol>` : nothing("This post is gone", "Its author deleted it, or it broke the house rules.", [["Community", "#/feed"], ["Stories", "#/news"]])}</div>`;
}
async function sUserBody(pr) { // header block shared by your profile and other people's
  const [fr, fg, ps] = await Promise.all([sb(`/rest/v1/follows?select=follower&followee=eq.${pr.id}&limit=5000`).catch(() => []), sb(`/rest/v1/follows?select=followee&follower=eq.${pr.id}&limit=5000`).catch(() => []), sPosts(`&user_id=eq.${pr.id}`)]);
  const joined = pr.created ? new Date(pr.created).toLocaleDateString("en-GB", { month: "long", year: "numeric" }) : "", own = S_ME && S_ME.id === pr.id, iF = S_ME && fr.some(f => f.follower === S_ME.id);
  const head = `<div class="px-ban" aria-hidden="true"></div><div class="px-top">${sAv(pr, "px-av")}${own ? `<button type="button" class="px-btn" id="px-edit">Edit profile</button>` : `<button type="button" class="px-btn" data-sfollow="${pr.id}" aria-pressed="${!!iF}">${iF ? "Following" : "Follow"}</button>`}</div>
<h1 class="px-h">${h(pr.name || pr.handle)}</h1><p class="px-sub">@${h(pr.handle)}</p>${pr.bio ? `<p class="px-bio">${sTxt(pr.bio)}</p>` : ""}<p class="px-sub">${joined ? `Joined ${h(joined)}` : ""}</p>
<p class="px-stats"><span><b>${fg.length}</b> Following</span><span><b>${fr.length}</b> Followers</span><span><b>${ps.length}</b> Posts</span></p>`;
  return { head, ps };
}
async function userPage(handle) {
  setTitle(`@${handle}`); await sMe();
  const pr = (await sb(`/rest/v1/profiles?select=id,handle,name,bio,avatar,created&handle=eq.${encodeURIComponent(handle)}`).catch(() => []))[0];
  if (!pr) { app.innerHTML = `<div class="wrap pt40 f-wrap">${nothing(`No one is called @${h(handle)}`, "Check the spelling, or the account was deleted.", [["Community", "#/feed"], ["Leaderboard", "#/leaders"]])}</div>`; return; }
  if (S_ME && S_ME.id === pr.id) { location.hash = "#/account"; return; }
  const { head, ps } = await sUserBody(pr);
  app.innerHTML = `<div class="wrap pt40 f-wrap ac px">${head}<div class="f-tabs" role="group" aria-label="Show"><button type="button" aria-pressed="true">Posts</button></div>${ps.length ? `<ol class="f-list">${ps.map(sPost).join("")}</ol>` : `<p class="empty">No posts yet.</p>`}</div>`;
}
async function sAvatarUpload(file) { // square 256 px JPEG, under the bucket's 300 KB
  const img = await createImageBitmap(file), c = document.createElement("canvas"), s = Math.min(img.width, img.height);
  c.width = c.height = 256; c.getContext("2d").drawImage(img, (img.width - s) / 2, (img.height - s) / 2, s, s, 0, 0, 256, 256);
  const blob = await new Promise(r => c.toBlob(r, "image/jpeg", 0.85)), a = await auToken();
  const r = await fetch(`${SB.url}/storage/v1/object/avatars/${a.uid}/avatar.jpg`, { method: "POST", headers: { apikey: SB.key, Authorization: `Bearer ${a.access}`, "Content-Type": "image/jpeg", "x-upsert": "true" }, body: blob });
  if (!r.ok) throw new Error("upload");
  return `${SB.url}/storage/v1/object/public/avatars/${a.uid}/avatar.jpg?v=${Date.now()}`;
}
async function profileView(pr, a, nSync) { // your own profile (#/account), signed in
  S_ME = null; await sMe(); pr = S_ME || pr;
  const [{ head, ps }, mine, sc, pl] = await Promise.all([sUserBody(pr), sb("/rest/v1/calls?select=game_id,market,side,made_at,hit,model_hit&order=made_at.desc&limit=300").catch(() => []), get("schedule.json"), get("players.json")]);
  const G = Object.fromEntries([...(sc.upcoming || []), ...(sc.results || [])].map(g => [g.id, g])), P = Object.fromEntries(pl.map(p => [p.id, p.name]));
  const done = mine.filter(c => c.hit !== null), hits = done.filter(c => c.hit).length, mh = done.filter(c => c.model_hit).length;
  const label = c => { const g = G[c.game_id]; if (c.market === "win") return g ? `${T(c.side === "home" ? g.home : g.away).short} to beat the ${T(c.side === "home" ? g.away : g.home).short}` : `Winner of game ${c.game_id}`;
    const [pid, st, ln] = c.market.split("|"); return `${P[pid] || "Player"} ${c.side} ${ln} ${ST_N[st] || st}`; };
  const call = c => `<li class="f-post">${sAv(pr)}<div class="f-body"><p class="f-meta"><b>${h(pr.name || pr.handle)}</b><span>called · <time datetime="${h(c.made_at)}">${fAgoC(c.made_at)}</time></span></p>
<p class="f-txt">${h(label(c))}</p><p class="px-res ${c.hit === null ? "" : c.hit ? "ok" : "no"}">${c.hit === null ? "Waiting for the final" : c.hit ? "Came true" : "Missed"}${c.model_hit === null ? "" : ` · our model ${c.model_hit ? "right" : "wrong"}`}</p></div></li>`;
  app.innerHTML = `<div class="wrap pt40 f-wrap ac px">${head}
<p class="px-stats"><span><b>${mine.length}</b> calls</span><span><b>${done.length ? Math.round(100 * hits / done.length) + "%" : "–"}</b> right</span><span><b>${done.length ? `${hits}–${mh}` : "–"}</b> you vs our model</span>${nSync != null ? `<span><b>${nSync}</b> players followed</span>` : ""}</p>
<p class="ac-links"><a href="#/calls">Make tonight's calls</a> <a href="#/leaders">Leaderboard</a></p>
<div class="f-tabs" role="group" aria-label="Show">${["posts", "calls", "scored", "alerts", "settings"].map((t, i) => `<button type="button" data-pt="${t}" aria-pressed="${!i}">${{ posts: "Posts", calls: "Calls", scored: "Scored", alerts: "Notifications", settings: "Settings" }[t]}</button>`).join("")}</div>
<div id="px-body"></div></div>`;
  const body = app.querySelector("#px-body"), show = async t => {
    app.querySelectorAll("[data-pt]").forEach(x => x.setAttribute("aria-pressed", x.dataset.pt === t));
    if (t === "posts") body.innerHTML = sComposer() + (ps.length ? `<ol class="f-list">${ps.map(sPost).join("")}</ol>` : `<p class="empty">No posts yet.</p>`);
    else if (t === "calls" || t === "scored") { const L = t === "scored" ? done : mine; body.innerHTML = L.length ? `<ol class="f-list">${L.map(call).join("")}</ol>` : `<p class="empty">${t === "scored" ? "Scored calls show here after the finals." : "No calls yet."} <a href="#/calls">Make tonight's calls</a></p>`; }
    else if (t === "alerts") {
      const ids = ps.map(p => p.id).join(","), [lk, rp, fl] = await Promise.all([ids ? sb(`/rest/v1/likes?select=post_id,created,profiles(handle,name,avatar)&post_id=in.(${ids})&order=created.desc&limit=50`).catch(() => []) : [], ids ? sb(`/rest/v1/posts?select=${S_SEL}&parent_id=in.(${ids})&order=created.desc&limit=50`).catch(() => []) : [], sb(`/rest/v1/follows?select=created,profiles!follows_follower_fkey(handle,name,avatar)&followee=eq.${pr.id}&order=created.desc&limit=50`).catch(() => [])]);
      const T_ = Object.fromEntries(ps.map(p => [p.id, p.text]));
      const ev = [...lk.map(l => ({ t: l.created, u: l.profiles, s: `liked your post: “${(T_[l.post_id] || "").slice(0, 80)}”`, href: `#/post/${l.post_id}` })), ...rp.map(r => ({ t: r.created, u: r.profiles, s: `replied: “${r.text.slice(0, 80)}”`, href: `#/post/${r.parent_id}` })), ...fl.map(f => ({ t: f.created, u: f.profiles, s: "followed you", href: `#/u/${f.profiles && f.profiles.handle}` }))].sort((x, y) => y.t.localeCompare(x.t));
      body.innerHTML = ev.length ? `<ol class="f-list">${ev.map(x => `<li class="f-post">${sAv(x.u)}<div class="f-body"><p class="f-txt"><a href="#/u/${h(x.u && x.u.handle)}"><b>${h(x.u && (x.u.name || x.u.handle))}</b></a> <a href="${h(x.href)}">${h(x.s)}</a></p><p class="f-meta"><span>${fAgoC(x.t)}</span></p></div></li>`).join("")}</ol>` : `<p class="empty">Likes, replies and new followers show here.</p>`;
    } else {
      body.innerHTML = `<div class="ac-row"><button type="button" id="ac-csv">Download my calls (CSV)</button><button type="button" id="ac-out">Sign out</button><button type="button" id="ac-del" class="ac-danger">Delete my account</button></div><p class="ac-msg" role="status"></p><p class="ac-small">${h(a.email)} · 18+ · no prizes, no money · <a href="#/about">privacy</a></p>`;
      app.querySelector("#ac-out").onclick = () => { auSet(null); S_ME = null; accountPage(); };
      app.querySelector("#ac-del").onclick = async () => {
        if (!confirm("Delete your account, handle, picture, posts and every call? This can't be undone.")) return;
        try { await fetch(`${SB.url}/storage/v1/object/avatars/${a.uid}/avatar.jpg`, { method: "DELETE", headers: { apikey: SB.key, Authorization: `Bearer ${(await auToken()).access}` } }).catch(() => null);
          await sb("/rest/v1/rpc/delete_me", { method: "POST", body: {} }); auSet(null); S_ME = null; accountPage(); } catch (err) { app.querySelector(".ac-msg").textContent = "That didn't work. Try again."; }
      };
      app.querySelector("#ac-csv").onclick = async () => {
        const rows = await sb("/rest/v1/calls?select=game_id,market,side,made_at,hit,model_hit&order=made_at");
        const csv = ["game_id,market,side,made_at,hit,model_hit", ...rows.map(r => [r.game_id, r.market, r.side, r.made_at, r.hit, r.model_hit].join(","))].join("\n");
        const u = URL.createObjectURL(new Blob([csv], { type: "text/csv" })), l = document.createElement("a"); l.href = u; l.download = "my-calls.csv"; l.click(); URL.revokeObjectURL(u);
      };
    }
  };
  app.querySelectorAll("[data-pt]").forEach(x => x.onclick = () => show(x.dataset.pt));
  app.querySelector("#px-edit").onclick = () => {
    body.innerHTML = `<form class="ac-f s-edit" id="px-f"><h2>Edit profile</h2><div class="s-pic">${sAv(pr, "px-av")}<label class="px-btn" for="px-img">Change picture</label><input id="px-img" type="file" accept="image/jpeg,image/png,image/webp" class="sr">${pr.avatar ? `<button type="button" class="px-btn" id="px-rm">Remove</button>` : ""}</div>
<label for="px-n">Name</label><input id="px-n" maxlength="40" value="${h(pr.name || "")}" autocomplete="name">
<label for="px-b">Bio</label><textarea id="px-b" maxlength="160" rows="3">${h(pr.bio || "")}</textarea>
<button type="submit">Save</button><p class="ac-msg" role="status"></p><p class="ac-small">Pictures: JPEG, PNG or WebP, cropped square. Your handle stays @${h(pr.handle)}.</p></form>`;
    app.querySelectorAll("[data-pt]").forEach(x => x.setAttribute("aria-pressed", "false"));
    let av = pr.avatar || null; const msg = body.querySelector(".ac-msg");
    body.querySelector("#px-img").onchange = async e => { const f = e.target.files[0]; if (!f) return; msg.textContent = "Uploading…";
      try { av = await sAvatarUpload(f); body.querySelector(".s-pic .px-av").outerHTML = sAv({ avatar: av }, "px-av"); msg.textContent = "Picture ready. Press Save."; } catch (err) { msg.textContent = "That picture didn't upload. Try a smaller JPEG or PNG."; } };
    const rm = body.querySelector("#px-rm"); if (rm) rm.onclick = () => { av = null; body.querySelector(".s-pic .px-av").outerHTML = sAv({ handle: pr.handle }, "px-av"); };
    body.querySelector("#px-f").onsubmit = async e => {
      e.preventDefault(); const nm = body.querySelector("#px-n").value.trim(), bio = body.querySelector("#px-b").value.trim();
      if (S_RULE.test(nm + " " + bio)) { msg.textContent = "Name and bio follow the house rules too: no links, bookmakers or betting advice."; return; }
      try { await sb(`/rest/v1/profiles?id=eq.${pr.id}`, { method: "PATCH", body: { name: nm || null, bio: bio || null, avatar: av } }); S_ME = null; accountPage(); } catch (err) { msg.textContent = "That didn't save. Try again."; }
    };
  };
  show("posts");
}
