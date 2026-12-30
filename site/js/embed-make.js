/* Tip-Off Numbers: the page that makes a card for your own site (#/embed, #/embed/player/ID, #/embed/game/ID). Loaded only there. */
"use strict";
(() => {
const css = `.em{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,400px);gap:28px 48px;margin:24px 0 60px;align-items:start}
.em label{display:block;font-size:14px;font-weight:600;margin:0 0 6px}.em select,.em textarea{width:100%;min-height:46px;padding:10px 12px;font:400 15px var(--text);color:var(--v-ink);background:var(--v-panel);border:1px solid var(--v-rule)}
.em textarea{font:400 13px/1.5 var(--mono);min-height:120px;resize:vertical}.em .f{margin:0 0 18px}.em .btn{font-size:14px}.em iframe{display:block;width:100%;height:232px;border:0}
@media (max-width:760px){.em{grid-template-columns:minmax(0,1fr)}.em-v{order:-1}}`;
window.embedPage = async (kind, id) => {
  if (!document.getElementById("em-css")) document.head.insertAdjacentHTML("beforeend", `<style id="em-css">${css}</style>`);
  setTitle("Put a card on your site");
  const [ps, sch] = await Promise.all([get("players.json"), get("schedule.json")]);
  const G = (sch.upcoming || []).filter(g => g.win_home != null).slice(0, 40), P = ps.filter(p => p.next_pts != null && !p.out).sort((a, b) => b.next_pts - a.next_pts);
  const opt = (v, l) => `<option value="${h(v)}">${h(l)}</option>`;
  app.innerHTML = `<div class="gp"><div class="wrap tm-page"><h1>Put a card on your site</h1><p class="sub mt8">Free. It updates itself every 15 minutes, with no cookies and no tracking.</p>
<div class="em"><div><div class="f"><label for="em-w">Card</label><select id="em-w"><optgroup label="Games">${G.map(g => opt(`game/${g.id}`, `${g.away} at ${g.home}, ${day(g.day)}`)).join("")}</optgroup><optgroup label="Players">${P.map(p => opt(`player/${p.id}`, `${p.name}, ${p.team}`)).join("")}</optgroup></select></div>
<div class="f"><label for="em-t">Colours</label><select id="em-t">${opt("", "Same as the reader's device")}${opt("dark", "Dark")}${opt("light", "Light")}</select></div>
<div class="f"><label for="em-c">Code to paste</label><textarea id="em-c" readonly spellcheck="false"></textarea></div><button type="button" class="btn" id="em-b">Copy the code</button></div>
<div class="em-v"><iframe id="em-f" title="Preview of the card"></iframe><p class="tsub mt8">Predictions, not betting advice.</p></div></div></div></div>`;
  const $ = i => document.getElementById(i), w = $("em-w"), t = $("em-t"), base = location.origin + location.pathname.replace(/[^/]*$/, "");
  if (kind && id && [...w.options].some(o => o.value === `${kind}/${id}`)) w.value = `${kind}/${id}`;
  const draw = () => {
    const u = `embed.html${t.value ? `?theme=${t.value}` : ""}#${w.value}`, name = w.selectedOptions[0] ? w.selectedOptions[0].textContent : "card";
    const f = $("em-f").cloneNode(); f.src = u; $("em-f").replaceWith(f);  // a new frame, so the back button isn't filled with previews
    $("em-c").value = `<iframe src="${base}${u}" title="${h(name)}: Tip-Off Numbers prediction" width="100%" height="232" style="border:0;max-width:420px" loading="lazy"></iframe>`;
  };
  w.onchange = t.onchange = draw; draw();
  $("em-b").onclick = async e => {
    try { await navigator.clipboard.writeText($("em-c").value); } catch (_) { $("em-c").select(); document.execCommand("copy"); }
    e.target.textContent = "Copied"; setTimeout(() => { e.target.textContent = "Copy the code"; }, 1600);
  };
};
})();
