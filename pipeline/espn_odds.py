"""Free game lines from ESPN's odds feed (its partner book, DraftKings in 2026-27), replacing the paid Odds API
(owner, 2026-12-09: cancelling the subscription).

Check before switching (research/model_plan.md, 2026-12-09): on 1,320 games of 2025-26 and 327 of 2026-27 the
ESPN book's closing spread and total, blended at the live 0.4 model weight, missed by as little as Pinnacle's
(margin 10.90 vs 10.92 and 10.68 vs 10.67; total 14.60 vs 14.64 and 14.62 vs 14.73).

Each pre-game game is re-read every REFRESH_MIN minutes (every few minutes in the last hour before tip-off) and
merged into state/odds_latest.json under the book key "draftkings", the same shape the Odds API used, so
oddsapi.attach() and the blend need no change. Snapshots are archived to data/odds/{day}.jsonl as before.
"""
import json
import urllib.request
from datetime import datetime, timedelta, timezone

from .store import DATA, STATE, read_json, write_json

B = "https://sports.core.api.espn.com/v2/sports/basketball/leagues/nba/events"
BOOK = "draftkings"
REFRESH_MIN, NEAR_MIN = 30, 8
PROPS_MIN = 120  # player lines: every 2 h, every 30 min in the last 75 min before tip-off
PROPS_CSV = DATA / "props" / "espn_lines.csv"
PROP_TYPES = {"Total Points": "pts", "Total Rebounds": "reb", "Total Assists": "ast", "Total 3-Point Field Goals": "tpm",
              "Total Points, Rebounds, and Assists": "pra"}
MILE_TYPES = {"Points Milestones": "pts", "Rebounds Milestones": "reb", "Assists Milestones": "ast",
              "3-Point Field Goals Milestones": "tpm", "Points + Assists + Rebounds Milestones": "pra"}
PROP_COLS = ["fetched_at", "game_id", "player", "stat", "line", "book", "over", "under"]


def _ts(o):
    try:
        return datetime.fromisoformat(str(o.get("last_update")).replace("Z", "+00:00"))
    except ValueError:
        return datetime.min.replace(tzinfo=timezone.utc)


def market(books):
    """The book the blend uses: the freshest of Pinnacle and the ESPN book (Pinnacle on a tie or within an hour),
    so a line left over from before a postponement never beats a current one."""
    books = books or {}
    have = [o for o in (books.get("pinnacle") or {}, books.get(BOOK) or {})
            if o.get("ml_home") or o.get("spread_home") is not None or o.get("total")]
    if not have:
        return {}
    if len(have) == 2 and _ts(have[1]) - _ts(have[0]) > timedelta(hours=1):
        return have[1]
    return have[0]


def line(books, odds):
    """A game's line, from market(books) where we have one and else from ESPN's scoreboard (the game's "odds", kept as odds_last)."""
    said = lambda d: {k: v for k, v in (d or {}).items() if v is not None}
    return {**said(odds), **said(market(books))}


def _num(x):
    try:
        return float(str(x).replace("+", ""))
    except (TypeError, ValueError):
        return None


def parse(od):
    """ESPN odds reply -> {ml_home, ml_away, spread_home, spread_price_home, spread_price_away, total, over, under,
    provider} from the first pre-game book (live-betting providers skipped); None when it has no lines."""
    for it in (od or {}).get("items", []):
        name = (it.get("provider") or {}).get("name") or ""
        if "Live" in name:
            continue
        h, a = it.get("homeTeamOdds") or {}, it.get("awayTeamOdds") or {}
        cur = lambda o: o.get("current") or o.get("close") or {}
        dec = lambda o, k: ((cur(o).get(k) or {}).get("decimal"))
        tot = cur(it)
        out = {"provider": name,
               "ml_home": dec(h, "moneyLine"), "ml_away": dec(a, "moneyLine"),
               "spread_home": _num((cur(h).get("pointSpread") or {}).get("american")),
               "spread_price_home": dec(h, "spread"), "spread_price_away": dec(a, "spread"),
               "total": _num((tot.get("total") or {}).get("american")) or _num(it.get("overUnder")),
               "over": (tot.get("over") or {}).get("decimal"), "under": (tot.get("under") or {}).get("decimal")}
        if out["ml_home"] or out["spread_home"] is not None or out["total"]:
            return out
    return None


