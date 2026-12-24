"""Objective scorecard for the site and the model (plan 2026-12-19). Every bar was written before any fix.

    python -m tools.rate              full card (runs ux_check, site_check and pytest; about 6 minutes)
    python -m tools.rate --quick      skips the browser checks and pytest (marked "skipped", left out of the average)

Website: S1-S10. Model: M1-M9, where 10 means proven ahead of the market (t >= 2 over games), 8 ahead (t 0.5-2),
5 level (|t| < 0.5), 3 behind (t -0.5 to -2), 1 proven behind; internal targets score 10 when met. Categories that
cannot be measured are shown as pending or not measured and left out of the averages, never guessed.
"""
import glob
import json
import math
import re
import subprocess
import sys
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
LIVE = "https://sykofn.github.io/tipoff-numbers/"
PY = sys.executable
PHONE_WORDS = 120  # S6 bar: words on the first phone screen


def get(url, timeout=60):
    req = urllib.request.Request(url, headers={"User-Agent": "tipoff-rate"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def band(t):
    if t is None:
        return None
    return 10 if t >= 2 else 8 if t >= 0.5 else 5 if t > -0.5 else 3 if t > -2 else 1


def tstat(xs):
    n = len(xs)
    if n < 20:
        return None, n
    m = sum(xs) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1))
    return (round(m / (sd / math.sqrt(n)), 2) if sd else 0.0), n


def run(cmd, timeout=900):
    try:
        return subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=timeout).stdout
    except Exception as e:  # noqa: BLE001
        return f"ERROR {e}"


def site_and_tests():
    """The whole site check (every size, main and Lab pages) and the whole test suite, as independent parts, four at a time.
    A part that dies counts as a problem: silence must never read as a pass."""
    from concurrent.futures import ThreadPoolExecutor
    sys.path.insert(0, str(ROOT / "tools"))
    from site_check import SIZES
    files = sorted(str(f.relative_to(ROOT)) for f in (ROOT / "tests").glob("test_*.py"))
    half = len(files) // 2
    jobs = [("site", [PY, "-m", "tools.site_check", f"--size={s}", f"--pages={p}"]) for p in ("main", "lab") for s in SIZES]
    jobs += [("tests", [PY, "-m", "pytest", "-q", *part]) for part in (files[:half], files[half:])]

    def one(job):
        try:
            r = subprocess.run(job[1], cwd=ROOT, capture_output=True, text=True, timeout=900)
            out, code = r.stdout, r.returncode
        except subprocess.TimeoutExpired:
            out, code = "", "timeout"
        if job[0] == "site" and (code or not out.strip()):
            out += f"\nERROR {' '.join(job[1][3:])} stopped (exit {code}), counts as an axe problem"
        return job[0], out, code

    with ThreadPoolExecutor(4) as ex:
        res = list(ex.map(one, jobs))
    site = "\n".join(o for k, o, _ in res if k == "site")
    tails = [(o.strip().splitlines() or ["no output"])[-1] for k, o, _ in res if k == "tests"]
    bad = any(c for k, _, c in res if k == "tests")
    return site, ("failed: " if bad else "") + " + ".join(tails)


# ---------------------------------------------------------------- website
def s1_s10_runs():
    """Update and test runs over the last 14 days from the public GitHub API."""
    since = (datetime.now(timezone.utc) - timedelta(days=14)).date().isoformat()
    runs = []
    for page in range(1, 30):
        d = json.loads(get(f"https://api.github.com/repos/SYKOfn/tipoff-numbers/actions/runs?per_page=100&page={page}&created=%3E%3D{since}"))
        runs += d.get("workflow_runs", [])
        if len(d.get("workflow_runs", [])) < 100:
            break
    up = [r for r in runs if r["name"] == "update" and r["conclusion"] in ("success", "failure")]
    ok = [r for r in up if r["conclusion"] == "success"]
    ts = sorted(datetime.fromisoformat(r["created_at"].replace("Z", "+00:00")) for r in ok)
    gap = max(((b - a).total_seconds() / 60 for a, b in zip(ts, ts[1:])), default=None)
    tests = [r for r in runs if r["name"] == "tests" and r["conclusion"] in ("success", "failure")]
    tok = sum(r["conclusion"] == "success" for r in tests) / len(tests) if tests else None
    return (len(ok) / len(up) if up else None), gap, len(up), tok, len(tests)


