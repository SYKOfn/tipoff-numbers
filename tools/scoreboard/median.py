import json, math, numpy as np, pandas as pd
from pipeline.oddsapi import norm_name
from pipeline.store import PRED
P = pd.read_csv("data/history/players_2027.csv", dtype={"game_id": str}); act = {(r.game_id, str(r.player_id)): r for r in P.itertuples()}
def cdfq(mu, d, cont):
    mu = max(mu, .05); d = max(d, 1.02); r, q = mu / (d - 1), 1 / d; pk = math.exp(r * math.log(q)); c = 0
    for k in range(300):
        if c + pk >= .5: return k - 0.5 + (.5 - c) / pk if cont else k   # continuous: interpolate within the integer's mass
        c += pk; pk *= (k + r) / (k + 1) * (1 - q)
proj = {}
for f in (PRED / "2027").glob("*.json"):
    d = json.loads(f.read_text())
    if d.get("frozen"):
        for s in ("home", "away"):
            for p in ((d.get("payload") or {}).get("players") or {}).get(s, []):
                if not p.get("out"): proj[(str(d["game_id"]), norm_name(p["name"]))] = (p, d["tip"][:10], str(d["game_id"]))
L = pd.read_csv("data/props/lines.csv", dtype={"game_id": str}); L = L[(L.book == "pinnacle") & (L.phase == "close") & L.over.notna()].sort_values("fetched_at").drop_duplicates(["game_id", "player", "stat"], keep="last")
rows = []
for r in L.itertuples():
    x = proj.get((r.game_id, norm_name(r.player)))
    if not x or r.stat not in ("pts", "reb", "ast", "tpm", "pra"): continue
    p, day, g = x; a = act.get((r.game_id, str(p["id"]))); dd = (p.get("disp") or {}).get(r.stat)
    if a is None or not a.min or p.get(r.stat) is None or not dd: continue
    y = a.pts + a.reb + a.ast if r.stat == "pra" else getattr(a, r.stat)
    pr = (p.get("model") or {}).get(r.stat, p[r.stat])  # raw model
    rows.append((r.stat, day >= "2026-11-25", g, y, pr, cdfq(pr, dd, False), cdfq(pr, dd, True), r.line))
d = pd.DataFrame(rows, columns=["st", "after", "g", "y", "mean", "med", "cmed", "pin"])
rng = np.random.default_rng(0)
for after, h in d.groupby("after"):
    print("AFTER fix" if after else "before fix")
    for st, s in h.groupby("st"):
        e = {k: (s.y - s[k]).abs() for k in ("mean", "med", "cmed", "pin")}
        diff = (e["pin"] - e["cmed"]).values; gs = s.g.values; ug = np.unique(gs)
        bs = np.mean([np.concatenate([diff[gs == k] for k in rng.choice(ug, len(ug))]).mean() > 0 for _ in range(500)])
        print(f"  {st:4} n={len(s):4} mean {e['mean'].mean():.3f} median {e['med'].mean():.3f} smooth median {e['cmed'].mean():.3f} | Pinnacle {e['pin'].mean():.3f} | smooth median beats Pinnacle in {bs:.0%}")
