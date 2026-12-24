"""Tonight's starting fives, from ESPN's early list, used only while that list keeps proving right.

Every early list is saved and compared with who really started. The projections use a new list only once at least MIN_GAMES
games have been checked and MIN_RIGHT of the players named really started (research/model_plan.md 2026-12-24)."""
from . import espn
from .store import STATE, read_json, write_json

FILE = STATE / "fives.json"
MIN_GAMES, MIN_RIGHT, KEEP = 10, 0.95, 60


def settle(log, players):
    """Fill "right" (0-10) for saved lists whose box score has arrived."""
    todo = [gid for gid, r in log.items() if "right" not in r]
    if todo:
        box = players[players["game_id"].astype(str).isin(todo) & (players["starter"].fillna(0).astype(int) == 1)]
        real = box.groupby(box["game_id"].astype(str))["player_id"].agg(lambda s: set(s.astype(str))).to_dict()
        for gid in todo:
            if len(real.get(gid, ())) == 10:
                log[gid]["right"] = len(real[gid] & {p for five in log[gid]["fives"].values() for p in five})
    return log


def trusted(log):
    done = [r["right"] for r in log.values() if "right" in r]
    return len(done) >= MIN_GAMES and sum(done) >= MIN_RIGHT * 10 * len(done)


def attach(soon, players, now):
    """soon: [(game, hours to tip)] in the last 45 minutes. Saves each new list; sets game["starters"] when lists are trusted."""
    log = settle(read_json(FILE, {}) or {}, players)
    ok = trusted(log)
    for g, left in soon:
        gid = str(g["game_id"])
        five = espn.starting_fives(gid, (g["home"], g["away"]))
        if five:
            log[gid] = {"seen": now.isoformat(timespec="seconds"), "min_to_tip": round(60 * left), "fives": five}  # the latest list counts
            if ok:
                g["starters"] = five
    write_json(FILE, dict(sorted(log.items(), key=lambda kv: kv[1]["seen"])[-KEEP:]))