def props(reply, names):
    """ESPN propBets reply -> [(player, stat, line, over price, under price)]: the main line of each player and stat, the
    one offered as a pair (both sides) whose two prices are closest. The pair carries no over/under label, but the
    "N+" price is the same bet as over N-0.5, so the side nearest to it is the over; without one, the first listed is
    (98.6% of main lines where both can be checked; confirmed by results on 21,052 lines, research/model_plan.md
    "Prices hidden in the free feed", 2026-12-30). Should the feed's order ever change, those lines get no price."""
    groups, miles = {}, {}
    for it in (reply or {}).get("items", []):
        kind = (it.get("type") or {}).get("name")
        st = PROP_TYPES.get(kind)
        o = it.get("odds") or {}
        line = _num(((o.get("total") or {}).get("value")))
        try:
            ath = it["athlete"]["$ref"].split("/athletes/")[1].split("?")[0]
            dec = float((o.get("decimal") or {}).get("value"))
        except (KeyError, IndexError, TypeError, ValueError):
            continue
        if st and line is not None:
            groups.setdefault((ath, st, line), []).append(dec)
        elif kind in MILE_TYPES:
            n = _num(((it.get("current") or {}).get("target") or {}).get("value"))
            if n is not None:
                miles[(ath, MILE_TYPES[kind], n - 0.5)] = dec
    best = {}
    for (ath, st, line), d in groups.items():
        if len(d) != 2:
            continue  # milestones and one-sided alternates
        gap = abs(d[0] - d[1])
        if (ath, st) not in best or gap < best[(ath, st)][0]:
            best[(ath, st)] = (gap, line, d, miles.get((ath, st, line)))
    told = [abs(d[0] - q) < abs(d[1] - q) for gap, _, d, q in best.values() if q is not None and gap > 0.02]
    order = len(told) < 10 or sum(told) / len(told) >= 0.9  # is the first listed still the over?
    out = []
    for (a, st), (gap, line, d, q) in best.items():
        if q is not None and abs(d[1] - q) < abs(d[0] - q):
            d = d[::-1]
        elif q is None and gap > 0.02 and not order:
            d = ("", "")
        out.append((names.get(a, a), st, line, *d))
    return out


def keep_changes(path, cols, key, vals, tol=0.0):
    """Rewrite a snapshot file so that a row stays only when something in vals differs from the last kept row of its key
    (tol: smallest price move that counts). 2026-12-30: 95% of the line rows and 81% of our own were repeats, and GitHub
    refuses files over 100 MB, which would have stopped every update in February 2027. Returns (rows before, after)."""
    import csv
    with open(path) as f:
        rows = list(csv.DictReader(f))
    seen, out = {}, []
    for r in rows:  # files are appended in time order
        k = tuple(r.get(c) for c in key)
        v = [r.get(c) or "" for c in vals]
        if k not in seen or moved(seen[k], v, tol):
            seen[k] = v
            out.append(r)
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", newline="") as f:
        w = csv.DictWriter(f, cols, restval="", extrasaction="ignore")
        w.writeheader()
        w.writerows(out)
    tmp.replace(path)
    return len(rows), len(out)


def moved(a, b, tol=0.0):
    """True when two lists of stored values differ, numbers by more than tol."""
    for x, y in zip(a, b):
        if x == y:
            continue
        try:
            if abs(float(x) - float(y)) > tol:
                return True
        except ValueError:
            return True
    return False


def last_rows(path, key, vals):
    """{key: last stored values} of a snapshot file."""
    import csv
    if not path.exists():
        return {}
    with open(path) as f:
        return {tuple(r.get(c) for c in key): [r.get(c) or "" for c in vals] for r in csv.DictReader(f)}


def _get(gid, path="odds"):
    try:
        with urllib.request.urlopen(f"{B}/{gid}/competitions/{gid}/{path}", timeout=20) as r:
            return json.load(r)
    except Exception:  # noqa: BLE001  never let the odds feed break the site
        return None


