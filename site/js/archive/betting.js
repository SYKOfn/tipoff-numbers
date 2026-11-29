/* Archived betting-page front end (#/parlay, #/results, #/ladder, #/you now redirect home). Not loaded by index.html;
   needs the helpers left in tickets.js (legDesc, effP, LS, PAR ...) if ever restored. */
"use strict";

function ticketValue(legs, p) {
  p = p * legs.reduce((a, l) => a * effP(l) / l.p, 1);
  const odds = legs.map(l => oddsOf(l.id));
  if (odds.some(o => !o)) return `<b>–</b>your combined odds: type Winamax odds for all ${legs.length} legs`;
  const prod = odds.reduce((a, b) => a * b, 1), ev = p * prod - 1;
  return `<b class="${ev >= 0 ? "up" : "down"}">${fx(prod, 2)}</b>your combined odds · chance ${pct(p)} · ${ev >= 0 ? "worth it" : "not worth it"}: ${sgn(ev * 100, 0)}% value`;
}

function ticket(pr, main, idx) {
  return `<div class="ticket ${main ? "main" : ""}"><div class="ticket-head"><div><h3>${h(pr.name)}${pr.result ? ` <span class="cat ${pr.result === "hit" ? "Hot" : "Cold"}">${pr.result}</span>` : ""}</h3><p>${h(pr.why || "")}</p>${pr.story ? `<p class="story"><b>Why this ticket:</b> ${h(pr.story)}</p>` : ""}</div>
    <span><button class="copybtn" data-copy="${h(ticketText(pr))}">Copy ticket</button> <button class="copybtn" data-record="${idx}">Record as my bet</button></span></div>
    <div class="tk-dots">${dots(tkP(pr))}</div>${TICKET_PRICES ? tkBox(pr, idx) : ""}
    <ul class="legs">${pr.legs.map(legRow).join("")}</ul>
    <p class="techsw"><button type="button" class="linkbtn" data-tech>Show the numbers behind it</button></p>
    <div class="ticket-foot"><div><b>${pct(pr.p)}</b>chance all ${pr.n_legs} land</div><div><b>${fx(pr.fair, 2)}</b>fair combined odds</div>
      ${TICKET_PRICES ? `<div class="go"><b>${fx(pr.min_odds, 2)}+</b>worth placing at these combined odds or better</div>` : ""}
      <div><b>${pr.lift >= 1 ? "+" : ""}${Math.round((pr.lift - 1) * 100)}%</b>correlation lift</div>
      ${pr.games < pr.n_legs && Math.abs(pr.lift - 1) >= 0.03 ? `<p class="lift-note">${pr.lift > 1 ? "In the game simulations these legs land together more often than chance would say" : "In the game simulations these legs tend to pull against each other, so landing all of them is a little less likely than the single chances suggest"}.</p>` : ""}
      ${TICKET_PRICES ? `<div class="you" data-tv="${idx}">${ticketValue(pr.legs, pr.p)}</div>` : ""}</div></div>`;
}

/* my bets (kept in this browser) */

