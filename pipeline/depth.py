"""Content-depth fields: player context, defence vs position, our accuracy, 'without X' splits.
All take the enriched frame from player_pages.enrich (one row per player-game played)."""
import glob
import json
import math

import pandas as pd


def _r(x, d=1):
    try:
        x = float(x)
        return None if math.isnan(x) or math.isinf(x) else round(x, d)
    except (TypeError, ValueError):
        return None


def _cur(ep, cur):
    if ep is None or not len(ep):
        return pd.DataFrame()
    return ep[ep["season"] == cur].sort_values(["day", "game_id"])


def ctx_index(ep, cur):
    """pid -> {"l5", "szn", "opp": {team: (avg pts, n)}} for this season."""
    out = {}
    d = _cur(ep, cur)
    for pid, g in d.groupby(d["player_id"].astype(str)):
        pts = g["pts"].astype(float)
        out[pid] = {"l5": [int(x) for x in pts.tail(5)], "szn": _r(pts.mean()),
                    "opp": {o: (_r(x.mean()), len(x)) for o, x in pts.groupby(g["opp"])}}
    return out


def player_ctx(idx, pid, opp):
    c = idx.get(str(pid))
    if not c:
        return None
    v = c["opp"].get(opp)
    return {"l5": c["l5"], "szn": c["szn"], "vs": [v[0], v[1]] if v else None}


def def_vs_pos(ep, cur):
    """team -> pos -> pts/reb/ast allowed per game to that position (rank 1 = most pts allowed)."""
    d = _cur(ep, cur)
    d = d[d["stype"] == 2] if len(d) else d
    if not len(d):
        return {}
    ng = d.groupby("opp")["game_id"].nunique()
    s = d.groupby(["opp", "pos"])[["pts", "reb", "ast"]].sum()
    out = {}
    for (team, pos), r in s.iterrows():
        if pos not in ("G", "F", "C"):
            continue
        n = ng[team]
        out.setdefault(team, {})[pos] = {"pts": _r(r["pts"] / n), "reb": _r(r["reb"] / n), "ast": _r(r["ast"] / n)}
    for pos in ("G", "F", "C"):
        for st, key in (("pts", "rank"), ("reb", "rank_reb"), ("ast", "rank_ast")):
            order = sorted((t for t in out if pos in out[t]), key=lambda t: -(out[t][pos][st] or 0))
            for i, t in enumerate(order):
                out[t][pos][key] = i + 1
    return out


def accuracy(ep, pred_glob):
    """pid -> {"n", "pts_mae", "rng_hit"} from frozen projections joined to box scores."""
    if ep is None or not len(ep):
        return {}
    act = {(str(g), str(p)): v for g, p, v in zip(ep["game_id"], ep["player_id"], ep["pts"])}
    err, hit = {}, {}
    for f in glob.glob(pred_glob):
        try:
            d = json.load(open(f))
        except (OSError, ValueError):
            continue
        if not d.get("frozen"):
            continue
        gid = str(d.get("game_id"))
        for side in ("home", "away"):
            for p in ((d.get("payload") or {}).get("players") or {}).get(side, []):
                a = act.get((gid, str(p.get("id"))))
                if a is None or p.get("out") or p.get("pts") is None:
                    continue
                pid = str(p["id"])
                err.setdefault(pid, []).append(abs(float(p["pts"]) - float(a)))
                rg = (p.get("rng") or {}).get("pts")
                if rg:
                    hit.setdefault(pid, []).append(rg[0] <= a <= rg[1])
    return {pid: {"n": len(e), "pts_mae": _r(sum(e) / len(e)),
                  "rng_hit": _r(sum(hit[pid]) / len(hit[pid]), 2) if len(hit.get(pid, [])) >= 5 and len(e) >= 5 else None}
            for pid, e in err.items()}


def without(ep, cur, team, missing_list, min_n=3):
    """For the top 2 out players by share: top 2 teammates' plain pts averages in games he missed."""
    d = _cur(ep, cur)
    if not len(d) or not missing_list:
        return []
    t = d[d["team"] == team]
    games = set(t["game_id"])
    out = []
    for m in sorted(missing_list, key=lambda x: -(x.get("share") or 0))[:2]:
        pr = t[t["name"] == m.get("name")]
        if not len(pr):
            continue
        missed = games - set(pr["game_id"])
        if len(missed) < min_n:
            continue
        g = t[t["game_id"].isin(missed) & (t["name"] != m["name"])]
        mates = []
        for nm, x in g.groupby("name"):
            if len(x) >= min_n:
                mates.append({"name": nm, "pts": _r(x["pts"].mean()), "n": len(x)})
        mates.sort(key=lambda z: -z["pts"])
        if mates:
            out.append({"out": m["name"], "mates": mates[:2]})
    return out


def rotation(stints, ep, cur, n_games=10, top=12):
    """{team: {players:[{id,name,min}], grid:[[48 floats]], games}}: share of the team's last n games each
    player was on court in each regulation minute. stints.start is cumulative game seconds."""
    e = _cur(ep, cur)
    if stints is None or not len(stints) or not len(e):
        return {}
    s = stints[stints["start"] < 2880].copy()
    s["game_id"] = s["game_id"].astype(str)
    e = e.assign(game_id=e["game_id"].astype(str))
    by_game = {g: d for g, d in s.groupby("game_id")}
    out = {}
    for team, te in e.groupby("team"):
        gids = [g for g in te.drop_duplicates("game_id")["game_id"] if g in by_game][-n_games:]
        if not gids:
            continue
        gset = set(gids)
        names = te.drop_duplicates("player_id").set_index(te.drop_duplicates("player_id")["player_id"].astype(str))["name"].to_dict()
        mins = te[te["game_id"].isin(gset)].groupby(te["player_id"].astype(str))["min"].sum()
        sec = {}
        for gid in gids:
            d = by_game[gid]
            home = set(te[te["game_id"] == gid]["player_id"].astype(str)) & set(";".join(d["home_ids"].astype(str)).split(";"))
            col = "home_ids" if home else "away_ids"
            for st, du, ids in zip(d["start"], d["dur"], d[col].astype(str)):
                for pid in ids.split(";"):
                    a = sec.setdefault(pid, {}).setdefault(gid, [0.0] * 48)
                    t, end = st, st + du
                    while t < end and t < 2880:
                        b = int(t // 60)
                        step = min(end, (b + 1) * 60) - t
                        a[b] += step
                        t += step
        pids = [p for p in mins.sort_values(ascending=False).index if p in sec][:top]
        out[team] = {"players": [{"id": int(p) if p.isdigit() else p, "name": names.get(p, p), "min": round(float(mins[p]) / len(gids), 1)} for p in pids],
                     "grid": [[round(sum(v[b] for v in sec[p].values()) / 60 / len(gids), 2) for b in range(48)] for p in pids],
                     "games": len(gids)}
    return out
