import json, numpy as np, pandas as pd
from pipeline.oddsapi import norm_name
from pipeline.store import PRED
P = pd.read_csv("data/history/players_2027.csv", dtype={"game_id": str})
act = {(r.game_id, str(r.player_id)): r for r in P.itertuples()}
proj = {}
for f in (PRED / "2027").glob("*.json"):
    d = json.loads(f.read_text())
    if d.get("frozen") and d["tip"][:10] >= "2026-11-25":
        for s in ("home", "away"):
            for p in ((d.get("payload") or {}).get("players") or {}).get(s, []):
                if not p.get("out"): proj[(str(d["game_id"]), norm_name(p["name"]))] = (p, d["tip"][:10])
L = pd.read_csv("data/props/lines.csv", dtype={"game_id": str})
L = L[(L.book == "pinnacle") & (L.phase == "close") & L.over.notna()].sort_values("fetched_at").drop_duplicates(["game_id", "player", "stat"], keep="last")
rows = []
for r in L.itertuples():
    x = proj.get((r.game_id, norm_name(r.player)))
    if not x or r.stat not in ("pts", "reb", "ast", "tpm", "pra"): continue
    p, day = x; a = act.get((r.game_id, str(p["id"])))
    if a is None or not a.min or p.get(r.stat) is None: continue
    y = a.pts + a.reb + a.ast if r.stat == "pra" else getattr(a, r.stat)
    rows.append((r.stat, day, (p.get("model") or {}).get(r.stat, p[r.stat]), r.line, y))  # raw model, not the blend
d = pd.DataFrame(rows, columns=["st", "day", "pr", "line", "y"]); W = np.round(np.arange(0, 1.01, .05), 2)
rng = np.random.default_rng(0); tot = {"us": 0, "pin": 0, "blend": 0, "n": 0}
for st, s in d.groupby("st"):
    out = []
    for day in s.day.unique():
        tr, te = s[s.day != day], s[s.day == day]
        w = W[np.argmin([(tr.y - (w * tr.pr + (1 - w) * tr.line)).abs().mean() for w in W])]
        out.append(pd.DataFrame({"us": (te.y - te.pr).abs(), "pin": (te.y - te.line).abs(), "bl": (te.y - (w * te.pr + (1 - w) * te.line)).abs(), "w": w, "day": day}))
    o = pd.concat(out); diff = (o.us - o.bl).values
    days = o.day.values; ud = np.unique(days)
    bs = [np.concatenate([diff[days == k] for k in rng.choice(ud, len(ud))]).mean() for _ in range(2000)]
    print(f"{st:4} n={len(o):3} days={len(ud)} our weight {o.w.mean():.2f} | miss us {o.us.mean():.3f} pin {o.pin.mean():.3f} blend {o.bl.mean():.3f} | blend beats us in {np.mean(np.array(bs) > 0):.0%}")
    tot["us"] += o.us.sum(); tot["pin"] += o.pin.sum(); tot["blend"] += o.bl.sum(); tot["n"] += len(o)
print("all stats", {k: round(v / tot["n"], 3) for k, v in tot.items() if k != "n"}, "n", tot["n"])
