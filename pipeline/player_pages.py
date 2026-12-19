"""Season lines, advanced stats, splits and game logs for every player (site data)."""
import math
from statistics import NormalDist

import numpy as np
import pandas as pd

from .teams import TEAMS


def _r(x, d=1):
    try:
        x = float(x)
        return None if math.isnan(x) or math.isinf(x) else round(x, d)
    except (TypeError, ValueError):
        return None


def enrich(players, games):
    """Player rows (who played) joined with game info and team totals."""
    if not len(players):
        return pd.DataFrame()
    p = players[players["min"].fillna(0) > 0].copy()
    g = games[["game_id", "day", "season", "stype", "home", "away", "home_pts", "away_pts", "ot",
               "h_fga", "h_fta", "h_tov", "a_fga", "a_fta", "a_tov", "h_reb", "a_reb", "h_oreb", "a_oreb", "h_fgm", "a_fgm"]].copy()
    g["game_id"] = g["game_id"].astype(str)
    p["game_id"] = p["game_id"].astype(str)
    p = p.merge(g, on="game_id", how="inner")
    home = p["team"] == p["home"]
    p["is_home"] = home
    p["opp"] = np.where(home, p["away"], p["home"])
    p["tm_pts"] = np.where(home, p["home_pts"], p["away_pts"])
    p["op_pts"] = np.where(home, p["away_pts"], p["home_pts"])
    p["win"] = p["tm_pts"] > p["op_pts"]
    for k in ("fga", "fta", "tov", "reb", "oreb", "fgm"):
        p[f"tm_{k}"] = np.where(home, p[f"h_{k}"], p[f"a_{k}"])
        p[f"op_{k}"] = np.where(home, p[f"a_{k}"], p[f"h_{k}"])
    p["tm_min"] = 240 + 25 * p["ot"].fillna(0)
    for c in ("fgm", "fga", "tpm", "tpa", "ftm", "fta", "oreb", "stl", "blk", "tov", "pf", "pm"):
        p[c] = pd.to_numeric(p[c], errors="coerce")
    return p


def line(df):
    """Per-game and advanced numbers for a set of player-games."""
    n = len(df)
    if not n:
        return None
    s = df[["min", "pts", "reb", "ast", "fgm", "fga", "tpm", "tpa", "ftm", "fta", "oreb", "stl", "blk", "tov", "pm"]].sum(min_count=1)
    mins = s["min"] or 0
    tsa = (s["fga"] or 0) + 0.44 * (s["fta"] or 0)
    usage_num = ((df["fga"] + 0.44 * df["fta"] + df["tov"]) * df["tm_min"] / 5).sum(min_count=1)
    usage_den = (df["min"] * (df["tm_fga"] + 0.44 * df["tm_fta"] + df["tm_tov"])).sum(min_count=1)
    reb_den = (df["min"] / (df["tm_min"] / 5) * (df["tm_reb"] + df["op_reb"])).sum(min_count=1)
    ast_den = ((df["min"] / (df["tm_min"] / 5)) * df["tm_fgm"] - df["fgm"]).sum(min_count=1)
    return {
        "gp": int(n), "gs": int(df["starter"].fillna(0).sum()), "mpg": _r(mins / n), "ppg": _r(s["pts"] / n), "rpg": _r(s["reb"] / n),
        "apg": _r(s["ast"] / n), "tpm": _r(s["tpm"] / n), "spg": _r(s["stl"] / n), "bpg": _r(s["blk"] / n), "topg": _r(s["tov"] / n),
        "fg": _r(s["fgm"] / s["fga"], 3) if s["fga"] else None, "tp": _r(s["tpm"] / s["tpa"], 3) if s["tpa"] else None,
        "ft": _r(s["ftm"] / s["fta"], 3) if s["fta"] else None,
        "ts": _r(s["pts"] / (2 * tsa), 3) if tsa else None, "efg": _r((s["fgm"] + 0.5 * s["tpm"]) / s["fga"], 3) if s["fga"] else None,
        "usg": _r(100 * usage_num / usage_den) if usage_den else None,
        "reb_pct": _r(100 * s["reb"] / reb_den) if reb_den else None,
        "ast_pct": _r(100 * s["ast"] / ast_den) if ast_den and ast_den > 0 else None,
        "ast_tov": _r(s["ast"] / s["tov"], 2) if s["tov"] else None,
        "p36": _r(36 * s["pts"] / mins) if mins else None, "r36": _r(36 * s["reb"] / mins) if mins else None,
        "a36": _r(36 * s["ast"] / mins) if mins else None, "pm": _r(s["pm"] / n) if pd.notna(s["pm"]) else None,
    }


