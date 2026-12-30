"""Our live site next to rival prop tools, model sites and design references, all measured the same way (plan 2026-12-30).

    python -m tools.rivals            the table, the D6 line, then a JSON line
    python -m tools.rivals --read     E3: share of text that is hard to read, each site's home and numbers pages (--us=URL for a local copy)

Each site gets LOADS plain phone-size page loads in a fresh browser: nothing is clicked, no consent is given and nothing
is disguised. A site that refuses the automated browser is shown as refused and left out, never worked around.
D6 bar (written before any fix): main content shown on our live home in LCP_MAX_MS or less, median of LOADS loads.
LOADS went from 5 to 9 on 2026-12-30, bar unchanged: with 5 the same page gave 1.84 s and 0.57 s on one day, with 9 it gave 0.83 s.
The slowest and fastest load are printed too."""
import json
import os
import re
import statistics
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlparse

LOADS, LCP_MAX_MS = 9, 1200
SITES = [("us (live)", "https://sykofn.github.io/tipoff-numbers/", "us"),
         ("BettingPros", "https://www.bettingpros.com/nba/props/", "prop tool"), ("Outlier", "https://outlier.bet/", "prop tool"),
         ("Linemate", "https://www.linemate.io/nba", "prop tool"), ("Props.cash", "https://www.props.cash/", "prop tool"),
         ("DRatings", "https://www.dratings.com/predictor/nba-basketball-predictions/", "model site"),
         ("Dunks & Threes", "https://dunksandthrees.com/", "model site"), ("TeamRankings", "https://www.teamrankings.com/nba/", "model site"),
         ("Sofascore", "https://www.sofascore.com/basketball", "design reference"), ("FotMob", "https://www.fotmob.com/", "design reference")]
MEASURE = """() => new Promise(res => { let cls = 0, lcp = 0;
  try { new PerformanceObserver(l => { for (const e of l.getEntries()) if (!e.hadRecentInput) cls += e.value; }).observe({type: 'layout-shift', buffered: true});
        new PerformanceObserver(l => { for (const e of l.getEntries()) lcp = e.startTime; }).observe({type: 'largest-contentful-paint', buffered: true}); } catch (e) {}
  setTimeout(() => res({cls: +cls.toFixed(3), lcp: Math.round(lcp), title: document.title.slice(0, 60)}), 400); })"""


