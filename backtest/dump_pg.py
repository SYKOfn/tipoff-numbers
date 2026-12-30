"""Every out-of-sample projection of the walk-forward replay with its result (2021-22 on), for model research.
Run: python backtest/dump_pg.py OUT.pkl   (read-only on the project)"""
import os, sys
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ".")
import pandas as pd
from model import engine, player_engine as PE, players as P
from pipeline.store import load_games, load_players, load_stints
own = {}
_note = P.note_disp
def note(q, actual, proj):
    d = q.get("dsp") or {}
    own[(str(actual["game_id"]), str(actual["player_id"]))] = (*d.get("pts", (0., 0.)), *d.get("reb", (0., 0.)))
    return _note(q, actual, proj)
P.note_disp = note
games, players = load_games(), load_players()
c = engine.build_context(games, players, [], {"half_life": 90, "lam": 3.0, "carry": 0.6, "lam_effects": 40.0}, stints=load_stints())
ev = {"pg": [], "floor": {}} if os.environ.get("FLOOR_REC") or os.environ.get("FLOOR") else {"pg": []}
pt, pe, disp, logs, track, byg = PE.walk(c, players, {}, 2027, ev=ev)
rows = []
for s, gid, team, side, pid, st, a, p in ev["pg"]:
    o = own.get((str(gid), str(pid)), (0., 0., 0., 0.))
    rows.append((s, str(gid), team, side, str(pid), st, *[a[k] for k in ("min", "pts", "reb", "ast", "tpm")], *[p[k] for k in ("min", "pts", "reb", "ast", "tpm")], *o))
D = pd.DataFrame(rows, columns=["season", "gid", "team", "side", "pid", "starter", "min", "pts", "reb", "ast", "tpm", "pmin", "ppts", "preb", "past", "ptpm", "sq_pts", "sm_pts", "sq_reb", "sm_reb"])
D["day"] = D.gid.map(games.assign(g=games.game_id.astype(str)).set_index("g").day)
for st in ("pts", "reb", "ast"):
    D["f_" + st] = [(ev.get("floor") or {}).get((g_, p_), {}).get(st, 0.0) for g_, p_ in zip(D.gid, D.pid)]
D.attrs["disp"] = disp; D.to_pickle(sys.argv[1])
print(len(D), D.groupby("season").size().to_dict(), disp)
