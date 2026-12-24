"""First basket of the game (research/model_plan.md 2026-12-24).  Run: python backtest/firstbasket.py PG.pkl"""
import os, sys, warnings
warnings.filterwarnings("ignore")
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ".")
import numpy as np, pandas as pd
from scipy.optimize import minimize
D = pd.read_pickle(sys.argv[1]).sort_values(["day", "gid"]); D["starter"] = D.starter.astype(int)
first, early = {}, {}
for s in (2024, 2025, 2026, 2027):
    e = pd.read_csv(f"data/history/events_{s}.csv.gz", dtype={"pid": str, "game_id": str}, usecols=["game_id", "t", "side", "kind", "pid", "made"])
    e = e[e.kind == "fg"].reset_index().sort_values(["game_id", "t", "index"])
    m = e[e.made == 1].groupby("game_id").first(); first.update(m.pid.to_dict())
    a = e[e.groupby(["game_id", "side"]).cumcount() < 4]
    for k, n in a.groupby(["game_id", "pid"]).size().items():
        early[k] = n
G = D[(D.season >= 2024) & (D.starter == 1) & D.gid.isin(first)].copy()
G = G[G.groupby("gid").pid.transform("size") == 10]


def shares(K):
    """His shrunk share of his team's first four shots in his earlier starts."""
    hist, out = {}, {}
    for gid, g in G.groupby("gid", sort=False):
        tp = g.groupby("team").ppts.transform("sum")
        for r, t in zip(g.itertuples(), tp):
            n, c = hist.get(r.pid, (0, 0)); out[r.Index] = (c + 4 * K * r.ppts / t * 0.93) / (4 * n + 4 * K)
        for r in g.itertuples():
            n, c = hist.get(r.pid, (0, 0)); hist[r.pid] = (n * .99 + 1, c * .99 + early.get((gid, r.pid), 0))
    return pd.Series(out)


G["hit"] = (G.pid == G.gid.map(first)).astype(int); G["home"] = (G.side == "home") * 1.0
G["three"] = (3 * G.ptpm / G.ppts.clip(1)).clip(0, 1)
gs = G.groupby("gid").hit.sum(); print("games", len(gs), "first basket by a starter", round(gs.mean(), 3)); bench = 1 - gs[G.groupby("gid").season.first() <= 2025].mean()


def feats(K):
    return np.column_stack([np.log(G.ppts.clip(1)), np.log(shares(K).reindex(G.index).clip(.005)), np.log(G.preb.clip(.5)), G.home, G.three])


def prob(w, X, gid):
    u = np.exp(X @ w); return (1 - bench) * u / pd.Series(u).groupby(gid).transform("sum").to_numpy()


def fit(cols, mask):
    X, gid, y = F[mask][:, cols], G.gid[mask].to_numpy(), G.hit[mask].to_numpy()
    return minimize(lambda w: -np.log(prob(w, X, gid)[y == 1]).sum() + .5 * (w ** 2).sum(), np.zeros(len(cols))).x


full, best = [0, 1, 2, 3, 4], None
for K in (4, 12, 30):  # chosen on 2024-25 after fitting on 2023-24 only
    F = feats(K); w = fit(full, (G.season == 2024).to_numpy()); m = (G.season == 2025).to_numpy()
    v = -np.log(prob(w, F[m], G.gid[m].to_numpy())[G.hit[m].to_numpy() == 1]).mean(); print("games of shrinkage", K, "log loss 2024-25", round(v, 4))
    if best is None or v < best[0]:
        best = (v, K)
F = feats(best[1]); w = fit(full, (G.season <= 2025).to_numpy()); print("chosen", best[1], "weights (points, early shots, rebounds, home, threes)", w.round(3), "bench share", round(bench, 4))
for name, mk in (("2025-26", G.season == 2026), ("2026-27", G.season == 2027)):
    mk = mk.to_numpy(); gid, y = G.gid[mk].to_numpy(), G.hit[mk].to_numpy(); ok = pd.Series(y).groupby(gid).transform("sum").to_numpy() == 1
    p = prob(w, F[mk][:, full], gid); flat = np.full(len(p), (1 - bench) / 10); pp = G.ppts[mk].to_numpy(); prop = (1 - bench) * pp / pd.Series(pp).groupby(gid).transform("sum").to_numpy()
    sel = ok & (y == 1); a = -np.log(p[sel]); n = sel.sum()
    for lab, q in (("1 in 10", flat), ("share of points", prop)):
        d = -np.log(q[sel]) - a; print(f"{name}: n {n} log loss {lab} {-np.log(q[sel]).mean():.4f} -> ours {a.mean():.4f} (t {d.mean() / d.std() * n ** .5:+.1f})")
    top = pd.DataFrame({"g": gid, "p": p, "y": y}).sort_values("p").groupby("g").tail(1); print(f"   our top name was first {100 * top.y.mean():.1f}% of games, said {100 * top.p.mean():.1f}%")
    b = pd.DataFrame({"b": pd.cut(p, [0, .05, .075, .1, .125, .15, .2, 1]), "p": p, "y": y}).groupby("b", observed=True).agg(p=("p", "mean"), y=("y", "mean"), n=("y", "size"))
    print("  ", " ".join(f"{100 * r.p:.1f}/{100 * r.y:.1f}({int(r.n)})" for r in b.itertuples()))
