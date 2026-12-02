import json, glob, math, pandas as pd
from model.players import quant_range
P = pd.read_csv("data/history/players_2027.csv", dtype={"game_id": str})
act = {(r.game_id, str(r.player_id)): r for r in P.itertuples()}
def pmf(mu, d, K=200):
    mu = max(mu, .05); d = max(d, 1.02); r, q = mu / (d - 1), 1 / d; pk = math.exp(r * math.log(q)); o = []
    for k in range(K): o.append(pk); pk *= (k + r) / (k + 1) * (1 - q)
    return o
def nearest(mu, d):   # bounds whose tail chances are each closest to 10%
    p = pmf(mu, d); c = 0; cdf = []
    for x in p: c += x; cdf.append(c)
    a = min(range(len(p)), key=lambda k: abs((cdf[k - 1] if k else 0) - .1))
    b = min(range(len(p)), key=lambda k: abs((1 - cdf[k]) - .1))
    return [a, max(a, b)], sum(p[a:max(a, b) + 1])
rows = []
for f in glob.glob("data/predictions/2027/*.json"):
    g = json.load(open(f))
    if not g.get("frozen"): continue
    for s in ("home", "away"):
        for p in ((g.get("payload") or {}).get("players") or {}).get(s, []):
            a = act.get((str(g["game_id"]), str(p["id"])))
            if p.get("out") or not p.get("disp") or a is None or not a.min: continue
            for st in ("pts", "reb", "ast", "tpm", "pra"):
                if p.get(st) is None or st not in p["disp"]: continue
                y = a.pts + a.reb + a.ast if st == "pra" else getattr(a, st)
                c = quant_range(st, p[st], p["disp"]); pm = pmf(p[st], p["disp"][st])
                n_, nexp = nearest(p[st], p["disp"][st])
                rows.append((st, c[0] <= y <= c[1], sum(pm[c[0]:c[1] + 1]), n_[0] <= y <= n_[1], nexp, c[1] - c[0], n_[1] - n_[0]))
d = pd.DataFrame(rows, columns=["st", "cur_in", "cur_model", "new_in", "new_model", "cur_w", "new_w"])
print(d.groupby("st").mean().mul([100, 100, 100, 100, 1, 1]).round(1).assign(n=d.groupby("st").size()).to_string())
