"""Shape test (research/model_plan.md 2026-12-23): the bookmaker's line as a median, and a short-night mixture.
Run: python backtest/shape.py   (about a minute; read-only)"""
import glob, json, os, sys
from concurrent.futures import ProcessPoolExecutor
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ".")
import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.stats import nbinom
from pipeline.vsmarket import BLEND_W, norm_name
STATS = ("pts", "reb", "ast", "tpm", "pra")
KMAX = {"pts": 75, "reb": 32, "ast": 28, "tpm": 16, "pra": 105}


def one(f):
    d = json.load(open(f))
    if not (d.get("frozen") and d.get("result")):
        return []
    out = []
    for side in ("home", "away"):
        for r in (d["payload"].get("players") or {}).get(side) or []:
            if r.get("out"):
                continue
            for s in STATS:
                if r.get(s) is None or not (r.get("disp") or {}).get(s):
                    continue
                out.append((str(d["game_id"]), d["made_at"], str(r["id"]), norm_name(r["name"]), s, r[s],
                            (r.get("model") or {}).get(s, r[s]), r["disp"][s]))
    return out


def lines(R):
    """The line live would have used: consensus of each book's latest nearest-to-even line, else DraftKings via ESPN."""
    fz = R.drop_duplicates("gid").set_index("gid").made
    L = pd.read_csv("data/props/lines.csv", dtype={"game_id": str}, usecols=["fetched_at", "game_id", "player", "stat", "line", "over", "under", "book"])
    L = L[L.stat.isin(STATS) & L.line.notna() & L.game_id.isin(fz.index)]
    L = L[pd.to_datetime(L.fetched_at, utc=True, format="ISO8601").values <= pd.to_datetime(L.game_id.map(fz), utc=True, format="ISO8601").values]
    k = ["game_id", "player", "stat", "book"]
    L = L[L.fetched_at == L.groupby(k).fetched_at.transform("max")].copy()
    io, iu = 1 / L.over.astype(float), 1 / L.under.astype(float)
    L["d"] = (io / (io + iu) - .5).abs().fillna(.5)
    L = L.sort_values("d").drop_duplicates(k)
    med = {(g, norm_name(p), s): v for (g, p, s), v in L.groupby(["game_id", "player", "stat"]).line.median().items()}
    E = pd.read_csv("data/props/espn_lines.csv", dtype={"game_id": str}, usecols=["fetched_at", "game_id", "player", "stat", "line"])
    E = E[E.stat.isin(STATS) & E.line.notna() & E.game_id.isin(fz.index)]
    E = E[pd.to_datetime(E.fetched_at, utc=True, format="ISO8601").values <= pd.to_datetime(E.game_id.map(fz), utc=True, format="ISO8601").values]
    E = E.sort_values("fetched_at").drop_duplicates(["game_id", "player", "stat"], keep="last")
    for g, p, s, v in zip(E.game_id, E.player, E.stat, E.line):
        med.setdefault((g, norm_name(p), s), float(v))
    return med


def cdf(mu, dp, K):
    """P(X <= k) for k = 0..K-1, one row per player."""
    mu, dp = np.maximum(mu, .05)[:, None], np.maximum(dp, 1.02)[:, None]
    return nbinom.cdf(np.arange(K)[None, :], mu / (dp - 1), 1 / dp)


def mean_at_median(line, dp):
    """Mean with P(X > line) = 50% (vectorised mu_for_over)."""
    lo, hi, k = np.full(len(line), .05), np.full(len(line), 120.), np.floor(line)
    dp = np.maximum(dp, 1.02)
    for _ in range(40):
        m = (lo + hi) / 2
        low = nbinom.sf(k, m / (dp - 1), 1 / dp) < .5
        lo, hi = np.where(low, m, lo), np.where(low, hi, m)
    return (lo + hi) / 2


def F(mu, dp, th, K):
    a, b, pi, rho = th
    m, d = mu * a, 1 + (dp - 1) * b
    if pi <= 0:
        return cdf(m, d, K)
    top = m / (1 - pi + pi * rho)
    return (1 - pi) * cdf(top, d, K) + pi * cdf(top * rho, d, K)


def nll(mu, dp, y, th, K):
    C = F(mu, dp, th, K); y = np.minimum(y, K - 1).astype(int); i = np.arange(len(y))
    p = C[i, y] - np.where(y > 0, C[i, np.maximum(y - 1, 0)], 0)
    return -np.log(np.maximum(p, 1e-9)).mean()


def fit(mu, dp, y, K, mix):
    if not mix:
        r = minimize(lambda x: nll(mu, dp, y, (np.exp(x[0]), np.exp(x[1]), 0, 1), K), [0, 0], method="Nelder-Mead", options=dict(maxiter=60, xatol=2e-3, fatol=1e-5))
        return float(np.exp(r.x[0])), float(np.exp(r.x[1])), 0., 1.
    sg = lambda v: 1 / (1 + np.exp(-v))
    r = minimize(lambda x: nll(mu, dp, y, (np.exp(x[0]), np.exp(x[1]), .3 * sg(x[2]), sg(x[3])), K), [0, -.2, -1.5, -.5], method="Nelder-Mead", options=dict(maxiter=160, xatol=3e-3, fatol=1e-5))
    return float(np.exp(r.x[0])), float(np.exp(r.x[1])), float(.3 * sg(r.x[2])), float(sg(r.x[3]))


