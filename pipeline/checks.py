"""Safety checks before anything is published.

Run after the pipeline, before the site is packaged. If a check fails, the workflow restores the last
published site data (so a bad run never reaches the site) and marks the run as failed, which makes
GitHub email the repository owner.  Exit code 1 = failed.
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site" / "data"


def _old(path):
    """The same file as last published (git HEAD), or None."""
    try:
        rel = path.relative_to(ROOT).as_posix()
        out = subprocess.run(["git", "show", f"HEAD:{rel}"], cwd=ROOT, capture_output=True, text=True, timeout=20)
        return json.loads(out.stdout) if out.returncode == 0 and out.stdout else None
    except Exception:
        return None


def _real_names():
    """Names in the stored box scores (this season and last): a projected player outside them is suspect."""
    import gzip, csv
    names = set()
    for f in [ROOT / "data/history/players_2027.csv", ROOT / "data/history/players_2026.csv.gz"]:
        if f.exists():
            op = gzip.open if f.suffix == ".gz" else open
            with op(f, "rt") as fh:
                names |= {r.get("name") for r in csv.DictReader(fh)}
    return names


def big_files(folder, warn_mb=50):
    """Data files on their way to 100 MB, the size GitHub refuses: one of them would stop every update (2026-12-30: two
    were due to get there in February 2027; pipeline/espn_odds.py keep_changes)."""
    out = [(p.stat().st_size / 1e6, p) for p in folder.rglob("*") if p.is_file() and "private" not in p.relative_to(folder).parts]
    return [f"{p.relative_to(folder)} is {mb:.0f} MB; GitHub refuses files over 100 MB" for mb, p in sorted(out, reverse=True) if mb > warn_mb]


def product_checks(warns):
    """Nov 2026 safety net: what reached the live site by mistake must never publish again (fake demo players,
    lost team colours, ranges that miss their own projection, a new field gone missing everywhere)."""
    fails = []
    try:
        teams = json.loads((SITE / "teams.json").read_text())
    except (FileNotFoundError, ValueError):
        return fails
    teams = teams if isinstance(teams, list) else list(teams.values())
    bad = [t.get("abbr") for t in teams if not str(t.get("color") or "").startswith("#") or len(str(t.get("color"))) != 7]
    if bad:
        fails.append(f"team colours missing or malformed: {', '.join(map(str, bad[:5]))}")
    names, seen, known, with_ctx, upcoming = _real_names(), 0, 0, 0, 0
    for f in sorted((SITE / "game").glob("*.json")):
        if f.stem.startswith(("500", "9202")):
            fails.append(f"{f.name}: a demo game id on the live site")
            continue
        try:
            g = json.loads(f.read_text())
        except ValueError:
            continue
        if g.get("result") or g.get("kind") not in (None, "estimate"):
            continue
        upcoming += 1
        for side in ("home", "away"):
            for p in (g.get("players") or {}).get(side, []):
                if p.get("out"):
                    continue
                seen += 1
                known += p.get("name") in names
                with_ctx += "ctx" in p
                r = (p.get("rng") or {}).get("pts")
                if r and p.get("pts") is not None and not r[0] - 0.5 <= p["pts"] <= r[1] + 0.5:
                    fails.append(f"{f.stem}: {p.get('name')} points {p['pts']} outside his range {r}")
    if names and seen >= 50 and known / seen < 0.8:
        fails.append(f"only {known} of {seen} projected players appear in the real box scores: demo or broken data")
    if upcoming >= 3 and seen and not with_ctx:
        warns.append("no player has a context line (ctx): the depth step may be failing")
    return fails[:20]


def run(compare=True):
    fails, warns = [], []
    games = 0
    jumps = n_players = 0
    for f in sorted((SITE / "game").glob("*.json")):
        try:
            g = json.loads(f.read_text())
        except ValueError:
            fails.append(f"{f.name}: not valid JSON")
            continue
        e = g.get("est") or {}
        pl = g.get("players") or {}
        if not pl or g.get("result") or g.get("kind") not in (None, "estimate"):
            continue
        games += 1
        name = f"{g.get('away', '?')} at {g.get('home', '?')} ({f.stem})"
        w = e.get("win_home")
        if w is None or not 0.01 <= w <= 0.99:
            fails.append(f"{name}: win chance {w}")
        ours, line = e.get("win_home_model"), e.get("win_home_market")
        if None not in (w, ours, line) and not min(ours, line) - 0.01 <= w <= max(ours, line) + 0.01:
            fails.append(f"{name}: win chance {w} is not between ours ({ours}) and the market's ({line})")
        if e.get("margin_market") is not None and e.get("margin_model") is None:  # the record compares our own margin with the line
            fails.append(f"{name}: our own margin is not stored next to the blended one")
        if e.get("margin") is not None and abs(e["margin"]) > 35:
            fails.append(f"{name}: margin {e['margin']:.1f}")
        if e.get("total") is not None and not 180 <= e["total"] <= 290:
            fails.append(f"{name}: total {e['total']:.1f}")
        for side in ("home", "away"):
            rows = [p for p in pl.get(side, []) if not p.get("out")]
            if not rows:
                continue
            # the engine's minute budget: since 2026-12-05 each side is scaled with the calibrated chance he plays for
            # regulars (pplay_map.rescale), which is the published p_play, so this sums to about 240 (at most)
            # (live games frozen before that change budget with the raw chance, p_play_model: either sum may pass)
            tot = sum(p.get("min", 0) * p.get("p_play", 1.0) for p in rows)
            tot_raw = sum(p.get("min", 0) * p.get("p_play_model", p.get("p_play", 1.0)) for p in rows)
            if not 170 <= tot <= 265 and not 170 <= tot_raw <= 265:
                fails.append(f"{name} {side}: expected minutes add up to {tot:.0f} (should be about 240)")
            top = sorted((p.get("min", 0) for p in rows), reverse=True)[:5]
            if len(top) == 5 and (top[0] > 44 or top[-1] < 12):
                fails.append(f"{name} {side}: top-5 minutes {[round(x, 1) for x in top]}")
            for p in rows:
                for st in ("min", "pts", "reb", "ast"):
                    v = p.get(st)
                    if v is None or v != v or v < 0 or v > {"min": 48, "pts": 60, "reb": 25, "ast": 20}[st]:
                        fails.append(f"{name}: {p.get('name')} {st} = {v}")
        if compare:
            old = _old(f)
            if old and old.get("players"):
                prev = {(s, p["id"]): p for s in ("home", "away") for p in old["players"].get(s, []) if not p.get("out")}
                for side in ("home", "away"):
                    for p in pl.get(side, []):
                        q = prev.get((side, p["id"]))
                        if not q or p.get("out") or q.get("pts", 0) < 10:
                            continue
                        n_players += 1
                        if abs(p["pts"] - q["pts"]) / q["pts"] > 0.4 and p.get("status") == q.get("status"):
                            jumps += 1
    if n_players >= 50 and jumps / n_players > 0.15:
        fails.append(f"{jumps} of {n_players} player projections moved more than 40% since the last run with no news")
    elif jumps:
        warns.append(f"{jumps} player projections moved more than 40% with no news")
    pj = SITE / "parlay.json"
    if pj.exists():
        try:
            par = json.loads(pj.read_text())
        except ValueError:
            par = {}
            fails.append("parlay.json: not valid JSON")
        td = par.get("today") or {}
        legs = list(td.get("board") or []) + list(td.get("singles") or [])
        for t in td.get("parlays") or []:
            legs += t.get("legs") or []
            if t.get("p") is not None and not 0 < t["p"] < 1:
                fails.append(f"ticket {t.get('name')}: chance {t['p']}")
        # every bet goes into one ticket only (MAX_TICKETS_PER_BET = 1)
        from model.parlay import exposure, MAX_TICKETS_PER_BET
        from collections import Counter
        used = Counter(exposure(lg) for t in td.get("parlays") or [] for lg in t.get("legs") or [])
        rep = [str(k[1]) for k, n in used.items() if n > MAX_TICKETS_PER_BET]
        if rep:
            (warns if td.get("locked") else fails).append(f"tickets repeat a bet: {', '.join(rep[:5])}")
        for lg in legs:
            p = lg.get("p")
            if p is not None and not 0 < p < 1:
                fails.append(f"parlay leg {lg.get('desc')}: chance {p}")
            o = lg.get("price")
            if isinstance(o, (int, float)) and o < 1.01:
                fails.append(f"parlay leg {lg.get('desc')}: odds {o}")
        # the game tickets: one game each, every leg from that game, honest chances, a "place at" above fair
        for t in td.get("game_tickets") or []:
            nm = f"game ticket {t.get('name')}"
            if t.get("p") is None or not 0 < t["p"] < 1:
                fails.append(f"{nm}: chance {t.get('p')}")
            tl = t.get("legs") or []
            if not tl or (t.get("n_legs") is not None and len(tl) != t["n_legs"]):
                fails.append(f"{nm}: {len(tl)} legs, says {t.get('n_legs')}")
            if t.get("game") and any(str(lg.get("game")) != str(t["game"]) for lg in tl):
                fails.append(f"{nm}: a leg from another game")
            for lg in tl:
                if lg.get("p") is None or not 0 < lg["p"] < 1:
                    fails.append(f"{nm}: leg {lg.get('desc')} chance {lg.get('p')}")
            if t.get("fair") and t.get("min_odds") and t["min_odds"] < t["fair"]:
                fails.append(f"{nm}: place-at odds {t['min_odds']} below fair {t['fair']}")
    # the files every page needs: present and readable
    for name in ("schedule.json", "players.json", "teams.json", "parlay.json", "accuracy.json", "standings.json", "meta.json"):
        f = SITE / name
        try:
            json.loads(f.read_text())
        except FileNotFoundError:
            fails.append(f"{name}: missing")
        except ValueError:
            fails.append(f"{name}: not valid JSON")
    fails += product_checks(warns)
    warns += big_files(ROOT / "data")
    if not (SITE / "replay.json").exists():
        warns.append("replay.json missing: the Record and How it works pages lose the replay")
    report = {"games_checked": games, "fails": fails[:50], "warnings": warns, "ok": not fails}
    (SITE / "checks.json").write_text(json.dumps(report, indent=1))
    return report


if __name__ == "__main__":
    r = run(compare="--no-compare" not in sys.argv)
    print(f"checks: {r['games_checked']} games, {len(r['fails'])} failures, {len(r['warnings'])} warnings")
    for x in r["fails"]:
        print("FAIL", x)
    for x in r["warnings"]:
        print("warn", x)
    sys.exit(0 if r["ok"] else 1)
