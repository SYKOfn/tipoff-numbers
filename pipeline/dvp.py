"""Matchup panel data (2026-12-05, owner request): what each defence allows to guards, forwards and centres, what each
team makes from them (2026-12-27: "attack"), and how
recent players at each position did against it next to the books' main line.

Descriptive only: opponent defence adds no accuracy beyond what the model already uses (cheap check 2026-11-30,
corr -0.03), so the panel shows our chance at the book line as the "how likely" number, not the label.

site/data/dvp.json = {"asof": day, "n": games per team, "teams": {ABBR: {G|F|C: {stat: [allowed a game, rank]}}},
                      "attack": {ABBR: {G|F|C: {stat: [made a game, rank, % of the team's total]}}},
                      "recent": {ABBR: {G|F|C: [[name, team, day, pts, reb, ast, tpm, {stat: line}], ...]}}}
rank 1 = allows (or makes) the most, 30 = the least. Positions are ESPN's, one per player. Attack by position is
description too: six tests, none improved a projection (backtest/attackpos.py).
"""
import pandas as pd

from .oddsapi import norm_name
from .vsmarket import LINES

STATS = ("pts", "reb", "ast", "tpm")
LAST = 15      # each defence's last 15 games
RECENT = 6     # recent opposing players shown per position


def _grp(pos):
    p = str(pos or "").upper()
    return "C" if p.startswith("C") else "F" if "F" in p else "G" if "G" in p else None


def main_lines(gids=None, before=None, keep="last"):
    """{(game_id, norm name): {stat: the main line most books offer}} from the latest fetch of each book
    (keep="first": from each book's first fetch, the opening line)."""
    from .espn_odds import PROPS_CSV  # free ESPN (DraftKings) main lines since the Odds API was cancelled (2026-12-11)
    parts = [pd.read_csv(f, dtype={"game_id": str}, usecols=["fetched_at", "game_id", "player", "stat", "line", "book"])
             for f in (LINES, PROPS_CSV) if f.exists()]
    if not parts:
        return {}
    L = pd.concat(parts, ignore_index=True)
    if gids is not None:
        L = L[L.game_id.isin(set(gids))]
    if before:
        L = L[[f < before.get(g, "9") for f, g in zip(L.fetched_at, L.game_id)]]
    L = L.dropna(subset=["line"]).sort_values("fetched_at").drop_duplicates(["game_id", "player", "stat", "book"], keep=keep)
    out = {}
    for (g, p, s), v in L.groupby(["game_id", "player", "stat"]).line:
        out.setdefault((g, norm_name(p)), {})[s] = float(v.mode().min())  # the line most books offer
    return out


def build(box, games, season):
    """box: player box scores (game_id, team, name, pos, min, pts, reb, ast, tpm); games: game_id, day, home, away."""
    b = box[box.season == season] if "season" in box else box
    b = b[b["min"].fillna(0) > 0].copy()
    g = games[["game_id", "day", "home", "away"]].copy()
    g["game_id"] = g.game_id.astype(str)
    b["game_id"] = b.game_id.astype(str)
    b = b.merge(g, on="game_id", how="inner")
    b["opp"] = [a if t == h else h for t, h, a in zip(b.team, b.home, b.away)]
    b["grp"] = b.pos.map(_grp)
    b = b[b.grp.notna()]
    if b.empty:
        return None
    # each defence's last LAST games, totals allowed to each position group per game
    last = (b[["opp", "game_id", "day"]].drop_duplicates().sort_values("day")
            .groupby("opp").tail(LAST)[["opp", "game_id"]])
    bl = b.merge(last, on=["opp", "game_id"])
    per = bl.groupby(["opp", "game_id", "grp"])[list(STATS)].sum().reset_index()
    avg = per.groupby(["opp", "grp"])[list(STATS)].mean()
    teams = {}
    for grp in ("G", "F", "C"):
        a = avg.xs(grp, level="grp") if grp in avg.index.get_level_values("grp") else None
        if a is None:
            continue
        for st in STATS:
            rk = a[st].rank(ascending=False, method="min").astype(int)
            for t, v in a[st].items():
                teams.setdefault(t, {}).setdefault(grp, {})[st] = [round(float(v), 1), int(rk[t])]
    # each team's own last LAST games: what it makes from each position, and that position's part of its total
    own = (b[["team", "game_id", "day"]].drop_duplicates().sort_values("day")
           .groupby("team").tail(LAST)[["team", "game_id"]])
    n = own.groupby("team").size()
    made = (b.merge(own, on=["team", "game_id"]).groupby(["team", "grp"])[list(STATS)].sum()
            .reindex(pd.MultiIndex.from_product([n.index, ("G", "F", "C")], names=["team", "grp"]), fill_value=0))
    attack = {}
    for st in STATS:
        a = made[st].unstack("grp")
        per_g, part = a.div(n, axis=0), a.div(a.sum(axis=1).clip(lower=1), axis=0) * 100
        rk = per_g.rank(ascending=False, method="min").astype(int)
        for t in a.index:
            for grp in ("G", "F", "C"):
                attack.setdefault(t, {}).setdefault(grp, {})[st] = [round(float(per_g.at[t, grp]), 1), int(rk.at[t, grp]), round(float(part.at[t, grp]))]
    # recent opposing players at each position (20+ minutes), with the books' main line when we stored one
    rec = bl[bl["min"] >= 20].sort_values(["day", "pts"], ascending=[False, False])
    rec = rec.groupby(["opp", "grp"]).head(RECENT)
    ml = main_lines(set(rec.game_id), None) if len(rec) else {}
    recent = {}
    for r in rec.itertuples():
        lines = ml.get((r.game_id, norm_name(r.name)), {})
        recent.setdefault(r.opp, {}).setdefault(r.grp, []).append(
            [r.name, r.team, r.day, int(r.pts), int(r.reb), int(r.ast), int(r.tpm),
             {k: v for k, v in lines.items() if k in STATS}])
    return {"asof": str(b.day.max()), "n": LAST, "teams": teams, "attack": attack, "recent": recent}
