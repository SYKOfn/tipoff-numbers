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


def _get(gid):
    try:
        with urllib.request.urlopen(f"{B}/{gid}/competitions/{gid}/odds", timeout=20) as r:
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
    keep = {str(g["game_id"]) for g in upcoming}
    st = {k: v for k, v in st.items() if k in keep}
    # merge the freshest ESPN line of every upcoming game into the shared snapshot
    for gid, v in st.items():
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