def collect(upcoming, now=None):
    now = now or datetime.now(timezone.utc)
    st = read_json(STATE / "espn_odds.json", {}) or {}
    snap = read_json(STATE / "odds_latest.json", {}) or {}
    status = {"fetched": 0, "games": 0}
    arch = DATA / "odds" / f"{now.date().isoformat()}.jsonl"
    rows = []
    for g in upcoming:
        if g.get("state") != "pre":
            continue
        try:
            tip = datetime.fromisoformat(g["date"].replace("Z", "+00:00"))
        except (KeyError, ValueError):
            continue
        if tip - now > timedelta(hours=36):
            continue
        status["games"] += 1
        gid = str(g["game_id"])
        last = (st.get(gid) or {}).get("at")
        gap = NEAR_MIN if tip - now <= timedelta(minutes=75) else REFRESH_MIN
        if last and now - datetime.fromisoformat(last) < timedelta(minutes=gap):
            continue
        o = parse(_get(gid))
        if not o:
            continue
        o["last_update"] = now.isoformat()
        st[gid] = {"at": now.isoformat(), "line": o}
        status["fetched"] += 1
        rows.append({"at": now.isoformat(), "game_id": gid, "books": {BOOK: o}})
    status["props"] = _props(upcoming, now, st)
    keep = {str(g["game_id"]) for g in upcoming}
    st = {k: v for k, v in st.items() if k in keep or k.startswith("props:") and k[6:] in keep}
    # merge the freshest ESPN line of every upcoming game into the shared snapshot
    for gid, v in st.items():
        if gid.startswith("props:"):
            continue
        e = snap.setdefault(gid, {"at": v["at"], "books": {}})
        e.setdefault("books", {})[BOOK] = v["line"]
        if v["at"] > (e.get("at") or ""):
            e["at"] = v["at"]
    write_json(STATE / "espn_odds.json", st)
    write_json(STATE / "odds_latest.json", snap)
    if rows:
        arch.parent.mkdir(parents=True, exist_ok=True)
        with open(arch, "a") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")
    return status


def _props(upcoming, now, st):
    """Append each pre-game game's main player lines to data/props/espn_lines.csv (PROP_COLS) when due, only those whose
    line changed or whose price moved by more than 0.02. Returns the number of lines written."""
    import csv
    if PROPS_CSV.exists():
        with open(PROPS_CSV) as f:
            old = f.readline().strip().split(",") != PROP_COLS
        if old:  # once: the file from before 2026-12-30 (no prices, every snapshot repeated)
            print("espn_lines.csv: rows kept", keep_changes(PROPS_CSV, PROP_COLS, ("game_id", "player", "stat"), ("line", "over", "under"), 0.02))
    seen = None
    names = {k: v.get("name") for k, v in ((read_json(STATE / "rosters.json", {}) or {}).get("players") or {}).items()}
    n = 0
    for g in upcoming:
        if g.get("state") != "pre":
            continue
        try:
            tip = datetime.fromisoformat(g["date"].replace("Z", "+00:00"))
        except (KeyError, ValueError):
            continue
        if tip - now > timedelta(hours=30):
            continue
        gid, k = str(g["game_id"]), "props:" + str(g["game_id"])
        gap = 30 if tip - now <= timedelta(minutes=75) else PROPS_MIN
        last = (st.get(k) or {}).get("at")
        if last and now - datetime.fromisoformat(last) < timedelta(minutes=gap):
            continue
        rows = props(_get(gid, "odds/100/propBets?limit=1000"), names)
        st[k] = {"at": now.isoformat()}
        if not rows:
            continue
        if seen is None:
            seen = last_rows(PROPS_CSV, ("game_id", "player", "stat"), ("line", "over", "under"))
        new = not PROPS_CSV.exists()
        PROPS_CSV.parent.mkdir(parents=True, exist_ok=True)
        with open(PROPS_CSV, "a", newline="") as f:
            w = csv.writer(f)
            if new:
                w.writerow(PROP_COLS)
            for name, stat, line, over, under in rows:
                v = [str(line), str(over), str(under)]
                if (gid, name, stat) in seen and not moved(seen[(gid, name, stat)], v, 0.02):
                    continue
                w.writerow([now.isoformat(timespec="seconds"), gid, name, stat, line, BOOK, over, under])
                n += 1
        try:  # marker for the projection step: our projection is saved next to this snapshot (pipeline/ours_at_lines.py)
            sp = STATE / "props_snapped.json"
            snapped = json.loads(sp.read_text()) if sp.exists() else {}
            snapped[gid] = {"phase": "close" if gap == 30 else "open", "at": now.isoformat()}
            sp.write_text(json.dumps(dict(list(snapped.items())[-60:])))
        except Exception as e:  # noqa: BLE001  never let the marker stop the odds step
            print("props marker skipped:", e)
    return n
