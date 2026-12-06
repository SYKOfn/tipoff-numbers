"""Luck-removed lineups (owner question 2026-12-06: "isn't there a way to figure luck?").
1. Shooting luck: every 3-point attempt counts as 3 x league 3P% (that season), every free throw as the shooter's
   season FT% (shrunk to league over 100 FTA). 2-point shots stay as they were. Standard "luck-adjusted" net rating.
2. Sample luck: empirical-Bayes shrink. Observed spread of lineup net/48 = true spread + noise that falls with minutes;
   estimate both from the data, shrink each lineup by m / (m + K) with K = noise / true variance.
Then the same cheap check as lu.py (same pass rule) with the luck-removed most-used-lineup feature."""
import sys
from collections import defaultdict

import numpy as np
import pandas as pd

from tools import lineup_check as lu

H = lu.H


def stint_adj(season):
    """stints with h_adj / a_adj = luck-removed points."""
    S = lu.stints(season).copy()
    E = pd.read_csv(H + f"events_{season}.csv.gz", dtype={"game_id": str})
    E = E[E.kind.isin(["fg", "ft"])]
    f3 = E[(E.kind == "fg") & (E.val == 3)]
    p3 = f3.made.mean()
    ft = E[E.kind == "ft"]
    lg = ft.made.mean()
    g = ft.groupby("pid").made.agg(["sum", "count"])
    pft = ((g["sum"] + 100 * lg) / (g["count"] + 100)).to_dict()
    E["dx"] = 0.0
    m3 = (E.kind == "fg") & (E.val == 3)
    E.loc[m3, "dx"] = 3 * p3 - 3 * E.loc[m3, "made"]
    mf = E.kind == "ft"
    E.loc[mf, "dx"] = E.loc[mf, "pid"].map(pft).fillna(lg) - E.loc[mf, "made"]
    S["t0"] = S.start
    S["t1"] = S.start + S.dur
    adj = np.zeros((len(S), 2))
    pos = {gid: i for gid, i in zip(*np.unique(S.game_id.values, return_index=True))}
    Sg = {k: v for k, v in S.reset_index(drop=True).groupby("game_id")}
    for gid, e in E.groupby("game_id"):
        if gid not in Sg:
            continue
        s = Sg[gid]
        t0, t1 = s.t0.values, s.t1.values
        for t, side, dx in zip(e.t.values, e.side.values, e.dx.values):
            # free throws at the stint boundary belong to the stint that was on court for the foul: take the earlier one
            k = np.flatnonzero((t0 < t) & (t <= t1))
            if not len(k):
                k = np.flatnonzero((t0 <= t) & (t <= t1))
            if len(k):
                adj[s.index[k[0]], 0 if side == "home" else 1] += dx
    S = S.reset_index(drop=True)
    S["h_pts"] = S.h_pts + adj[:, 0]
    S["a_pts"] = S.a_pts + adj[:, 1]
    print(f"{season}: league 3P% {p3:.3f}, FT% {lg:.3f}, total luck moved {np.abs(adj).sum():.0f} pts")
    return S


def eb_k(agg):
    """K = noise variance per 48 min / true variance, from lineups with 10+ minutes (method of moments)."""
    a = agg[agg["min"] >= 10]
    w = a["min"].values
    x = a.net48.values
    mu = np.average(x, weights=w)
    # var(net48 | m) ~ tau2 + s2 * 48 / m ; regress squared deviations on 48/m
    y = (x - mu) ** 2
    X = np.c_[np.ones(len(a)), 48 / w]
    tau2, s2 = np.linalg.lstsq(X * np.sqrt(w)[:, None], y * np.sqrt(w), rcond=None)[0]
    tau2 = max(tau2, 1e-6)
    return s2 * 48 / tau2, tau2, s2


def table(S, nm):
    L = lu.lineup_rows(S)
    agg = L.groupby(["team", "lu"]).agg(min=("min", "sum"), pf=("pf", "sum"), pa=("pa", "sum")).reset_index()
    agg["net48"] = (agg.pf - agg.pa) / agg["min"] * 48
    K, tau2, s2 = eb_k(agg)
    print(f"true spread of lineups (sd) {np.sqrt(tau2):.1f} per 48; noise sd at 48 min {np.sqrt(s2):.1f}; K = {K:.0f} minutes")
    agg["true"] = agg.net48 * agg["min"] / (agg["min"] + K)
    se = np.sqrt(1 / (1 / tau2 + agg["min"] / (48 * s2)))
    agg["lo"], agg["hi"] = agg.true - 1.645 * se, agg.true + 1.645 * se
    return agg, K


def main():
    nm = lu.names(2027)
    raw, _ = table(lu.stints(2027), nm)
    S27 = stint_adj(2027)
    agg, K = table(S27, nm)
    agg = agg.merge(raw[["team", "lu", "net48"]].rename(columns={"net48": "raw48"}), on=["team", "lu"])
    nmf = lambda k: "-".join(sorted(nm.get(i, i) for i in k.split(";")))
    rows = []
    for t, a in agg.groupby("team"):
        mu = a.sort_values("min").iloc[-1]
        be = a.sort_values("true").iloc[-1]
        rows.append([t, nmf(mu.lu), round(mu["min"]), round(mu.raw48, 1), round(mu.net48, 1), round(mu.true, 1),
                     f"{mu.lo:+.0f}..{mu.hi:+.0f}", nmf(be.lu), round(be["min"]), round(be.raw48, 1), round(be.true, 1)])
    T = pd.DataFrame(rows, columns=["team", "most_used", "min", "raw", "shot_luck_out", "true_est", "90%_range",
                                    "best_true", "b_min", "b_raw", "b_true"])
    T = T.sort_values("true_est", ascending=False).reset_index(drop=True)
    T.index += 1
    T.to_csv("/Users/josehiguerasellitri/tipoff/drafts/lineups_2027_luck.csv")
    pd.set_option("display.width", 260, "display.max_colwidth", 50)
    print(T.to_string())
    # cheap check with the luck-removed, EB-shrunk most-used-lineup feature
    lu.K = K
    orig = lu.stints
    cache = {s: stint_adj(s) for s in (2026, 2027)}
    lu.stints = lambda s: cache[s]
    lu.part_b()
    lu.stints = orig


if __name__ == "__main__":
    main()
