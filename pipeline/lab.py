"""Data for the Lab (site/js/lab*.js): the analyst tools. Built at the end of every update from the site's own files and
the stored box scores, so it adds no source and feeds nothing back to the model.
  lab/core.json      ratings used by the season simulator, team rates (season and last 10), games played and to come
  lab/players.json   one row per player: per game, shooting, usage, shot diet, on/off, consistency, last 10
  lab/lineups.json   five-man lineups, pairs and on/off per team, from the play-by-play stints
  lab/injuries.json  every listed player with what his team loses
  lab/log_YYYY.json  every player box score of a season, for the game finder (past seasons are written once)"""
import itertools
from collections import defaultdict

import numpy as np
import pandas as pd

from model.features import is_cup_final

from .store import SITE, STATE, read_json, write_json

LAB = SITE / "lab"
FIRST = 2018
LOG = ("starter", "min", "pts", "reb", "ast", "tpm", "tpa", "fgm", "fga", "ftm", "fta", "oreb", "stl", "blk", "tov", "pf", "pm")
BOX = ("pts", "fgm", "fga", "tpm", "tpa", "ftm", "fta", "oreb", "reb", "ast", "tov")
MIN_UNIT, MIN_PAIR = 15.0, 60.0  # minutes together before a lineup or a pair is listed


def r(x, d=1):
    return None if x is None or pd.isna(x) or not np.isfinite(x) else round(float(x), d)


def q(a, b, d=1, k=100.0):
    return r(k * a / b, d) if b else None


def team_rows(g):
    """Two rows per game, one per team; the opponent's box totals carry an x_ prefix."""
    out = []
    for me, op in (("h", "a"), ("a", "h")):
        side = {"h": "home", "a": "away"}
        d = pd.DataFrame({"gid": g.game_id.astype(str), "day": g.day, "team": g[side[me]], "home": me == "h"})
        for c in BOX:
            d[c] = g[f"{side[me]}_pts"] if c == "pts" else g[f"{me}_{c}"]
            d["x_" + c] = g[f"{side[op]}_pts"] if c == "pts" else g[f"{op}_{c}"]
        d["mins"] = 48 + 5 * g.ot.fillna(0)
        out.append(d)
    d = pd.concat(out).sort_values(["day", "gid"], kind="stable").reset_index(drop=True)
    p = lambda x: d[x + "fga"] - d[x + "oreb"] + d[x + "tov"] + 0.44 * d[x + "fta"]
    d["poss"] = (p("") + p("x_")) / 2
    return d


def team_rates(d):
    s = d.drop(columns=["gid", "day", "team", "home"]).sum()
    if not len(d) or not s.poss:
        return None
    v = {"gp": len(d), "w": int((d.pts > d.x_pts).sum()), "l": int((d.pts < d.x_pts).sum()), "ortg": q(s.pts, s.poss), "drtg": q(s.x_pts, s.poss),
         "net": q(s.pts - s.x_pts, s.poss), "pace": q(s.poss, s.mins, k=48), "ast": q(s["ast"], s.fgm)}
    for pre, me, op in (("", "", "x_"), ("d_", "x_", "")):  # d_ = what the defence allows
        v[pre + "efg"] = q(s[me + "fgm"] + .5 * s[me + "tpm"], s[me + "fga"])
        v[pre + "tov"] = q(s[me + "tov"], s.poss)
        v[pre + "orb"] = q(s[me + "oreb"], s[me + "oreb"] + s[op + "reb"] - s[op + "oreb"])
        v[pre + "ftr"] = q(s[me + "ftm"], s[me + "fga"])
        v[pre + "tpar"] = q(s[me + "tpa"], s[me + "fga"])
        v[pre + "tpp"] = q(s[me + "tpm"], s[me + "tpa"])
    return v


def lineups(stints, games):
    """Per team: five-man units, pairs and each player's on/off, as points per 100 possessions. A stint's possessions are
    its share of the game's, by the clock."""
    if stints is None or not len(stints):
        return {}, {}
    g = games.set_index(games.game_id.astype(str))
    tr = team_rows(games).drop_duplicates("gid").set_index("gid")
    pace = (tr.poss / (tr.mins * 60)).to_dict()  # possessions a second
    unit, pair, on, tot = defaultdict(lambda: [0.0] * 4), defaultdict(lambda: [0.0] * 4), defaultdict(lambda: [0.0] * 4), defaultdict(lambda: [0.0] * 4)
    for x in stints.itertuples():
        gid = str(x.game_id)
        if gid not in g.index or not x.dur or gid not in pace:
            continue
        for ids, team, pf, pa in ((x.home_ids, g.at[gid, "home"], x.h_pts, x.a_pts), (x.away_ids, g.at[gid, "away"], x.a_pts, x.h_pts)):
            five = tuple(sorted(str(ids).split(";")))
            if len(five) != 5:
                continue
            add = (x.dur / 60, pf, pa, x.dur * pace[gid])
            for box, keys in ((unit, [(team, five)]), (tot, [team]), (on, [(team, p) for p in five]),
                              (pair, [(team, a, b) for a, b in itertools.combinations(five, 2)])):
                for k in keys:
                    v = box[k]
                    for i in range(4):
                        v[i] += add[i]
    out, oo = {}, {}
    row = lambda v: [r(v[0], 0), q(v[1], v[3]), q(v[2], v[3])]
    for (team, five), v in unit.items():
        if v[0] >= MIN_UNIT:
            out.setdefault(team, {"units": [], "pairs": [], "on": {}})["units"].append([list(five), *row(v)])
    for (team, a, b), v in pair.items():
        if v[0] >= MIN_PAIR and team in out:
            out[team]["pairs"].append([a, b, *row(v)])
    for (team, p), v in on.items():
        t = tot[team]
        off = [t[i] - v[i] for i in range(4)]
        if v[0] >= MIN_PAIR and off[0] >= MIN_PAIR and team in out:
            out[team]["on"][p] = [*row(v), *row(off)]
            oo[(team, p)] = (q(v[1] - v[2], v[3]), q(off[1] - off[2], off[3]))
    for t in out.values():
        t["units"].sort(key=lambda u: -u[1])
        t["pairs"].sort(key=lambda u: -u[2])
    return out, oo