def one(url):
    from playwright.sync_api import sync_playwright
    host = (urlparse(url).hostname or "").replace("www.", "")
    out = {"lcp": [], "cls": [], "refused": False}

    def done():
        if out["lcp"]:
            out.update(lcp_ms=int(statistics.median(out["lcp"])), shift=round(statistics.median(out["cls"]), 3))
        print(json.dumps(out), flush=True)
        os._exit(0)
    t = threading.Timer(170, done)  # a browser that hangs while closing must not take the measurements with it
    t.daemon = True
    t.start()
    with sync_playwright() as pw:
        b = pw.chromium.launch(channel="chrome")
        for i in range(LOADS):
            cx = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, service_workers="block")
            pg = cx.new_page()
            tot = {"n": 0, "bytes": 0, "code": 0, "hosts": set()}

            def on(r, tot=tot):
                try:
                    h = urlparse(r.url).hostname or ""
                    tot["n"] += 1
                    if not h.endswith(host):
                        tot["hosts"].add(".".join(h.split(".")[-2:]))
                    sz = r.sizes().get("responseBodySize", 0) or 0
                    tot["bytes"] += sz
                    if r.resource_type in ("script", "stylesheet"):
                        tot["code"] += sz
                except Exception:
                    pass
            pg.on("requestfinished", on)
            try:
                resp = pg.goto(url, timeout=25000, wait_until="load")
                pg.wait_for_timeout(3500)
                m = pg.evaluate(MEASURE)
                st = resp.status if resp else 0
                if st in (401, 403, 429, 503) or re.search(ROBOT, (m["title"] + " " + pg.evaluate("document.body.innerText.slice(0, 900)")).lower()):
                    out["refused"] = True
                    done()
                out["lcp"].append(m["lcp"])
                out["cls"].append(m["cls"])
                if i == 0:
                    out.update(kb=tot["bytes"] // 1024, code_kb=tot["code"] // 1024, requests=tot["n"], hosts=len(tot["hosts"]))
            except Exception as e:
                out.setdefault("errors", []).append(str(e)[:80])
            cx.close()
        done()


READ_PAGES = {  # E3, written before any site was measured: the home page and the page with the numbers, where the site has both in the open
    "BettingPros": ["https://www.bettingpros.com/", "https://www.bettingpros.com/nba/props/"], "Outlier": ["https://outlier.bet/"],
    "Linemate": ["https://www.linemate.io/", "https://www.linemate.io/nba"], "Props.cash": ["https://www.props.cash/"],
    "DRatings": ["https://www.dratings.com/", "https://www.dratings.com/predictor/nba-basketball-predictions/"],
    "Sofascore": ["https://www.sofascore.com/", "https://www.sofascore.com/basketball"], "FotMob": ["https://www.fotmob.com/"]}


ROBOT = "just a moment|access denied|attention required|captcha|turnstile|tick the box|verify you are human|are you a robot"
HIDE = """() => { for (const e of document.querySelectorAll('body, body *')) for (const [k, v] of [['color', 'transparent'], ['-webkit-text-fill-color', 'transparent'],
  ['-webkit-text-stroke-color', 'transparent'], ['text-shadow', 'none'], ['text-decoration-color', 'transparent'], ['transition', 'none']]) e.style.setProperty(k, v, 'important');
  for (const e of document.querySelectorAll('svg text, svg tspan')) e.style.setProperty('fill', 'transparent', 'important'); }"""


def read_one(url):
    """The D11 test of tools/design_check.py on one page as it opens on a phone: one plain load, nothing clicked, the site's own theme.
    Not measured: a robot check (left alone), a page behind a consent window. Not judged: words painted with a gradient (no text colour).
    The first try, 2026-12-30, called 100% of one site unreadable: its own rules kept the words on the picture. Hidden word by word since."""
    import io
    from PIL import Image
    from playwright.sync_api import sync_playwright
    from tools.design_check import READ, _rgba, hard_to_read
    with sync_playwright() as pw:
        pg = pw.chromium.launch(channel="chrome").new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, service_workers="block").new_page()
        try:
            resp = pg.goto(url, timeout=25000, wait_until="load")
            pg.wait_for_timeout(2500)
            words = (pg.title() + " " + pg.evaluate("document.body.innerText.slice(0, 900)")).lower()
            if (resp and resp.status in (401, 403, 429, 503)) or re.search(ROBOT, words):
                return {"refused": True}
            pg.set_viewport_size({"width": 390, "height": min(9000, max(6000, pg.evaluate("document.documentElement.scrollHeight")))})  # tall, for pages that scroll inside a box
            pg.wait_for_timeout(1500)
            t = pg.evaluate(READ)
            behind = pg.evaluate("() => { const e = document.elementFromPoint(195, 422); for (let q = e; q && q !== document.body; q = q.parentElement) { const c = getComputedStyle(q), r = q.getBoundingClientRect();"
                                 " if (c.position === 'fixed' && r.width > 380 && r.height > 5000) return true; } return false; }")
            if behind:
                return {"error": "behind a consent window"}
            plain = [x for x in t if (_rgba(x[4]) or [0, 0, 0, 0])[3] > 0]
            pg.evaluate(HIDE)
            pg.wait_for_timeout(300)
            bad = hard_to_read(Image.open(io.BytesIO(pg.screenshot())).convert("RGB"), plain)
            return {"lines": len(plain), "hard": len(bad), "small": sum(x[6] < 12 for x in plain), "examples": [b[3] for b in bad[:4]]}
        except Exception as e:  # noqa: BLE001
            return {"error": str(e)[:90]}


