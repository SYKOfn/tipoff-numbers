"""Write tonight's home page into index.html just before it is published, so a first visit shows the games as soon as the page
and its styles arrive instead of after the scripts and the data (plan 2026-12-30, release 5).

    python -m tools.draw_home [site_dir]

The page is drawn by the site's own scripts in a real browser and copied as it stands, so there is no second template to
keep in step. The scripts then draw it again with live data in the same place. The copy is ignored on any other page, when it
is over 3 hours old, and its clock times stay hidden, because they are in the publishing machine's time zone (site/index.html,
the script in the head). It is only kept if the page still works with it: no script error and nothing moves."""
import functools
import http.server
import os
import re
import subprocess
import sys
import threading
from datetime import datetime, timezone
from pathlib import Path

HEAD, MAIN = '<meta name="drawn" content="{at}">\n', '<main id="app" tabindex="-1" data-drawn>{html}</main>'
SHIFT_MAX = 0.05  # the design card's own bar (D1)
COPY = """() => { const a = document.querySelector('#app').cloneNode(true);
  a.classList.remove('entering', 'leaving'); a.querySelectorAll('[data-s]').forEach(e => e.removeAttribute('data-s'));
  a.querySelectorAll('img').forEach(e => { e.loading = 'lazy'; });  // a hidden picture is then never fetched
  a.querySelectorAll('[style*="view-transition-name"]').forEach(e => { e.style.viewTransitionName = ''; });
  const w = document.createTreeWalker(a, NodeFilter.SHOW_TEXT), t = []; let n; while (n = w.nextNode()) if (/\\b\\d\\d:\\d\\d\\b/.test(n.nodeValue) && !n.parentElement.closest('svg')) t.push(n);
  t.forEach(x => { const s = document.createElement('span'); s.className = 'hh'; x.replaceWith(s); s.append(x); });
  return a.innerHTML; }"""
SHIFT = """() => new Promise(r => { let v = 0; new PerformanceObserver(l => { for (const e of l.getEntries()) if (!e.hadRecentInput) v += e.value; }).observe({type: 'layout-shift', buffered: true});
  setTimeout(() => r(+v.toFixed(3)), 300); })"""


def serve(site):
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(site)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}/"


def with_home(shell, html, at):
    """The page shell with the drawn home in it. Raises if the shell no longer has the two places it goes."""
    out, n = re.subn(r'<main id="app"[^>]*>.*?</main>', lambda _: MAIN.format(html=html), shell, flags=re.S)
    if n != 1 or out.count("<script>try {") != 1 or "</main>" in html:
        raise ValueError("index.html has changed shape")
    out = re.sub(r'<meta name="drawn"[^>]*>\n', "", out)
    return out.replace("<script>try {", HEAD.format(at=at) + "<script>try {")


def launch(pw):
    try:
        return pw.chromium.launch()
    except Exception:
        return pw.chromium.launch(channel="chrome")  # a computer without Playwright's own browser


def draw(site):
    """Draw, copy, try it on a phone and a desktop, keep it only if it is sound. Returns a line to print."""
    from playwright.sync_api import sync_playwright
    page = Path(site) / "index.html"
    shell = page.read_text()
    srv, url = serve(site)
    kept = False
    try:
        b = launch(sync_playwright().start())  # left open: closing it can hang for minutes, and this process ends right after

        def visit(w, h):
            cx = b.new_context(viewport={"width": w, "height": h}, is_mobile=w < 700, has_touch=w < 700, service_workers="block", reduced_motion="reduce", locale="en-US")
            pg = cx.new_page()
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)[:160]))
            pg.goto(url)
            pg.wait_for_selector("#app:not([data-drawn]) h1", state="attached", timeout=20000)
            pg.wait_for_timeout(1200)
            return pg, errs
        pg, errs = visit(390, 844)
        html = pg.evaluate(COPY)
        if errs or len(html) < 5000 or "Couldn't load" in html:
            raise ValueError(f"home not fit to copy: {errs[:1] or len(html)}")
        page.write_text(with_home(shell, html, datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ")))
        for w, h in ((390, 844), (1280, 900)):
            pg, errs = visit(w, h)
            v = pg.evaluate(SHIFT)
            if errs or v > SHIFT_MAX:
                raise ValueError(f"at {w} px: moved {v}, errors {errs[:1]}")
        kept = True
        return f"home drawn into index.html: {len(html)} characters"
    finally:
        if not kept:
            page.write_text(shell)
        srv.shutdown()


def apart(site, limit=180, cmd=None):
    """draw() in a process of its own with a time limit, for the update: a browser that hangs must never hold a publish back.
    The page as it was comes back unless the drawn one was tried and found sound."""
    site = Path(site).resolve()
    page = site / "index.html"
    plain = page.read_text()
    try:
        said = subprocess.run(cmd or [sys.executable, "-m", "tools.draw_home", str(site)], cwd=Path(__file__).resolve().parents[1],
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, timeout=limit).stdout.strip() or "home not drawn, the plain page is published"
    except subprocess.TimeoutExpired:
        said = f"home not drawn within {limit} s, the plain page is published"
    if not said.startswith("home drawn"):
        page.write_text(plain)
    return said


def main(argv):
    try:
        print(draw(argv[0] if argv else "site"), flush=True)
    except Exception as e:  # the page works without it: never stop a publish for this
        print(f"home not drawn, the plain page is published: {str(e)[:300]}", flush=True)
    return 0


if __name__ == "__main__":
    os._exit(main(sys.argv[1:]))
