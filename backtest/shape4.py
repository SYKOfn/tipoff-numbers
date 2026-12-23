"""Second look for points (research/model_plan.md 2026-12-23): short-night mixture fitted on past seasons only.
Run: python backtest/shape4.py PG.pkl"""
import glob, sys
from backtest import shape as S
import numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
from scipy.optimize import minimize
from pipeline.vsmarket import BLEND_W
sg = lambda v: 1 / (1 + np.exp(-v))


def mix_mean_at_median(line, dp, th, K):
    a, b, pi, rho = th; lo, hi, k = np.full(len(line), .05), np.full(len(line), 120.), np.floor(line).astype(int)
    for _ in range(30):
        m = (lo + hi) / 2; low = 1 - S.F(m, dp, th, K)[np.arange(len(m)), k] < .5
        lo, hi = np.where(low, m, lo), np.where(low, hi, m)
    return (lo + hi) / 2


def main():
    D = pd.read_pickle(sys.argv[1]); D = D[D.season.between(2024, 2026) & (D.pmin >= 18)]
    d0 = 3.2177; dp = (D.sq_pts + d0 * 100) / (D.sm_pts + 100); i = np.random.default_rng(0).choice(len(D), 30000, replace=False)
    mu, dp, y, K = D.ppts.values[i], dp.values[i], D.pts.values[i], S.KMAX["pts"]
    f = lambda x: S.nll(mu, dp, y, (np.exp(x[0]), np.exp(x[1]), .3 * sg(x[2]), sg(x[3])), K)
    r = minimize(f, [0, -.2, -1.5, -.5], method="Nelder-Mead", options=dict(maxiter=130, xatol=5e-3, fatol=1e-5))
    th = (1., float(np.exp(r.x[1])), float(.3 * sg(r.x[2])), float(sg(r.x[3])))
    print("fitted on", len(D), "past player-games: mean factor", round(float(np.exp(r.x[0])), 3), "spread", round(th[1], 3), "pi", round(th[2], 3), "rho", round(th[3], 3),
          "| nll one-piece", round(S.nll(mu, dp, y, (1, 1, 0, 1), K), 4), "mixture", round(r.fun, 4), flush=True)
    fs = sorted(glob.glob("data/predictions/2027/*.json"))
    with ProcessPoolExecutor(6) as ex:
        R = pd.DataFrame([r for x in ex.map(S.one, fs, chunksize=20) for r in x], columns=["gid", "made", "pid", "nm", "stat", "pub", "raw", "disp"])
    R = R[R.stat == "pts"]
    B = pd.read_csv("data/history/players_2027.csv", dtype={"game_id": str, "player_id": str}); B = B[B["min"].fillna(0) > 0]
    R = R.merge(B[["game_id", "player_id", "pts"]].rename(columns={"game_id": "gid", "player_id": "pid", "pts": "y"}), on=["gid", "pid"])
    G = pd.read_csv("data/history/games.csv", dtype={"game_id": str}, usecols=["game_id", "day"]); R["day"] = R.gid.map(G.set_index("game_id").day)
    med = S.lines(R); R["line"] = [med.get(k, np.nan) for k in zip(R.gid, R.nm, R.stat)]
    days = sorted(R.day.unique()); R = R[R.day >= "2026-12-05"].reset_index(drop=True); w = BLEND_W["pts"]; has = R.line.notna().values
    f0 = np.where(has, w * R.raw + (1 - w) * R.line, R.raw)
    f4 = R.raw.values.copy(); f4[has] = w * R.raw[has] + (1 - w) * mix_mean_at_median(R.line[has].values, R.disp[has].values, th, K)
    C0 = S.cdf(f0, R.disp.values, K); C4 = C0.copy(); C4[has] = S.F(f4[has], R.disp.values[has], th, K)
    ks = np.arange(K); Y = (R.y.values[:, None] <= ks).astype(float); sc = []
    for nm, C in (("F0", C0), ("F4", C4)):
        rps = ((C - Y) ** 2).sum(1); ok = has & (R.line != R.y).values; q = np.clip(1 - C[np.arange(len(R)), np.nan_to_num(np.floor(R.line)).astype(int)], .001, .999)[ok]
        o = (R.y > R.line).values[ok].astype(float); ll = -(o * np.log(q) + (1 - o) * np.log(1 - q)); P, H = 1 - C[:, :-1], 1 - Y[:, :-1]; m = (P >= .8) & (P <= .985)
        sc.append((rps, ll)); t = S.tg(sc[0][0] - rps, R.gid.values)[0] if nm == "F4" else 0; tl = S.tg(sc[0][1] - ll, R.gid.values[ok])[0] if nm == "F4" else 0
        print(f"  pts {nm}: score {rps.mean():.4f} (t {t:+.2f}, {R.gid.nunique()} games) | log loss at line {ll.mean():.4f} (t {tl:+.2f}) over said {q.mean():.3f} was {o.mean():.3f} | 80%+ said {P[m].mean():.3f} was {H[m].mean():.3f}")


if __name__ == "__main__":
    main()