def read_table(us):
    jobs = [("us", us + p) for p in ("", "#/props")] + [(n, u) for n, us_ in READ_PAGES.items() for u in us_]

    def go(j):
        r = subprocess.run([sys.executable, "-m", "tools.rivals", f"--read-one={j[1]}"], capture_output=True, text=True, cwd=str(Path(__file__).resolve().parents[1]), timeout=120)
        try:
            return json.loads(r.stdout.strip().splitlines()[-1])
        except Exception:
            return {"error": (r.stderr or r.stdout)[-120:]}
    with ThreadPoolExecutor(4) as ex:
        res = list(ex.map(go, jobs))
    out = {}
    for (n, u), r in zip(jobs, res):
        k = out.setdefault(n, {"pages": 0, "lines": 0, "hard": 0, "small": 0, "notes": []})
        if r.get("lines"):
            for f in ("lines", "hard", "small"):
                k[f] += r[f]
            k["pages"] += 1
        else:
            k["notes"].append("refused" if r.get("refused") else r.get("error", "no text"))
    print(f"{'site':<14}{'pages':>6}{'lines':>8}{'hard to read':>14}{'under 12 px':>13}")
    for n, k in sorted(out.items(), key=lambda x: (not x[1]["lines"], x[1]["hard"] / (x[1]["lines"] or 1))):
        print(f"{n:<14}{k['pages']:>6}{k['lines']:>8}" + (f"{k['hard'] / k['lines']:>14.1%}{k['small'] / k['lines']:>13.1%}" if k["lines"] else f"{'not measured':>14}") + ("  " + "; ".join(k["notes"]) if k["notes"] else ""))
    share = {n: k["hard"] / k["lines"] for n, k in out.items() if k["lines"]}
    rest = [v for n, v in share.items() if n != "us"]
    ok = "us" in share and bool(rest) and share["us"] < min(rest)
    print(f"E3  {'PASS' if ok else 'LEVEL' if share.get('us') == min(rest, default=1) else 'FAIL'}  ours {share.get('us', 1):.1%}, best of {len(rest)} others {min(rest, default=1):.1%}  [bar: smallest share of all]")
    print(json.dumps({"E3": ok, "rows": out}))
    return 0


def table():
    def go(s):
        r = subprocess.run([sys.executable, "-m", "tools.rivals", f"--one={s[1]}"], capture_output=True, text=True, cwd=str(Path(__file__).resolve().parents[1]), timeout=600)
        try:
            return json.loads(r.stdout.strip().splitlines()[-1])
        except Exception:
            return {"errors": [(r.stderr or r.stdout)[-200:]], "lcp": []}
    with ThreadPoolExecutor(2) as ex:  # two at a time, so the timings do not fight for the line
        res = list(ex.map(go, SITES))
    return [dict(r, name=s[0], kind=s[2]) for s, r in zip(SITES, res)]


def main(argv):
    one_url = next((a.split("=", 1)[1] for a in argv if a.startswith("--one=")), None)
    if one_url:
        one(one_url)  # prints and exits by itself
    one_read = next((a.split("=", 1)[1] for a in argv if a.startswith("--read-one=")), None)
    if one_read:
        print(json.dumps(read_one(one_read)), flush=True)
        os._exit(0)  # closing the browser can hang for minutes
    if "--read" in argv:
        return read_table(next((a.split("=", 1)[1] for a in argv if a.startswith("--us=")), SITES[0][1]))
    rows = table()
    us = rows[0]
    print(f"{'site':<16}{'kind':<18}{'weight':>9}{'code':>9}{'other hosts':>13}{'content shown':>15}{'fastest, slowest':>19}{'shift':>8}")
    for r in sorted(rows, key=lambda r: (r.get("lcp_ms") is None, r.get("lcp_ms") or 0)):
        if r.get("lcp_ms") is None:
            print(f"{r['name']:<16}{r['kind']:<18}{'refused the automated browser' if r.get('refused') else 'failed to load':>54}")
        else:
            print(f"{r['name']:<16}{r['kind']:<18}{r['kb'] / 1024:>7.1f}MB{r['code_kb']:>7}KB{r['hosts']:>13}{r['lcp_ms'] / 1000:>13.2f} s{min(r['lcp']) / 1000:>11.2f}, {max(r['lcp']) / 1000:.2f} s{r['shift']:>8}")
    ok = us.get("lcp_ms") is not None and us["lcp_ms"] <= LCP_MAX_MS
    rest = sorted(r["lcp_ms"] for r in rows[1:] if r.get("lcp_ms") is not None)
    text = (f"our content shown in {us['lcp_ms'] / 1000:.2f} s (median of {LOADS}); faster than {sum(us['lcp_ms'] < x for x in rest)} of {len(rest)} measured sites, fastest {rest[0] / 1000:.2f} s"
            if us.get("lcp_ms") is not None and rest else "live site could not be measured")
    print(f"D6  {'PASS' if ok else 'FAIL'}  {text}  [bar: <= {LCP_MAX_MS / 1000} s]")
    print(json.dumps({"D6": [ok, text, f"<= {LCP_MAX_MS / 1000} s"], "rows": rows}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