def psi(path, strat="mobile"):
    url = ("https://www.googleapis.com/pagespeedonline/v5/runPagespeed?url=" + urllib.request.quote(LIVE + path, safe="")
           + f"&strategy={strat}&category=performance&category=accessibility&category=seo")
    try:
        d = json.loads(get(url, timeout=150))
    except Exception:  # noqa: BLE001  quota or network: pending, not a score
        return None
    if "lighthouseResult" not in d:
        return None
    return {k: round(v["score"] * 100) for k, v in d["lighthouseResult"]["categories"].items()}


def sitemap_sample():
    """5 URLs per static page type: 200, title, description, valid JSON-LD."""
    locs = re.findall(r"<loc>([^<]+)</loc>", get(LIVE + "sitemap.xml"))
    by = {}
    for u in locs:
        m = re.search(r"/s/([a-z])/", u)
        if m:
            by.setdefault(m.group(1), []).append(u)
    good, total, bad = 0, 0, []
    for k, us in sorted(by.items()):
        for u in us[:5]:
            total += 1
            try:
                h = get(u)
                blob = re.search(r'<script type="application/ld\+json">(.*?)</script>', h, re.S)
                ok = ("<title>" in h and 'name="description"' in h and blob and json.loads(blob.group(1)).get("@type"))
            except Exception:  # noqa: BLE001
                ok = False
            good += bool(ok)
            if not ok:
                bad.append(k)
    return len(locs), good, total, sorted(set(bad))


def phone_fit():
    """S6: words on the first phone screen (home, a player page), the player search on the first screen, props chances."""
    sys.path.insert(0, str(ROOT / "tools"))
    from playwright.sync_api import sync_playwright
    from site_check import SIZES, serve
    sched = json.loads((ROOT / "site" / "data" / "schedule.json").read_text())
    players = json.loads((ROOT / "site" / "data" / "players.json").read_text())
    pid = next((p["id"] for p in players if p.get("next_pts") is not None), players[0]["id"])
    words_js = """() => { let n = 0; const w = document.createTreeWalker(document.getElementById('app'), NodeFilter.SHOW_TEXT);
      for (let t; t = w.nextNode();) { const e = t.parentElement; if (!t.nodeValue.trim() || !e.offsetParent) continue;
        const r = e.getBoundingClientRect(); if (r.width <= 1 || r.height <= 1 || r.left >= innerWidth || r.right <= 0) continue;  // screen-reader-only or scrolled off to the side: not visible
        if (r.top < innerHeight && r.bottom > 0) n += t.nodeValue.trim().split(/\\s+/).length; } return n; }"""
    out = {}
    httpd, url = serve()
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(channel="chrome")
            ctx = b.new_context(service_workers="block", **SIZES["phone"])
            pg = ctx.new_page()
            for name, h in (("home", "#/"), ("player", f"#/player/{pid}")):
                pg.goto(url + h)
                pg.wait_for_load_state("networkidle")
                pg.wait_for_timeout(600)
                out[name] = pg.evaluate(words_js)
                if name == "home":
                    out["search"] = pg.evaluate("(() => { const e = document.querySelector('.hero-q'); if (!e) return false; const r = e.getBoundingClientRect(); return r.top < innerHeight && r.bottom > 0; })()")
            pg.goto(url + "#/props")
            pg.wait_for_load_state("networkidle")
            pg.wait_for_timeout(600)
            out["props"] = pg.evaluate("document.querySelectorAll('#app table tbody tr').length > 0 && /\\d%/.test(document.getElementById('app').innerText)")
            b.close()
    finally:
        httpd.shutdown()
    out["upcoming"] = bool(sched.get("upcoming"))
    return out


def source_checks():
    js = "".join(Path(f).read_text() for f in glob.glob(str(ROOT / "site" / "js" / "*.js")))
    wf = {Path(f).name: Path(f).read_text() for f in glob.glob(str(ROOT / ".github" / "workflows" / "*.yml"))}
    idx = (ROOT / "site" / "index.html").read_text()
    trust = {"misses page": "#/misses" in js, "t statistic": "not luck" in js, "AI label": "AI-assisted" in js, "frozen at tip-off": "frozen" in js}
    legal = {"18+": "18+" in js, "privacy section": 'id="privacy"' in js, "help line": "jugarbien.es" in js and "${HELP}" in js,
             "predictions-only wording": "not advice" in js}
    uses = [u for s in wf.values() for u in re.findall(r"uses:\s*(\S+)", s)]
    sec = {"no input pasted into a script": not any("${{ github.event.inputs" in line for s in wf.values() for line in s.splitlines() if "run:" in line),
           "actions pinned by SHA": all(re.search(r"@[0-9a-f]{40}$", u) for u in uses),
           "permissions in every workflow": all("permissions:" in s for s in wf.values()),
           "CSP on the app": "Content-Security-Policy" in idx}
    return trust, legal, sec


