import json, glob, math, numpy as np, pandas as pd
from pipeline.oddsapi import norm_name
P = pd.read_csv("data/history/players_2027.csv", dtype={"game_id": str})
G = pd.read_csv("data/history/games.csv", dtype={"game_id": str}); G = G[G.season == G.season.max()].copy(); G["date"] = pd.to_datetime(G.date)
P = P.merge(G[["game_id", "date"]], on="game_id")
mpg = P[P["min"] > 0].groupby("player_id")["min"].mean()
act = {(r.game_id, str(r.player_id)): r for r in P.itertuples()}
# pace: possessions per team-game, prior average per team
pos = []
for r in G.itertuples():
    for t, s in ((r.home, "h"), (r.away, "a")):
        v = getattr(r, f"{s}_fga") - getattr(r, f"{s}_oreb") + getattr(r, f"{s}_tov") + 0.44 * getattr(r, f"{s}_fta")
        pos.append((r.game_id, r.date, t, v))
pos = pd.DataFrame(pos, columns=["g", "date", "t", "v"]).sort_values("date")
pos["prior"] = pos.groupby("t").v.transform(lambda x: x.shift().expanding(3).mean()); lg = pos.v.mean()
pace = {(r.g, r.t): r.prior for r in pos.itertuples()}
def nb_median(mu, d):
    mu = max(mu, .05); d = max(d, 1.02); r, q = mu / (d - 1), 1 / d; pk = math.exp(r * math.log(q)); c = 0
    for k in range(300):
        c += pk
        if c >= .5: return k
        pk *= (k + r) / (k + 1) * (1 - q)
L = pd.read_csv("data/props/lines.csv", dtype={"game_id": str}); L = L[(L.book == "pinnacle") & (L.phase == "close")].sort_values("fetched_at").drop_duplicates(["game_id", "player", "stat"], keep="last")
line = {(r.game_id, norm_name(r.player), r.stat): r.line for r in L.itertuples()}
rows = []
for f in glob.glob("data/predictions/2027/*.json"):
    j = json.load(open(f))
    if not j.get("frozen"): continue
    g = str(j["game_id"]); pl = (j.get("payload") or {}).get("players") or {}
    gm = G[G.game_id == g]
    if gm.empty: continue
    side_team = {"home": gm.home.iloc[0], "away": gm.away.iloc[0]}
    for s, o in (("home", "away"), ("away", "home")):
        opp_out = sum(mpg.get(int(p["id"]), 0) for p in pl.get(o, []) if p.get("out"))
        pc = (pace.get((g, side_team[s])) or np.nan) + (pace.get((g, side_team[o])) or np.nan) - 2 * lg
        for p in pl.get(s, []):
            a = act.get((g, str(p["id"])))
            if p.get("out") or a is None or not a.min or not p.get("min"): continue
            row = dict(day=j["tip"][:10], pm=p["min"], am=a.min, pace=pc, opp_out=opp_out,
                       pres=a.pts - p["pts"] * a.min / p["min"], rres=a.reb - p["reb"] * a.min / p["min"])
            for st in ("pts", "reb", "ast", "tpm", "pra"):
                y = a.pts + a.reb + a.ast if st == "pra" else getattr(a, st)
                row[st], row["y_" + st] = p.get(st), y
                dd = (p.get("disp") or {}).get(st)
                row["med_" + st] = nb_median(p[st], dd) if dd and p.get(st) is not None else np.nan
                row["ln_" + st] = line.get((g, norm_name(p["name"]), st), np.nan)
            rows.append(row)
d = pd.DataFrame(rows); print("n", len(d))
print("--- 2. mean vs median (average miss)")
for st in ("pts", "reb", "ast", "tpm", "pra"):
    s = d.dropna(subset=["med_" + st, st])
    print(f"  {st}: n {len(s)} mean {(s['y_'+st]-s[st]).abs().mean():.3f} median {(s['y_'+st]-s['med_'+st]).abs().mean():.3f}")
print("--- 1. market-implied minutes (fit first half of days, score second half)")
for st in ("pts", "pra"):
    s = d.dropna(subset=["ln_" + st]).copy(); s = s[(s[st] > 0) & (s["ln_" + st] > 0)]
    s["x"] = np.log(s["ln_" + st] / s[st]); s["dm"] = s.am - s.pm
    days = sorted(s.day.unique()); cut = days[len(days) // 2]; tr, te = s[s.day < cut], s[s.day >= cut]
    b = np.polyfit(tr.x, tr.dm, 1)
    newm = (te.pm + np.polyval(b, te.x)).clip(lower=1); k = newm / te.pm
    for t in ("pts", "pra"):
        print(f"  using {st} line, slope {b[0]:+.1f} min per log-unit, test n {len(te)}: {t} miss {(te['y_'+t]-te[t]).abs().mean():.3f} -> {(te['y_'+t]-te[t]*k).abs().mean():.3f}; minutes miss {(te.am-te.pm).abs().mean():.2f} -> {(te.am-newm).abs().mean():.2f}")
print("--- 3. pace / 6. opponent missing players")
for y, x, bins in (("pres", "pace", [-99, -4, -1.5, 1.5, 4, 99]), ("pres", "opp_out", [-1, .5, 25, 50, 999]), ("rres", "opp_out", [-1, .5, 25, 50, 999])):
    s = d[[y, x]].dropna(); t = s.groupby(pd.cut(s[x], bins), observed=True)[y].agg(["size", "mean"])
    print(f"  {y} by {x}: corr {s[y].corr(s[x]):+.3f} |", " ".join(f"{k}:{m:+.2f}(n{int(n)})" for k, (n, m) in t.iterrows()))