def player_rows(d, oo):
    """One row per player from his page (site/data/player) and this season's box scores."""
    idx = {str(p["id"]): p for p in read_json(SITE / "players.json", []) or []}
    d = d.sort_values("day")
    out = []
    for pid, x in d.groupby("pid"):
        p = idx.get(pid)
        if not p:
            continue
        pg = read_json(SITE / "player" / f"{pid}.json", {}) or {}
        cu, z, s, n = pg.get("current") or {}, pg.get("zones") or {}, x.sum(numeric_only=True), len(x)
        l10 = x.tail(10)
        cats = (x[["pts", "reb", "ast", "stl", "blk"]] >= 10).sum(axis=1)
        zn = {k: (z.get(k) or [0, None]) for k in ("rim", "short", "mid", "three")}
        att = sum(v[0] or 0 for v in zn.values())
        t = lambda y: q(y.pts.sum(), 2 * (y.fga.sum() + .44 * y.fta.sum()))
        bt = [g["pts"] - g["proj"]["pts"] for g in pg.get("log") or [] if (g.get("proj") or {}).get("pts") is not None and g.get("pts") is not None]
        nx = {} if p.get("out") else {k: p.get("next_" + k) for k in ("min", "pts", "reb", "ast", "tpm")}
        m = lambda c: r(s[c] / n)
        out.append({
            "id": pid, "name": p["name"], "team": p["team"], "pos": (p.get("pos") or "F")[:1], "gp": n, "gs": int(x.starter.fillna(0).sum()),
            **{k: m(k) for k in ("min", "pts", "reb", "ast", "tpm", "stl", "blk", "tov", "pf", "pm", "fga", "tpa", "fta", "oreb")},
            "fgp": q(s.fgm, s.fga), "tpp": q(s.tpm, s.tpa), "ftp": q(s.ftm, s.fta), "ts": t(x), "efg": q(s.fgm + .5 * s.tpm, s.fga),
            "usg": r(cu.get("usg")), "astp": r(cu.get("ast_pct")), "rebp": r(cu.get("reb_pct")), "tovp": q(s.tov, s.fga + .44 * s.fta + s.tov),
            "tpr": q(s.tpa, s.fga), "ftr": q(s.fta, s.fga), "rim": q(zn["rim"][0], att), "rimp": r(zn["rim"][1]),
            "midr": q((zn["short"][0] or 0) + (zn["mid"][0] or 0), att), "p36": q(s.pts, s["min"], k=36), "r36": q(s.reb, s["min"], k=36), "a36": q(s["ast"], s["min"], k=36),
            "on": (oo.get((p["team"], pid)) or (None, None))[0], "off": (oo.get((p["team"], pid)) or (None, None))[1],
            "sd": r(x.pts.std(ddof=0)) if n >= 5 else None, "hi": int(x.pts.max()), "dd": int((cats >= 2).sum()), "td": int((cats >= 3).sum()),
            "beat": r(100 * np.mean([v > 0 for v in bt])) if len(bt) >= 5 else None, "vs": r(np.mean(bt)) if len(bt) >= 5 else None,
            **{k + "10": r(l10[k].mean()) for k in ("min", "pts", "reb", "ast", "tpm")}, "ts10": t(l10),
            **{"n" + k: v for k, v in nx.items()}, "opp": p.get("next_opp"), "st": p.get("status"),
        })
    for v in out:
        v["net"] = r(v["on"] - v["off"]) if v["on"] is not None and v["off"] is not None else None
        v["dpts"] = r(v["pts10"] - v["pts"]) if v["gp"] >= 15 else None
    return out


def table(rows):
    """List of dicts -> {cols, rows} so names are not repeated."""
    cols = list(dict.fromkeys(k for x in rows for k in x))
    return {"cols": cols, "rows": [[x.get(c) for c in cols] for x in rows]}


