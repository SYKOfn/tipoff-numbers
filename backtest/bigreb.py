"""Big rebounders: is there a weak spot, and do recent rate or missing teammates help? (research/model_plan.md 2026-12-27)
Run: python backtest/bigreb.py PG.pkl"""
import collections, glob, os, runpy, sys
import numpy as np, pandas as pd
m = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "parts.py"), run_name="x"); P, D = m["P"], m["D"]
P = P.merge(D.groupby("game_id").season.first().reset_index(), on="game_id", how="left"); P["season"] = P.season.ffill()
s = P.groupby(["player_id", "season"], sort=False)
for c in ("reb", "min"): P["s10_" + c] = s[c].transform(lambda x: x.shift().rolling(10, min_periods=10).mean())
g = P.groupby("player_id", sort=False)
r10, m10 = (g[c].transform(lambda x: x.shift().rolling(10, min_periods=8).sum()) for c in ("reb", "min")); P["rate10"] = r10 / m10
# rebounds of rotation teammates who sit out: played 5+ of the team's last 10, 12+ minutes on average
hist, last, miss = collections.defaultdict(lambda: collections.deque(maxlen=10)), {}, {}
for (dt, gid, tm), z in P.groupby(["date", "game_id", "team"], sort=False):
    now = dict(zip(z.player_id, zip(z["min"], z.reb))); cnt = collections.Counter(p for d in hist[tm] for p in d)
    v = 0.0
    for p, n in cnt.items():
        if n >= 5 and p not in now:
            a = [d[p] for d in hist[tm] if p in d]
            if np.mean([q[0] for q in a]) >= 12: v += np.mean([q[1] for q in a])
    miss[(gid, tm)] = v; hist[tm].append(now)
P["mis"] = [miss[k] for k in zip(P.game_id, P.team)]
P["mis_usual"] = P.groupby("player_id", sort=False).mis.transform(lambda x: x.shift().ewm(halflife=15, min_periods=5).mean())
x = D.merge(P[["game_id", "player_id", "s10_reb", "s10_min", "rate10", "mis", "mis_usual"]], on=["game_id", "player_id"])
tt = lambda d, k: (lambda q: q.mean() / (q.std() / len(q) ** .5))(d.groupby(k).mean())
w = x[(x.s10_min >= 20) & (x.s10_reb >= 8)]; d = (w.reb - w.s10_reb).abs() - (w.reb - w.preb).abs()
print("averaging 8+, same season only: season (n) last10 -> ours")
print("  " + " | ".join(f"{int(k)} ({len(z)}) {(z.reb - z.s10_reb).abs().mean():.2f}->{(z.reb - z.preb).abs().mean():.2f}" for k, z in w.groupby("season")))
print(f"  all: better by {d.mean():.3f} (t {tt(d, w.game_id):+.1f}, n {len(w)})")
x["f_F1"] = (x.rate10 / (x.preb / x.pmin) - 1).clip(-.6, .6); x["f_F2"] = (x.mis - x.mis_usual) / 10
for n in ("F1", "F2"):
    z = x[x.preb >= 6].dropna(subset=["f_" + n]); p, y, f = z.preb, z.reb, z["f_" + n]; tr = z.season <= 2025; f = f - f[tr].mean(); q = p * f
    b = (q * (y - p))[tr].sum() / (q ** 2)[tr].sum(); out = []
    for lab, k in (("to 2024-25", tr), ("2025-26", z.season == 2026), ("2026-27", z.season == 2027)):
        e = ((y - p).abs() - (y - p * (1 + b * f)).abs())[k]
        out.append(f"{lab} n {k.sum()} {(y - p).abs()[k].mean():.4f}->{(y - p * (1 + b * f)).abs()[k].mean():.4f} t {tt(e, z.game_id[k]):+.1f}")
    print(f"{n} weight {b:+.3f} (typical size {100 * abs(b) * f.std():.1f}%) | " + " | ".join(out))