function betClv(leg) {
  const c = PAR && PAR.leg_close && PAR.leg_close[leg.id];
  if (!c) return null;
  if (leg.odds && c.pin_fair) return { txt: `${sgn((leg.odds * c.pin_fair - 1) * 100, 1)}% vs Pinnacle's closing fair odds ${fx(1 / c.pin_fair, 2)}`, v: leg.odds * c.pin_fair - 1 };
  if (leg.odds && c.price) return { txt: `${sgn((leg.odds / c.price - 1) * 100, 1)}% vs close ${fx(c.price, 2)}`, v: leg.odds / c.price - 1 };
  if (c.line != null && leg.line != null) {
    const d = leg.kind === "spread" ? leg.line - c.line : leg.side === "under" ? leg.line - c.line : c.line - leg.line;
    return { txt: `${sgn(d)} pts vs close ${fx(c.line)}`, v: d };
  }
  return null;
}
function myBets() {
  const bets = LS.get(BETS_KEY, []);
  if (!bets.length) return `<p class="sub">No bets recorded in this browser yet. Type the Winamax odds on a ticket and press "Record as my bet".</p>`;
  const res = (PAR && PAR.leg_results) || {};
  let clvN = 0, clvBeat = 0;
  const rows = bets.map((b, bi) => {
    const lr = b.legs.map(l => res[l.id]);
    const status = lr.some(r => r === "miss") ? "lost" : lr.every(r => r === "hit" || r === "void") && lr.length ? "won" : "open";
    const legs = b.legs.map(l => { const c = betClv(l); if (c) { clvN++; if (c.v > 0) clvBeat++; } return `<span class="${res[l.id] === "hit" ? "up" : res[l.id] === "miss" ? "down" : ""}">${res[l.id] === "hit" ? "✓" : res[l.id] === "miss" ? "✗" : "·"}</span> ${h(l.desc)}${l.odds ? ` @ ${fx(l.odds, 2)}` : ""}${c ? ` <span class="sub">(CLV ${h(c.txt)})</span>` : ""}`; }).join("<br>");
    const ev = b.odds ? b.p * b.odds - 1 : null;
    return `<tr><td class="small">${day(b.at.slice(0, 10))}</td><td>${h(b.name)}</td><td class="small">${legs}</td><td class="n">${b.odds ? fx(b.odds, 2) : "–"}</td><td class="n">${pct(b.p)}</td><td class="n ${ev == null ? "" : ev >= 0 ? "up" : "down"}">${ev == null ? "–" : sgn(ev * 100, 0) + "%"}</td><td class="n">${b.stake ?? "–"}</td><td class="${status === "won" ? "up" : status === "lost" ? "down" : "sub"}">${status}</td><td><button class="copybtn" data-del="${bi}">✕</button></td></tr>`;
  }).join("");
  return `${clvN ? `<p class="verdict"><b>Your closing-line value:</b> you beat the closing price on ${clvBeat} of ${clvN} legs (${pct(clvBeat / clvN)}). For winners the yardstick is Pinnacle's closing price with its margin removed: beating it on more than half of 200+ bets is the earliest reliable sign of a real edge.</p>` : ""}
    <div class="tscroll"><table><tr><th>Day</th><th>Ticket</th><th>Legs</th><th class="n">Odds</th><th class="n">Chance</th><th class="n">Value</th><th class="n">Stake</th><th>Status</th><th></th></tr>${rows}</table></div>`;
}


/* ---------------------------------------------------------------- your bets (kept on this phone only) */
async function yourBets() {
  const par = await get("parlay.json").catch(() => ({}));
  PAR = par;
  setTitle("Your bets");
  const res = par.leg_results || {};
  const bets = LS.get(BETS_KEY, []).map(b => {
    const lr = b.legs.map(l => res[l.id]);
    const status = lr.some(r => r === "miss") ? "lost" : lr.length && lr.every(r => r === "hit" || r === "void") ? "won" : "open";
    return { ...b, lr, status };
  });
  const done = bets.filter(b => b.status !== "open").reverse();  // oldest first
  const won = done.filter(b => b.status === "won").length, exp = done.reduce((a, b) => a + (b.p || 0), 0);
  const priced = done.filter(b => b.odds);
  const avgVal = priced.length ? priced.reduce((a, b) => a + (b.p * b.odds - 1), 0) / priced.length : null;
  const staked = done.filter(b => b.stake && b.odds);
  const net = staked.reduce((a, b) => a + (b.status === "won" ? b.stake * (b.odds - 1) : -b.stake), 0);
  // landed against expected, bet by bet
  let cw = 0, ce = 0;
  const pts = done.map(b => { cw += b.status === "won" ? 1 : 0; ce += b.p || 0; return [cw, ce]; });
  const W = 320, Hh = 110, mx = Math.max(1, ...pts.map(x => Math.max(x[0], x[1])));
  const path = k => pts.map((x, i) => `${i ? "L" : "M"}${(pts.length < 2 ? 0 : i / (pts.length - 1)) * W},${Hh - (x[k] / mx) * Hh}`).join(" ");
  const chart = pts.length >= 2 ? `<svg class="yb-chart" viewBox="-4 -4 ${W + 8} ${Hh + 8}" role="img" aria-label="Tickets landed against expected">
      <path d="${path(1)}" fill="none" stroke="#5B5F70" stroke-width="2" stroke-dasharray="4 4"/><path d="${path(0)}" fill="none" stroke="#3DF0A5" stroke-width="2.5"/></svg>
      <p class="sub small"><span style="color:#3DF0A5">━</span> tickets landed &nbsp; <span style="color:#8b8f9c">┅</span> what the chances said</p>` : "";
  const card = (b, i) => `<article class="yb-item ${b.status}"><div class="yb-top"><span class="sub small">${day(b.at.slice(0, 10))}</span>
      <span class="chip ${b.status === "won" ? "ok" : b.status === "lost" ? "warn" : ""}">${b.status === "won" ? "Landed" : b.status === "lost" ? "Missed" : "Open"}</span></div>
    <h3>${h(b.name)}</h3>
    <ul>${b.legs.map((l, j) => `<li><span class="${b.lr[j] === "hit" ? "up" : b.lr[j] === "miss" ? "down" : "sub"}">${b.lr[j] === "hit" ? "✓" : b.lr[j] === "miss" ? "✗" : "·"}</span> ${h(l.desc)}</li>`).join("")}</ul>
    <p class="sub small">${pct(b.p)} chance${b.odds ? ` · your odds ${fx(b.odds, 2)} (fair ${fx(1 / b.p, 2)}: ${sgn((b.p * b.odds - 1) * 100, 0)}% ${b.p * b.odds >= 1 ? "in your favour" : "against you"})` : ""}${b.stake ? ` · stake ${fx(b.stake, 2)}` : ""}</p>
    <button type="button" class="linkbtn" data-ydel="${i}">Remove</button></article>`;
  app.innerHTML = `<div class="wrap tn"><section class="tn-hero" style="padding-bottom:18px"><div class="lead"><p class="eyebrow">Kept on this phone only</p><h1>Track record</h1>
      <nav class="daytabs seg" aria-label="Whose record"><a href="#/accuracy" aria-current="false">The model</a><a href="#/you" aria-current="page">Your bets</a></nav></div></section>
    ${bets.length ? `<section class="rec-tiles">
      <div class="tile big"><p class="k">Tickets landed</p><p class="v num">${won}/${done.length}</p><p class="s">the chances said about ${fx(exp, 1)}</p></div>
      <div class="tile"><p class="k">Your odds vs fair</p><p class="v num ${avgVal == null ? "" : avgVal >= 0 ? "up" : "down"}">${avgVal == null ? "–" : sgn(avgVal * 100, 0) + "%"}</p><p class="s">the real measure of skill: getting more than the fair price</p></div>
      ${staked.length ? `<div class="tile"><p class="k">Net, recorded stakes</p><p class="v num ${net >= 0 ? "up" : "down"}">${sgn(net, 2)}</p><p class="s">${staked.length} settled bets with a stake</p></div>` : ""}
      <div class="tile"><p class="k">Open</p><p class="v num">${bets.length - done.length}</p><p class="s">waiting for results</p></div></section>
      ${chart ? `<section class="tn-sec"><div class="panel">${chart}</div></section>` : ""}
      ${done.length && done.length < 30 ? `<p class="note small">${done.length} settled ticket${done.length === 1 ? "" : "s"} is far too few to judge anything: a few weeks of results start to mean something.</p>` : ""}
      <section class="tn-sec yb">${bets.map(card).join("")}</section>
      <p class="sub small yb-backup"><button type="button" class="linkbtn" id="ybexp">Download a backup</button> · <label class="linkbtn">Restore a backup<input type="file" accept="application/json" id="ybimp" hidden></label>
        <br>Your bets live in this browser only: download a backup now and then, and restore it on a new phone or after clearing the browser.</p>`
    : `<section class="tn-sec"><div class="panel"><h3>No bets recorded yet</h3><p class="sub small"><label class="linkbtn">Restore a backup<input type="file" accept="application/json" id="ybimp" hidden></label></p><p class="sub">On a ticket, type the combined odds Winamax gives you and press "Record as my bet". Your tickets, their results and the odds you got against the fair price appear here. Nothing leaves this phone.</p><p><a class="pill-btn" href="#/parlay">Tonight's tickets</a></p></div></section>`}</div>`;
  const imp = document.getElementById("ybimp");
  if (imp) imp.onchange = async () => {
    try {
      const got = JSON.parse(await imp.files[0].text());
      if (!Array.isArray(got)) throw new Error("not a bets file");
      const have = LS.get(BETS_KEY, []), seen = new Set(have.map(b => b.at + b.name));
      LS.set(BETS_KEY, [...have, ...got.filter(b => b && b.at && b.legs && !seen.has(b.at + b.name))].sort((a, b) => b.at.localeCompare(a.at)));
      yourBets();
    } catch (err) { alert("That file is not a Tip-Off bets backup."); }
  };
  app.onclick = e => {
    const d = e.target.closest("[data-ydel]");
    if (d) { const all = LS.get(BETS_KEY, []); all.splice(+d.dataset.ydel, 1); LS.set(BETS_KEY, all); yourBets(); }
    if (e.target.id === "ybexp") {
      const blob = new Blob([JSON.stringify(LS.get(BETS_KEY, []), null, 1)], { type: "application/json" });
      const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = `tipoff-my-bets-${new Date().toISOString().slice(0, 10)}.json`; a.click();
    }
  };
}

function custom() {
  const t = PAR && PAR.today;
  if (!t) return "";
  const legs = slipLegs();
  if (!legs.length) return `<p class="sub">Tick legs in the table below, or tap + on any leg anywhere on the site, to build your own ticket; same-game correlation is taken into account.</p>`;
  const p = jointOf(legs);
  return `<ul class="legs">${legs.map(legRow).join("")}</ul><div class="ticket-foot"><div><b>${pct(p)}</b>chance all ${legs.length} land</div><div><b>${fx(1 / p, 2)}</b>fair combined odds</div>${TICKET_PRICES ? `<div class="go"><b>${fx(1.05 / p, 2)}+</b>worth placing at</div><div class="you" data-tv="custom">${ticketValue(legs, p)}</div>` : ""}<div><button class="copybtn" data-record="custom">Record as my bet</button></div></div>`;
}

function refreshValues() {
  const t = PAR && PAR.today;
  if (!t) return;
  (t.parlays || []).forEach((pr, i) => { const el = app.querySelector(`[data-tv="${i}"]`); if (el) el.innerHTML = ticketValue(pr.legs, pr.p); });
  const cel = document.getElementById("custom");
  if (cel) cel.innerHTML = custom();
}

async function parlayPage() {
  const d = await get("parlay.json");
  PAR = d;
  setTitle("Daily parlay");
  const t = d.today;
  const rec = d.record || {};
  const clv = d.clv || {};
  const selR = rec._selection;
  const selHtml = selR && selR.ticket_legs.n ? `<p class="sub small" style="margin-top:12px">Legs that went into tickets: <b>${selR.ticket_legs.hits}/${selR.ticket_legs.n}</b> landed (expected ${fx(selR.ticket_legs.expected, 1)}) · every other leg the model rated: <b>${selR.other_legs.hits}/${selR.other_legs.n}</b> (expected ${fx(selR.other_legs.expected, 1)}). If ticket legs keep falling short while the rest do not, the way tickets are chosen is biased.${selR.ticket_by_source ? " By source: " + [["team", "team legs"], ["prop_priced", "player legs with a real price"], ["prop_estimated", "player legs with an estimated price"]].filter(([k]) => (selR.ticket_by_source[k] || {}).n).map(([k, lab]) => `${lab} <b>${selR.ticket_by_source[k].hits}/${selR.ticket_by_source[k].n}</b> (expected ${fx(selR.ticket_by_source[k].expected, 1)})`).join(" · ") + "." : ""}</p>` : "";
  const recHtml = Object.keys(rec).filter(k => !k.startsWith("_")).length ? `<div class="grid">${Object.entries(rec).filter(([k]) => !k.startsWith("_")).map(([k, r]) => `<div class="panel"><h3>${h(k)}</h3><div class="adv"><div><b>${r.hits}/${r.n}</b>tickets landed<br>expected ${fx(r.expected, 1)}</div><div><b>${r.leg_hits}/${r.legs}</b>legs landed<br>expected ${fx(r.leg_expected, 1)}</div>${r.profit_est != null ? `<div><b>${sgn(r.profit_est, 1)}</b>units at the estimated Winamax payout<br>${sgn(r.profit_fair, 1)} at fair odds · 1 unit a ticket</div>` : ""}</div>${r.by_kind ? `<p class="small">${Object.entries(r.by_kind).map(([k, b]) => `${h(KIND[k] || k)}: ${b.hits}/${b.legs} (expected ${fx(b.expected, 1)})`).join(" · ")}</p>` : ""}</div>`).join("")}</div>`
    : `<p class="note">No slate has been scored yet. Each day's tickets are frozen at the first tip-off and scored after the last game; nothing is ever changed afterwards.</p>`;
  const clvBox = (title, c, unit) => `<div class="panel"><h3>${title}</h3>${c && c.moved ? `<div class="adv"><div><b>${c.beat}/${c.moved}</b>moved our way<br>${pct(c.beat / c.moved)}</div>${c.avg_p != null ? `<div><b>${sgn(c.avg_p * 100, 2)}</b>avg chance points</div>` : ""}${c.avg_pts != null ? `<div><b>${sgn(c.avg_pts, 2)}</b>avg line points</div>` : ""}</div>` : `<p class="sub small">${unit}</p>`}</div>`;
  const mc = clv.model || {};
  const oa = d.odds_api || {};
  const oddsNote = oa.enabled ? `Prices from ${h(String(oa.books || "").split(",").map(b => ({ winamax_fr: "Winamax", pinnacle: "Pinnacle" }[b.trim()] || b.trim())).join(" and "))}, refreshed with every update.` : `Real Winamax prices are off: add a free The Odds API key as the GitHub secret ODDS_API_KEY to switch them on. Until then market prices come from ESPN's US feed.`;
  const hist = (d.history || []).length ? `<div class="tscroll"><table><tr><th>Day</th><th>Ticket</th><th class="n">Chance</th><th class="n">Fair odds</th><th>Legs</th><th>Result</th></tr>${d.history.flatMap(hd => hd.parlays.map(pr => `<tr><td>${day(hd.day)}</td><td>${h(pr.name)}</td><td class="n">${pct(pr.p)}</td><td class="n">${fx(pr.fair, 2)}</td><td class="small">${pr.legs.map(l => `<span class="${l.result === "hit" ? "up" : l.result === "miss" ? "down" : "sub"}">${l.result === "hit" ? "✓" : l.result === "miss" ? "✗" : "–"}</span> ${h(l.kind === "ml" ? T(l.team).short + " win" : l.desc)}`).join(" · ")}</td><td class="${pr.result === "hit" ? "up" : pr.result === "miss" ? "down" : "sub"}">${pr.result}</td></tr>`)).join("")}</table></div>` : "";
  const cal = d.calibration || {};
  const calHtml = `<div class="tscroll"><table><tr><th>Stat</th><th class="n">Shrink</th><th class="n">Lines tested</th><th>When we said… it happened</th></tr>${Object.entries(cal).map(([k, c]) => `<tr><td>${h({ pts: "Points", reb: "Rebounds", ast: "Assists", tpm: "Threes", pra: "Pts+Reb+Ast" }[k] || k)}</td><td class="n">${fx(c.t, 2)}</td><td class="n">${(c.n || 0).toLocaleString("en-GB")}</td><td class="small">${(c.bins || []).map(b => `${pct(b.p)} → ${pct(b.hit)}`).join(" · ") || "not enough history yet"}</td></tr>`).join("")}</table></div>`;
  const picked = t ? LS.get("tipoff.pick." + t.day, []) : [];
  const board = t && t.board ? `<div class="tscroll"><table class="ptable"><tr><th></th><th>Leg</th><th>Game</th><th class="n">Chance</th><th class="n">Fair</th>${TICKET_PRICES ? `<th class="n">Take at</th><th>Winamax line · odds</th>` : ""}<th>Mind</th></tr>${t.board.map(l => `<tr><td><input type="checkbox" class="pick" data-leg="${l.id}" ${picked.includes(l.id) ? "checked" : ""} aria-label="Add to my ticket"></td><td><span class="kind ${l.kind}">${KIND[l.kind]}</span><span data-d="${l.id}">${h(legDesc(l))}</span></td><td class="small"><a href="#/game/${h(l.game)}">${h(l.matchup)}</a></td><td class="n hl" data-p="${l.id}">${pct(effP(l))}</td><td class="n" data-f="${l.id}">${fx(1 / effP(l), 2)}</td>${TICKET_PRICES ? `<td class="n">${fx(l.min_odds, 2)}</td><td>${oddsCell(l)}</td>` : ""}<td><span class="mflag ${l.mind_flag}">${l.mind_flag}</span></td></tr>`).join("")}</table></div>` : "";
  const vr = d.value_record;
  const boosts = t ? LS.get("tipoff.boost." + t.day, {}) : {};
  const vEdge = (v, odds) => (v.fair_p == null || !odds) ? null : odds * v.fair_p - 1;
  const valueHtml = t && t.value && t.value.length ? `<div class="tscroll"><table class="ptable"><tr><th>Winner</th><th>Game</th><th class="n">Winamax</th><th class="n">Pinnacle fair odds</th><th class="n">Edge</th><th class="n">Our model</th><th>Boosted odds?</th></tr>${t.value.map(v => {
      const key = v.game + v.side, bo = boosts[key], e = vEdge(v, bo || v.price);
      return `<tr class="${v.value ? "hot" : ""}"><td><b>${h(T(v.team).short)}</b>${v.value ? ` <span class="pill strong">value</span>` : ""}</td><td class="small">${h(T(v.team).abbr)} vs ${h(T(v.opp).abbr)}</td><td class="n">${fx(v.price, 2)}</td><td class="n">${v.fair_odds ? fx(v.fair_odds, 2) : "–"}</td><td class="n ${e == null ? "" : e > 0 ? "up" : "down"}" data-vedge="${key}">${e == null ? "–" : sgn(e * 100, 1) + "%"}</td><td class="n">${v.model_p == null ? "–" : pct(v.model_p)}${v.agree === false ? ` <span class="sub small">disagrees</span>` : ""}</td><td><input class="boostin oddsin" data-vid="${key}" data-fair="${v.fair_p ?? ""}" type="number" step="0.01" min="1.01" placeholder="${fx(v.price, 2)}" value="${bo || ""}" aria-label="Boosted Winamax odds"></td></tr>`; }).join("")}</table></div>` : `<p class="sub">No Winamax and Pinnacle prices for this slate yet (they appear with the odds key, refreshed before tip-off).</p>`;
  const valueRec = vr && vr.n ? `<p class="verdict"><b>Track record of the value board:</b> ${vr.won}/${vr.n} won (Pinnacle's fair prices expected ${fx(vr.expected_won, 1)}), ${sgn(vr.profit, 2)} units at Winamax's prices for 1 unit each; ${vr.clv_beat}/${vr.clv_n} beat Pinnacle's closing price (average ${sgn((vr.clv_avg || 0) * 100, 1)}%).</p>` : "";
  const singles = t && t.singles && t.singles.length ? `<div class="ticket"><ul class="legs">${t.singles.map(legRow).join("")}</ul></div>` : t && t.locked === false ? `<p class="sub">Tonight's singles are chosen at ${tip(t.lock_at)}, with the tickets.</p>` : `<p class="sub">No single is worth taking today.</p>`;
  const lockLine = !t ? "No games on the board right now." : t.locked && t.locked_at ? `${h(longDay(t.day))} · ${t.games} game${t.games === 1 ? "" : "s"} · locked at ${tip(t.locked_at)}, they will not change`
    : `${h(longDay(t.day))} · ${t.games} game${t.games === 1 ? "" : "s"} · chosen once at ${tip(t.lock_at)}, three hours before the first tip-off`;
  app.innerHTML = `<section class="hero court"><div class="wrap"><h1>Tonight's tickets</h1>
    <p class="lede" style="margin-top:10px">${lockLine}</p></div></section>
  <div class="wrap">${demoBanner()}
    <nav class="segs" aria-label="Tickets page sections">${[["tickets", "Game tickets", "Tickets"], ["singles", "Singles", "Singles"], ["value", "Value", "Value"], ["build", "Build your own", "Build"], ["record", "Record & method", "Method"]].map(([k, v, sh]) => `<button type="button" data-seg="${k}" aria-label="${v}"><span class="seg-l">${v}</span><span class="seg-s" aria-hidden="true">${sh}</span></button>`).join("")}</nav>
    <p class="note small" data-pane="tickets">Tickets are chosen and shown by chance of landing only: every leg is the most likely to land, and fair odds are simply 1 ÷ chance. Statistical estimates, not advice; 18+.</p>
    <section class="section" data-pane="tickets"><h2>One ticket per game <span class="sub">the main picks: each game's three legs most likely to land together</span></h2>
      <p class="sub small">Each game is simulated 20,000 times, so legs that win and lose together are counted together. Bookmakers pay well below fair odds on combined bets, so a ticket is a prediction, not a profitable bet.</p>
      ${t && t.game_tickets && t.game_tickets.length ? `<div class="slips">${t.game_tickets.map(gameTicket).join("")}</div>` : t && t.locked === false ? `<p class="sub">Chosen at ${tip(t.lock_at)}, with the singles.</p>` : `<p class="sub">No game ticket today.</p>`}</section>
    <section class="section" data-pane="singles"><h2>Tonight's singles <span class="sub">each bet on its own, Winamax's margin paid once</span></h2>
      <p class="sub small">The night's best values among winners, handicaps, totals and player legs: our chance times the odds Winamax is expected to pay (its real odds for winners; for the rest, its usual discount, about 0.87 to 0.93 of the fair odds). Only positive values are listed. Bet one only if Winamax shows at least the "take ≥" odds.</p>${singles}</section>

    <details class="section" data-pane="build"><summary><h2 style="display:inline">Parlays <span class="sub">set aside: a combiné pays about half its fair winnings, so it loses more on average</span></h2></summary>
    ${t && t.locked === false ? `<section class="section"><div class="panel"><h3>Today's tickets are chosen at ${tip(t.lock_at)}</h3><p class="sub">Three hours before the first tip-off, once the main injury reports are in, the full model picks the day's tickets once. From then on they never change: no reshuffling on reload. If a player in a locked ticket is ruled out later, his leg is flagged (Winamax voids a leg whose player does not play).</p></div></section>`
      : t && t.parlays && t.parlays.length ? `${t.parlays.map((pr, i) => ticket(pr, i === 0, i)).join("")}` : `<p class="empty">No ticket today: not enough legs pass the filters. That is an answer too.</p>`}
    </details>
    <section class="section" data-pane="build"><h2>Build your own ticket</h2><div class="panel"><div id="custom">${custom()}</div><p class="sub small" style="margin-top:10px">Optional stake to record with your bets (for your own log; the site never suggests stakes): <input id="stake" type="number" min="0" step="0.5" class="oddsin" style="width:90px"></p></div></section>
    <section class="section" data-pane="record"><h2>My bets <span class="sub">kept in this browser only</span></h2><div id="mybets">${myBets()}</div>
      <p style="margin-top:10px"><button class="copybtn" id="exp">Export my bets</button> <label class="copybtn" style="display:inline-block">Import<input id="imp" type="file" accept="application/json" hidden></label></p></section>
    <section class="section" data-pane="value"><h2>Winamax vs Pinnacle <span class="sub">winners where Winamax pays more than the sharpest price</span></h2>
      <p class="sub small">Pinnacle's odds with its margin removed are the best available estimate of the true chance. When Winamax pays more than that, the bet profits in the long run whatever any model says. "Value" = an edge of 2% or more and our model not rating the side clearly lower. Got a boost (<i>cote boostée</i>)? Type the boosted odds: the edge recalculates against Pinnacle's fair price.</p>
      ${valueHtml}${valueRec}</section>
    <section class="section" data-pane="record"><h2>Closing-line value <span class="sub">did the market move our way after we published?</span></h2>
      <div class="grid">${clvBox("Ticket legs", clv.tickets, "Measured from the first frozen slate on.")}${clvBox("Every published leg", clv.all_legs, "Measured from the first frozen slate on.")}
      <div class="panel"><h3>Model vs market</h3>${mc.n ? `<div class="adv"><div><b>${mc.with}/${mc.n}</b>games where the closing price moved towards the model<br>${pct(mc.with / mc.n)}</div><div><b>${sgn((mc.avg_move_our_way || 0) * 100, 2)}</b>avg chance points our way</div></div>` : `<p class="sub small">Every game where the model disagreed with the opening price: did the closing price move towards the model? Fills in as games are played.</p>`}</div></div></section>
    <section class="section" data-pane="record"><h2 class="mind">The bettor's mind <span class="sub">what research on bettors says goes wrong</span></h2><div class="grid2"><div class="panel mind"><ul class="checklist">
      <li><b>Decide the stake before you look at the payout.</b> Prospect theory: people overweight small chances of big wins, which is exactly what long tickets sell.</li>
      <li><b>Don't add a leg to make the odds look better.</b> Every extra leg adds margin; if a leg wasn't worth taking alone, it isn't worth taking in a ticket.</li>
      <li><b>No chasing.</b> After a loss, bettors take riskier bets to win it back; after a win, they feel skilled. Both change the bet, not the chances.</li>
      <li><b>Streaks are not memory.</b> A team or player being "due" is the gambler's fallacy; a hot hand is only real here if the measured effect says so.</li>
      <li><b>Distrust the story you like.</b> Confirmation bias makes the leg you want feel safer. The chance on this page doesn't know which team you support.</li>
      <li><b>Judge yourself on closing prices, not results.</b> A month of wins or losses is mostly luck; beating the closing price is skill.</li></ul></div>
      <div class="panel"><h3>How sure are the player chances?</h3><p class="sub small">Model chances are shrunk towards 50% by a factor fitted on past player-games (1.00 = no change needed), so "80%" should land about 80% of the time.</p>${calHtml}</div></div></section>
    <section class="section" data-pane="record"><h2>Track record</h2>${recHtml}${selHtml}${hist}</section>
    <section class="section" data-pane="build"><h2>All strong legs today <span class="sub">tick to build your own ticket</span></h2>${board}</section>
    <section class="section" data-pane="record"><details class="howto"><summary>How tickets are chosen</summary>
    <div class="principles">
      <div><span class="n">1</span><b>Every leg must stand alone</b>A leg goes in only if its chance beats its price. A parlay of bad bets is a worse bet, not a better one.</div>
      <div><span class="n">2</span><b>Fewer legs, less margin</b>The margin compounds with every leg: about 9% with two legs and around 24% with six at standard prices. The Value 2 is the main pick; the three long shots pay far more and land far less.</div>
      <div><span class="n">3</span><b>Beat the closing price</b>The quickest proof of an edge is getting better odds than the final price before tip-off, long before wins and losses can tell.</div>
      <div><span class="n">4</span><b>Psychology both ways</b>Team and player spots are inside the chances, and no leg is picked with a psychological spot working against it.</div>
    </div>
    ${t && t.book ? `<p class="verdict"><b>Every leg below is listed on ${t.book === "winamax_fr" ? "Winamax" : h(t.book)}</b>, at its own line and price (from the last refresh: prices move, so check the slip). ${t.not_on_book && t.not_on_book.length ? `Not on ${t.book === "winamax_fr" ? "Winamax" : h(t.book)} yet, so left out: ${t.not_on_book.map(x => h(x.split(" at ").map(a => T(a).short).join(" at "))).join(", ")}.` : ""}</p>` : ""}
    <p class="note small">${oddsNote}</p></details></section></div>`;
  showSeg(LS.get("tipoff.seg", "tickets"));
  app.oninput = e => {
    const bi = e.target.closest(".boostin[data-vid]");
    if (bi && t) {
      const all = LS.get("tipoff.boost." + t.day, {}), v = parseFloat(bi.value), fair = parseFloat(bi.dataset.fair);
      if (v > 1) all[bi.dataset.vid] = v; else delete all[bi.dataset.vid];
      LS.set("tipoff.boost." + t.day, all);
      const cell = app.querySelector(`[data-vedge="${bi.dataset.vid}"]`), row = t.value.find(x => x.game + x.side === bi.dataset.vid);
      const odds = v > 1 ? v : row.price, ed = isNaN(fair) ? null : odds * fair - 1;
      if (cell) { cell.textContent = ed == null ? "–" : sgn(ed * 100, 1) + "%"; cell.className = "n " + (ed == null ? "" : ed > 0 ? "up" : "down"); }
      return;
    }
    if (e.target.closest(".tkodds")) return;  // handled globally
    const inp = e.target.closest(".oddsin[data-leg], .linein[data-leg]");
    if (!inp) return;
    const id = inp.dataset.leg, v = parseFloat(inp.value);
    if (inp.classList.contains("linein")) LS.set(`tipoff.line.${id}`, isNaN(v) ? null : v);
    else LS.set(`tipoff.odds.${id}`, v > 1 ? v : null);
    const l = legIndex()[id];
    if (!l) return;
    const p = effP(l), vd = verdict(p, oddsOf(id));
    app.querySelectorAll(`[data-vd="${id}"]`).forEach(x => { x.className = `vd ${vd.cls}`; x.textContent = vd.txt; });
    app.querySelectorAll(`[data-p="${id}"]`).forEach(x => { x.textContent = pct(p); });
    app.querySelectorAll(`[data-f="${id}"]`).forEach(x => { x.textContent = fx(1 / p, 2); });
    app.querySelectorAll(`[data-m="${id}"]`).forEach(x => { x.textContent = `fair · take ≥ ${fx(1.05 / p, 2)}`; });
    app.querySelectorAll(`[data-d="${id}"]`).forEach(x => { x.textContent = legDesc(l); });
    app.querySelectorAll(`.${inp.classList.contains("linein") ? "linein" : "oddsin"}[data-leg="${id}"]`).forEach(x => { if (x !== inp) x.value = inp.value; });
    clearTimeout(app._t); app._t = setTimeout(refreshValues, 150);
  };
  app.onchange = e => {
    const cb = e.target.closest(".pick");
    if (cb && t) {
      const k = "tipoff.pick." + t.day;
      let p = LS.get(k, []);
      p = cb.checked ? [...new Set([...p, cb.dataset.leg])] : p.filter(x => x !== cb.dataset.leg);
      LS.set(k, p);
      document.getElementById("custom").innerHTML = custom();
      renderSlip();
      syncAddButtons();
    }
    if (e.target.id === "imp" && e.target.files[0]) {
      e.target.files[0].text().then(txt => { try { const inc = JSON.parse(txt); const cur = LS.get(BETS_KEY, []); const seen = new Set(cur.map(b => b.at)); LS.set(BETS_KEY, cur.concat(inc.filter(b => !seen.has(b.at)))); document.getElementById("mybets").innerHTML = myBets(); } catch (err) { /* bad file */ } });
    }
  };
  app.onclick = e => {
    const r = e.target.closest("[data-record]");
    if (r && t) {
      const k = r.dataset.record;
      if (k === "custom") { const legs = slipLegs(); if (legs.length) recordBet("My ticket", legs, jointOf(legs)); }
      else { const pr = tkOf(t, k); if (!pr) return; recordBet(pr.name, pr.legs, tkP(pr), LS.get(tkKey(pr), null)); }
      document.getElementById("mybets").innerHTML = myBets();
      r.textContent = "Recorded";
    }
    const del = e.target.closest("[data-del]");
    if (del) { const b = LS.get(BETS_KEY, []); b.splice(+del.dataset.del, 1); LS.set(BETS_KEY, b); document.getElementById("mybets").innerHTML = myBets(); }
    if (e.target.id === "exp") {
      const blob = new Blob([JSON.stringify(LS.get(BETS_KEY, []), null, 1)], { type: "application/json" });
      const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = `tipoff-my-bets-${new Date().toISOString().slice(0, 10)}.json`; a.click();
    }
  };
}

