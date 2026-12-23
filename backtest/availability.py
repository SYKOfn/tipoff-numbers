"""Availability test (research/model_plan.md 2026-12-19): 2026-27 replay with the freeze statuses (A) vs box score (H) vs live.
Run: python backtest/availability.py 2>/dev/null | grep -E "^  " """
import os, sys, json, glob
os.chdir("/Users/josehiguerasellitri/tipoff"); sys.path.insert(0, ".")
import pandas as pd
from model import engine, player_engine as PE
from pipeline.store import load_games, load_players, load_stints
from pipeline.vsmarket import norm_name
from tools.rate import tstat, band
games, players = load_games(), load_players()
G = games.assign(gid=games.game_id.astype(str)).set_index("gid")
ptype = type(players.player_id.iloc[0])
st_, days_, live = {}, set(), []
for f in glob.glob("data/predictions/2027/*.json"):
    pj = json.load(open(f))
    if not (pj.get("result") and pj.get("frozen")) or pj["game_id"] not in G.index:
        continue
    gid = pj["game_id"]; day = G.loc[gid, "day"]; days_.add(day)
    for side, lst in (pj["payload"].get("players") or {}).items():
        team = G.loc[gid, side]
        st_[(day, team)] = {"st": {ptype(r["id"]): ("Out" if r.get("out") or (r.get("p_play") or 1) < 0.5 else r.get("status"))
                                   for r in lst or [] if r.get("id") is not None}}
        for r in lst or []:
            if not r.get("out"):
                live.append(dict(gid=gid, pid=str(r["id"]), name=norm_name(r.get("name", "")), tip=pj["tip"], **{s: r.get(s) for s in ("pts", "reb", "ast")}))
lock = {"st": st_, "days": days_, "season": 2027, "play": PE.LOCK_PLAY}
PE.LOCK = (st_, days_)
c = engine.build_context(games, players, [], {"half_life": 90, "lam": 3.0, "carry": 0.6, "lam_effects": 40.0}, stints=load_stints(), lock=lock)
pt, pe, pdisp, plogs, ptrack, byg = PE.walk(c, players, {}, 2027)
Arep = {(gid, str(r["id"])): r["proj"] for (gid, side), lst in pt.lock_rows.items() for r in lst}
box = players[players["min"].fillna(0) > 0]
Y = {(str(r.game_id), str(r.player_id)): r for r in box[["game_id", "player_id", "pts", "reb", "ast"]].itertuples(index=False)}
E = pd.read_csv("data/props/espn_lines.csv", dtype={"game_id": str}); E["ts"] = pd.to_datetime(E.fetched_at, utc=True, format="ISO8601"); E["nm"] = E.player.map(norm_name)
L = pd.DataFrame(live); L["tip"] = pd.to_datetime(L.tip, utc=True)
E = E.merge(L[["gid", "tip"]].drop_duplicates(), left_on="game_id", right_on="gid")
last = E[E.ts < E.tip].sort_values("ts").groupby(["game_id", "nm", "stat"]).line.last().to_dict()
W = {"pts": 0.25, "reb": 0.5, "ast": 0.5}; rows = []
for r in live:
    k = (r["gid"], r["pid"]); y, a, h = Y.get(k), Arep.get(k), plogs.get(k)
    if y is None or a is None or h is None:
        continue
    for st, w in W.items():
        ln = last.get((r["gid"], r["name"], st))
        if ln is None or r[st] is None:
            continue
        rows.append(dict(gid=r["gid"], stat=st, line=ln, y=getattr(y, st), live=r[st], A=w * a[st] + (1 - w) * ln, H=w * h[st] + (1 - w) * ln,
                         mA=a[st], mH=h[st]))
D = pd.DataFrame(rows); print("lines", len(D), "games", D.gid.nunique(), "| lock rows", len(Arep))
for st in W:
    d = D[D.stat == st]; out = []
    for col in ("live", "A", "H"):
        t, n = tstat(list(d.assign(x=(d.line - d.y).abs() - (d[col] - d.y).abs()).groupby("gid").x.mean()))
        out.append(f"{col} t {t:+.2f}")
    print(f"  {st}: " + "   ".join(out) + f"   | raw model miss A {(d.mA - d.y).abs().mean():.3f} H {(d.mH - d.y).abs().mean():.3f}")
for st in W:
    d = D[D.stat == st]
    t, n = tstat(list(d.assign(x=(d.live - d.y).abs() - (d.A - d.y).abs()).groupby("gid").x.mean()))
    print(f"  PAIRED {st}: A closer than live by {((d.live - d.y).abs() - (d.A - d.y).abs()).mean():+.3f}, t {t}")
