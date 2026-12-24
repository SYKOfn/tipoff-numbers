"""Double-doubles, triple-doubles and milestones (research/model_plan.md 2026-12-24).  Run: python backtest/milestones.py PG.pkl"""
import glob, json, os, sys, warnings
warnings.filterwarnings("ignore")
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ".")
import numpy as np, pandas as pd
from scipy.stats import nbinom, norm
from model import players as P
D = pd.read_pickle(sys.argv[1]).sort_values(["day", "gid"]).reset_index(drop=True); L = D.attrs["disp"]
MARKS = [("pts", 24.5), ("pts", 29.5), ("pts", 39.5), ("reb", 9.5), ("ast", 9.5), ("tpm", 4.5)]
NIGHT = P.SHORT_NIGHT["pts"]


def sf(line, mu, d):
    mu, d = np.maximum(mu, 0.05), np.maximum(d, 1.02)
    return nbinom.sf(np.floor(line), mu / (d - 1), 1 / d)


def pts(line, mu, d, night):
    if not night:
        return sf(line, mu, d)
    b, pi, rho = NIGHT
    top, dd = mu / (1 - pi + pi * rho), 1 + (d - 1) * b
    return (1 - pi) * sf(line, top, dd) + pi * sf(line, top * rho, dd)


for st in ("pts", "reb"):
    k = P.K_DISP.get(st, 0)
    D["d_" + st] = np.maximum(1.02, (D["sq_" + st] + L[st] * k) / (D["sm_" + st] + k)) if k else L[st]
D["d_ast"], D["d_tpm"] = L["ast"], L["tpm"]
D["dd"] = ((D[["pts", "reb", "ast"]] >= 10).sum(axis=1) >= 2).astype(int)
D["td"] = ((D[["pts", "reb", "ast"]] >= 10).all(axis=1)).astype(int)
names = [f"{s}{int(l + .5)}" for s, l in MARKS] + ["dd", "td"]
for (s, l), n in zip(MARKS, names):
    D[n] = (D[s] > l).astype(int)

# his own rate at each mark so far (this season and last), shrunk to the league's with 8 games
for n in names:
    base = D.loc[D.season <= 2024, n].mean()
    g = D.groupby("pid")[n]
    seen = g.cumcount().clip(upper=100)
    hits = g.transform(lambda x: x.shift().rolling(100, min_periods=1).sum()).fillna(0)
    D["own_" + n] = (hits + 8 * base) / (seen + 8)
R = D[D.pmin >= 12].copy()

# shared factor: correlations of the normal scores of each result within its own forecast (seasons to 2023-24)
rng = np.random.default_rng(1)
f = R[(R.season >= 2021) & (R.season <= 2024) & (R.ppts >= 8) & ((R.preb >= 5) | (R.past >= 5))]
Z = {}
for s in ("pts", "reb", "ast"):
    hi, lo = 1 - sf(f[s] + .5, f["p" + s], f["d_" + s]), 1 - sf(f[s] - .5, f["p" + s], f["d_" + s])
    lo = np.where(f[s] == 0, 0, lo)
    Z[s] = norm.ppf(np.clip(lo + rng.random(len(f)) * (hi - lo), 1e-6, 1 - 1e-6))
c = np.corrcoef([Z["pts"], Z["reb"], Z["ast"]]); r12, r13, r23 = c[0, 1], c[0, 2], c[1, 2]
print("correlations pts-reb %.3f pts-ast %.3f reb-ast %.3f" % (r12, r13, r23))
if min(r12, r13, r23) > 0:
    lam = np.minimum([np.sqrt(r12 * r13 / r23), np.sqrt(r12 * r23 / r13), np.sqrt(r13 * r23 / r12)], 0.95)
else:
    lam = np.array([max(r12, r13, 0.0) ** .5] * 3)
print("loadings", lam.round(3))
gx, gw = np.polynomial.hermite_e.hermegauss(15); gw = gw / gw.sum()


def joint(p3, lam):
    """P(two or more), P(all three) from the three chances and one shared factor."""
    q = [norm.ppf(np.clip(1 - np.asarray(p), 1e-9, 1 - 1e-9)) for p in p3]
    two = all3 = 0
    for x, w in zip(gx, gw):
        a, b, e = [1 - norm.cdf((qi - li * x) / np.sqrt(1 - li * li)) for qi, li in zip(q, lam)]
        t = a * b * e
        all3, two = all3 + w * t, two + w * (a * b + a * e + b * e - 2 * t)
    return two, all3


def chances(X, night, shared):
    out = {n: (pts(l, X.ppts, X.d_pts, night) if s == "pts" else sf(l, X["p" + s], X["d_" + s])) for (s, l), n in zip(MARKS, names)}
    out["dd"], out["td"] = joint([pts(9.5, X.ppts, X.d_pts, night), sf(9.5, X.preb, X.d_reb), sf(9.5, X.past, X.d_ast)], lam if shared else np.zeros(3))
    return out


def ll(y, p):
    p = np.clip(p, 1e-4, 1 - 1e-4)
    return -(y * np.log(p) + (1 - y) * np.log(1 - p))


def tstat(diff, gid):
    g = pd.Series(np.asarray(diff)).groupby(np.asarray(gid)).sum()
    return g.sum() / np.sqrt(((g - g.mean()) ** 2).sum())