def book_view(nxt, glog, gp=0):
    """Tonight's books' main lines for the props screener: {stat: [line, our over chance, games over it in his last
    10 played, games counted, our projection, over/count in the last 5, over/count in the last 20, over/count this
    season, over/count against tonight's opponent, the opening line]}. Descriptive; no picks."""
    bl = (nxt or {}).get("bl") or {}
    if not bl or nxt.get("out"):
        return {}
    played = [g for g in glog if g.get("min")]
    opp = nxt.get("opp")
    out = {}
    for st, b in bl.items():
        ln, ov = b[0], b[1]

        def hit(gs):
            v = [g[st] for g in gs if g.get(st) is not None]
            return [sum(x > ln for x in v), len(v)]
        out[st] = [ln, ov, *hit(played[:10]), ((nxt.get("proj") or {}).get(st)), *hit(played[:5]), *hit(played[:20]),
                   *hit(played[:gp] if gp else played), *hit([g for g in played if opp and g.get("opp") == opp]),
                   b[2] if len(b) > 2 else None]
    return out and {"bl": out}


def next_summary(nxt):
    """Compact next-game view for the players list: projections, the likeliest overs, the spots."""
    if not nxt or nxt.get("out") or not nxt.get("proj"):
        return {}
    pr = nxt["proj"]
    best = []
    for st, lst in (nxt.get("lines") or {}).items():
        ok = [l for l in (lst or []) if (l.get("over") or 0) >= 0.6]
        if ok:
            top = max(ok, key=lambda l: l["line"])
            best.append({"stat": st, "line": top["line"], "over": top["over"]})
    order = {"pts": 0, "pra": 1, "reb": 2, "ast": 3, "tpm": 4}
    best.sort(key=lambda b: order.get(b["stat"], 9))
    return {"next_min": pr.get("min"), "next_reb": pr.get("reb"), "next_ast": pr.get("ast"), "next_tpm": pr.get("tpm"),
            "next_tip": nxt.get("tip"), "next_opp": nxt.get("opp"), "next_home": nxt.get("home"), "next_best": best[:3],
            "next_spots": [x.get("label") for x in (nxt.get("spots") or []) if x.get("label")][:2]}


STEADY_LAD = {"pts": (10, 15, 20, 25, 30, 35), "reb": (4, 6, 8, 10, 12, 14), "ast": (2, 4, 6, 8, 10, 12)}


def steady(nxt, glog):
    """The Steady tab (owner, 2026-12-19): for points, rebounds and assists, the highest X+ ladder line a player
    cleared in at least 18 of his last 20 played games, kept only when our chance there is within 5 points of that
    rate. Rule fixed before the check: on X+ lines since 4 Dec, 285 such lines came true 94.0% of the time (ours said
    92.3%); last-20 alone runs about 5 points high, and on the books' main lines it is a trap (41% over 4 seasons).
    -> {"next_steady": [{stat, k, over, hits}]}."""
    ge = (nxt or {}).get("ge")
    if not ge or nxt.get("out"):
        return {}
    played = [g for g in glog if g.get("min")][:20]
    if len(played) < 20:
        return {}
    out = []
    for st, lad in STEADY_LAD.items():
        v = [g.get(st) for g in played]
        if st not in ge or any(x is None for x in v):
            continue
        k = next((k for k in reversed(lad) if sum(x >= k for x in v) >= 18), None)
        if k is None:
            continue
        k0, arr = ge[st]
        p = 0.995 if k < k0 else (arr[k - k0] if k - k0 < len(arr) else 0.0)
        hits = sum(x >= k for x in v)
        if abs(p - hits / 20) <= 0.05:
            out.append({"stat": st, "k": k, "over": round(p, 3), "hits": hits})
    return {"next_steady": out} if out else {}