# ---------------------------------------------------------------- model
def model_rows():
    import pandas as pd
    from pipeline.oddsapi import norm_name
    box = pd.read_csv(ROOT / "data/history/players_2027.csv", dtype={"game_id": str, "player_id": str})
    act = {(r.game_id, r.player_id): r for r in box.itertuples() if not pd.isna(r.min) and r.min > 0}
    G = pd.read_csv(ROOT / "data/history/games.csv", dtype={"game_id": str}).set_index("game_id")
    L = pd.read_csv(ROOT / "data/props/lines.csv", dtype={"game_id": str})
    L = L[L.book == "pinnacle"]
    E = pd.read_csv(ROOT / "data/props/espn_lines.csv", dtype={"game_id": str})
    pg, gm, mins, rng = {}, {"margin": [], "total": []}, [], [0, 0]
    for f in glob.glob(str(ROOT / "data/predictions/2027/*.json")):
        g = json.load(open(f))
        gid, tip = str(g["game_id"]), g["tip"]
        if not g.get("frozen") or tip < "2026-11-26" or gid not in G.index or pd.isna(G.loc[gid].home_pts):
            continue
        r, e = G.loc[gid], g["payload"]["est"]
        pin = (g.get("books_last") or {}).get("pinnacle") or {}
        mk = pin if pin.get("total") else (g.get("odds_last") or {})
        if mk.get("total") is not None and mk.get("spread_home") is not None:
            mg, tot = r.home_pts - r.away_pts, r.home_pts + r.away_pts
            gm["margin"].append(abs(-mk["spread_home"] - mg) - abs(e["margin"] - mg))
            gm["total"].append(abs(mk["total"] - tot) - abs(e["total"] - tot))
        tz = tip.replace("Z", "+00:00")
        l = L[(L.game_id == gid) & (L.fetched_at < tz)].sort_values("fetched_at").drop_duplicates(["player", "stat"], keep="last")
        pl = {(norm_name(p), s): v for p, s, v in zip(l.player, l.stat, l.line)}
        d = E[(E.game_id == gid) & (E.fetched_at < tz)].sort_values("fetched_at").drop_duplicates(["player", "stat"], keep="last")
        for p, s, v in zip(d.player, d.stat, d.line):
            pl.setdefault((norm_name(p), s), v)
        for side in ("home", "away"):
            ps = [p for p in g["payload"]["players"][side] if not p.get("out")]
            top9 = {p["id"] for p in sorted(ps, key=lambda p: -(p.get("min") or 0))[:9]}
            for p in ps:
                a = act.get((gid, str(p.get("id"))))
                if a is None:
                    continue
                if tip >= "2026-12-06" and p["id"] in top9 and p.get("min") is not None:
                    mins.append(a.min - p["min"])
                for st in ("pts", "reb", "ast", "tpm", "pra"):
                    y = (a.pts + a.reb + a.ast) if st == "pra" else getattr(a, st)
                    band_ = (p.get("rng") or {}).get(st)
                    if band_ and not pd.isna(y) and tip >= "2026-12-05":  # current range rule since 12-05 (model_plan, M7 check)
                        rng[0] += band_[0] <= y <= band_[1]
                        rng[1] += 1
                    ln = pl.get((norm_name(p["name"]), st))
                    if ln is not None and p.get(st) is not None:
                        pg.setdefault(st, {}).setdefault(gid, []).append(abs(ln - y) - abs(p[st] - y))
    per = {st: tstat([sum(x) / len(x) for x in v.values()]) for st, v in pg.items()}
    return per, {k: tstat(v) for k, v in gm.items()}, (sum(mins) / len(mins) if mins else None, len(mins)), rng


