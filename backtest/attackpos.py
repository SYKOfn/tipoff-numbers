"""Does a team's attack by position add to the projections? (research/model_plan.md 2026-12-27)  Run: python backtest/attackpos.py PG.pkl"""
import os, runpy, sys
import numpy as np, pandas as pd
m = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "parts.py"), run_name="x"); P, D = m["P"], m["D"]
sys.path.insert(0, os.getcwd())
from pipeline.dvp import _grp
P["grp"] = P.pos.map(_grp); D = D.merge(P[["game_id", "player_id", "grp"]], on=["game_id", "player_id"]).dropna(subset=["grp"])
ST = ["pts", "reb", "ast"]
g = P.groupby(["date", "game_id", "team", "grp"])[ST].sum().unstack("grp").fillna(0).stack("grp").reset_index()
tot = g.groupby(["game_id", "team"])[ST].transform("sum"); g[ST] = g[ST] / tot.clip(lower=1)  # shares of the team's total
two = g[["game_id", "team"]].drop_duplicates(); opp = two.merge(two, on="game_id"); opp = opp[opp.team_x != opp.team_y].rename(columns={"team_x": "team", "team_y": "opp"})
g = g.merge(opp, on=["game_id", "team"]).sort_values("date", kind="stable")
for s in ST:
    lg = g.groupby("grp")[s].transform(lambda x: x.shift(2).rolling(400, min_periods=100).mean())
    g["A_" + s] = g.groupby(["team", "grp"])[s].transform(lambda x: x.shift().ewm(halflife=10, min_periods=8).mean()) / lg - 1
    g["d_" + s] = g.groupby(["opp", "grp"])[s].transform(lambda x: x.shift().ewm(halflife=10, min_periods=8).mean()) / lg - 1
x = D.merge(g[["game_id", "team", "grp", *["A_" + s for s in ST], *["d_" + s for s in ST]]], on=["game_id", "team", "grp"])
for s in ST:
    for n, f in (("T1 attack x defence", x["A_" + s] * x["d_" + s]), ("T2 attack alone", x["A_" + s])):
        ok = f.notna(); z = x[ok]; f = f[ok]; p, y = z["p" + s], z[s]; tr = z.season <= 2025; f = f - f[tr].mean(); q = p * f
        b = (q * (y - p))[tr].sum() / (q ** 2)[tr].sum(); out = []
        for lab, k in (("to 2024-25", tr), ("2025-26", z.season == 2026), ("2026-27", z.season == 2027)):
            e = ((y - p).abs() - (y - p * (1 + b * f)).abs())[k].groupby(z.game_id[k]).mean()
            out.append(f"{lab} {(y - p).abs()[k].mean():.4f}->{(y - p * (1 + b * f)).abs()[k].mean():.4f} t {e.mean() / (e.std() / len(e) ** .5):+.1f}")
        print(f"{s} {n:20s} weight {b:+.3f} (typical size {100 * abs(b) * f.std():.2f}%) | " + " | ".join(out))