def form10(glog):
    """Last 10 games with a projection (most recent first in glog): [games, points above our projection a game,
    PRA above a game, games over our points]. Form, not a prediction: shown as hot/cold on the players page."""
    g = [r for r in glog if r.get("proj") and r["proj"].get("pts") is not None and r.get("pts") is not None][:10]
    if len(g) < 5:
        return None
    dp = [r["pts"] - r["proj"]["pts"] for r in g]
    dpra = [r["pts"] + r["reb"] + r["ast"] - r["proj"]["pra"] for r in g if r["proj"].get("pra") is not None]
    return [len(g), _r(sum(dp) / len(g)), _r(sum(dpra) / len(dpra)) if dpra else None, sum(d > 0 for d in dp)]


def formlist(glog):
    """Points minus our projection in his last 10 projected games, oldest first (the form bars on player cards)."""
    g = [r for r in glog if r.get("proj") and r["proj"].get("pts") is not None and r.get("pts") is not None][:10]
    return [round(r["pts"] - r["proj"]["pts"]) for r in reversed(g)] if len(g) >= 3 else None


RATING_POOL_MIN = 150  # season minutes to be ranked; fewer minutes get ratings marked "few minutes"


_ND = NormalDist()  # 2K-style scale: 70 = typical rotation player, +-13 per standard deviation, 25-99
SEASON_W = (1.0, 0.5, 0.25)  # this season, last season, the one before


def ratings(rows, cur=None):
    """25-99 category ratings (2K-style: 70 typical, 90+ elite) from the percentile among players with RATING_POOL_MIN+ minutes this season, from the last three
    seasons weighted SEASON_W (one hot month can't make a shooter). Shooting percentages are shrunk to the league
    rate, and threes to a poor shooter's rate (0.30), so rarely shooting never looks average. Display only."""
    if not len(rows):
        return {}
    cols = ["min", "fgm", "fga", "tpm", "tpa", "ftm", "fta", "reb", "ast", "tov", "stl", "blk"]
    if cur is None:
        cur = rows["season"].max() if "season" in rows else 0
    if "season" not in rows:
        rows = rows.assign(season=cur)
    rows = rows[rows["season"] > cur - len(SEASON_W)]
    w = rows["season"].map(lambda x: SEASON_W[int(cur - x)])
    now = rows[rows["season"] == cur].groupby("pid")["min"].sum()
    t = (rows[cols].fillna(0).mul(w, axis=0)).groupby(rows["pid"]).sum()
    t = t.loc[t.index.isin(now[now > 0].index)]
    per = 36 / t["min"]
    lg = t.sum()

    def shrunk(m, a, prior):
        return (t[m] + prior * lg[m] / max(lg[a], 1)) / (t[a] + prior)

    two_m, two_a = t["fgm"] - t["tpm"], t["fga"] - t["tpa"]
    two = (two_m + 100 * (lg["fgm"] - lg["tpm"]) / max(lg["fga"] - lg["tpa"], 1)) / (two_a + 100)
    raw = {
        "threes": [t["tpa"] * per, (t["tpm"] + 100 * 0.30) / (t["tpa"] + 100)],
        "inside": [two_a * per, two],
        "ft": [t["fta"] * per, shrunk("ftm", "fta", 40)],
        "reb": [t["reb"] * per],
        "play": [t["ast"] * per, t["ast"] / (t["tov"] + 3)],
        "def": [(t["stl"] + t["blk"]) * per],
    }
    pool = now.reindex(t.index).fillna(0) >= RATING_POOL_MIN
    if pool.sum() < 20:
        return {}
    out = {pid: {"min": int(now.get(pid, 0)), "ranked": bool(pool[pid])} for pid in t.index}
    for k, parts in raw.items():
        score = sum(x.map(lambda v, ref=x[pool]: (ref < v).mean() + 0.5 * (ref == v).mean()) for x in parts) / len(parts)
        ref = score[pool]
        for pid, v in score.items():
            pct = min(max((ref < v).mean() + 0.5 * (ref == v).mean(), 0.002), 0.998)
            out[pid][k] = int(min(99, max(25, round(70 + 13 * _ND.inv_cdf(pct)))))
    return out


