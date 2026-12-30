"""Design and product card (plan of 2026-12-30). Every bar was written before any fix; each one is pass or fail.

    python -m tools.design_check                          every part, side by side; one line per bar, then a JSON line
    python -m tools.design_check --part=look --size=phone  one part: look, shift, weight, func, signed, empty

The accounts service is always the local stand-in (tests/standin/accounts.py): no request of these checks reaches it.

D1 layout shift, D2 text sizes (text meant to be read: decoration marked aria-hidden is not counted), D3 shapes, D4 page length, D5 first-load code, D7 controls and links, D8 empty states,
D9 story pictures, D10 feature list. D6 (speed on the live site, next to rivals) is tools/rivals.py."""
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).resolve().parents[1] / "tests" / "standin")]
from playwright.sync_api import sync_playwright  # noqa: E402
from accounts import Accounts  # noqa: E402
from site_check import SITE, SIZES, serve, pages  # noqa: E402

SIZES = {k: SIZES[k] for k in ("phone", "desktop")}  # the plan's bars are for phone and desktop

# The bars. Do not move one after seeing a result.
SHIFT_MAX, SIZES_MAX, MIN_PX, SCREENS_MAX, BYTES_MAX, PICS_MIN = 0.05, 10, 12, 8, 200_000, 3
MAIN = ["#/", "#/games", "#/players", "#/props", "#/news", "#/player/5104157"]
EXTRA = ["#/feed", "#/about", "#/account", "#/calls", "#/leaders", "#/check", "#/card"]
SIGNED = ["#/account", "#/feed", "#/calls", "#/leaders", "#/u/test_fan", "#/post/1"]  # opened again by a made-up person who is signed in
FEATURES = [  # the rival prop tools' list, minus what needs paid data: (name, pages to look on, words that prove it)
    ("projections", ["#/player/5104157"], r"points[\s\S]{0,14}\d+\.\d[\s\S]{0,14}season"),
    ("chance over a line", ["#/player/5104157"], r"chance of at least"),
    ("hit rates", ["#/player/5104157"], r"hit rate against a line"),
    ("matchup", ["#/player/5104157"], r"matchup"),
    ("with or without a teammate", ["#/player/5104157"], r"with a teammate off the floor"),
    ("favourites", ["#/player/5104157"], r"my players"),
    ("alerts", ["#/", "#/players", "#/account"], r"alert me while this site is open|alerts on while this site is open"),
    ("public record", ["#/accuracy"], r"live record"),
    ("line check", ["#/check"], r"break-even"),
    ("my card", ["#/card"], r"my card"),
]
ERR = r"Couldn't load this page|nothing at this address|Something went wrong"

LOOK = """(minpx) => {
  const o = {sizes: {}, small: 0, sq: {}, screens: +(document.documentElement.scrollHeight / innerHeight).toFixed(1)};
  const n1 = e => e.tagName.toLowerCase() + (typeof e.className === 'string' && e.className ? '.' + e.className.trim().split(/\\s+/)[0] : '');
  const nm = e => (typeof e.className === 'string' && e.className ? '' : n1(e.parentElement) + '>') + n1(e);
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); let n;
  while (n = w.nextNode()) { const t = n.nodeValue.trim(), e = n.parentElement; if (!t || !e || e.closest('svg,script,style,noscript,[aria-hidden="true"]')) continue;
    const c = getComputedStyle(e), r = e.getBoundingClientRect(); if (!r.width || c.visibility === 'hidden') continue;
    const k = Math.round(parseFloat(c.fontSize) * 2) / 2; o.sizes[k] = (o.sizes[k] || 0) + t.length; if (k < minpx) o.small += t.length; }
  const clipped = e => { const r = e.getBoundingClientRect(); for (let p = e.parentElement; p && p !== document.body; p = p.parentElement) { const c = getComputedStyle(p);
    if ((parseFloat(c.borderTopLeftRadius) || 0) > 0 && c.overflow !== 'visible') { const q = p.getBoundingClientRect();  // a round parent only rounds what reaches its edge
      return r.left <= q.left + 3 || r.right >= q.right - 3; } } return false; };
  for (const e of document.querySelectorAll('#app *, .top *, .nav, .nav *')) {
    if (e.closest('svg') || ['TD', 'TH', 'TR', 'SPAN', 'I', 'B', 'IMG', 'CANVAS', 'IFRAME', 'VIDEO'].includes(e.tagName)) continue;
    if (e.tagName === 'INPUT' && ['checkbox', 'radio', 'range'].includes(e.type)) continue;
    const r = e.getBoundingClientRect(); if (r.width < 60 || r.height < 28) continue;
    const c = getComputedStyle(e); if (c.position === 'sticky' || c.position === 'fixed') continue;
    const [bT, bR, bB, bL] = ['Top', 'Right', 'Bottom', 'Left'].map(s => parseFloat(c['border' + s + 'Width']) > 0 && c['border' + s + 'Style'] !== 'none');
    const corner = (bT || bB) && (bL || bR);  // tiles of a hairline grid share their borders, so each has two or three
    const filled = c.backgroundColor !== 'rgba(0, 0, 0, 0)' && c.backgroundColor !== 'transparent';
    if (!(corner || (filled && r.width < innerWidth - 4))) continue;  // until 2026-12-30 evening a filled box with one to three borders slipped through
    const raw = c.borderTopLeftRadius, rad = parseFloat(raw) || 0, round = raw.includes('%') || rad >= 100;
    if (round ? Math.min(r.width, r.height) > 62 && !raw.includes('%') : !(rad === 16 || rad === 10) && !clipped(e)) o.sq[nm(e)] = (o.sq[nm(e)] || 0) + 1; }
  return o; }"""
