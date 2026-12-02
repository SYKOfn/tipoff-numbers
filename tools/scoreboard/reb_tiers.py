"""Cheap check: rebounds per minute, projected vs actual, by projected rebounding level and minutes (2026-27 frozen
projections). Per-minute rates remove minutes errors, so a bias here is the rebound rate itself."""
import glob, json
import numpy as np, pandas as pd
P = pd.read_csv("data/history/players_2027.csv", dtype={"game_id": str})
act = {(r.game_id, str(r.player_id)): (r.min, r.reb) for r in P.itertuples() if r.min and r.min > 0}
rows = []
for f in glob.glob("data/predictions/2027/*.json"):
    d = json.load(open(f))
    if not d.get("frozen"):
        continue
    p = d.get("payload") or {}; gid = str(d.get("game_id") or f.split("/")[-1][:-5])
    for s in ("home", "away"):
        for x in (p.get("players") or {}).get(s, []):
            a = act.get((gid, str(x["id"])))
            if a and not x.get("out") and x.get("min", 0) >= 12 and a[0] >= 12:
                rows.append({"day": p.get("day"), "pmin": x["min"], "preb": x["reb"], "amin": a[0], "areb": a[1]})
d = pd.DataFrame(rows)
d["prate"] = d.preb / d.pmin * 36; d["arate"] = d.areb / d.amin * 36
d["tier"] = pd.cut(d.prate, [0, 5, 7, 9, 11, 30], labels=["<5", "5-7", "7-9", "9-11", "11+"])
d["star"] = np.where(d.pmin >= 32, "star 32m+", "others")
g = d.groupby(["star", "tier"], observed=True).agg(n=("arate", "size"), proj=("prate", "mean"), actual=("arate", "mean"))
g["bias_per36"] = g.proj - g.actual
g["reb_bias_game"] = (g.bias_per36 * d.groupby(["star", "tier"], observed=True).amin.mean() / 36)
print(g.round(2)); print("all: proj", round(d.prate.mean(), 2), "actual", round(d.arate.mean(), 2), "n", len(d))