def teammates_missed(rows, top=4, min_missed=2):
    """{(team, pid): [[teammate, [games this season he missed while the team played]], ...]} for each player's
    teammates with the most minutes, so the hit-rate panel can split by "with" and "without" him."""
    r = rows[rows["min"].fillna(0) > 0]
    out = {}
    for tm, d in r.groupby("team"):
        tg = set(d["game_id"].astype(str))
        mins = d.groupby("pid")["min"].sum().sort_values(ascending=False)
        names = d.drop_duplicates("pid").set_index("pid")["name"]
        played = {k: set(v.astype(str)) for k, v in d.groupby("pid")["game_id"]}
        for pid in mins.index:
            m = []
            for o in mins.index:
                if o == pid:
                    continue
                miss = sorted(tg - played[o])
                if len(miss) >= min_missed and len(miss) < len(tg):
                    m.append([names[o], miss])
                if len(m) == top:
                    break
            out[(tm, pid)] = m
    return out


def build(players, games, cur, logs, next_proj, pt, notes, ctxs):
    """Returns (index list, {pid: page})."""
    ep = enrich(players, games)
    if not len(ep):
        return [], {}
    ep["pid"] = ep["player_id"].astype(str)
    b2b = {}
    for gid, ctx in ctxs.items():
        b2b[(gid, "home")] = ctx["home"]["b2b"]
        b2b[(gid, "away")] = ctx["away"]["b2b"]
    ep["b2b"] = [b2b.get((g, "home" if h else "away"), 0) for g, h in zip(ep["game_id"], ep["is_home"])]
    cur_rows = ep[ep["season"] == cur]
    rates = ratings(ep, cur)
    active = set(cur_rows["pid"]) | set(next_proj)
    mates_of = teammates_missed(cur_rows)
    index, pages = [], {}
    for pid, df in ep[ep["pid"].isin(active)].groupby("pid"):
        df = df.sort_values("day")
        last = df.iloc[-1]
        q = pt.p.get(pid, {})
        team = q.get("team") or last["team"]
        seasons = []
        for (s, tm), d in df.groupby(["season", "team"]):
            ln = line(d)
            seasons.append({"season": int(s), "team": tm, **ln})
        seasons.sort(key=lambda x: (x["season"], x["gp"]))
        dc = df[df["season"] == cur]
        reg = dc[dc["stype"] == 2]
        cur_line = line(dc) if len(dc) else None
        splits = []
        if len(dc):
            for name, mask in (("Home", dc["is_home"]), ("Away", ~dc["is_home"]), ("Wins", dc["win"]), ("Losses", ~dc["win"]),
                               ("Back-to-back", dc["b2b"] == 1), ("Last 5", dc.index.isin(dc.tail(5).index)),
                               ("Last 10", dc.index.isin(dc.tail(10).index))):
                d = dc[mask]
                if len(d):
                    ln = line(d)
                    splits.append({"name": name, "gp": ln["gp"], "mpg": ln["mpg"], "ppg": ln["ppg"], "rpg": ln["rpg"],
                                   "apg": ln["apg"], "tpm": ln["tpm"], "ts": ln["ts"]})
        vs = []
        if len(dc):
            for opp, d in df[df["season"] >= cur - 1].groupby("opp"):
                ln = line(d)
                vs.append({"opp": opp, "gp": ln["gp"], "ppg": ln["ppg"], "rpg": ln["rpg"], "apg": ln["apg"]})
            vs.sort(key=lambda x: -x["gp"])
        log_src = dc if len(dc) else df[df["season"] == df["season"].max()]
        glog = []
        for r in log_src.sort_values("day", ascending=False).to_dict("records"):
            pr = logs.get((r["game_id"], pid))
            glog.append({"id": r["game_id"], "day": r["day"], "opp": r["opp"], "home": bool(r["is_home"]), "win": bool(r["win"]),
                         "score": f"{int(r['tm_pts'])}-{int(r['op_pts'])}", "min": int(r["min"]), "pts": int(r["pts"]),
                         "reb": int(r["reb"]), "ast": int(r["ast"]), "tpm": _r(r["tpm"], 0), "stl": _r(r["stl"], 0),
                         "blk": _r(r["blk"], 0), "tov": _r(r["tov"], 0),
                         "fg": f"{int(r['fgm'])}-{int(r['fga'])}" if pd.notna(r["fgm"]) else None,
                         "tp": f"{int(r['tpm'])}-{int(r['tpa'])}" if pd.notna(r["tpm"]) else None,
                         "ft": f"{int(r['ftm'])}-{int(r['fta'])}" if pd.notna(r["ftm"]) else None,
                         "pm": _r(r["pm"], 0), "proj": pr})
        nt = notes.get(pid) or {}
        former = [t for t in q.get("teams", []) if t != team]
        story = []
        if former:
            story.append(f"Former team{'s' if len(former) > 1 else ''}: " + ", ".join(TEAMS[t][2] for t in former if t in TEAMS) + ".")
        if nt.get("contract_year"):
            story.append(nt.get("note") or "Final year of his contract.")
        elif nt.get("note"):
            story.append(nt["note"])
        if q.get("back_left"):
            story.append("Recently back from a long absence.")
        nxt = next_proj.get(pid)
        page = {"id": pid, "name": q.get("name") or last["name"], "pos": q.get("pos") or last["pos"],
                "jersey": None if pd.isna(last.get("jersey")) else str(last.get("jersey")).split(".")[0],
                "team": team, "seasons": seasons, "current": cur_line, "splits": splits, "vs": vs[:12], "log": glog[:82],
                "next": nxt, "story": story, "former": former, "contract_year": bool(nt.get("contract_year")),
                "ratings": rates.get(pid), "mates": mates_of.get((team, pid), [])}
        pages[pid] = page
        cl = cur_line or {}
        index.append({"id": pid, "name": page["name"], "team": team, "pos": page["pos"], "jersey": page["jersey"], "gp": cl.get("gp", 0), "mpg": cl.get("mpg"),
                      "ppg": cl.get("ppg"), "rpg": cl.get("rpg"), "apg": cl.get("apg"), "tpm": cl.get("tpm"), "spg": cl.get("spg"),
                      "bpg": cl.get("bpg"), "ts": cl.get("ts"), "usg": cl.get("usg"), "pm": cl.get("pm"),
                      "l5": next((s["ppg"] for s in splits if s["name"] == "Last 5"), None),
                      "next_pts": nxt["proj"]["pts"] if nxt and not nxt.get("out") else None,
                      "next_game": nxt["game"] if nxt else None, "status": nxt.get("status") if nxt else None, "news": nxt.get("news") if nxt else None,
                      "out": bool(nxt and nxt.get("out")), "former": bool(former), "contract_year": page["contract_year"],
                      "f10": form10(glog), "fl": formlist(glog), **next_summary(nxt), **book_view(nxt, glog, cl.get("gp") or 0), **steady(nxt, glog)})
    board_extra(index, pages)
    index.sort(key=lambda x: -(x["ppg"] or 0))
    return index, pages


