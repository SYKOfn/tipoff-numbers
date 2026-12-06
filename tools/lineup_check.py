"""Lineups (owner request 2026-12-06).
A: 2026-27 table - each team's most-used 5-man lineup vs its most efficient one (>= MINQ minutes), net points per 48.
B: cheap check - does the lineup gap add to our margin? Feature known before tip, from earlier games only:
   shrunk net/48 of each team's most-used lineup so far (home minus away). Second, upper-bound variant: the actual
   starting five's prior net (leaks starters, which are only confirmed ~30 min before tip; M1).
Pass rule (written before the run, M5 style): residual = actual - replay margin. Fit beta on one season, apply to the
other; the margin miss must improve by 0.03+ points in both directions and in 80%+ of day-block resamples."""
import sys
from collections import defaultdict

import numpy as np
import pandas as pd

H = "/Users/josehiguerasellitri/tipoff/data/history/"
MINQ, K = 40, 250.0  # min minutes for "most efficient"; shrink: net * m / (m + K)
G = pd.read_csv(H + "games.csv", dtype={"game_id": str}, usecols=["game_id", "day", "season", "home", "away"])
G = G.set_index("game_id")


def stints(season):
    f = H + (f"stints_{season}.csv" if season == 2027 else f"stints_{season}.csv.gz")
    S = pd.read_csv(f, dtype={"game_id": str})
    return S[S.game_id.isin(G.index)]


def lineup_rows(S):
    """one row per (game, team side) stint: team, lineup key, minutes, pts for, pts against."""
    out = []
    for r in S.itertuples():
        g = G.loc[r.game_id]
        m = r.dur / 60.0
        out.append((r.game_id, g.day, g.home, r.home_ids, m, r.h_pts, r.a_pts))
        out.append((r.game_id, g.day, g.away, r.away_ids, m, r.a_pts, r.h_pts))
    return pd.DataFrame(out, columns=["gid", "day", "team", "lu", "min", "pf", "pa"])


def names(season):
    f = H + (f"players_{season}.csv" if season == 2027 else f"players_{season}.csv.gz")
    P = pd.read_csv(f, usecols=["player_id", "name"]).drop_duplicates("player_id")
    return {str(int(a)): [w for w in b.split() if w.rstrip(".") not in ("Jr", "Sr", "II", "III", "IV")][-1] for a, b in zip(P.player_id, P.name)}


def part_a():
    L = lineup_rows(stints(2027))
    nm = names(2027)
    agg = L.groupby(["team", "lu"]).agg(min=("min", "sum"), pf=("pf", "sum"), pa=("pa", "sum")).reset_index()
    agg["net48"] = (agg.pf - agg.pa) / agg["min"] * 48
    tm = L.groupby("team")["min"].sum() / 5 * 5  # team minutes (each stint counted once per team)
    rows = []
    for t, a in agg.groupby("team"):
        mu = a.sort_values("min").iloc[-1]
        q = a[a["min"] >= MINQ]
        be = q.sort_values("net48").iloc[-1] if len(q) else mu
        rows.append([t, "-".join(sorted(nm.get(i, i) for i in mu.lu.split(";"))), round(mu["min"]),
                     round(100 * mu["min"] / tm[t]), round(mu.net48, 1),
                     "-".join(sorted(nm.get(i, i) for i in be.lu.split(";"))), round(be["min"]), round(be.net48, 1)])
    T = pd.DataFrame(rows, columns=["team", "most_used", "mu_min", "mu_share%", "mu_net48", "best", "b_min", "b_net48"])
    T["gap"] = (T.b_net48 - T.mu_net48).round(1)
    T = T.sort_values("mu_net48", ascending=False).reset_index(drop=True)
    T.index += 1
    T.to_csv(sys.argv[2] if len(sys.argv) > 2 else "lineups_2027.csv")
    pd.set_option("display.width", 250, "display.max_colwidth", 60)
    print(T.to_string())


def features(season):
    """per game: home-minus-away shrunk net48 of (a) the most-used lineup so far, (b) the starting five so far."""
    S = stints(season)
    L = lineup_rows(S)
    first = S.sort_values(["period", "start"]).groupby("game_id").first()
    acc = defaultdict(lambda: defaultdict(lambda: [0.0, 0.0]))  # team -> lu -> [min, net pts]
    out = {}
    for day, d in L.sort_values("day").groupby("day", sort=True):
        for gid in d.gid.unique():  # features from games before this day only
            g = G.loc[gid]
            fr = first.loc[gid] if gid in first.index else None
            fa, fb = [], []
            for t, ids in ((g.home, fr.home_ids if fr is not None else None), (g.away, fr.away_ids if fr is not None else None)):
                a = acc[t]
                if not a:
                    fa.append(0.0), fb.append(0.0)
                    continue
                lu = max(a, key=lambda k: a[k][0])
                sh = lambda k: a[k][1] / a[k][0] * 48 * a[k][0] / (a[k][0] + K) if k in a and a[k][0] > 0 else 0.0
                fa.append(sh(lu)), fb.append(sh(ids))
            out[gid] = (fa[0] - fa[1], fb[0] - fb[1])
        for r in d.itertuples():
            v = acc[r.team][r.lu]
            v[0] += r.min
            v[1] += r.pf - r.pa
    return out


def part_b():
    D = pd.read_csv(sys.argv[1], names=["gid", "day", "season", "m", "t", "am", "at"], dtype={"gid": str})
    D = D.drop_duplicates("gid", keep="last")
    fs = {}
    for s in (2026, 2027):
        fs.update(features(s))
    D = D[D.gid.isin(fs)].copy()
    D["fa"] = [fs[g][0] for g in D.gid]
    D["fb"] = [fs[g][1] for g in D.gid]
    D["res"] = D.am - D.m
    rng = np.random.default_rng(7)
    for f in ("fa", "fb"):
        print(f"\n== feature {f} ({'most-used lineup so far' if f == 'fa' else 'starting five so far (upper bound, leaks starters)'})")
        for s in (2026, 2027):
            x = D[D.season == s]
            print(f"  {s}: n={len(x)} corr(feature, residual)={np.corrcoef(x[f], x.res)[0, 1]:+.3f}")
        for fit, test in ((2026, 2027), (2027, 2026)):
            a, b = D[D.season == fit], D[D.season == test]
            beta = float((a[f] * a.res).sum() / (a[f] ** 2).sum())
            base = np.abs(b.res)
            new = np.abs(b.res - beta * b[f])
            days = b.day.unique()
            wins = 0
            for _ in range(1000):
                pick = rng.choice(days, len(days))
                idx = np.concatenate([np.flatnonzero(b.day.values == d) for d in pick])
                wins += new.values[idx].mean() < base.values[idx].mean()
            print(f"  fit {fit} -> test {test}: beta={beta:+.3f}  miss {base.mean():.3f} -> {new.mean():.3f}"
                  f" ({base.mean() - new.mean():+.3f}), better in {wins / 10:.0f}% of resamples")


if __name__ == "__main__":
    part_a()
    part_b()