PICS = """() => { const p = [...document.querySelectorAll('.n-pic')], d = e => !!(e.dataset.art && e.dataset.art !== '');
  return {n: p.length, designed: p.filter(d).length, first: new Set(p.filter(e => e.getBoundingClientRect().top < innerHeight && d(e)).map(e => e.dataset.art)).size}; }"""
SHIFT = """() => new Promise(r => { let s = 0; new PerformanceObserver(l => { for (const e of l.getEntries()) if (!e.hadRecentInput) s += e.value; })
  .observe({type: 'layout-shift', buffered: true}); setTimeout(() => r(+s.toFixed(3)), 300); })"""
CTRL = """() => [...document.querySelectorAll('#app button, #app [role=button], #app select, #app summary, #app input[type=checkbox], #app input[type=range]')].map((e, i) => {
  const r = e.getBoundingClientRect(), cs = getComputedStyle(e); e.dataset.fx = i;
  return {i, tag: e.tagName, type: e.type || '', cur: !!(e.getAttribute('aria-current') || e.getAttribute('aria-pressed') === 'true' || e.getAttribute('aria-selected') === 'true'),
    vis: r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && !e.disabled && !e.closest('details:not([open]) > *:not(summary)'),
    txt: (e.getAttribute('aria-label') || e.textContent || e.name || e.id || e.className || '').trim().replace(/\\s+/g, ' ').slice(0, 40)}; })"""
SIG = """() => { let s = document.body.innerHTML + [...document.querySelectorAll('textarea,output')].map(e => e.value).join(), h = 0; for (let i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) | 0; const f = window.__fx;
  return [location.hash, s.length, h, Math.round(scrollY), f.n, document.querySelectorAll('dialog[open],details[open],[aria-expanded=true]').length, (document.activeElement || {}).tagName]; }"""
STUB = ("window.__fx={n:0};try{navigator.clipboard.writeText=()=>{__fx.n++;return Promise.resolve()}}catch(e){}window.open=()=>{__fx.n++;return null};try{navigator.share=()=>{__fx.n++;return Promise.resolve()}}catch(e){}"
        "window.confirm=()=>{__fx.n++;return false};window.prompt=()=>{__fx.n++;return null};{const c=URL.createObjectURL;URL.createObjectURL=b=>{__fx.n++;return c.call(URL,b)}}")
SKIP = re.compile(r"^sign out$|install|notif|alert", re.I)  # tests/test_signed_in.py signs out; the rest open a browser prompt


def all_pages():
    return list(dict.fromkeys(pages("all") + EXTRA))


def open_page(page, url, h, wait=1200):
    page.goto("about:blank")
    page.goto(url + h)
    try:
        page.wait_for_selector("#app h1, #app h2, #app table, #app form", state="attached", timeout=9000)
    except Exception:
        pass
    page.wait_for_timeout(wait)


def new_page(b, size, signed=False, stub=False):
    """A page whose accounts service is the stand-in. Signed in, the clock stands an hour before the next game, so calls are open."""
    cx = b.new_context(service_workers="block", reduced_motion="reduce", **SIZES[size])
    up = json.loads((SITE / "data" / "schedule.json").read_text()).get("upcoming") or []
    tip = [datetime.fromisoformat(g["tip"].replace("Z", "+00:00")) for g in up]
    now = min(tip) - timedelta(hours=1) if tip else datetime.now(timezone.utc)
    Accounts(signed_in=signed, profile=signed, games={g["id"]: g["tip"] for g in up}, now=now).install(cx)
    if stub:
        cx.add_init_script(STUB)
    pg = cx.new_page()
    if signed:
        pg.clock.set_fixed_time(now)
    return pg