def log_file(season, games, d):
    """Every box score line of a season, column by column."""
    g = games[(games.season == season) & games.stype.isin([2, 3, 5])].copy()
    g["gid"] = g.game_id.astype(str)
    d = d[(d["min"].fillna(0) > 0) & d.gid.isin(set(g.gid))]
    g = g[g.gid.isin(set(d.gid))].sort_values(["day", "gid"]).reset_index(drop=True)
    gi = {k: i for i, k in enumerate(g.gid)}
    home = dict(zip(g.gid, g.home))
    names = d.drop_duplicates("pid", keep="last")
    pi = {k: i for i, k in enumerate(names.pid)}
    d = d.assign(_g=d.gid.map(gi)).sort_values(["_g", "team"], kind="stable")
    col = lambda c: [None if pd.isna(v) else int(v) for v in d[c]]
    return {"season": int(season), "games": [[x.gid, x.day, x.home, x.away, int(x.home_pts), int(x.away_pts), int(x.stype)] for x in g.itertuples()],
            "players": [[x.pid, x.name_, (x.pos if isinstance(x.pos, str) else "F")[:1]] for x in names.rename(columns={"name": "name_"}).itertuples()],
            "cols": {"g": col("_g"), "p": [pi[k] for k in d.pid], "h": [int(t == home[k]) for t, k in zip(d.team, d.gid)], **{c: col(c) for c in LOG}}}


def injuries():
    out = []
    ply = {str(p["id"]): p for p in read_json(SITE / "players.json", []) or []}
    raw = (read_json(STATE / "injuries.json", {}) or {})
    for team, xs in (raw.get("teams") or {}).items():
        for x in xs:
            p = ply.get(str(x.get("player_id"))) or {}
            out.append({"id": str(x.get("player_id")), "name": x.get("name"), "team": team, "status": x.get("status"), "detail": x.get("detail"),
                        "returns": x.get("returns"), "since": (x.get("date") or "")[:10], "min": p.get("mpg"), "pts": p.get("ppg"), "reb": p.get("rpg"),
                        "ast": p.get("apg"), "gp": p.get("gp")})
    out.sort(key=lambda x: -(x["min"] or 0))
    return {"as_of": raw.get("as_of"), **table(out)}


def build(games, players, stints, cur, net, off, dfn, home_edge, sd):
    games = games.copy()
    games["gid"] = games.game_id.astype(str)
    P = players[["game_id", "team", "player_id", "name", "pos", *LOG]].copy()
    P["pid"], P["gid"] = P.player_id.astype(str), P.game_id.astype(str)
    season_of = dict(zip(games.gid, games.season))
    P["season"] = P.gid.map(season_of)
    g = games[(games.season == cur) & (games.stype == 2) & (games.home_pts > 0)].sort_values(["day", "gid"])
    box = g[g.h_fga.fillna(0) > 0]
    tr = team_rows(box)
    ts = {}
    for t, x in tr.groupby("team"):
        ts[t] = {"all": team_rates(x), "l10": team_rates(x.tail(10)), "home": team_rates(x[x.home]), "away": team_rates(x[~x.home])}
    one = tr[tr.home].set_index("gid").poss.to_dict()
    rest = [[x["id"], x["day"], x["home"], x["away"], x.get("win_home")] for x in (read_json(SITE / "schedule.json", {}) or {}).get("upcoming", []) if x.get("stype") == 2]
    seen = {x[0] for x in rest}
    rest += [[str(x["game_id"]), x["day"], x["home"], x["away"], None] for x in read_json(STATE / "season_rest.json", []) or [] if str(x["game_id"]) not in seen]
    write_json(LAB / "core.json", {
        "season": int(cur), "home": r(home_edge, 2), "sd": r(sd, 2), "drift": 2.0,
        "rating": {t: [r(net[t], 2), r(off[t], 2), r(dfn[t], 2)] for t in net},
        "teams": ts, "rest": rest,
        "games": [[x["gid"], x["day"], x["home"], x["away"], int(x["home_pts"]), int(x["away_pts"]), r(one.get(x["gid"])), int(not is_cup_final(x))]
                  for x in g.to_dict("records")]})  # last value: 1 when the game counts in the standings (0 = Cup final)
    st = stints[stints.game_id.astype(str).isin(set(g.gid))] if stints is not None and len(stints) else None
    lu, oo = lineups(st, box)
    write_json(LAB / "lineups.json", {"min_unit": MIN_UNIT, "min_pair": MIN_PAIR, "teams": lu})
    now = P[(P.season == cur) & P.gid.isin(set(g.gid)) & (P["min"].fillna(0) > 0)].merge(g[["gid", "day"]], on="gid")
    write_json(LAB / "players.json", table(player_rows(now, oo)))
    write_json(LAB / "injuries.json", injuries())
    done = []
    for s in range(FIRST, int(cur) + 1):
        f = LAB / f"log_{s}.json"
        if s < cur and f.exists():
            done.append(s)
            continue
        d = P[P.season == s]
        if len(d):
            write_json(f, log_file(s, games, d))
            done.append(s)
    write_json(LAB / "seasons.json", done)
