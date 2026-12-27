"""How much do a team's attack and the opponent's defence by position say about that night? (research/model_plan.md 2026-12-27)
Sets the weights of the player page's matchup label.  Run: python backtest/posweight.py"""
import glob, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.getcwd())
from pipeline.dvp import LAST, STATS, _grp
ST = list(STATS); fr = []
for f in sorted(glob.glob("data/history/players_20*.csv*")):
    x = pd.read_csv(f, dtype={"game_id": str}, usecols=["game_id", "team", "pos", "min", *ST]); x["season"] = int(os.path.basename(f)[8:12]); fr.append(x)
P = pd.concat(fr); P = P[P["min"].fillna(0) > 0]; P["grp"] = P.pos.map(_grp)
G = pd.concat([pd.read_csv(f, dtype={"game_id": str}, usecols=["game_id", "date"]) for f in ["data/history/games.csv", *glob.glob("data/history/games_archive_*.csv.gz")]]).drop_duplicates("game_id")
g = P.groupby(["season", "game_id", "team", "grp"])[ST].sum().unstack("grp").fillna(0).stack("grp").reset_index().merge(G, on="game_id")
t = g[["game_id", "team"]].drop_duplicates(); o = t.merge(t, on="game_id"); o = o[o.team_x != o.team_y].rename(columns={"team_x": "team", "team_y": "opp"})
g = g.merge(o, on=["game_id", "team"]).sort_values(["date", "game_id"], kind="stable").reset_index(drop=True)
rows = []
for s in ST:
    for k, key in (("A", "team"), ("D", "opp")):
        g[k] = g.groupby(["season", key, "grp"])[s].transform(lambda v: v.shift().rolling(LAST, min_periods=10).mean())
    x = g.dropna(subset=["A", "D"]).copy(); b = x.groupby(["season", "grp"])
    for k in "AD": x[k + "z"] = (x[k] - b[k].transform("mean")) / b[k].transform("std")
    x["y"] = (x[s] - b[s].transform("mean")) / b[s].transform("std")
    tr = x.season <= 2025; w = np.linalg.lstsq(x.loc[tr, ["Az", "Dz"]], x.loc[tr, "y"], rcond=None)[0]; x["c"] = x.Az * w[0] + x.Dz * w[1]; x["half"] = x.Az + x.Dz
    out = [f"{lab}: together {np.corrcoef(q.c, q.y)[0, 1]:.3f} attack {np.corrcoef(q.Az, q.y)[0, 1]:.3f} defence {np.corrcoef(q.Dz, q.y)[0, 1]:.3f} half-half {np.corrcoef(q.half, q.y)[0, 1]:.3f}" for lab, q in (("2025-26", x[x.season == 2026]), ("2026-27", x[x.season == 2027]))]
    print(f"{s} n {len(x)} weights attack {w[0]:.3f} defence {w[1]:.3f} -> attack {100 * w[0] / w.sum():.0f}% | " + " | ".join(out))