def part_look(pw, url, size):
    b = pw.chromium.launch(channel="chrome")
    pg, me = new_page(b, size), new_page(b, size, signed=True)
    sizes, sq, small, longest, feats, pics = {}, {}, 0, {}, {}, None
    for h in all_pages() + ["me " + h for h in SIGNED]:
        pg_ = me if h.startswith("me ") else pg
        open_page(pg_, url, h.replace("me ", ""))
        r = pg_.evaluate(LOOK, MIN_PX)
        print(f"look {size} {h}: {len(r['sizes'])} sizes", file=sys.stderr, flush=True)
        for k, v in r["sizes"].items():
            sizes[k] = sizes.get(k, 0) + v
        for k, v in r["sq"].items():
            sq[k] = sq.get(k, 0) + v
        small += r["small"]
        longest[h] = r["screens"]
        if h == "#/news":
            pics = pg.evaluate(PICS)
    # alerts are offered once someone follows a player, so the feature list is read by a visitor who follows one
    pg.context.grant_permissions(["notifications"])
    pg.evaluate("localStorage.setItem('tipoff-follow', '[\"5104157\"]')")
    for name, hs, rx in FEATURES:
        feats[name] = False
        for h in hs:
            open_page(pg, url, h, 900)
            if re.search(rx, pg.evaluate("document.querySelector('#app').innerText"), re.I):
                feats[name] = True
                break
    return {"sizes": sizes, "small": small, "sq": sq, "screens": longest, "features": feats, "pics": pics}


def part_shift(pw, url, size):
    b = pw.chromium.launch(channel="chrome")
    out = {}
    for h in MAIN:
        cx = b.new_context(service_workers="block", **SIZES[size])  # a first visit: nothing stored
        pg = cx.new_page()
        open_page(pg, url, h, 3000)
        out[h] = pg.evaluate(SHIFT)
        cx.close()
    return out


def part_weight(pw, url, size):
    b = pw.chromium.launch(channel="chrome")
    pg = b.new_context(service_workers="block", **SIZES["desktop"]).new_page()
    open_page(pg, url, "#/", 1500)
    n = pg.evaluate("performance.getEntriesByType('resource').filter(r => /\\.(js|css)(\\?|$)/.test(r.name) && r.name.startsWith(location.origin)).reduce((a, r) => a + r.decodedBodySize, 0)")
    return {"bytes": n}


def part_signed(pw, url, size):
    """The same as part_func, on the pages that change once someone is signed in."""
    return part_func(pw, url, size, signed=True)


def part_func(pw, url, size, slice_=(0, 1), signed=False):
    """Press every visible control (up to 45 a page) and follow every internal link (3 per kind of page)."""
    pg = new_page(pw.chromium.launch(channel="chrome"), size, signed, stub=True)
    pg.set_default_timeout(10000)
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:140]))
    out = {"pages": 0, "controls": 0, "dead": [], "errors": [], "links": 0, "bad_links": [], "error_pages": []}
    mine = SIGNED if signed else [h for i, h in enumerate(all_pages()) if i % slice_[1] == slice_[0]]
    links = set()
    for h in mine:
        errs.clear()
        open_page(pg, url, h)
        out["pages"] += 1
        txt = pg.evaluate("document.querySelector('#app').innerText")
        if re.search(ERR, txt):
            out["error_pages"].append(h)
        links |= set(pg.evaluate("[...new Set([...document.querySelectorAll('a[href^=\"#/\"]')].map(x => x.getAttribute('href')))]"))
        seen = set()
        for c in [c for c in pg.evaluate(CTRL) if c["vis"]]:
            key = (c["tag"], c["txt"])
            if key in seen or len(seen) >= 45 or SKIP.search(c["txt"]):
                continue
            seen.add(key)
            try:
                if pg.evaluate("location.hash") != h:
                    open_page(pg, url, h, 900)
                    pg.evaluate(CTRL)
                el = pg.locator(f'[data-fx="{c["i"]}"]').first
                if not el.count() or not el.is_visible():
                    continue
                s0, was = pg.evaluate(SIG), None
                if c["tag"] == "SELECT":
                    opts, was = el.evaluate("e => [[...e.options].map(o => o.value), e.value]")
                    if len(opts) < 2:
                        continue
                    el.select_option(opts[1] if el.evaluate("e => e.selectedIndex") == 0 else opts[0])
                elif c["type"] == "range":
                    el.evaluate("e => { e.value = (+e.max + +e.min) / 2 + +(e.step || 1); e.dispatchEvent(new Event('input', {bubbles: true})); e.dispatchEvent(new Event('change', {bubbles: true})); }")
                else:
                    el.click(timeout=2500)
                pg.wait_for_timeout(300)
                out["controls"] += 1
                if pg.evaluate(SIG) == s0 and not c["cur"]:
                    out["dead"].append(f'{h} {c["tag"].lower()} "{c["txt"]}"')
                if was is not None and el.count():
                    el.select_option(was)  # filters must not pile up: the next one would have nothing left to change
                pg.keyboard.press("Escape")
            except Exception as e:
                out["errors"].append(f'{h} {c["tag"].lower()} "{c["txt"]}": {str(e)[:70]}')
        if errs:
            out["errors"] += [f"{h} script: {e}" for e in dict.fromkeys(errs)][:3]
    groups = {}
    for link in sorted(links):
        groups.setdefault(re.sub(r"^(#/(?:player|game|team|news|post|u|ask|compare)/)[^/]+.*", r"\1*", link), []).append(link)
    for link in sorted(x for k, v in groups.items() for x in v[:(3 if "*" in k else 99)]):
        errs.clear()
        open_page(pg, url, link, 700)
        out["links"] += 1
        t = pg.evaluate("document.querySelector('#app').innerText")
        if re.search(ERR, t) or len(t.split()) < 12 or errs:
            out["bad_links"].append(link)
    return out