def clv():
    """Closing-line movement on DraftKings (via ESPN) since 2026-12-15, where our opening projection had a side."""
    import pandas as pd
    from pipeline.oddsapi import norm_name
    O = pd.read_csv(ROOT / "data/props/ours_at_lines.csv", dtype={"game_id": str})
    E = pd.read_csv(ROOT / "data/props/espn_lines.csv", dtype={"game_id": str})
    E = E[E.fetched_at >= "2026-12-15"].copy()
    E["k"], O["k"] = E.player.map(norm_name), O.name.map(norm_name)
    op = O[O.phase == "open"].sort_values("ours_at").drop_duplicates(["game_id", "k", "stat"], keep="first")
    es = E.sort_values("fetched_at")
    m = (op.merge(es.drop_duplicates(["game_id", "k", "stat"], keep="first")[["game_id", "k", "stat", "line"]], on=["game_id", "k", "stat"])
           .merge(es.drop_duplicates(["game_id", "k", "stat"], keep="last")[["game_id", "k", "stat", "line"]], on=["game_id", "k", "stat"], suffixes=("_o", "_c")))
    m = m[(m.mu - m.line_o).abs() >= 0.5]
    mv = (m.line_c - m.line_o) * (m.mu > m.line_o).map({True: 1, False: -1})
    w = m.assign(w=(mv > 0).astype(int) - (mv < 0).astype(int)).groupby("game_id").w.mean().tolist()
    days = E.fetched_at.str[:10].nunique()
    return len(m), days, (mv > 0).mean() if len(m) else 0, (mv < 0).mean() if len(m) else 0, tstat(w)[0]


