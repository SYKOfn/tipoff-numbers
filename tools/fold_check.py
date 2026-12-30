"""Do the pages that open short still give everything? (2026-12-30, plan release 2.)
On a phone: every page opens within 8 screens; every "Show all" button shows more rows and moves the focus to the first
new one; every closed section opens, holds something and stays inside the screen; every section link opens what it names.

    python -m tools.fold_check            exit 0 when all pass; one line a page
"""
import functools
import http.server
import json
import multiprocessing as mp
import os
import sys
import threading
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent / "site"
SCREENS_MAX = 8  # the plan's bar D4, frozen 2026-12-30
JS = """async () => {
  const out = [], wait = ms => new Promise(r => setTimeout(r, ms)), app = document.querySelector('#app'), seen = e => e.offsetParent !== null;
  const screens = app.getBoundingClientRect().height / 844;
  if (screens > %d) out.push(`opens ${screens.toFixed(1)} screens long`);
  const chips = [...document.querySelectorAll('.jump button')];
  for (const c of chips) {
    c.click(); await wait(30);
    const n = c.textContent.trim(), s = [...app.querySelectorAll('details.shut')].find(d => !d.open && d.querySelector('summary').textContent.trim().startsWith(n));
    if (s) out.push(`section link "${n}" leaves its section closed`);
  }
  const shuts = [...app.querySelectorAll('details.shut')];
  for (const d of shuts) {
    const t = d.querySelector('summary').textContent.trim().slice(0, 40);
    d.open = false; await wait(20); d.querySelector('summary').click(); await wait(60);
    const box = [...d.children].filter(e => e.tagName !== 'SUMMARY').reduce((a, e) => a + e.getBoundingClientRect().height, 0);
    if (!d.open || box < 20) out.push(`section "${t}" opens empty`);
  }
  await wait(600);
  const folds = [...app.querySelectorAll('.fold')].filter(seen);
  for (const f of folds) {
    const t = f.textContent.trim(), h0 = app.scrollHeight; f.click(); await wait(500);
    if (app.scrollHeight <= h0 + 40) out.push(`button "${t}" shows nothing new`);
    if (!document.activeElement || document.activeElement === document.body || !document.activeElement.offsetParent) out.push(`button "${t}" loses the keyboard focus`);
  }
  await wait(400);
  if (document.documentElement.scrollWidth > innerWidth + 1) out.push(`page is ${document.documentElement.scrollWidth} px wide once open`);
  const wide = [...app.querySelectorAll('details.shut *')].filter(e => { const r = e.getBoundingClientRect(); return r.width && r.right > innerWidth + 2 && !e.closest('.tscroll,.tw,[data-scroll],svg,.rot,.pxw') && getComputedStyle(e.parentElement).overflowX === 'visible'; }).slice(0, 3);
  if (wide.length) out.push('runs off the screen: ' + wide.map(e => e.tagName.toLowerCase() + '.' + e.className).join(', '));
  return [screens, shuts.length, folds.length, chips.length, out];
}""" % SCREENS_MAX


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def one(url, pages, q, ci):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(**({} if ci else {"channel": "chrome"}))
        for h in pages:
            c = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, service_workers="block", reduced_motion="reduce")
            g = c.new_page()
            errs = []
            g.on("pageerror", lambda e: errs.append(str(e)[:90]))
            g.goto(url + h)
            g.wait_for_load_state("networkidle")
            g.wait_for_timeout(2100)  # sections that load on their own, and the second pass of the section links
            r = g.evaluate(JS)
            q.put((h, r, errs))
            c.close()
        q.put(None)
        q.close(); q.join_thread()
        os._exit(0)  # closing Chrome can hang for minutes


def main(argv):
    ps = json.loads((SITE / "data" / "players.json").read_text())
    top = sorted((p for p in ps if p.get("next_pts")), key=lambda p: -p["next_pts"])
    who = [top[0]["id"], top[len(top) // 2]["id"], top[-1]["id"]] if top else [ps[0]["id"]]
    game = (json.loads((SITE / "data" / "schedule.json").read_text()).get("upcoming") or [{}])[0].get("id")
    sets = [["#/", "#/games", "#/players", "#/players/all", "#/props", "#/news"], [f"#/player/{i}" for i in who] + [f"#/game/{game}"],
            ["#/team/BOS", "#/team/DEN", "#/about", "#/accuracy", "#/feed"], ["#/lab", "#/lab/injuries", "#/lab/season", "#/bracket", "#/compare", "#/leaders", "#/calls", "#/account"]]
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(SITE)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    q = mp.get_context("fork").Queue()
    ws = [mp.get_context("fork").Process(target=one, args=(f"http://127.0.0.1:{srv.server_address[1]}/", s, q, "--ci" in argv)) for s in sets]
    [w.start() for w in ws]
    left, bad, n = len(ws), 0, 0
    while left:
        got = q.get(timeout=120)
        if got is None:
            left -= 1
            continue
        h, (screens, shuts, folds, chips, out), errs = got
        out += [f"script error: {e}" for e in errs[:2]]
        n += 1
        bad += bool(out)
        print(f"{'FAIL' if out else 'PASS'} {h}: {screens:.1f} screens, {shuts} closed sections, {folds} buttons, {chips} links" + "".join(f"\n     {x}" for x in out))
    print(f"{n - bad} of {n} pages pass")
    sys.stdout.flush()
    os._exit(1 if bad else 0)


if __name__ == "__main__":
    main(sys.argv[1:])
