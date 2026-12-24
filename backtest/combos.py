"""Points+rebounds, points+assists, rebounds+assists (research/model_plan.md 2026-12-24).  Run: python backtest/combos.py PG.pkl"""
import glob, json, os, sys, warnings
warnings.filterwarnings("ignore")
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ".")
import numpy as np, pandas as pd
from scipy.stats import nbinom
D = pd.read_pickle(sys.argv[1]); D = D[(D.pmin >= 12) & (D.season >= 2021)]
S = ("pts", "reb", "ast")
real = {(a, b): r for a, b, *r in pd.read_csv("data/history/players_2027.csv", dtype={"game_id": str, "player_id": str})[["game_id", "player_id", "min", *S]].itertuples(index=False)}
F = []
for fn in glob.glob("data/predictions/2027/*.json"):
    d = json.load(open(fn))
    if d.get("frozen") and d.get("result"):
        for lst in (d["payload"].get("players") or {}).values():
            for r in lst:
                a = real.get((str(d["game_id"]), str(r["id"])))
                if a and (a[0] or 0) > 0 and not r.get("out") and (r.get("min") or 0) >= 12:
                    F.append((*a[1:], *[r[s] for s in S]))
F = pd.DataFrame(F, columns=[*S, *["p" + s for s in S]])


def table(X, a, b, d):
    mu, y = (X["p" + a] + X["p" + b]).to_numpy(), (X[a] + X[b]).to_numpy(); P, H = [], []
    for step in (-2, -1, 0, 1, 2):
        ln = np.floor(mu) + step * np.maximum(1, np.round(mu * .12)) + .5; ok = ln > 0
        P.append(nbinom.sf(np.floor(ln[ok]), mu[ok] / (d - 1), 1 / d)); H.append(y[ok] > ln[ok])
    g = pd.DataFrame({"p": np.concatenate(P), "y": np.concatenate(H)}); g["b"] = pd.cut(g.p, np.arange(0, 1.01, .1))
    return g.groupby("b", observed=True).agg(p=("p", "mean"), y=("y", "mean"), n=("y", "size"))


for a, b in (("pts", "reb"), ("pts", "ast"), ("reb", "ast")):
    f = D[D.season <= 2025]; mu = f["p" + a] + f["p" + b]; d = float((((f[a] + f[b]) - mu) ** 2).sum() / mu.sum())
    for lab, X, lim, nmin in (("2025-26", D[D.season == 2026], .02, 1000), ("frozen", F, .03, 300)):
        t = table(X, a, b, d); t = t[t.n >= nmin]; bad = (t.p - t.y).abs() > lim
        print(f"{a}+{b} spread {d:.3f} {lab}: {'FAIL' if bad.any() else 'pass'} | " + " ".join(f"{100 * r.p:.0f}/{100 * r.y:.0f}{'!' if m else ''}" for r, m in zip(t.itertuples(), bad)))
