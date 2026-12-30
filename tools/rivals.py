"""Our live site next to rival prop tools, model sites and design references, all measured the same way (plan 2026-12-30).

    python -m tools.rivals            the table, the D6 line, then a JSON line

Each site gets LOADS plain phone-size page loads in a fresh browser: nothing is clicked, no consent is given and nothing
is disguised. A site that refuses the automated browser is shown as refused and left out, never worked around.
D6 bar (written before any fix): main content shown on our live home in LCP_MAX_MS or less, median of LOADS loads."""
import json
import statistics
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlparse

LOADS, LCP_MAX_MS = 5, 1200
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
                if st in (401, 403, 429, 503) or any(k in m["title"].lower() for k in ("just a moment", "access denied", "attention required", "captcha")):
                    out["refused"] = True
                    cx.close()
                    break
                out["lcp"].append(m["lcp"])
                out["cls"].append(m["cls"])
                if i == 0:
                    out.update(kb=tot["bytes"] // 1024, code_kb=tot["code"] // 1024, requests=tot["n"], hosts=len(tot["hosts"]))
            except Exception as e:
                out.setdefault("errors", []).append(str(e)[:80])
            cx.close()
        b.close()
    if out["lcp"]:
        out.update(lcp_ms=int(statistics.median(out["lcp"])), shift=round(statistics.median(out["cls"]), 3))
    return out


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
        print(json.dumps(one(one_url)))
        return 0
    rows = table()
    us = rows[0]
    print(f"{'site':<16}{'kind':<18}{'weight':>9}{'code':>9}{'other hosts':>13}{'content shown':>15}{'shift':>8}")
    for r in sorted(rows, key=lambda r: (r.get("lcp_ms") is None, r.get("lcp_ms") or 0)):
        if r.get("lcp_ms") is None:
            print(f"{r['name']:<16}{r['kind']:<18}{'refused the automated browser' if r.get('refused') else 'failed to load':>54}")
        else:
            print(f"{r['name']:<16}{r['kind']:<18}{r['kb'] / 1024:>7.1f}MB{r['code_kb']:>7}KB{r['hosts']:>13}{r['lcp_ms'] / 1000:>13.2f} s{r['shift']:>8}")
    ok = us.get("lcp_ms") is not None and us["lcp_ms"] <= LCP_MAX_MS
    rest = sorted(r["lcp_ms"] for r in rows[1:] if r.get("lcp_ms") is not None)
    text = (f"our content shown in {us['lcp_ms'] / 1000:.2f} s (median of {LOADS}); faster than {sum(us['lcp_ms'] < x for x in rest)} of {len(rest)} measured sites, fastest {rest[0] / 1000:.2f} s"
            if us.get("lcp_ms") is not None and rest else "live site could not be measured")
    print(f"D6  {'PASS' if ok else 'FAIL'}  {text}  [bar: <= {LCP_MAX_MS / 1000} s]")
    print(json.dumps({"D6": [ok, text, f"<= {LCP_MAX_MS / 1000} s"], "rows": rows}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
