"""Learned correction on the raw projection (research/model_plan.md 2026-12-23).  Run: python backtest/learned.py PG.pkl STAT"""
import sys
import numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor as HGB
D = pd.read_pickle(sys.argv[1]).sort_values(["day", "gid"]).reset_index(drop=True); st = sys.argv[2]
ST = ["min", "pts", "reb", "ast", "tpm"]; day = pd.to_datetime(D.day)
D["opp"] = np.where(D.side == "home", 0, 1); g = D.groupby("pid")
X = D[["pmin", "ppts", "preb", "past", "ptpm", "starter", "opp"]].rename(columns={"opp": "away"}).astype(float)
REC = {}
X["rest"] = g["day"].transform(lambda s: pd.to_datetime(s).diff().dt.days).clip(0, 60)
X["nth"] = D.groupby(["pid", "season"]).cumcount()
for s in dict.fromkeys(["min", st, "pts"]):
    r = D[s] - D["p" + s]
    for n in (3, 10, 40):
        X[f"r_{s}_{n}"] = r.groupby(D.pid).transform(lambda v: v.shift().ewm(halflife=n, min_periods=1).mean())
    REC[s] = D[s].groupby(D.pid).transform(lambda v: v.shift().ewm(halflife=5, min_periods=1).mean())
    X[f"m_{s}"] = REC[s] - D["p" + s]
    X[f"sd_{s}"] = r.groupby(D.pid).transform(lambda v: v.shift().rolling(12, min_periods=4).std())
X["st_chg"] = D.starter - D.starter.groupby(D.pid).transform(lambda v: v.shift().rolling(5, min_periods=1).mean())
T = D.groupby(["gid", "team"], sort=False).agg(n=("pid", "size"), tm=("pmin", "sum"), tp=("ppts", "sum"), day=("day", "first"), a=(st, "sum"), p=("p" + st, "sum")).reset_index()
o = T.merge(T, on="gid", suffixes=("", "_o")); o = o[o.team != o.team_o].sort_values("day")
o["allow"] = (o.a_o - o.p_o).groupby(o.team).transform(lambda v: v.shift().ewm(halflife=10, min_periods=3).mean())
A = o.set_index(["gid", "team"]).allow.to_dict(); OT = o.set_index(["gid", "team"]).team_o.to_dict()
key = list(zip(D.gid, D.team)); X["opp_allow"] = [A.get((k[0], OT.get(k))) for k in key]
# no feature may use who actually played (team size, team share): a deep bench gives a blowout away
y = (D[st] - D["p" + st]).values; tr, va, te, nw = (D.season <= 2024).values & (D.season >= 2019).values, (D.season == 2025).values, (D.season == 2026).values, (D.season == 2027).values
if len(sys.argv) > 3: X = X.drop(columns=["starter", "st_chg"])  # NOST: no starting flags at all
best = None
for leaf, lr, it in ((400, .03, 250), (400, .03, 400)):
    m = HGB(max_iter=it, learning_rate=lr, min_samples_leaf=leaf, max_leaf_nodes=15, l2_regularization=50, random_state=0).fit(X[tr], y[tr])
    e = ((y[va] - m.predict(X[va])) ** 2).mean()
    if best is None or e < best[0]: best = (e, (leaf, lr, it), m)
def rep(nm, i, m):
    c = m.predict(X[i]); a = D[st].values[i]; p = D["p" + st].values[i]; d = np.abs(a - p) - np.abs(a - np.maximum(p + c, 0)); k = p >= np.quantile(p, .5)
    d2 = (a - p) ** 2 - (a - np.maximum(p + c, 0)) ** 2; G = pd.Series(d2).groupby(D.gid.values[i]).mean(); G1 = pd.Series(d).groupby(D.gid.values[i]).mean()
    print(f"  {st} {nm}: n {i.sum()} miss {np.abs(a - p).mean():.4f} -> {np.abs(a - p).mean() - d.mean():.4f} (gain {d.mean():+.4f}, t {G1.mean() / (G1.std() / len(G1) ** .5):+.1f}; top half {d[k].mean():+.4f}) | sq error gain {d2.mean() / ((a - p) ** 2).mean() * 100:+.2f}% (t {G.mean() / (G.std() / len(G) ** .5):+.1f}) | bias {(a - p).mean():+.3f} -> {(a - p - c).mean():+.3f}")
rep("2024-25 (chosen on)", va, best[2])
m = HGB(max_iter=best[1][2], learning_rate=best[1][1], min_samples_leaf=best[1][0], max_leaf_nodes=15, l2_regularization=50, random_state=0).fit(X[tr | va], y[tr | va])
rep("2025-26 (one look)", te, m)
m = HGB(max_iter=best[1][2], learning_rate=best[1][1], min_samples_leaf=best[1][0], max_leaf_nodes=15, l2_regularization=50, random_state=0).fit(X[tr | va | te], y[tr | va | te])
rep("2026-27 replay", nw, m)
# the real test: this season's frozen live projections (what we knew before tip-off), same model
import glob, json
L = []
for f in glob.glob("data/predictions/2027/*.json"):
    d = json.load(open(f))
    if not (d.get("frozen") and d.get("result")): continue
    for side in ("home", "away"):
        for r in (d["payload"].get("players") or {}).get(side) or []:
            if not r.get("out") and r.get("min") is not None:
                L.append((str(d["game_id"]), str(r["id"]), float(bool(r.get("started") or r.get("lineup"))), *[(r.get("model") or {}).get(s, r.get(s)) for s in ST]))
L = pd.DataFrame(L, columns=["gid", "pid", "lst"] + ["l" + s for s in ST]).dropna()
ix = pd.Series(np.arange(len(D)), index=pd.MultiIndex.from_arrays([D.gid, D.pid])); L["i"] = [ix.get(k, -1) for k in zip(L.gid, L.pid)]; L = L[L.i >= 0]
Z = X.iloc[L.i.values].reset_index(drop=True)
if "starter" in Z:  # only what the frozen page knew
    Z["st_chg"] = L.lst.values - (Z.starter - Z.st_chg); Z["starter"] = L.lst.values
for s in ST: Z["p" + s] = L["l" + s].values
for s in REC: Z[f"m_{s}"] = REC[s].values[L.i.values] - L["l" + s].values
c = m.predict(Z); a = D[st].values[L.i.values]; p = L["l" + st].values; q = np.maximum(p + c, 0)
for nm, k in (("all", p > -1), ("from 12-06", D.day.values[L.i.values] >= "2026-12-06"), ("18+ min", L.lmin.values >= 18)):
    d = np.abs(a - p) - np.abs(a - q); d2 = (a - p) ** 2 - (a - q) ** 2; G = pd.Series(d[k]).groupby(L.gid.values[k]).mean(); G2 = pd.Series(d2[k]).groupby(L.gid.values[k]).mean()
    print(f"  {st} LIVE {nm}: n {k.sum()} games {len(G)} miss {np.abs(a - p)[k].mean():.4f} -> {np.abs(a - q)[k].mean():.4f} (gain {d[k].mean():+.4f}, t {G.mean() / (G.std() / len(G) ** .5):+.1f}) | sq error gain {d2[k].sum() / ((a - p) ** 2)[k].sum() * 100:+.2f}% (t {G2.mean() / (G2.std() / len(G2) ** .5):+.1f}) | bias {(a - p)[k].mean():+.3f} -> {(a - q)[k].mean():+.3f}")
L["c"] = c; L[["gid", "pid", "c", "l" + st]].to_pickle(sys.argv[1].replace("pg.pkl", f"corr_{st}{'_nost' if len(sys.argv) > 3 else ''}.pkl"))