def part_empty(pw, url, size):
    """Community and calls pages with their data missing: each must still say something useful."""
    b = pw.chromium.launch(channel="chrome")
    cx = b.new_context(service_workers="block", reduced_motion="reduce", **SIZES[size])
    cx.route(re.compile(r"supabase\.co|/data/(leaders|feed)\.json"), lambda r: r.abort())
    pg = cx.new_page()
    errs, bad = [], {}
    pg.on("pageerror", lambda e: errs.append(str(e)[:120]))
    for h in ("#/feed", "#/calls", "#/leaders", "#/account", "#/u/nobody", "#/post/none"):
        errs.clear()
        open_page(pg, url, h, 2500)
        t = pg.evaluate("document.querySelector('#app').innerText")
        why = ("script error" if errs else "error page" if re.search(ERR, t) else "says nothing" if len(t.split()) < 12
               else "shows undefined" if re.search(r"\bundefined\b|\bNaN\b|\[object ", t) else "no heading" if not pg.query_selector("#app h1, #app h2") else "")
        if why:
            bad[h] = why
    return bad


PARTS = {"look": part_look, "shift": part_shift, "weight": part_weight, "func": part_func, "signed": part_signed, "empty": part_empty}


def run_part(part, size, slice_=None):
    """Print one part's result as JSON, then leave at once: closing Chrome can hang for minutes after the work is done."""
    _, url = serve()
    with sync_playwright() as pw:
        out = PARTS[part](pw, url, size, slice_) if slice_ else PARTS[part](pw, url, size)
        print(json.dumps(out), flush=True)
        os._exit(0)


