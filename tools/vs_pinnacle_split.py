"""Our projections vs Pinnacle's closing player lines, before and after the minutes fix (SCALE_HI 1.05, 2026-11-25).
Per stat: rows, our bias (actual - projection), minutes bias, and how often our side of Pinnacle's line won
(52.4% breaks even). Usage: python -m tools.vs_pinnacle_split [YYYY-MM-DD split day]"""
import json, sys
import pandas as pd
from pipeline.oddsapi import norm_name
from pipeline.store import PRED

SPLIT = sys.argv[1] if len(sys.argv) > 1 else "2026-11-25"
P = pd.read_csv("data/history/players_2027.csv", dtype={"game_id": str})
act = {(r.game_id, str(r.player_id)): r for r in P.itertuples()}
proj = {}
for f in (PRED / "2027").glob("*.json"):
    d = json.loads(f.read_text())
    if d.get("frozen"):
        for s in ("home", "away"):
            for p in ((d.get("payload") or {}).get("players") or {}).get(s, []):
                if not p.get("out"):
                    proj[(str(d["game_id"]), norm_name(p["name"]))] = (p, d["tip"][:10])
L = pd.read_csv("data/props/lines.csv", dtype={"game_id": str})
L = L[(L.book == "pinnacle") & (L.phase == "close") & L.over.notna()].sort_values("fetched_at")
L = L.drop_duplicates(["game_id", "player", "stat"], keep="last")
rows = []
for r in L.itertuples():
    x = proj.get((r.game_id, norm_name(r.player)))
    if not x or r.stat not in ("pts", "reb", "ast", "tpm", "pra"):
        continue
    p, day = x
    a = act.get((r.game_id, str(p["id"])))
    if a is None or not a.min or p.get(r.stat) is None:
        continue
    y = a.pts + a.reb + a.ast if r.stat == "pra" else getattr(a, r.stat)
    rows.append(dict(st=r.stat, after=day >= SPLIT, pr=(p.get("model") or {}).get(r.stat, p[r.stat]), y=y, line=r.line, pm=p["min"], am=a.min))
d = pd.DataFrame(rows)
for (st, after), g in d.groupby(["st", "after"]):
    g2 = g[(g.y != g.line) & (g.pr != g.line)]
    print(f"{st:4} {'after ' if after else 'before'} n={len(g):4} bias {(g.y - g.pr).mean():+.2f} "
          f"min bias {(g.am - g.pm).mean():+.2f} our side wins {((g2.pr > g2.line) == (g2.y > g2.line)).mean():.3f}")