def bands(y, p):
    b = pd.cut(p, [0, .05, .1, .2, .3, .5, .7, 1.0]); g = pd.DataFrame({"b": b, "y": np.asarray(y), "p": np.asarray(p)}).groupby("b", observed=True)
    return " ".join(f"{100 * r.p:.0f}/{100 * r.y:.0f}{'!' if abs(r.p - r.y) > .03 else ''}({int(r.n)})" for r in g.agg(p=("p", "mean"), y=("y", "mean"), n=("y", "size")).itertuples() if r.n >= 200)


print("\nCHOOSE on 2024-25: average log loss x1000, lower is better")
X = R[R.season == 2025]
for n in names:
    row = {lab: 1000 * ll(X[n], chances(X, nt, sh)[n]).mean() for lab, nt, sh in (("plain", 0, 1), ("short night", 1, 1), ("plain, independent", 0, 0))}
    print(f"  {n:6s}", {k: round(v, 2) for k, v in row.items()}, "own rate", round(1000 * ll(X[n], X["own_" + n]).mean(), 2))


def verdict(X, name, night):
    ch = chances(X, night, True)
    print(f"\n{name}, {len(X)} player-games, points {'short night' if night else 'plain'}: said/landed % (n) by band, ! = off by 3+")
    for n in names:
        a, b = ll(X[n], X["own_" + n]), ll(X[n], ch[n])
        print(f"  {n:6s} said {100 * np.mean(ch[n]):5.2f}% landed {100 * X[n].mean():5.2f}% | own rate {1000 * a.mean():.1f} -> ours {1000 * b.mean():.1f} (t {tstat(a - b, X.gid):+.1f}) | {bands(X[n], ch[n])}")


for nt in (0, 1):
    verdict(R[R.season == 2026], "2025-26", nt)

real = {(a, b): r for a, b, *r in pd.read_csv("data/history/players_2027.csv", dtype={"game_id": str, "player_id": str})[["game_id", "player_id", "min", "pts", "reb", "ast", "tpm"]].itertuples(index=False)}
own = R[R.season == 2027].set_index(["gid", "pid"])[["own_" + n for n in names]].to_dict("index")
F = []
for fn in glob.glob("data/predictions/2027/*.json"):
    d = json.load(open(fn)); gid = str(d["game_id"])
    if d.get("frozen") and d.get("result"):
        for lst in (d["payload"].get("players") or {}).values():
            for r in lst:
                a, o = real.get((gid, str(r["id"]))), own.get((gid, str(r["id"])))
                if r.get("out") or not a or not (a[0] or 0) > 0 or not o or (r.get("min") or 0) < 12:
                    continue
                F.append({"gid": gid, "pid": r["id"], **dict(zip(("min", "pts", "reb", "ast", "tpm"), a)), **{"p" + s: r[s] for s in ("pts", "reb", "ast", "tpm")}, **{"d_" + s: (r.get("disp") or L).get(s, L[s]) for s in ("pts", "reb", "ast", "tpm")}, **o})
F = pd.DataFrame(F)
F["dd"] = ((F[["pts", "reb", "ast"]] >= 10).sum(axis=1) >= 2).astype(int); F["td"] = (F[["pts", "reb", "ast"]] >= 10).all(axis=1).astype(int)
for (s, l), n in zip(MARKS, names):
    F[n] = (F[s] > l).astype(int)
for nt in (0, 1):
    verdict(F, "frozen 2026-27 pages", nt)


# ---- his own rate on top of ours (rule: model_plan.md 2026-12-24, third idea)
from scipy.optimize import minimize
lg = lambda p: np.log(np.clip(p, 1e-4, 1 - 1e-4) / (1 - np.clip(p, 1e-4, 1 - 1e-4)))
T = R[(R.season >= 2021) & (R.season <= 2025)]
cT, c26, cF = chances(T, 1, True), chances(R[R.season == 2026], 1, True), chances(F, 1, True)
print("\nBLEND with his own rate, fitted on 2020-21..2024-25")
for n in names:
    fx = lambda c, X: np.column_stack([np.ones(len(X)), lg(c[n]), lg(X["own_" + n])])
    A, y = fx(cT, T), T[n].to_numpy()
    w = minimize(lambda w: (np.logaddexp(0, A @ w) - y * (A @ w)).mean(), [0, 1, 0.0], method="BFGS").x
    out = [f"  {n:6s} w {np.round(w, 3)}"]
    for lab, c, X in (("2025-26", c26, R[R.season == 2026]), ("frozen", cF, F)):
        q = 1 / (1 + np.exp(-(fx(c, X) @ w))); d = ll(X[n], c[n]) - ll(X[n], q)
        out.append(f"{lab} {1000 * ll(X[n], c[n]).mean():.1f} -> {1000 * ll(X[n], q).mean():.1f} (t {tstat(d, X.gid):+.1f}) {bands(X[n], q)}")
    print(" | ".join(out))
x = F[F.pid.astype(str).isin([str(i) for i in ("3945274", "5104157", "3975", "4278073")])]
print("Doncic, Wembanyama, Curry, Gilgeous-Alexander 40+: said", round(cF["pts40"][x.index].sum() if hasattr(cF["pts40"], "index") else np.asarray(cF["pts40"])[x.index].sum(), 1), "landed", x.pts40.sum(), "of", len(x))
