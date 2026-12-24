"""Confirmed starting five and role changes (research/model_plan.md 2026-12-24).  Run: python backtest/five.py PG.pkl"""
import glob, json, os, sys
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ".")
import numpy as np, pandas as pd
from model.player_engine import MAX_MIN, ROLE_BENCH, ROLE_START
K = ["min", "pts", "reb", "ast", "tpm"]
D = pd.read_pickle(sys.argv[1]).sort_values(["day", "gid"]).reset_index(drop=True)
D["starter"] = D.starter.astype(int)
D["prev"] = D.groupby(["season", "pid"]).starter.shift()
D = D[D.prev.notna() & (D.pmin >= 6)]

# this season's frozen pages: what we showed before tip, last game's role, tonight's real role
pl = pd.read_csv("data/history/players_2027.csv", dtype={"game_id": str, "player_id": str})
real = {(a, b): r for a, b, *r in pl[["game_id", "player_id", "starter"] + K].itertuples(index=False)}
F = []
for f in glob.glob("data/predictions/2027/*.json"):
    d = json.load(open(f))
    if not (d.get("frozen") and d.get("result")):
        continue
    for side, lst in (d["payload"].get("players") or {}).items():
        for r in lst:
            a = real.get((str(d["game_id"]), str(r["id"])))
            if r.get("out") or a is None or not (a[1] or 0) > 0 or r.get("started") is None or not r.get("min"):
                continue
            F.append((str(d["game_id"]), int(a[0]), int(r["started"]), bool(r.get("status")), *a[1:], *[r[k] for k in K]))
F = pd.DataFrame(F, columns=["gid", "starter", "prev", "listed"] + K + ["p" + k for k in K])


def miss(X, m):
    """Average miss (now, variant) and the gain's t, clustered by game. m = new minutes."""
    out, r = {}, np.asarray(m) / X.pmin.to_numpy()
    for k in ("min", "pts"):
        now, new = (X[k] - X["p" + k]).abs(), (X[k] - X["p" + k] * r).abs()
        g = (now - new).groupby(X.gid.to_numpy()).sum()
        out[k] = f"{now.mean():.2f} -> {new.mean():.2f} (t {g.sum() / np.sqrt(((g - g.mean()) ** 2).sum()):+.1f})"
    return out


line = lambda c, x: np.clip(c[0] + c[1] * x, 0.3 * x, MAX_MIN)
fit = D[D.season <= 2024]
C = {}
for s in (1, 0):
    x = fit[(fit.starter == s) & (fit.prev != s)]
    b, a = np.polyfit(x.pmin, x["min"], 1)
    C[s] = (round(a, 1), round(b, 2))
print("live lines", ROLE_START, ROLE_BENCH, "| refit to 2023-24", C)
SETS = [("2024-25", D[D.season == 2025]), ("2025-26", D[D.season == 2026]), ("frozen 2026-27", F)]
for name, X in SETS:
    ch = X[X.starter != X.prev]
    print(f"\n{name}: {len(X)} players, {len(ch)} changed role ({100 * len(ch) / len(X):.1f}%)")
    for s, lab, old in ((1, "now starts", ROLE_START), (0, "now benched", ROLE_BENCH)):
        x = ch[ch.starter == s]
        print(f"  {lab} n {len(x)}, projected {x.pmin.mean():.1f}, played {x['min'].mean():.1f}")
        print("    A live line ", miss(x, line(old, x.pmin)))
        print("    B refit line", miss(x, line(C[s], x.pmin)))
        if not s:
            y = x[~x.listed] if "listed" in x else x
            print("    x0.5 rule   ", miss(y, 0.5 * y.pmin), "| bench line on the same rows", miss(y, line(C[0], y.pmin)))
    for v, c in (("A", {1: ROLE_START, 0: ROLE_BENCH}), ("B", C)):
        print("  all changers", v, miss(ch, np.where(ch.starter == 1, line(c[1], ch.pmin), line(c[0], ch.pmin))))
    y = X[(X.starter == 1) & (X.prev == 1)]
    print(f"  still starting n {len(y)}: projected {y.pmin.mean():.1f}, played {y['min'].mean():.1f}")
