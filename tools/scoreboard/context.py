import json, glob, numpy as np, pandas as pd
P = pd.read_csv("data/history/players_2027.csv", dtype={"game_id": str})
G = pd.read_csv("data/history/games.csv", dtype={"game_id": str}); G = G[G.season == G.season.max()].copy()
G["date"] = pd.to_datetime(G.date); G = G.sort_values("date")
P = P.merge(G[["game_id", "date"]], on="game_id")
ppg = P[P["min"] > 0].sort_values("date").groupby("player_id").pts.agg("mean")   # season scoring (whole season; only for ranking who is out)
act = {(r.game_id, str(r.player_id)): r for r in P.itertuples()}
# opponent points allowed per game before each game
al = pd.concat([G[["game_id", "date", "home", "away_pts"]].rename(columns={"home": "t", "away_pts": "allowed"}),
                G[["game_id", "date", "away", "home_pts"]].rename(columns={"away": "t", "home_pts": "allowed"})]).sort_values("date")
al["prior"] = al.groupby("t").allowed.transform(lambda x: x.shift().expanding(3).mean())
allowed = {(r.game_id, r.t): r.prior for r in al.itertuples()}
refs = dict(zip(G.game_id, G.refs.fillna("")))
rows = []
for f in glob.glob("data/predictions/2027/*.json"):
    j = json.load(open(f))
    if not j.get("frozen"): continue
    g = str(j["game_id"]); pl = (j.get("payload") or {}).get("players") or {}
    teams = {"home": j["payload"].get("home") or (j.get("home")), "away": j["payload"].get("away") or j.get("away")}
    for s in ("home", "away"):
        lst = pl.get(s, []); lost = sum(ppg.get(int(p["id"]), 0) for p in lst if p.get("out"))
        for p in lst:
            a = act.get((g, str(p["id"])))
            if p.get("out") or a is None or not a.min or not p.get("min"): continue
            opp = [t for t in (G.loc[G.game_id == g, "home"].tolist() + G.loc[G.game_id == g, "away"].tolist()) if t != a.team]
            rows.append(dict(lost=lost, opp_allowed=allowed.get((g, opp[0])) if opp else np.nan, ref=refs.get(g, ""),
                             dm=a.min - p["min"], pres=a.pts - p["pts"] * a.min / p["min"], fta_res=a.fta - p.get("fta", 0) * a.min / p["min"], g=g))
d = pd.DataFrame(rows); print("n", len(d))
def show(y, x, bins):
    s = d[[y, x]].dropna(); q = pd.cut(s[x], bins); t = s.groupby(q, observed=True)[y].agg(["size", "mean"])
    print(f"{y} by {x}: corr {s[y].corr(s[x]):+.3f} |", " ".join(f"{k}:{m:+.2f}(n{int(n)})" for k, (n, m) in t.iterrows()))
show("pres", "lost", [-1, 0.5, 10, 20, 99]); show("dm", "lost", [-1, 0.5, 10, 20, 99])
show("pres", "opp_allowed", [0, 110, 114, 118, 999])
# referees: per crew-member average FTA and points residual per game (members with 10+ player-games)
r = d.assign(ref=d.ref.str.split(r"[;,|]")).explode("ref"); r["ref"] = r.ref.str.strip(); r = r[r.ref != ""]
t = r.groupby("ref").agg(n=("g", "nunique"), fta=("fta_res", "mean"), pts=("pres", "mean")); t = t[t.n >= 8]
print("refs with 8+ games:", len(t), "| FTA residual spread sd", round(t.fta.std(), 3), "pts residual sd", round(t.pts.std(), 3),
      "| top 3 by pts:", t.pts.sort_values().tail(3).round(2).to_dict(), "bottom 3:", t.pts.sort_values().head(3).round(2).to_dict())
