"""UX gate from the plan's "Definition of 10". Prints PASS/FAIL per item, exits 1 on any FAIL.
Run: ~/.venvs/tipoff/bin/python tools/ux_check.py [--ci]"""
import os
import sys
from contextlib import nullcontext
sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
from playwright.sync_api import sync_playwright  # noqa: E402
from site_check import SITE, SIZES, QUIET, serve, json  # noqa: E402

# JS+CSS bytes on home, measured 2026-11-29 at BUDGET_BASE; budget is 80% of it.
BASE_BYTES = 303305  # raw JS+CSS bytes of site/js/*.js + styles.css
BUDGET = int(BASE_BYTES * 0.8)
SHIFT_MAX = 0.05  # same bar as tools/design_check.py D1
SHIFT_PAGES = ["#/", "#/games", "#/players", "#/props", "#/news", "#/player/5104157"]

TEXT = """() => {
  const fams = {}, small = [], wide = new Set();
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n; n = w.nextNode();) {
    if (!n.nodeValue.trim()) continue;
    const e = n.parentElement; if (!e || e.closest('script,style,noscript')) continue;
    const r = e.getBoundingClientRect(), cs = getComputedStyle(e);
    if (!r.width || !r.height || cs.visibility === 'hidden' || cs.display === 'none' || +cs.opacity === 0) continue;
    if (e.closest('details:not([open])') && !e.closest('summary')) continue;
    const f = cs.fontFamily.split(',')[0].replace(/["']/g, '').trim();
    fams[f] = (fams[f] || 0) + 1;
    if (cs.fontStretch !== '100%' && cs.fontStretch !== 'normal') wide.add(cs.fontStretch);
    const s = parseFloat(cs.fontSize);
    if (s < 12) small.push(e.tagName.toLowerCase() + (e.className && typeof e.className === 'string' ? '.' + e.className.split(' ')[0] : '') + ' ' + s + 'px');
  }
  const loaded = [...document.fonts].filter(x => x.status === 'loaded').map(x => x.family.replace(/["']/g, ''));
  return {fams, small: small.slice(0, 4), nsmall: small.length, wide: [...wide], loaded};
}"""
SECTIONS = """() => {
  // visible top-level blocks of the page: sections and open <details>, none inside a closed <details>
  const ok = e => e.offsetHeight && !e.closest('details:not([open])') && !e.parentElement.closest('section');
  const secs = [...document.querySelectorAll('#app section')].filter(ok);
  const dets = [...document.querySelectorAll('#app details[open]')].filter(e => ok(e) && !e.closest('section'));
  return secs.length + dets.length;
}"""
TAPS = """() => {
  const bad = [];
  for (const e of document.querySelectorAll('a[href],button,[role=button],summary')) {
    const r = e.getBoundingClientRect(), cs = getComputedStyle(e);
    if (!r.width || !r.height || cs.visibility === 'hidden' || e.closest('details:not([open])') && e.tagName !== 'SUMMARY') continue;
    if (e.tagName === 'A' && cs.display === 'inline' && e.closest('p,li,span:not(.pill)') && e.closest('p')) continue;
    const m = Math.min(r.width, r.height);
    if (m < 44) bad.push((e.tagName.toLowerCase() + (typeof e.className === 'string' && e.className ? '.' + e.className.split(' ')[0] : '')) + ' ' + Math.round(m) + 'px');
  }
  return bad;
}"""
FIRST = """() => {
  // Tonight board (2026-12-05 redesign): the game ticker and the first board rows on the first phone screen, the record on the page
  const vh = 844, q = s => { const e = document.querySelector(s); if (!e) return false; const r = e.getBoundingClientRect(); return r.top < vh && r.bottom > 0; };
  return {ticker: q('#ticker .tk'), board: q('#board tbody tr'), rec: !!document.querySelector('[data-record]')};
}"""


def load(page, url, hsh):
    page.goto(url + hsh)
    page.wait_for_load_state("networkidle")
    page.wait_for_function("() => document.querySelector('#app') && !document.querySelector('#app .sk') && document.querySelector('#app').children.length")
    page.add_style_tag(content=QUIET)
    page.wait_for_timeout(150)


