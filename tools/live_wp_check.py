"""Calibration check of a live win-probability model on stored play-by-play.

P(home wins) = Phi((lead + m*r) / (sigma*sqrt(r)))
  lead = home - away score; r = share of 48 min left (OT: OT time left / 48);
  m = pre-game expected home margin = HCA + (shrunk season-to-date avg margin of home - away),
  HCA = 2.5 (0 if neutral); avg margin uses only earlier games that season, shrunk n/(n+10).
  (No stored pre-game predictions for past seasons, so this proxy is used.)
sigma = 13.5 * K (K=1 baseline; fixed fit on the earlier season, judged on the later one).
One point per game at the end of each minute (regular season games; OT minutes too).
Events stored before 2026-12-30 miss a third of free throws (store.save_events dropped the second make of a trip;
fixed, and gone from a season once it is fetched again), so the score is corrected to the true quarter-end scores
(linear between). With complete events the correction is close to zero.
Run: python tools/live_wp_check.py [seasons...]   (default 2024 2025 2026)
"""
import sys, math, os
import numpy as np, pandas as pd
from scipy.special import ndtr

H = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "history")
HCA, SIG, SHR = 2.5, 13.5, 10


def pregame_m(g):
    g = g[g.stype == 2].sort_values(["date", "game_id"])
    tot, n, out = {}, {}, {}
    for r in g.itertuples():
        def nr(t):
            return tot.get(t, 0.0) / (n.get(t, 0) + SHR)
        out[r.game_id] = (0 if r.neutral else HCA) + nr(r.home) - nr(r.away)
        mg = r.home_pts - r.away_pts
        for t, s in ((r.home, mg), (r.away, -mg)):
            tot[t] = tot.get(t, 0.0) + s
            n[t] = n.get(t, 0) + 1
    return out


def build(season, games):
    g = games[games.season == season]
    mm = pregame_m(g)
    g = g[g.stype == 2].set_index("game_id")
    ev = pd.read_csv(f"{H}/events_{season}.csv.gz")
    ev = ev[(ev.made == 1) & ev.kind.isin(["fg", "ft"]) & ev.game_id.isin(g.index)]
    rows = []
    for gid, e in ev.groupby("game_id"):
        e = e.sort_values("t")
        gm = g.loc[gid]
        if gm[["h_q1", "h_q2", "h_q3", "h_q4", "a_q1", "a_q2", "a_q3", "a_q4"]].isna().any():
            continue
        t = e.t.values
        v = e.val.values
        hv = np.where(e.side.values == "home", v, 0).cumsum()
        av = np.where(e.side.values == "away", v, 0).cumsum()
        end = 2880 + 300 * int(gm.ot)
        # events stored before 2026-12-30 miss a third of free throws: correct the score so it hits the
        # true cumulative score at every quarter end (and final), linear in time between knots
        kt = [0, 720, 1440, 2160, 2880] + ([end] if end > 2880 else [])
        th = np.cumsum([0] + [gm[f"h_q{i}"] for i in (1, 2, 3, 4)])
        ta = np.cumsum([0] + [gm[f"a_q{i}"] for i in (1, 2, 3, 4)])
        if end > 2880:
            th = np.append(th, gm.home_pts); ta = np.append(ta, gm.away_pts)
        elif th[-1] != gm.home_pts or ta[-1] != gm.away_pts:
            continue
        def cum(arr, k):
            i = np.searchsorted(t, k, side="right") - 1
            return arr[i] if i >= 0 else 0
        dh = [th[j] - cum(hv, k) for j, k in enumerate(kt)]
        da = [ta[j] - cum(av, k) for j, k in enumerate(kt)]
        win = 1 if gm.home_pts > gm.away_pts else 0
        for s in range(60, end, 60):
            h = cum(hv, s) + np.interp(s, kt, dh)
            a = cum(av, s) + np.interp(s, kt, da)
            if s <= 2880:
                r = (2880 - s) / 2880
            else:
                r = (2880 + 300 * math.ceil((s - 2880) / 300) - s) / 2880
            if r <= 0:
                continue
            rows.append((gid, h - a, r, mm[gid], win))
    return pd.DataFrame(rows, columns=["gid", "lead", "r", "m", "win"])


def prob(d, k=1.0, use_m=True):
    m = d.m.values if use_m else 0.0
    return ndtr((d.lead.values + m * d.r.values) / (SIG * k * np.sqrt(d.r.values)))


def brier(p, y):
    return float(np.mean((p - y) ** 2))


def table(p, y, label):
    print(f"  {label}")
    worst, ok = 0.0, True
    for lo in np.arange(0, 1, 0.1):
        s = (p >= lo) & (p < lo + 0.1 + (1e-9 if lo > 0.89 else 0))
        n = int(s.sum())
        if n == 0:
            continue
        st, ac = p[s].mean(), y[s].mean()
        gap = ac - st
        flag = ""
        if n >= 200:
            worst = max(worst, abs(gap))
            if abs(gap) > 0.03:
                ok = False; flag = " FAIL"
        print(f"    {lo:.1f}-{lo+.1:.1f} stated {st:.3f} actual {ac:.3f} gap {gap:+.3f} n={n}{flag}")
    print(f"  worst band gap (n>=200) {worst:.3f}  -> {'PASS' if ok else 'FAIL'}")
    return worst, ok


def main():
    seasons = [int(x) for x in sys.argv[1:]] or [2024, 2025, 2026]
    games = pd.read_csv(f"{H}/games.csv")
    D = {s: build(s, games) for s in seasons}
    fit = {}
    for s, d in D.items():
        y = d.win.values
        print(f"season {s}: {d.gid.nunique()} games, {len(d)} points")
        print(f"  Brier with m {brier(prob(d), y):.4f} | m=0 {brier(prob(d, use_m=False), y):.4f}")
        table(prob(d), y, "with m, sigma=13.5")
    e, l = seasons[-2], seasons[-1]
    ks = np.arange(0.8, 2.01, 0.01)
    kbest = min(ks, key=lambda k: brier(prob(D[e], k), D[e].win.values))
    print(f"\nfix: scale k on sigma fit on {e}: k={kbest:.2f}")
    d = D[l]; y = d.win.values
    print(f"  {l} Brier k={kbest:.2f}: {brier(prob(d, kbest), y):.4f} (k=1: {brier(prob(d), y):.4f})")
    table(prob(d, kbest), y, f"{l} with m, sigma={SIG*kbest:.2f}")


if __name__ == "__main__":
    main()