/* ---------------------------------------------------------------- the public record: every ticket ever issued */

function replayPanel(r) {
  if (!r || !r.seasons) return "";
  const S = r.seasons, sum = k => S.reduce((a, x) => a + x[k], 0);
  const n = sum("tickets"), land = sum("landed"), exp = sum("expected"), fair = sum("fair"), wmx = sum("winamax");
  return `<section class="section rp"><h2>Before going live: two past seasons replayed</h2>
    <p class="sub">${h(r.note)}</p>
    <div class="rp-grid">
      <div class="tile"><p class="k">Tickets landed</p><p class="v num">${land.toLocaleString("en-GB")} of ${n.toLocaleString("en-GB")}</p><p class="sub small">the chances said ${fx(exp, 0)} (${pct(exp / n)}): ${land >= exp ? "a little more landed than stated" : "a little fewer landed than stated"}</p></div>
      <div class="tile"><p class="k">Legs landed</p><p class="v num">${pct(sum("legs_landed") / sum("legs"))}</p><p class="sub small">${sum("legs_landed").toLocaleString("en-GB")} of ${sum("legs").toLocaleString("en-GB")}; stated ${pct(sum("legs_expected") / sum("legs"))}</p></div>
      <div class="tile"><p class="k">At fair odds</p><p class="v num up">${sgn(fair, 1)}</p><p class="sub small">units over ${n.toLocaleString("en-GB")} tickets (${sgn(fair / n * 100, 1)}% a ticket)</p></div>
      <div class="tile"><p class="k">At Winamax's estimated payout</p><p class="v num down">${sgn(wmx, 1)}</p><p class="sub small">units (${sgn(wmx / n * 100, 0)}% a ticket)</p></div>
    </div>
    <p class="verdict"><b>What this means.</b> The chances are honest and the tickets land a little more often than stated, so at fair odds they would make a small profit. But combined bets are where bookmakers take the most: if Winamax pays about half the fair winnings, as assumed here, the same tickets lose about a third of every stake. That payout is an estimate. The odds you record on your tickets (<a href="#/you">Your bets</a>) are what settles it: place a ticket only when Winamax's odds reach the "Place at" figure.</p>
    <div class="tscroll"><table class="rp-t"><tr><th>Season</th><th class="n">Tickets</th><th class="n">Landed</th><th class="n">Stated</th><th class="n">Fair odds</th><th class="n">Winamax est.</th></tr>
      ${S.map(x => `<tr><td>${h(x.season)}</td><td class="n">${x.tickets}</td><td class="n">${x.landed}</td><td class="n">${fx(x.expected, 1)}</td><td class="n up">${sgn(x.fair, 1)}</td><td class="n down">${sgn(x.winamax, 1)}</td></tr>`).join("")}</table></div>
  </section>`;
}
async function results() {
  const [par, rp] = await Promise.all([get("parlay.json"), get("replay.json").catch(() => null)]);
  PAR = par;
  setTitle("Results");
  const hist = par.history || [], tl = tallyHist(hist), g = tl.game, s1 = tl.single;
  const badge = r => r === "hit" ? `<span class="rs-b up">Landed</span>` : r === "miss" ? `<span class="rs-b down">Missed</span>` : `<span class="rs-b">Pending</span>`;
  const legMark = r => r === "hit" ? `<b class="up">✓</b>` : r === "miss" ? `<b class="down">✗</b>` : r === "void" ? `<b class="sub">void</b>` : `<b class="sub">·</b>`;
  const days = hist.filter(d => (d.game_tickets || []).length || (d.singles || []).length).map(d => {
    const gts = d.game_tickets || [], sg = d.singles || [], landed = gts.filter(t => t.result === "hit").length, done = gts.filter(t => t.result).length;
    return `<section class="rs-day"><header><h2>${h(longDay(d.day))}</h2><p class="sub">${gts.length ? `${done ? `${landed} of ${done} game tickets landed` : "game tickets pending"}` : ""}${sg.length ? ` · ${sg.filter(l => l.result === "hit").length} of ${sg.filter(l => l.result === "hit" || l.result === "miss").length} singles` : ""}</p></header>
      ${gts.length ? `<ul class="rs-list">${gts.map(t => `<li><details><summary><span class="rs-name">${h(String(t.name).split(" at ").length === 2 ? String(t.name).split(" at ").map(x => T(x).short).join(" at ") : t.name)}</span><span class="rs-p"><b>${pct(t.p)}</b><span>stated</span></span><span class="rs-p"><b>${fx(t.fair, 2)}</b><span>fair odds</span></span>${badge(t.result)}</summary>
        <ul class="rs-legs">${t.legs.map(l => `<li>${legMark(l.result)}<span>${h(l.desc)}</span><span class="sub">${pct(l.p)}</span></li>`).join("")}</ul></details></li>`).join("")}</ul>` : ""}
      ${sg.length ? `<details class="rs-singles"><summary>Singles (${sg.length})</summary><ul class="rs-legs">${sg.map(l => `<li>${legMark(l.result)}<span>${h(l.desc)}</span><span class="sub">${pct(l.p)}${l.wmx ? ` · ${fx(l.wmx, 2)}` : ""}</span></li>`).join("")}</ul></details>` : ""}
    </section>`;
  }).join("");
  app.innerHTML = `<section class="hero court"><div class="wrap"><h1>Every ticket, every result</h1>
    <p class="lede" style="margin-top:10px">Each night's tickets are frozen when they're chosen and scored after the last game. Nothing is removed or edited afterwards, wins or losses.</p></div></section>
  <div class="wrap">${demoBanner()}
    <div class="rs-sum">
      <div class="tile"><p class="k">Game tickets landed</p><p class="v num">${g.n ? `${g.hits} of ${g.n}` : "–"}</p><p class="sub small">${g.n ? `we said ${fx(g.exp, 1)} (${pct(g.exp / g.n)}), it was ${pct(g.hits / g.n)}` : "scored after tonight's games"}</p></div>
      <div class="tile"><p class="k">Ticket legs landed</p><p class="v num">${g.legs ? pct(g.leg_hits / g.legs) : "–"}</p><p class="sub small">${g.legs ? `${g.leg_hits} of ${g.legs}; we said ${pct(g.leg_exp / g.legs)}` : ""}</p></div>
      <div class="tile"><p class="k">Singles landed</p><p class="v num">${s1.n ? `${s1.hits} of ${s1.n}` : "–"}</p><p class="sub small">${s1.n ? `we said ${fx(s1.exp, 1)}` : ""}</p></div>
    </div>
    <p class="note small">A ticket's chance is the share of the time it should land. When we say 37%, about 37 of 100 such tickets should land; landing more or less over a few nights is mostly luck. Combined bets lose money on average at usual bookmaker prices, which is why every ticket shows the odds it is worth placing at. Statistical estimates, not advice; 18+.</p>
    ${days || `<p class="empty">The first tickets are scored after tonight's games.</p>`}
    ${replayPanel(rp)}
  </div>`;
}

document.addEventListener("click", e => {
  const pn = e.target.closest && e.target.closest("a.pc-name[href^='#/player/']");
  if (pn && document.startViewTransition && !REDUCED) { LAST_PLAYER = null; pn.style.viewTransitionName = "player-name"; return; }
  const card = e.target.closest && e.target.closest("a.gm[href^='#/game/'], a[href^='#/game/'] > .gm");
  if (card && document.startViewTransition && !REDUCED) { LAST_GAME = null; card.style.viewTransitionName = "game-hero"; }
}, true);

/* ---------------------------------------------------------------- live tickets: legs follow the game as it is played */
// Straight from ESPN's public game feed in the browser (it allows it), every 45 s while the page is open and a
// ticket's game is on. Nothing is stored: the official results still come from the nightly scoring.

/* ---------------------------------------------------------------- Tickets page: one section at a time */
function showSeg(k) {
  const panes = app.querySelectorAll("[data-pane]");
  if (!panes.length) return;
  if (![...panes].some(p => p.dataset.pane === k)) k = "tickets";
  panes.forEach(p => { p.hidden = p.dataset.pane !== k; });
  app.querySelectorAll("[data-seg]").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.seg === k)));
  LS.set("tipoff.seg", k);
}
document.addEventListener("click", e => {
  const b = e.target.closest && e.target.closest("[data-seg]");
  if (!b) return;
  showSeg(b.dataset.seg);
  const nav = b.closest(".segs");
  if (nav && nav.getBoundingClientRect().top < 0) nav.scrollIntoView({ block: "start" });
});

/* ---------------------------------------------------------------- the Ladder: one bet a day at Winamax 2.00-2.10 */
// A landed bet climbs one rung, a miss sends it back to level 1, a void bet or a day without a pick keeps the level.
// The pick and the levels come from the pipeline (model/parlay.py ladder_pick, pipeline/ladder.py).
function ladderRungs(level, goal, climb) {
  const n = Math.max(goal, level), rows = [];
  for (let i = n; i >= 1; i--) {
    const done = i < level, now = i === level, step = climb[i - 1];
    rows.push(`<li class="lr ${done ? "done" : ""} ${now ? "now" : ""}"><span class="lr-n">${i}</span><span class="lr-bar">${done && step ? `${h(step.desc)} <b>${fx(step.odds, 2)}</b>` : now ? "Today" : ""}</span></li>`);
  }
  return `<ol class="lrungs" aria-label="Ladder levels, level ${level} of ${goal}">${rows.join("")}</ol>`;
}
// The Ladder desk may overrule the model; its own pick stays visible and is scored, so the team is measured against it.
function ladderModelLine(lp, today) {
  const m = today && today.ladder_model;
  if (!lp.team || !m || m.leg.id === lp.leg.id) return "";
  const r = m.result ? ` · ${m.result === "hit" ? "landed" : m.result === "miss" ? "missed" : "void"}` : "";
  return `<p class="lb-model">The model alone would have bet ${h(legDesc(m.leg))} at ${fx(m.odds, 2)} (${pct(m.p)})${r}.</p>`;
}

function ladderBet(lp, today, level) {
  if (!lp) return `<div class="panel lb-none"><h2>No games today</h2><p>The ladder waits at level ${level} for the next night with games.</p></div>`;
  const l = lp.leg, draft = today && today.ladder_locked === false, res = lp.result;
  const [aw, hm] = String(l.matchup || "").split(" at ");
  const odds = lp.odds_real
    ? `<span class="lb-ok">Winamax price checked</span>`
    : `<span class="lb-check">Winamax price estimated from the market: check it shows ${lp.tier === 4 ? `about ${fx(lp.odds, 2)}` : "2.00-2.10"} before placing</span>`;
  return `<article class="slip lb ${res || ""}">
    <header class="slip-head"><div class="slip-teams">${aw && hm ? `${disc(aw, "sm")}<span class="slip-at">at</span>${disc(hm, "sm")}` : ""}<div>
      <p class="eyebrow">Level ${level} · ${tip(lp.tip)}</p><h3>${h(legDesc(l))}</h3><p>${aw && hm ? `${h(T(aw).short)} at ${h(T(hm).short)}` : ""}</p></div></div>
      ${draft ? `<span class="slip-draft">Draft · final at ${tipTime(today.ladder_lock_at || today.lock_at)}</span>` : ""}
      <div class="slip-chance">${ring(lp.p, 74, "big")}<div><b>${pct(lp.p)}</b><span>chance</span></div></div>
      ${res ? `<span class="slip-stamp ${res === "hit" ? "up" : res === "miss" ? "down" : ""}">${res === "hit" ? "Landed" : res === "miss" ? "Missed" : "Void"}</span>` : ""}</header>
    <div class="perf" aria-hidden="true"></div>
    <div class="lb-why">${lp.team ? `<p class="lb-note"><b>The team's pick.</b> ${h(lp.team.reason || "")}</p>` : lp.note ? `<p class="lb-note">${h(lp.note)}</p>` : ""}<p>${h(lp.why)}</p>${ladderModelLine(lp, today)}</div>
    <div class="perf" aria-hidden="true"></div>
    <footer class="slip-foot"><div class="slip-figs"><div><span>Winamax odds</span><b>${fx(lp.odds, 2)}</b></div><div><span>Fair odds</span><b>${fx(lp.fair, 2)}</b></div><div class="go"><span>Worth it from</span><b>${fx(lp.min_odds, 2)}</b></div></div>${odds}</footer>
  </article>`;
}
async function ladderPage() {
  const [par, rp] = await Promise.all([get("parlay.json"), get("replay.json").catch(() => null)]);
  const past = rp && rp.ladder;
  PAR = par;
  setTitle("The Ladder");
  const run = par.ladder_run || { level: 1, goal: 10, climb: [], bank: 10, start: 10, best: 0, restarts: 0, bets: 0, won: 0, expected: 0, profit: 0, steps: [] };
  const today = par.today || {}, lp = today.ladder || null;
  const pending = lp && lp.result == null;
  const level = run.level;
  const steps = run.steps.filter(s => s.result || s.day !== today.day);
  app.innerHTML = `<div class="wrap tn">${demoBanner()}
  <section class="tn-hero lh"><div class="lead"><p class="eyebrow">One bet a day at Winamax odds of 2.00-2.10</p><h1>The Ladder</h1>
    <p class="sublede">Every day the model picks the bet it rates most likely to land among those Winamax pays 2.00-2.10 for. A win climbs one level, a miss sends it back to level 1. Ten levels in a row turn ${fx(run.start, 0)}&nbsp;€ into about ${Math.round(run.start * Math.pow(2.05, run.goal)).toLocaleString("en-GB")}&nbsp;€.</p></div>
    <div class="lh-level"><p class="k">Level</p><p class="v num">${level}</p><p class="s">of ${run.goal}${pending ? (today.ladder_locked === false ? ` · today's bet locks at ${tipTime(today.ladder_lock_at || today.lock_at)}` : " · today's bet is on") : ""}</p></div></section>
  <section class="tn-sec lgrid">
    <div>${ladderBet(lp, today, level)}
      <div class="rec-tiles lt">
        <div class="tile"><p class="k">${fx(run.start, 0)} € rolled over</p><p class="v num">${fx(run.bank, 2)} €</p><p class="s">${run.climb.length ? `after ${run.climb.length} win${run.climb.length === 1 ? "" : "s"} in a row` : "back at the start"}</p></div>
        <div class="tile"><p class="k">Ladders completed</p><p class="v num">${(run.trophies || []).length}</p><p class="s">${(run.trophies || []).length ? (run.trophies.map(t => `${h(day(t.from))} to ${h(day(t.to))}: ${fx(t.bank, 0)}&nbsp;€`).join("<br>")) : `ten wins in a row: about one ladder every 8 seasons`}</p></div>
        <div class="tile"><p class="k">Best climb</p><p class="v num">${run.best}</p><p class="s">${run.best_days ? `${h(day(run.best_days[0]))} to ${h(day(run.best_days[1]))}` : "levels in a row"}</p></div>
        <div class="tile"><p class="k">Bets landed</p><p class="v num">${run.bets ? `${run.won}/${run.bets}` : "–"}</p><p class="s">${run.bets ? `the chances said ${fx(run.expected, 1)}` : "the first one is tonight"}</p></div>
        <div class="tile"><p class="k">1 unit a day</p><p class="v num ${run.profit >= 0 ? "up" : "down"}">${run.bets ? sgn(run.profit, 2) : "–"}</p><p class="s">${run.restarts} restart${run.restarts === 1 ? "" : "s"} so far</p></div>
        <div class="tile"><p class="k">Price moved our way</p><p class="v num">${run.clv_n ? `${run.clv_beat}/${run.clv_n}` : "–"}</p><p class="s">from the lock to tip-off: the sign that locking early pays</p></div>
      </div></div>
    <div class="panel"><h2>The climb</h2>${ladderRungs(level, run.goal, run.climb)}</div>
  </section>
  <section class="tn-sec"><h2>Every step</h2>${steps.length ? `<ul class="lsteps">${steps.map(s => `<li class="${s.result || ""}"><span class="ls-l">L${s.level}</span><span class="ls-d"><b>${h(s.desc)}</b><span class="sub">${h(day(s.day))}${s.matchup ? ` · ${h(s.matchup)}` : ""} · ${pct(s.p)} · ${fx(s.odds, 2)}${s.odds_real ? "" : " est."}</span></span><span class="ls-r">${s.result === "hit" ? "✓ up" : s.result === "miss" ? "✗ back to 1" : s.result === "void" ? "void · holds" : "pending"}</span></li>`).join("")}</ul>` : `<p class="sub">The first step is tonight.</p>`}</section>
  ${past ? `<section class="tn-sec"><div class="panel lpast"><h2>How it would have done: ${h(past.season)}</h2>
    <p class="sub">${h(past.note)}</p>
    <div class="rec-tiles"><div class="tile"><p class="k">Bets landed</p><p class="v num">${past.won}/${past.bets}</p><p class="s">the chances said ${fx(past.expected, 1)}</p></div>
      <div class="tile"><p class="k">Best climb</p><p class="v num">${past.best}</p><p class="s">levels in a row</p></div>
      <div class="tile"><p class="k">Restarts</p><p class="v num">${past.restarts}</p><p class="s">over the season</p></div>
      <div class="tile"><p class="k">1 unit a day</p><p class="v num ${past.profit >= 0 ? "up" : "down"}">${sgn(past.profit, 1)}</p><p class="s">at the estimated Winamax odds</p></div></div>
    ${past.verdict ? `<p class="verdict">${h(past.verdict)}</p>` : ""}</div></section>` : ""}
  <section class="tn-sec"><div class="panel lrules"><h2>The rules</h2><ul>
    <li><b>One bet a day</b>, locked six hours before the first tip-off (${today.ladder_lock_at ? tipTime(today.ladder_lock_at) : "19:00"} tonight), earlier than the tickets: the market moves towards the model during the day, so earlier prices are better. Place it as soon as it locks. It never changes afterwards; if late news hits it, an alert suggests a replacement.</li>
    <li><b>Always a bet when there are games, at odds of 2.00-2.10 at Winamax.</b> A match winner at Winamax's real price comes first, then a player or team bet whose price comes from a bookmaker's real line (check Winamax shows 2.00-2.10 before placing).</li>
    <li><b>The model should rate it at least 5% above break-even</b> (about 51% at 2.05). On a night where nothing does, the Ladder still bets the most likely one at 2.00-2.10 and says so; if nothing is priced 2.00-2.10 at all, it bets the closest.</li>
    <li><b>Win: up one level. Miss: back to level 1.</b> A void bet (the player sat) keeps the level.</li>
    <li><b>Level 10 is the finish line.</b> Win the level-10 bet and the ladder is complete: ${fx(run.start, 0)}&nbsp;€ rolled over ten times at about 2.05 is roughly ${Math.round(run.start * Math.pow(2.05, run.goal)).toLocaleString("en-GB")}&nbsp;€. It counts as a trophy and a new ladder starts at level 1.</li>
    <li>At 2.05 a bet the model rates 53% lands a little more than half the time; ten in a row happens about once in 570 tries, roughly one completed ladder every 8 seasons. It is a game: stake only what you are happy to lose.</li></ul></div></section>
  </div>`;
}

