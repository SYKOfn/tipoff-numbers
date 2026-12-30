"""Objective scorecard for the site and the model (plan 2026-12-19). Every bar was written before any fix.

    python -m tools.rate              full card (runs ux_check, site_check and pytest; about 6 minutes)
    python -m tools.rate --quick      skips the browser checks and pytest (marked "skipped", left out of the average)

Added 2026-12-30 (plan "Road to a strict 10"), without touching any S or M bar: a model craft card K1-K6 (only what we
control), a design and product card D1-D10 (tools/design_check.py, tools/rivals.py) and the rival table. K and D bars
are pass or fail, written before any fix; a bar that is not measured yet counts as not met.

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
                d = json.loads(blob.group(1)) if blob else {}
                # measuring fix 2026-12-30 (bar unchanged): a @graph whose items all carry @type is valid JSON-LD; the sampler used to read only a top-level @type
                typed = d.get("@type") or (bool(d.get("@graph")) and all(n.get("@type") for n in d["@graph"]))
                ok = ("<title>" in h and 'name="description"' in h and blob and typed)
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
    ver = set()  # games predicted by the newest version (the stamp "model_v")
    cal, fav = [[0.0, 0, 0] for _ in range(10)], [0.0, 0, 0]  # K3: stated chance, times it happened, results
    for f in glob.glob(str(ROOT / "data/predictions/2027/*.json")):
        g = json.load(open(f))
        gid, tip = str(g["game_id"]), g["tip"]
        if not g.get("frozen") or tip < "2026-11-26" or gid not in G.index or pd.isna(G.loc[gid].home_pts):
            continue
        r, e = G.loc[gid], g["payload"]["est"]
        if g.get("model_v"):
            ver.add((g["model_v"], gid))
        if tip >= "2026-12-05" and e.get("win_home") is not None and r.home_pts != r.away_pts:
            fav[0] += max(e["win_home"], 1 - e["win_home"]); fav[1] += (e["win_home"] >= 0.5) == (r.home_pts > r.away_pts); fav[2] += 1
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
                    if tip >= "2026-12-05" and not pd.isna(y) and (p.get("p_play") or 1) >= 0.99:  # K3: the chances we published
                        for it in ((p.get("lines") or {}).get(st) or []):
                            if it.get("over") is not None:
                                c = cal[min(9, int(it["over"] * 10))]
                                c[0] += it["over"]; c[1] += y > it["line"]; c[2] += 1
                    ln = pl.get((norm_name(p["name"]), st))
                    if ln is not None and p.get(st) is not None:
                        pg.setdefault(st, {}).setdefault(gid, []).append(abs(ln - y) - abs(p[st] - y))
    per = {st: tstat([sum(x) / len(x) for x in v.values()]) for st, v in pg.items()}
    last = max((v for v, _ in ver), default=None)
    now = {gid for v, gid in ver if v == last}
    own = {st: tstat([sum(x) / len(x) for k, x in v.items() if k in now]) for st, v in pg.items()}
    return per, {k: tstat(v) for k, v in gm.items()}, (sum(mins) / len(mins) if mins else None, len(mins)), rng, (cal, fav), (last, len(now), own)


def plan_covers_model_changes():
    """K6: every day since 2026-12-19 with a commit under model/ is written up in research/model_plan.md."""
    import os
    repo = Path(os.environ.get("TIPOFF_REPO", ROOT))
    plan = repo / "research" / "model_plan.md"
    if not (repo / ".git").exists() or not plan.exists():
        return None, "not measured here (needs the git repo and research/model_plan.md; set TIPOFF_REPO)"
    days = sorted(set(subprocess.run(["git", "-C", str(repo), "log", "--all", "--since=2026-12-19", "--format=%ad", "--date=short", "--", "model"],
                                     capture_output=True, text=True).stdout.split()))
    text = plan.read_text()
    miss = [d for d in days if d not in text]
    return not miss, f"{len(days) - len(miss)} of {len(days)} days with model commits are written up" + (f" (missing: {', '.join(miss)})" if miss else "")


def side_card(mod):
    """Run tools.design_check or tools.rivals and return its last JSON line (None if it broke)."""
    r = subprocess.run([PY, "-m", mod], capture_output=True, text=True, cwd=ROOT, timeout=2400)
    try:
        return json.loads(r.stdout.strip().splitlines()[-1]), r.stdout
    except Exception:
        return None, (r.stderr or r.stdout)[-400:]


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
    fails = [l for l in ux.splitlines() if l.startswith("FAIL") and "layout shift" not in l]  # S4 stays the 12 gates of 12-19; the shift gate added 12-30 is D1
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
    add("model", "M1", "Win chances vs market", f"our own Brier {mb.get('brier_model')} vs the line {mb.get('brier_market')} (t {mb.get('t')}, {mb.get('need')} games to prove); mixed {mb.get('brier_blend')}",
        "t >= 2", band(mb.get("t")))
    per, gm, (mb_, mn), (rin, rn), (cal, fav), (ver, vn, own) = model_rows()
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

    # reported beside the card, never scored (added 2026-12-30)
    es, pr = acc.get("vs_espn") or {}, [r for r in ((acc.get("vs_market") or {}).get("by_stat") or {}).values() if r.get("priced")]
    add("model", "-", "Win chances vs ESPN's", f"Brier {es['ours']} vs {es['espn']}, t {es['t']}, {es['n']} games, both from before tip-off" if es else "ESPN's chances are stored from the next push on", "t >= 2", None)
    if pr:
        n_ = sum(r["priced"] for r in pr)
        add("model", "-", "Our side of the line, after its price", f"{sum(r['priced_wins'] for r in pr) / n_:.1%} came in, the prices asked {sum(r['priced'] * r['need'] for r in pr) / n_:.1%}, {n_} lines", "more than asked", None)

    add("model", "-", "Newest version alone against the line", f"version {ver}: " + (", ".join(f"{k} t {v[0]}" for k, v in own.items()) if vn >= 100 else "first read at 100 games") + f" ({vn} games)"
        if ver else "predictions carry a version stamp from the next push on; first read at 100 games", "t >= 2", None)

    # ---- model craft card (plan 2026-12-30): pass or fail, only what we control
    def bar(sec, cid, name, ok, measured, b):
        add(sec, cid, name, measured, b, 10 if ok else 0)
    bar("craft", "K1", "Minutes bias", mb_ is not None and abs(mb_) <= 0.3, f"{mb_:+.2f} min over {mn} player-games" if mb_ is not None else "no data", "|bias| <= 0.3")
    bar("craft", "K2", "Ranges", bool(rn) and rin / rn >= 0.9, f"{rin / rn:.1%} of {rn} inside" if rn else "no data", ">= 90%")
    bands = [(i, s / n, h / n, n) for i, (s, h, n) in enumerate(cal) if n >= 300] + ([("win", fav[0] / fav[2], fav[1] / fav[2], fav[2])] if fav[2] >= 300 else [])
    off = [f"{'favourites' if i == 'win' else f'{i * 10}-{i * 10 + 10}%'}: said {p:.1%}, happened {h:.1%} ({n})" for i, p, h, n in bands if abs(p - h) > 0.03]
    bar("craft", "K3", "Stated chances come true", bool(bands) and not off, f"{len(bands) - len(off)} of {len(bands)} bands within 3 points, {sum(b[3] for b in bands)} results since 12-05"
        + (f" (off: {'; '.join(off)})" if off else ""), "every band with 300+ results within 3 points")
    ts = {"margin": gm["margin"][0], "total": gm["total"][0], **{k: v[0] for k, v in per.items()}}
    behind = [f"{k} t {v}" for k, v in ts.items() if v is not None and v <= -0.5]
    bar("craft", "K4", "Never behind the line", not behind, f"{len(behind)} of {len(ts)} stats behind" + (f" ({', '.join(behind)})" if behind else ""), "no stat with t <= -0.5")
    par = (ROOT / "tests" / "test_live_replay.py").exists()
    bar("craft", "K5", "Live path equals replay", par and not quick and pt_ok, "parity test passes" if par and pt_ok else "parity test not built yet" if not par else "tests skipped",
        "same inputs, same projection, on 200 sampled player-games")
    k6, k6t = plan_covers_model_changes()
    bar("craft", "K6", "Every change written up", bool(k6), k6t, "rule, replay and verdict in research/model_plan.md for every model change since 12-19")

    # ---- design and product card
    names = {"D1": "Layout stays still", "D2": "One type scale", "D3": "One shape system", "D4": "Page length", "D5": "First-load code", "D6": "Speed next to rivals",
             "D7": "Everything works", "D8": "Empty states", "D9": "Story pictures", "D10": "Rival feature list", "D11": "Readable text"}
    rivals_out = ""
    if not quick:
        dc, dc_out = side_card("tools.design_check")
        rv, rivals_out = side_card("tools.rivals") if "--no-rivals" not in argv else (None, "")
        dc = dict(dc or {}, **({"D6": rv["D6"]} if rv else {}))
        for cid in sorted(names, key=lambda k: int(k[1:])):
            if cid in dc:
                bar("design", cid, names[cid], dc[cid][0], dc[cid][1], dc[cid][2])
            elif cid == "D6" and "--no-rivals" in argv:
                add("design", cid, names[cid], "not measured in this run", "-", None)
            else:
                bar("design", cid, names[cid], False, f"check broke: {(rivals_out if cid == 'D6' else dc_out)[-120:]}", "-")

    heads = {"site": "WEBSITE", "model": "MODEL (edge: against the market)", "craft": "MODEL CRAFT (only what we control; pass or fail)", "design": "DESIGN AND PRODUCT (pass or fail)"}
    for sec in ("site", "model", "craft", "design"):
        rows = [r for r in card if r[0] == sec]
        if not rows:
            continue
        print(f"\n{heads[sec]}")
        for _, cid, name, meas, bar, score in rows:
            print(f"  {cid:<3} {name:<34} {('-' if score is None else score):>3}  {meas}  [bar: {bar}]")
        sc_ = [r[5] for r in rows if r[5] is not None]
        print(f"  average of {len(sc_)} measured: {sum(sc_) / len(sc_):.1f}" if sc_ else "  nothing measured")
    if rivals_out:
        print("\nNEXT TO RIVALS (same test, same hour)\n" + "\n".join("  " + l for l in rivals_out.splitlines() if l and not l.startswith(("{", "D6"))))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
