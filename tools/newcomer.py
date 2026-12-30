"""E4 (plan 2026-12-30): eight things a first-time visitor comes for, each within TAPS taps of the home page, by the words on the screen.

    python -m tools.newcomer [URL] [--desktop]      real taps in a fresh browser; without URL it serves site/ itself

The bar and the eight tasks were written before the first run. A tap counts only on something visible with that label; the answer has to
stand on the first screen after the last tap."""
import functools
import http.server
import json
import os
import re
import sys
import threading
from pathlib import Path

TAPS = 2
SEEN = """(re) => { const w = document.createTreeWalker(document.querySelector('#app') || document.body, NodeFilter.SHOW_TEXT); let n, k = 0; const r = new RegExp(re, 'i');
  while (n = w.nextNode()) { const e = n.parentElement; if (!r.test(n.nodeValue) || !e.checkVisibility({checkOpacity: true})) continue; const g = document.createRange(); g.selectNodeContents(n);
    const b = g.getBoundingClientRect(); if (b.width && b.top >= 0 && b.bottom <= innerHeight) k++; } return k; }"""
FIELDS = "() => [...document.querySelectorAll('#app input, #app select')].filter(e => { const b = e.getBoundingClientRect(); return b.width && b.top >= 0 && b.top < innerHeight; }).length"
STAR = "button[aria-label^='Follow']"
# task, taps by visible label, what must then stand on the first screen: (kind, value, how many)
TASKS = [("a player's number tonight", ["Players"], ("text", r"^\s*\d{1,2}\.\d\s*$", 3)),
         ("tonight's win chances", [], ("text", r"^\s*\d{1,2}%", 2)),
         ("check a line and a price", ["More", "Line check"], ("fields", None, 2)),
         ("how accurate we are", ["More", "Track record"], ("text", r"\d+/\d{3}", 1)),
         ("who is out", ["More", "Injury report"], ("text", r"\bout\b", 1)),
         ("compare two players", ["More", "Compare players"], ("fields", None, 2)),
         ("follow a player", ["Players", STAR], ("pressed", None, 1)),
         ("how it works", ["More", "How it works"], ("text", r"how it works|from box scores", 1))]


def run(url, desktop=False):
    from playwright.sync_api import sync_playwright
    out = []
    with sync_playwright() as pw:
        b = pw.chromium.launch(channel="chrome")
        for name, taps, (kind, val, need) in TASKS:
            pg = b.new_context(viewport={"width": 1280, "height": 900} if desktop else {"width": 390, "height": 844}, is_mobile=not desktop, has_touch=not desktop, service_workers="block").new_page()
            why = None
            try:
                pg.goto(url, wait_until="load")
                pg.wait_for_timeout(1200)
                for t in taps:
                    if t == STAR:
                        at = pg.locator(STAR + ":visible").first
                    else:  # the words on it start with the label (the first try took "Look up a player" for "Players")
                        at = pg.locator("a:visible, button:visible, summary:visible").filter(has_text=re.compile(rf"^\s*{t}(?![a-z])")).first
                    box = at.bounding_box(timeout=3000)
                    if not box or box["y"] < 0 or box["y"] > pg.viewport_size["height"]:
                        why = f"'{t}' is not on the first screen"
                        break
                    at.click(timeout=3000)
                    pg.wait_for_timeout(900)
                if not why:
                    got = (pg.evaluate(SEEN, val) if kind == "text" else pg.evaluate(FIELDS) if kind == "fields"
                           else pg.locator(STAR + "[aria-pressed='true']").count())
                    why = None if got >= need else f"the answer is not on the first screen ({got} of {need} found)"
            except Exception as e:  # noqa: BLE001
                why = str(e).splitlines()[0][:90]
            out.append({"task": name, "taps": len(taps), "ok": why is None and len(taps) <= TAPS, "why": why})
            pg.context.close()
        print(json.dumps(out))
    return out


def main(argv):
    url = next((a for a in argv if a.startswith("http")), None)
    if not url:
        class Q(http.server.SimpleHTTPRequestHandler):
            def log_message(self, *a):
                pass
        s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Q, directory=str(Path(__file__).resolve().parents[1] / "site")))
        threading.Thread(target=s.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{s.server_port}/"
    rows = run(url, "--desktop" in argv)
    for r in rows:
        print(f"{'PASS' if r['ok'] else 'FAIL'}  {r['task']:<28}{r['taps']} taps  {r['why'] or ''}")
    ok = sum(r["ok"] for r in rows)
    print(f"E4  {'PASS' if ok == len(rows) else 'FAIL'}  {ok} of {len(rows)} tasks within {TAPS} taps", flush=True)
    os._exit(0 if ok == len(rows) else 1)  # closing the browser can hang for minutes


if __name__ == "__main__":
    main(sys.argv[1:])
