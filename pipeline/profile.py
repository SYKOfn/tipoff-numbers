"""Player-page extras (owner request 2026-12-03): shot zones from ESPN play-by-play, position rank, games played,
the next opponent (defence against his position, defence by shot zone, rest, last 5 results) and his team's
absences. Context only: none of this feeds the model (position defence and recent form were tested and closed)."""
from datetime import datetime, timedelta

import pandas as pd

from .store import load_events

ZONES = ("rim", "short", "mid", "three")  # 0-4 ft, 5-14 ft, 15 ft+ two, three


def _r(x, d=1):
    return None if x is None or pd.isna(x) else round(float(x), d)


def zones(games, cur):
    """(player -> {zone: [attempts per game, FG%]}, team -> {zone: [FG% allowed, rank (1 = highest allowed)]},
    league {zone: FG%}) for this regular season."""
    ev = load_events(seasons=[cur])
    if ev is None or not len(ev):
        return {}, {}, {}
    g = games[(games.season == cur) & (games.stype == 2)]
    g = g.set_index(g.game_id.astype(str))
    ev = ev[(ev["kind"] == "fg") & ev["game_id"].astype(str).isin(g.index) & ev["dist"].notna()].copy()
    gid = ev["game_id"].astype(str)
    ev["def"] = [g.at[i, "away"] if s == "home" else g.at[i, "home"] for i, s in zip(gid, ev["side"])]
    ev["z"] = ["three" if v == 3 else "rim" if d <= 4 else "short" if d <= 14 else "mid" for v, d in zip(ev["val"], ev["dist"])]
    ev["pid"] = ev["pid"].astype(str)
    gp = ev.groupby("pid")["game_id"].nunique()
    pz = ev.groupby(["pid", "z"])["made"].agg(["size", "mean"])
    player = {}
    for (pid, z), r in pz.iterrows():
        player.setdefault(pid, {})[z] = [_r(r["size"] / gp[pid]), _r(r["mean"] * 100)]
    tz = ev.groupby(["def", "z"])["made"].agg(["size", "mean"])
    lg = {z: _r(m * 100) for z, m in ev.groupby("z")["made"].mean().items()}
    team = {}
    for z in ZONES:
        sub = tz.xs(z, level="z") if z in tz.index.get_level_values("z") else None
        if sub is None:
            continue
        for i, (t, r) in enumerate(sub.sort_values("mean", ascending=False).iterrows()):
            team.setdefault(t, {})[z] = [_r(r["mean"] * 100), i + 1]
    return player, team, lg


def attach(pages, ep, dvp, games, cur, next_proj):
    """Adds gp, pos_rank, opp (next opponent panel), absent (own team's missing regulars) and zones to each page."""
    d = ep[(ep.season == cur) & (ep.stype == 2) & (ep["min"].fillna(0) > 0)].copy()
    d["pid"] = d["player_id"].astype(str)
    tg = d.groupby("team")["game_id"].nunique()
    agg = d.groupby("pid").agg(gp=("game_id", "nunique"), pts=("pts", "mean"), reb=("reb", "mean"),
                               ast=("ast", "mean"), tpm=("tpm", "mean"), mpg=("min", "mean"))
    pos = {pid: (p.get("pos") or "F")[:1] for pid, p in pages.items()}
    elig = agg[agg.gp >= 0.4 * (tg.max() if len(tg) else 0)].copy()
    elig["pos"] = elig.index.map(lambda i: pos.get(i, "F"))
    rank = {}
    for st in ("pts", "reb", "ast", "tpm"):
        for _, grp in elig.groupby("pos"):
            for i, pid in enumerate(grp.sort_values(st, ascending=False).index):
                rank.setdefault(pid, {})[st] = [i + 1, len(grp)]
    try:
        pz, tz, lg = zones(games, cur)
    except Exception as e:  # zones are optional
        print("zones skipped:", e)
        pz, tz, lg = {}, {}, {}
    fin = games[(games.season == cur) & games.home_pts.notna()].sort_values("date")
    out_by_team = {}
    for pid, n in next_proj.items():
        p = pages.get(pid)
        if p and n and n.get("out") and pid in agg.index and agg.at[pid, "mpg"] >= 15:
            out_by_team.setdefault(p["team"], []).append([p["name"], _r(agg.at[pid, "pts"])])
    for pid, p in pages.items():
        team = p.get("team")
        p["gp"] = [int(agg.at[pid, "gp"]), int(tg.get(team, 0))] if pid in agg.index else None
        p["pos_rank"] = rank.get(pid)
        p["zones"] = pz.get(pid)
        p["absent"] = sorted((x for x in out_by_team.get(team, []) if x[0] != p["name"]), key=lambda x: -(x[1] or 0))[:5]
        n = p.get("next")
        if not n or not n.get("opp"):
            p["opp"] = None
            continue
        o, tip = n["opp"], n.get("tip") or ""
        try:  # the game's US date (tip-off is in UTC)
            tday = (datetime.fromisoformat(tip.replace("Z", "+00:00")) - timedelta(hours=5)).date()
        except ValueError:
            p["opp"] = None
            continue
        og = fin[((fin.home == o) | (fin.away == o)) & (fin.date < tip)]
        last = og.tail(5)
        rest = None
        if len(og):
            try:
                rest = (tday - datetime.fromisoformat(str(og.iloc[-1]["day"])[:10]).date()).days - 1
            except ValueError:
                rest = None
        p["opp"] = {"abbr": o, "dvp": (dvp.get(o) or {}).get(pos.get(pid, "F")), "zones": tz.get(o), "lg": lg, "rest": rest,
                    "g8": int(sum(1 for x in og["day"] if (tday - datetime.fromisoformat(str(x)[:10]).date()).days <= 8)),
                    "last5": [[r.day, r.away if r.home == o else r.home, r.home == o, int(r.home_pts if r.home == o else r.away_pts),
                               int(r.away_pts if r.home == o else r.home_pts)] for r in last.itertuples()]}
    return pages