def board_extra(index, pages):
    """Adds to each props-screener line (bl): [14,15] over/count at tonight's venue (home or away), [16,17,18]
    over/count in games a teammate who is out tonight also missed, and his name, [19,20] in how many of his last
    games our projection was closer to the result than his previous-10-game average. Descriptive; no picks."""
    out_tonight = {(it["team"], it["name"]) for it in index if it.get("out")}
    for it in index:
        bl, pg = it.get("bl"), pages.get(it["id"]) or {}
        if not bl:
            continue
        nxt, log = pg.get("next") or {}, [g for g in pg.get("log") or [] if g.get("min")]
        mate = next(((n, set(ids)) for n, ids in pg.get("mates") or [] if (it["team"], n) in out_tonight), None)
        for st, b in bl.items():
            ln = b[0]

            def hit(gs):
                v = [g[st] for g in gs if g.get(st) is not None]
                return [sum(x > ln for x in v), len(v)]
            ven = hit([g for g in log if g.get("home") == nxt.get("home")])
            mo = hit([g for g in log if mate and g["id"] in mate[1]]) + [mate[0] if mate else None]
            k = n = 0
            for i, g in enumerate(log[:20]):
                prev = [x[st] for x in log[i + 1:i + 11] if x.get(st) is not None]
                pr = (g.get("proj") or {}).get(st)
                if pr is None or len(prev) < 5 or g.get(st) is None or n == 10:
                    continue
                n += 1
                k += abs(pr - g[st]) < abs(sum(prev) / len(prev) - g[st])
            b.extend(ven + mo + [k, n])
