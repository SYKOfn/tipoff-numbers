"""Backlog 2c (pre-registered 2026-11-28): the p_play table, fitted on 2019-20 to 2022-23 lock lists only.

    python -m backtest.pplay_cal [FIRST_DAY LAST_DAY]

For every team game on a day with an NBA injury report at the lock (unsubmitted reports skipped), each rotation
player as PlayerTracker.rotation counts him (still on the team, appeared within the last 15 team games, recent
minutes when he plays 6+, the proxy for lock_side's 6-minute projection floor) is counted by his lock status
(unlisted, Probable, Questionable, Doubtful) x recent participation (share of the team's last 5 games he played:
0, (0, 0.4], (0.4, 0.8], (0.8, 1]); the cell's rate is the share who actually played (minutes > 0).
Prints the table as model/player_engine.PPLAY_TABLE expects it.
"""
import sys
from collections import defaultdict, deque

import pandas as pd

from backtest import injury_reports as IR
from model.players import MIN_HL
from pipeline.store import load_games, load_players

STATUSES = (None, "Probable", "Questionable", "Doubtful")


def seen_bin(seen):
    return 0 if seen <= 0 else 1 if seen <= 0.4 + 1e-9 else 2 if seen <= 0.8 + 1e-9 else 3


def fit(d0="2019-10-01", d1="2023-06-30"):
    st, days = IR.load()
    g = load_games().sort_values(["day", "game_id"])
    p = load_players()[["game_id", "team", "player_id", "min"]].copy()
    p["game_id"] = p["game_id"].astype(str)
    p["player_id"] = p["player_id"].astype(str)
    p["min"] = pd.to_numeric(p["min"], errors="coerce").fillna(0.0)
    box = {k: v for k, v in p.groupby(["game_id", "team"])}
    a = 0.5 ** (1 / MIN_HL)
    q = defaultdict(lambda: {"team": None, "ew": (0.0, 0.0), "season": None, "last": {}})
    team_games, team_hist = defaultdict(int), defaultdict(lambda: deque(maxlen=5))
    cnt = defaultdict(lambda: [0, 0])
    for gid, day, season, home, away in zip(g["game_id"].astype(str), g["day"], g["season"], g["home"], g["away"]):
        for team in (home, away):
            b = box.get((gid, team))
            if b is None:
                continue
            mins = dict(zip(b["player_id"], b["min"]))
            e = st.get((day, team)) or {"st": {}, "unsub": False}
            if d0 <= day <= d1 and day in days and not e["unsub"]:
                recent = list(team_hist[team])
                for pid, r in q.items():
                    if r["team"] != team or r["ew"][1] == 0:
                        continue
                    if r["ew"][0] / r["ew"][1] < 6 or team_games[team] - r["last"].get(team, -99) > 15:
                        continue
                    s = e["st"].get(pid)
                    if s not in STATUSES:
                        continue
                    seen = sum(pid in x for x in recent) / len(recent) if recent else 1.0
                    c = cnt[(s, seen_bin(seen))]
                    c[0] += 1
                    c[1] += mins.get(pid, 0.0) > 0
            team_games[team] += 1
            played = set()
            for pid, m in mins.items():
                if m <= 0:
                    continue
                r = q[pid]
                if r["season"] != season:
                    r["ew"], r["season"] = (r["ew"][0] * 0.2, r["ew"][1] * 0.2), season  # as PlayerTracker
                r["ew"] = (r["ew"][0] * a + m, r["ew"][1] * a + 1.0)
                r["team"] = team
                r["last"][team] = team_games[team]
                played.add(pid)
            team_hist[team].append(played)
    return cnt


if __name__ == "__main__":
    cnt = fit(*sys.argv[1:3])
    print("status        n by bin (0, <=.4, <=.8, >.8)            rate")
    tab = {}
    for s in STATUSES:
        row = [cnt[(s, b)] for b in range(4)]
        tab[s] = [round(c[1] / c[0], 3) if c[0] else None for c in row]
        print(f"{str(s):13s} {[c[0] for c in row]}  {tab[s]}")
    print("PPLAY_TABLE =", tab)