# ---------------------------------------------------------------- card
def main(argv):
    quick = "--quick" in argv
    card = []  # (section, id, name, measured, bar, score or None)

    def add(sec, cid, name, measured, bar, score):
        card.append((sec, cid, name, measured, bar, score))

    ok, gap, n_up, tok, n_t = s1_s10_runs()
    add("site", "S1", "Data reliability", f"{ok:.1%} of {n_up} update runs, longest gap {gap:.0f} min", ">= 99%, no gap > 60 min",
        10 if ok >= 0.99 and gap <= 60 else 8 if ok >= 0.97 and gap <= 120 else 5)
    pages = ["", "s/g/", "s/p/"]
    ps = [psi(p) for p in ("",)]
    lh = ps[0]
    ux = "" if quick else run([PY, "-m", "tools.ux_check"])
    sc, tests = ("", "") if quick else site_and_tests()  # after ux_check, which times the page and must run alone
    fails = [l for l in ux.splitlines() if l.startswith("FAIL")]
    probs = [l for l in sc.splitlines() if l.strip() and not l.startswith(("OK", "screenshots"))]
    a11y = [l for l in probs if re.search(r"axe|contrast|aria|label|focus|keyboard", l, re.I)]
    speed = [l for l in fails if re.search(r"fcp|content|paint|bytes", l)]
    add("site", "S2", "Speed", ("Lighthouse mobile perf " + str(lh["performance"]) if lh else "Lighthouse pending (quota)") + ("" if quick else f"; local speed gates {'pass' if not speed else 'FAIL'}"),
        "Lighthouse mobile >= 90 and local gates pass", None if not lh or quick else (10 if lh["performance"] >= 90 and not speed else 8 if lh["performance"] >= 80 else 5))
    add("site", "S3", "Accessibility", ("skipped" if quick else f"{len(a11y)} axe/keyboard problems") + (f"; Lighthouse {lh['accessibility']}" if lh else "; Lighthouse pending"),
        "0 axe serious/critical and Lighthouse 100", None if quick else (10 if not a11y and (not lh or lh["accessibility"] == 100) else 8 if not a11y else 5))
    gates = 12 - len(fails) if not quick else None
    add("site", "S4", "Phone experience", "skipped" if quick else f"{gates} of 12 gates pass" + (f" ({'; '.join(f[5:40] for f in fails)})" if fails else ""),
        "12 of 12", None if quick else max(0, 10 - 2 * len(fails)))
    nloc, good, total, bad = sitemap_sample()
    add("site", "S5", "Findability", f"{nloc} sitemap pages; {good}/{total} sampled pages have 200 + title + description + JSON-LD" + (f" (missing on {','.join(bad)})" if bad else "")
        + (f"; Lighthouse SEO {lh['seo']}" if lh else ""), "all sampled pages pass; Lighthouse SEO 100",
        10 if good == total and (not lh or lh["seo"] == 100) else round(10 * good / total) if total else 0)
    if quick:
        add("site", "S6", "Product fit", "skipped", f"player search on first screen, props chances, <= {PHONE_WORDS} words", None)
    else:
        f = phone_fit()
        okf = [f["search"], f["props"] or not f["upcoming"], f["home"] <= PHONE_WORDS, f["player"] <= PHONE_WORDS]
        add("site", "S6", "Product fit", f"search on first screen {'yes' if f['search'] else 'no'}; props chances {'yes' if f['props'] else 'no'};"
            f" first-screen words home {f['home']}, player {f['player']}", f"all four; <= {PHONE_WORDS} words", 10 - 2 * okf.count(False) - (okf.count(False) > 2))
    trust, legal, sec = source_checks()
    for cid, name, d in (("S7", "Trust", trust), ("S8", "Legal and privacy", legal), ("S9", "Security", sec)):
        miss = [k for k, v in d.items() if not v]
        add("site", cid, name, f"{len(d) - len(miss)} of {len(d)}" + (f" (missing: {', '.join(miss)})" if miss else ""), f"all {len(d)}",
            round(10 * (len(d) - len(miss)) / len(d)))
    pt = "skipped" if quick else [tests]
    pt_ok = (not quick) and pt and "failed" not in pt[0] and "passed" in pt[0]
    add("site", "S10", "Code health", f"pytest: {pt if quick else pt[0]}; CI tests {tok:.0%} of {n_t}" if tok is not None else f"pytest {pt}", "all pass, CI >= 99%",
        None if quick else (10 if pt_ok and (tok or 0) >= 0.99 else 8 if pt_ok else 3))
    add("site", "-", "Visits, return rate", "not measured (no analytics, owner's choice 2026-12-19)", "-", None)

    acc = json.loads(get(LIVE + "data/accuracy.json"))
    mb = acc.get("market_blend") or {}
    add("model", "M1", "Win chances vs market", f"Brier {mb.get('brier_blend')} vs {mb.get('brier_market')}, t {mb.get('t')}, {mb.get('need')} more games to prove",
        "t >= 2", band(mb.get("t")))
    per, gm, (mb_, mn), (rin, rn) = model_rows()
    for cid, name, key in (("M2", "Game margin", "margin"), ("M3", "Game total", "total")):
        t, n = gm[key]
        add("model", cid, name, f"t {t} over {n} games", "t >= 2", band(t))
    for st, lab in (("pts", "Points"), ("reb", "Rebounds"), ("ast", "Assists"), ("tpm", "Threes"), ("pra", "Pts+reb+ast")):
        t, n = per.get(st, (None, 0))
        add("model", "M4" if st in ("pts", "reb", "pra") else "M5", lab, f"t {t} over {n} games", "t >= 2", band(t))
    add("model", "M6", "Minutes, regulars", f"bias {mb_:+.2f} min over {mn} player-games since 12-06", "|bias| <= 0.3",
        None if mb_ is None else 10 if abs(mb_) <= 0.3 else 8 if abs(mb_) <= 0.6 else 5)
    add("model", "M7", "Ranges", f"{rin / rn:.1%} of {rn} results inside (since 12-05, current rule)" if rn else "no data", ">= 90%",
        None if not rn else 10 if rin / rn >= 0.9 else 8 if rin / rn >= 0.87 else 5)
    pin = next((b for b in acc.get("vs_books") or [] if b["book"] == "pinnacle"), None)
    add("model", "M8", "Over/under chances vs book prices", f"log loss {pin['ours']} vs Pinnacle {pin['book_ll']}, t {pin['t']} (prices end 2026-12-11)" if pin else "no data",
        "t >= 2", band(pin["t"]) if pin else None)
    n, days, up, down, t = clv()
    add("model", "M9", "Closing-line movement", f"our way {up:.1%}, against {down:.1%}, {n} lines, {days} game days, t {t}", "t >= 2 with 300+ lines over 20+ days",
        band(t) if n >= 300 and days >= 20 else None)

    for sec in ("site", "model"):
        rows = [r for r in card if r[0] == sec]
        print(f"\n{'WEBSITE' if sec == 'site' else 'MODEL'}")
        for _, cid, name, meas, bar, score in rows:
            print(f"  {cid:<3} {name:<34} {('-' if score is None else score):>3}  {meas}  [bar: {bar}]")
        sc_ = [r[5] for r in rows if r[5] is not None]
        print(f"  average of {len(sc_)} measured: {sum(sc_) / len(sc_):.1f}" if sc_ else "  nothing measured")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