def tg(x, g):
    m = pd.Series(x).groupby(np.asarray(g)).mean()
    return m.mean() / (m.std(ddof=1) / len(m) ** .5), len(m)


def study(a):
    s, d, cut = a
    K = KMAX[s]; tr, te = (d.day < cut).values, (d.day >= cut).values
    y, dp = d.y.values, d.disp.values
    mus = {"F0": d.pub.values, "F1": d.mf1.values}
    ths = {"F0": (1, 1, 0, 1), "F1": (1, 1, 0, 1)}
    ths["F2"] = fit(mus["F1"][tr], dp[tr], y[tr], K, False)
    ths["F3"] = fit(mus["F1"][tr], dp[tr], y[tr], K, True)
    ks = np.arange(K); out = []; base = None
    Y = (y[te][:, None] <= ks).astype(float); ln = d.line.values[te]; ok = ~np.isnan(ln) & (ln != y[te])
    for f in ("F0", "F1", "F2", "F3"):
        C = F(mus["F0" if f == "F0" else "F1"][te], dp[te], ths[f], K)
        rps = ((C - Y) ** 2).sum(1)
        q = np.clip(1 - C[np.arange(te.sum()), np.nan_to_num(np.floor(ln)).astype(int)], .001, .999)[ok]
        o = (y[te] > ln)[ok].astype(float); ll = -(o * np.log(q) + (1 - o) * np.log(1 - q))
        P = 1 - C[:, :-1]; hit = 1 - Y[:, :-1]; m = (P >= .8) & (P <= .985)
        if f == "F0":
            base = (rps, ll)
        t, n = tg(base[0] - rps, d.gid.values[te]) if f != "F0" else (0, d.gid[te].nunique())
        tl = tg(base[1] - ll, d.gid.values[te][ok])[0] if f != "F0" else 0
        out.append(f"  {s} {f}: rps {rps.mean():.4f} (t {t:+.2f}, {n} games, {te.sum()} rows) | line logloss {ll.mean():.4f} (t {tl:+.2f}, n {ok.sum()}) "
                   f"over said {q.mean():.3f} was {o.mean():.3f} | 80%+ said {P[m].mean():.3f} was {hit[m].mean():.3f} | {tuple(round(v, 3) for v in ths[f])}")
    return "\n".join(out)


def main():
    fs = sorted(glob.glob("data/predictions/2027/*.json"))
    with ProcessPoolExecutor(6) as ex:
        R = pd.DataFrame([r for x in ex.map(one, fs, chunksize=20) for r in x], columns=["gid", "made", "pid", "nm", "stat", "pub", "raw", "disp"])
        B = pd.read_csv("data/history/players_2027.csv", dtype={"game_id": str, "player_id": str})
        B = B[B["min"].fillna(0) > 0]; B["pra"] = B.pts + B.reb + B.ast
        Y = B.melt(["game_id", "player_id", "day"] if "day" in B else ["game_id", "player_id"], list(STATS), "stat", "y").rename(columns={"game_id": "gid", "player_id": "pid"})
        R = R.merge(Y, on=["gid", "pid", "stat"]).dropna(subset=["y"])
        if "day" not in R:
            G = pd.read_csv("data/history/games.csv", dtype={"game_id": str}, usecols=["game_id", "day"]); R["day"] = R.gid.map(G.set_index("game_id").day)
        med = lines(R)
        R["line"] = [med.get(k, np.nan) for k in zip(R.gid, R.nm, R.stat)]
        R["mf1"] = R.pub; delta = pd.Series(0., index=R.index)
        for s, w in BLEND_W.items():  # today's live blend applied to every game, so F0 is the rule that is live now
            i = R.index[(R.stat == s) & R.line.notna()]
            f0 = w * R.raw[i] + (1 - w) * R.line[i]; f1 = w * R.raw[i] + (1 - w) * mean_at_median(R.line[i].values, R.disp[i].values)
            R.loc[i, "pub"], R.loc[i, "mf1"] = f0, f1
            nb = R.index[(R.stat == s) & R.line.isna()]; R.loc[nb, "pub"] = R.loc[nb, "mf1"] = R.raw[nb]
        P = R.pivot_table(index=["gid", "pid"], columns="stat", values=["pub", "mf1", "raw"])
        for c in ("pub", "mf1"):
            sh = sum((P[c][s] - P["raw"][s]) for s in ("pts", "reb", "ast")).to_dict(); i = R.index[R.stat == "pra"]
            R.loc[i, c] = [R.raw[j] + (sh.get((R.gid[j], R.pid[j])) or 0) for j in i]
        R = R.dropna(subset=["pub", "mf1"])
        days = sorted(R.day.unique()); cut = days[int(len(days) * .6)]
        print("rows", len(R), "games", R.gid.nunique(), "days", days[0], days[-1], "cut", cut, flush=True)
        for o in ex.map(study, [(s, R[R.stat == s].reset_index(drop=True), cut) for s in STATS]):
            print(o, flush=True)


if __name__ == "__main__":
    main()