def card():
    """All parts side by side (each its own process), then the bars. Returns {bar: (ok, text)}."""
    jobs = [("look", s, None) for s in SIZES] + [("shift", s, None) for s in SIZES] + [("weight", "desktop", None), ("empty", "phone", None)]
    jobs += [("func", s, f"{i}/3") for s in SIZES for i in range(3)] + [("signed", s, None) for s in SIZES]

    def go(j):
        cmd = [sys.executable, "-m", "tools.design_check", f"--part={j[0]}", f"--size={j[1]}"] + ([f"--slice={j[2]}"] if j[2] else [])
        r = subprocess.run(cmd, capture_output=True, text=True, cwd=str(SITE.parent), timeout=1500)
        try:
            return json.loads(r.stdout.strip().splitlines()[-1])
        except Exception:
            return {"failed": (r.stderr or r.stdout)[-300:]}
    with ThreadPoolExecutor(6) as ex:
        res = list(ex.map(go, jobs))
    broke = [f"{j[0]} {j[1]}: {r['failed']}" for j, r in zip(jobs, res) if "failed" in r]
    if broke:
        raise SystemExit("design_check part failed:\n" + "\n".join(broke))
    got = {}
    for j, r in zip(jobs, res):
        got.setdefault(j[0], {}).setdefault(j[1], []).append(r)
    look = {s: v[0] for s, v in got["look"].items()}
    out = {}
    worst = max(((v, f"{s} {h}") for s, d in got["shift"].items() for h, v in d[0].items()), default=(0, ""))
    out["D1"] = (worst[0] <= SHIFT_MAX, f"worst layout shift {worst[0]} ({worst[1]})", f"<= {SHIFT_MAX} on first load of {len(MAIN)} main pages")
    ns = {s: len(d["sizes"]) for s, d in look.items()}
    small = sum(d["small"] for d in look.values())
    out["D2"] = (max(ns.values()) <= SIZES_MAX and not small, f"text sizes: {', '.join(f'{s} {n}' for s, n in ns.items())}; characters under {MIN_PX}px: {small}", f"<= {SIZES_MAX} sizes, none under {MIN_PX}px")
    sq = {}
    for d in look.values():
        for k, v in d["sq"].items():
            sq[k] = sq.get(k, 0) + v
    top = sorted(sq.items(), key=lambda x: -x[1])[:5]
    out["D3"] = (not sq, f"{len(sq)} kinds of box off the three shapes" + (f" ({', '.join(k for k, _ in top)})" if sq else ""), "0: every box 60x28 or more is 999, 16 or 10")
    scr = sorted(look["phone"]["screens"].items(), key=lambda x: -x[1])
    over = [f"{h} {v}" for h, v in scr if v > SCREENS_MAX]
    out["D4"] = (not over, f"{len(over)} pages over {SCREENS_MAX} phone screens" + (f" ({', '.join(over[:4])})" if over else f"; longest {scr[0][0]} {scr[0][1]}"), f"none over {SCREENS_MAX}")
    nb = got["weight"]["desktop"][0]["bytes"]
    out["D5"] = (nb <= BYTES_MAX, f"first-load code {nb} bytes", f"<= {BYTES_MAX}")
    f = {k: sum(len(r[k]) if isinstance(r[k], list) else r[k] for part in ("func", "signed") for rs in got[part].values() for r in rs) for k in ("pages", "controls", "dead", "errors", "links", "bad_links", "error_pages")}
    ex_ = [x for part in ("func", "signed") for rs in got[part].values() for r in rs for x in (r["dead"] + r["errors"] + r["bad_links"] + r["error_pages"])][:4]
    mine = sum(r["controls"] for rs in got["signed"].values() for r in rs)
    out["D7"] = (not (f["dead"] or f["errors"] or f["bad_links"] or f["error_pages"]) and mine > 0,
                 f"{f['controls']} controls pressed, {f['dead']} did nothing, {f['errors']} errors; {f['links']} links followed, {f['bad_links']} bad; "
                 f"{f['error_pages']} error pages; {mine} of the controls signed in" + (f" ({'; '.join(ex_)})" if ex_ else ""),
                 "0 dead, 0 errors, 0 bad links, phone and desktop, signed out and signed in")
    bad = got["empty"]["phone"][0]
    out["D8"] = (not bad, f"{len(bad)} of 6 community pages fail without their data" + (f" ({', '.join(f'{h} {w}' for h, w in bad.items())})" if bad else ""), "0")
    p = look["desktop"]["pics"] or {"n": 0, "designed": 0, "first": 0}
    out["D9"] = (p["n"] > 0 and p["designed"] == p["n"] and p["first"] >= PICS_MIN, f"{p['designed']} of {p['n']} story pictures designed; {p['first']} kinds on the first News screen", f"all, and {PICS_MIN}+ kinds")
    ft = look["phone"]["features"]
    miss = [k for k, v in ft.items() if not v]
    out["D10"] = (not miss, f"{len(ft) - len(miss)} of {len(ft)} features" + (f" (missing: {', '.join(miss)})" if miss else ""), f"all {len(ft)}")
    return out


def main(argv):
    arg = {a.split("=")[0].lstrip("-"): a.split("=")[1] for a in argv if "=" in a}
    if "part" in arg:
        sl = tuple(int(x) for x in arg["slice"].split("/")) if "slice" in arg else None
        run_part(arg["part"], arg.get("size", "phone"), sl)
    c = card()
    for k, (ok, text, bar) in c.items():
        print(f"{k:<4}{'PASS' if ok else 'FAIL'}  {text}  [bar: {bar}]")
    print(f"design and product: {sum(ok for ok, _, _ in c.values())} of {len(c)} bars met (D6, speed against rivals, is in tools/rivals.py)")
    print(json.dumps({k: [ok, text, bar] for k, (ok, text, bar) in c.items()}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