def main(argv):
    sched = json.loads((SITE / "data" / "schedule.json").read_text())
    gid = (sched.get("upcoming") or sched.get("recent") or [{}])[0].get("id")
    pages = ["#/", f"#/game/{gid}", "#/accuracy", "#/players"]
    res = {k: [] for k in ["fonts", "min text", "sections", "first screen", "tap targets", "console", "bytes", "fcp", "content", "lcp", "jargon", "inline", "shift"]}
    httpd, url = serve()
    with nullcontext(sync_playwright().start()) as p:  # never closed: closing Chrome hung for minutes twice on 2026-12-30
        browser = p.chromium.launch(**({} if "--ci" in argv else {"channel": "chrome"}))
        for size, opts in SIZES.items():
            ctx = browser.new_context(service_workers="block", **opts)
            page = ctx.new_page()
            errs = []
            page.on("console", lambda m: m.type == "error" and "404" not in m.text and not (m.location or {}).get("url", "").startswith("https://cdn.nba.com/") and errs.append(m.text[:80]))
            page.on("pageerror", lambda e: errs.append(str(e)[:80]))
            for h in pages:
                load(page, url, h)
                t = page.evaluate(TEXT)
                fams = set(t["fams"])
                if len(fams) > 2 or not fams <= {"Inter", "ui-monospace"}:  # v2 (2026-12-11): Inter plus the system mono for labels
                    res["fonts"].append(f"{size} {h}: {sorted(fams)}")
                if t["wide"]:
                    res["fonts"].append(f"{size} {h}: font-stretch {t['wide']}")
                if t["loaded"] and "Inter" not in set(t["loaded"]):
                    res["fonts"].append(f"{size} {h}: web fonts not loaded {t['loaded']}")
                if t["nsmall"]:
                    res["min text"].append(f"{size} {h}: {t['nsmall']}x {t['small'][0]}")
                if h.startswith("#/game"):
                    n = page.evaluate(SECTIONS)
                    if n > 5:
                        res["sections"].append(f"{size}: {n} open")
                if size == "phone":
                    bad = page.evaluate(TAPS)
                    if bad:
                        res["tap targets"].append(f"{h} " + ", ".join(bad[:5]) + (f" (+{len(bad)-5})" if len(bad) > 5 else ""))
                if h in ("#/", f"#/game/{gid}"):
                    txt = page.evaluate("document.getElementById('app').innerText")
                    if "psychological layer" in txt.lower():
                        res["jargon"].append(f"{size} {h}: 'psychological layer'")
                    miss = page.evaluate("[...document.querySelectorAll('[data-term]')].filter(e => !e.title).length")
                    if miss:
                        res["jargon"].append(f"{size} {h}: {miss} [data-term] without title")
                if size == "phone" and h == "#/":
                    f = page.evaluate(FIRST)
                    for k, msg in (("ticker", "no game ticker"), ("board", "no board rows"), ("rec", "[data-record] missing")):
                        if not f[k]:
                            res["first screen"].append(msg)
            res["console"] += [f"{size}: {e}" for e in errs[:3]]
            ctx.close()
        # bytes on home (desktop, fresh context)
        ctx = browser.new_context(service_workers="block", **SIZES["desktop"])
        pg = ctx.new_page()
        load(pg, url, "#/")
        total = [pg.evaluate("performance.getEntriesByType('resource').filter(r => /\\.(js|css)(\\?|$)/.test(r.name) && r.name.startsWith(location.origin)).reduce((a, r) => a + r.decodedBodySize, 0)")]
        res["bytes"] = [] if total[0] <= BUDGET else [f"{total[0]} > budget {BUDGET}"]
        bytes_now = total[0]; ctx.close()
        # layout shift on a first visit (plan 2026-12-30, bar D1): nothing may jump while a main page loads
        worst = 0
        for size, opts in SIZES.items():
            for h in SHIFT_PAGES:
                ctx = browser.new_context(service_workers="block", **opts)
                pg = ctx.new_page(); pg.goto(url + h); pg.wait_for_load_state("networkidle"); pg.wait_for_timeout(1500)
                s = pg.evaluate("new Promise(r => { let s = 0; new PerformanceObserver(l => { for (const e of l.getEntries()) if (!e.hadRecentInput) s += e.value; }).observe({type: 'layout-shift', buffered: true}); setTimeout(() => r(s), 300); })")
                worst = max(worst, s)
                if s > SHIFT_MAX:
                    res["shift"].append(f"{size} {h}: {s:.3f}")
                ctx.close()
        # FCP, phone, 4x CPU throttle
        ctx = browser.new_context(service_workers="block", **SIZES["phone"])
        pg = ctx.new_page()
        cdp = ctx.new_cdp_session(pg); cdp.send("Emulation.setCPUThrottlingRate", {"rate": 4})
        # time until the page shows real content instead of "Loading…" (first paint alone can be the placeholder)
        pg.add_init_script("new MutationObserver((m, o) => { const a = document.getElementById('app'); if (a && a.firstElementChild && !a.querySelector('.loading')) { window.__ready = performance.now(); o.disconnect(); } }).observe(document, {childList: true, subtree: true})")
        pg.goto(url + "#/"); pg.wait_for_load_state("networkidle")
        fcp = pg.evaluate("performance.getEntriesByName('first-contentful-paint')[0]?.startTime ?? -1")
        if not 0 <= fcp <= 1500:
            res["fcp"].append(f"{fcp:.0f}ms > 1500")
        lcp = pg.evaluate("new Promise(r => { let v = -1; new PerformanceObserver(l => { for (const e of l.getEntries()) v = e.startTime; }).observe({type: 'largest-contentful-paint', buffered: true}); setTimeout(() => r(v), 300); })")
        if not 0 <= lcp <= 1500:
            res["lcp"].append(f"{lcp:.0f}ms > 1500")
        ready = pg.evaluate("window.__ready ?? -1")
        if not 0 <= ready <= 1000:
            res["content"].append(f"{ready:.0f}ms > 1000")
    httpd.shutdown()
    # no style attributes in markup (2026-12-05 terminal plan: style=" <= 5; the CSS size target was dropped by the owner)
    import glob
    n_inl = sum(open(f).read().count('style="') for f in glob.glob(str(SITE / "js" / "*.js")))
    if n_inl > 5:
        res["inline"].append(f"{n_inl} style attributes in site/js")
    names = {"fonts": "fonts", "min text": "min text >=12px", "sections": "game open sections <=5", "first screen": "phone first screen",
             "tap targets": "tap targets", "console": "console errors", "bytes": f"bytes ({bytes_now})", "fcp": f"fcp ({fcp:.0f}ms)", "content": f"content ({ready:.0f}ms)", "lcp": f"largest paint ({lcp:.0f}ms)", "jargon": "jargon", "shift": f"layout shift ({worst:.3f})", "inline": f"inline styles ({n_inl})"}
    fail = 0
    for k, v in res.items():
        fail += bool(v)
        print(("FAIL " if v else "PASS ") + names[k] + (": " + "; ".join(v[:4]) if v else ""))
    return 1 if fail else 0


if __name__ == "__main__":
    code = main(sys.argv[1:])
    sys.stdout.flush()
    os._exit(code)
