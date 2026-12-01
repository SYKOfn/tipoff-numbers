"""Cheap check (model_plan.md, man-to-man): upper bound on what defender quality can add.
Uses the ACTUAL defenders of each game (an oracle no live model has), so a small result closes the idea.
Expected points = scorer's prior points per matchup possession x his possessions that game. Defender quality =
his prior points allowed per possession above the scorers' own rates, shrunk (K possessions). Earlier games only."""
import numpy as np, pandas as pd
K = 300.0
m = pd.read_csv("data/history/matchups_2025-26.csv.gz", dtype={"game_id": str})
m = m.sort_values(["date", "game_id"])
dates = sorted(m.date.unique())
s_pts, s_pos, d_ex, d_pos = {}, {}, {}, {}
out = []
for dt in dates:
    day = m[m.date == dt]
    # scorer expected rate, defender quality from earlier days only
    lg = sum(s_pts.values()) / max(sum(s_pos.values()), 1) if s_pos else 1.0
    rate = day.off_id.map(lambda i: (s_pts.get(i, 0) + 20 * lg) / (s_pos.get(i, 0) + 20))
    q = day.def_id.map(lambda i: d_ex.get(i, 0) / (d_pos.get(i, 0) + K))
    day = day.assign(exp=rate * day.poss, adj=q * day.poss)
    g = day.groupby(["game_id", "off_id"]).agg(pts=("pts", "sum"), exp=("exp", "sum"), adj=("adj", "sum"), poss=("poss", "sum"))
    g["date"] = dt; out.append(g.reset_index())
    # update with today's results
    for i, v in day.groupby("off_id")[["pts", "poss"]].sum().iterrows():
        s_pts[i] = s_pts.get(i, 0) + v.pts; s_pos[i] = s_pos.get(i, 0) + v.poss
    day = day.assign(ex=day.pts - day.exp)
    for i, v in day.groupby("def_id")[["ex", "poss"]].sum().iterrows():
        d_ex[i] = d_ex.get(i, 0) + v.ex; d_pos[i] = d_pos.get(i, 0) + v.poss
r = pd.concat(out)
r = r[(r.poss >= 20) & (r.date >= dates[len(dates) // 5])]  # skip the first fifth (no history yet)
res = r.pts - r.exp
half = r.date < sorted(r.date.unique())[len(r.date.unique()) // 2]
b = np.polyfit(r.adj[half], res[half], 1)  # fit on first half, judge on second
t = ~half
base = (r.pts[t] - r.exp[t]).abs().mean()
new = (r.pts[t] - r.exp[t] - np.polyval(b, r.adj[t])).abs().mean()
print(f"scorer-games {len(r)} (judged {t.sum()}), slope {b[0]:.2f}, corr {np.corrcoef(r.adj, res)[0,1]:.3f}")
print(f"defender adj sd {r.adj.std():.2f} pts; points miss {base:.3f} -> {new:.3f} (gain {base-new:+.3f}) with oracle defenders")
