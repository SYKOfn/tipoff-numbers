"""Our player projections against the bookmakers' lines, every night, in the open.

For every player line on a game whose projections were frozen at tip-off (closing_lines: the last one before it), compare our
pre-game projection with the line once the game is played:
  - which one missed the actual stat by less,
  - when they disagree, how often our side of the line came in, and how often the price asked (about 52.4% at standard prices).
Shown on the Model accuracy page. Players in the same game move together, so the result means little until
there are about 150 games behind it (TARGET_GAMES).
"""
import json
import math
import os
from collections import defaultdict
from pathlib import Path

import pandas as pd

from .espn_odds import line as game_line
from .oddsapi import norm_name
from .store import PRED, ROOT

LINES = ROOT / "data" / "props" / "lines.csv"
ESPN_LINES = ROOT / "data" / "props" / "espn_lines.csv"
TARGET_GAMES = 150
BREAK_EVEN = 0.524


def closing_lines(tips):
    """tips {game id: tip-off}. {(game, player key, stat): (line, chance our price needs over, under)}, the last line before tip-off:
    Pinnacle's close where we had it, else the free feed's main line. The paid feed ended on 2026-12-11 and only its lines were read
    here, so the public comparison stood still from then until 2026-12-30."""
    out = {}
    if ESPN_LINES.exists():
        E = pd.read_csv(ESPN_LINES, dtype={"game_id": str}).reindex(columns=["fetched_at", "game_id", "player", "stat", "line", "over", "under"])
        E = E[E.line.notna() & (E.fetched_at.str[:16] <= E.game_id.map(tips).fillna("").str[:16])]
        for r in E.sort_values("fetched_at").drop_duplicates(["game_id", "player", "stat"], keep="last").itertuples():
            out[(r.game_id, norm_name(r.player), r.stat)] = (float(r.line), *((1 / r.over, 1 / r.under) if r.over > 1 and r.under > 1 else (None, None)))
    if LINES.exists():
        L = pd.read_csv(LINES, dtype={"game_id": str})
        L = L[(L.book == "pinnacle") & (L.phase == "close") & L.over.notna() & L.under.notna()].sort_values("fetched_at")
        for r in L.drop_duplicates(["game_id", "player", "stat"], keep="last").itertuples():
            out[(r.game_id, norm_name(r.player), r.stat)] = (float(r.line), 1 / float(r.over), 1 / float(r.under))
    return out


def summary(players_df, season):
    proj, tips, day = {}, {}, {}
    for f in sorted((PRED / str(season)).glob("*.json")):
        d = json.loads(f.read_text())
        if not d.get("frozen"):
            continue
        gid = str(d["game_id"])
        tips[gid], day[gid] = d.get("tip") or "", (d.get("payload") or {}).get("day") or (d.get("tip") or "")[:10]
        for side in ("home", "away"):
            for p in ((d.get("payload") or {}).get("players") or {}).get(side, []):
                if not p.get("out"):
                    proj[(gid, norm_name(p["name"]))] = p
    if not proj:
        return None
    pl = players_df[players_df["game_id"].astype(str).isin({g for g, _ in proj})]
    act = {(str(r.game_id), str(r.player_id)): r for r in pl.itertuples()}
    n = 0; ours = line = 0.0; lean = wins = big = big_wins = 0
    games, days = set(), set()
    by_stat = defaultdict(lambda: [0, 0.0, 0.0, 0, 0, 0.0, 0, 0, 0.0])  # the last three: leans with a price, how many came in, what it asked
    for (gid, key, st), (ln, need_o, need_u) in closing_lines(tips).items():
        p = proj.get((gid, key))
        if not p or p.get(st) is None:
            continue
        a = act.get((gid, str(p.get("id"))))
        if a is None or not a.min:
            continue
        v = (a.pts + a.reb + a.ast) if st == "pra" else getattr(a, st, None)
        if v is None or pd.isna(v) or v == ln:
            continue
        pr = float(p[st]); n += 1; games.add(gid); days.add(day[gid])
        ours += abs(v - pr); line += abs(v - ln)
        s = by_stat[st]; s[0] += 1; s[1] += abs(v - pr); s[2] += abs(v - ln)
        s[5] += abs(v - float((p.get("model") or {}).get(st, pr)))  # raw model before the blend with the line
        if pr != ln:
            won = (pr > ln) == (v > ln)
            lean += 1; wins += won; s[3] += 1; s[4] += won
            if abs(pr - ln) >= 2:
                big += 1; big_wins += won
            if need_o:  # what the price of our side asked for, on the same rows
                s[6] += 1; s[7] += won; s[8] += need_o if pr > ln else need_u
    if not n:
        return None
    return {"n": n, "games": len(games), "days": len(days), "since": min(days), "to": max(days), "target_games": TARGET_GAMES, "break_even": BREAK_EVEN,
            "mae_ours": round(ours / n, 3), "mae_line": round(line / n, 3),
            "lean": lean, "lean_wins": wins, "big": big, "big_wins": big_wins,
            "by_stat": {k: {"n": s[0], "mae_ours": round(s[1] / s[0], 3), "mae_line": round(s[2] / s[0], 3),
                            "mae_raw": round(s[5] / s[0], 3), "lean": s[3], "lean_wins": s[4],
                            **({"priced": s[6], "priced_wins": s[7], "need": round(s[8] / s[6], 4)} if s[6] else {})} for k, s in sorted(by_stat.items())}}


def games_vs_pinnacle(scored):
    """Our raw model's frozen margin and total (before any market is mixed in) against the last spread and total before tip-off (Pinnacle's
    until the paid feed ended, the free feed's since), scored on the final result: how often ours was closer, and each side's average
    miss. Ties count for neither."""
    out = {}
    for key, ours, theirs, actual in (
            ("margin", lambda e: e.get("margin_model", e["margin"]), lambda b: -b["spread_home"], lambda r: r["home_pts"] - r["away_pts"]),
            ("total", lambda e: e.get("total_model", e["total"]), lambda b: b["total"], lambda r: r["home_pts"] + r["away_pts"])):
        n = closer = tie = 0
        m_us = m_pin = 0.0
        for p in scored:
            pin = game_line(p.get("books_last"), p.get("odds_last"))
            try:
                a, b, y = ours(p["payload"]["est"]), theirs(pin), actual(p["result"])
            except (KeyError, TypeError):
                continue
            du, dp = abs(a - y), abs(b - y)
            n += 1
            m_us += du
            m_pin += dp
            closer += du < dp
            tie += du == dp
        if n:
            out[key] = {"n": n, "closer": closer, "tie": tie,
                        "miss": round(m_us / n, 2), "miss_pin": round(m_pin / n, 2)}
    return out


# Our weight in the projection; the rest is the bookmakers' consensus line before tip-off: each book's latest main
# line (the one whose de-vigged over is nearest 50%), median across books. Points and rebounds fitted 2026-12-03 on
# Pinnacle's line (tools/scoreboard/blend.py: points 5.138 -> 5.078, rebounds 2.210 -> 2.192). 2026-12-04 (plan A4,
# frozen 2026-27 rows): the consensus line beats Pinnacle's own on the rows Pinnacle quotes (points 5.069 -> 5.053,
# assists 1.949 -> 1.935), covers more players (assists 1,697 vs 811), and assists gain from a 0.5 blend
# (1.644 -> 1.629). Threes: no gain (1.131 -> 1.129), no blend.
BLEND_W = {"pts": 0.25, "reb": 0.5, "ast": 0.5}
# The line is read at its price (research/model_plan.md "Prices hidden in the free feed", 2026-12-30): line + PRICE_C x
# log-odds of the no-margin chance over it, fitted on 186,234 closing prices of 2022-25. This season's 229 frozen games, same
# weights: points 4.7483 -> 4.7417 (t +2.55), rebounds 1.9788 -> 1.9639 (+4.22), assists 1.5867 -> 1.5743 (+3.50), both halves
# of the days each. Threes stay unblended (t +0.47). TIPOFF_PRICES=0 switches prices off for a comparison run.
PRICE_C = {"pts": 2.30, "reb": 1.35, "ast": 1.05}
# The line for the sum is read as well (model_plan K4, 2026-12-30): 0.25 our parts added up + 0.75 (line + 4.5 x log-odds). Chosen on the
# first 60% of days, 6.1983 -> 6.1801 on the rest (t +1.40), level with the bare line (t +0.64; -1.30 before). Sharing the difference out
# over points, rebounds and assists made rebounds worse (t -2.37), so the sum can differ a little from its parts. Its chances do not move.
PRA_W, PRA_C = 0.25, 4.5
USE_PRICES = os.environ.get("TIPOFF_PRICES", "1") != "0"
_PIN = {}


def _pin_latest(now):
    """{(game, player key, stat): (consensus line, no-margin chance over it or None)} from every book's latest prices
    before now. Threes and pts+reb+ast only come with a price: they are not blended, only their chances use it."""
    if now not in _PIN:
        _PIN.clear()
        L = pd.read_csv(LINES, dtype={"game_id": str}, usecols=["fetched_at", "game_id", "player", "stat", "line", "over", "under", "book"]) if LINES.exists() else pd.DataFrame(columns=["fetched_at", "game_id", "player", "stat", "line", "over", "under", "book"])
        L = L[L.stat.isin(list(BLEND_W)) & L.line.notna() & (L.fetched_at <= now.isoformat())]
        k = ["game_id", "player", "stat", "book"]
        L = L[L.fetched_at == L.groupby(k).fetched_at.transform("max")].copy()
        io, iu = 1 / L.over.astype(float), 1 / L.under.astype(float)
        L["d"] = (io / (io + iu) - 0.5).abs().fillna(0.5)
        L = L.sort_values("d").drop_duplicates(k)
        med = L.groupby(["game_id", "player", "stat"]).line.median()
        _PIN[now] = {(g, norm_name(p), s): (float(v), None) for (g, p, s), v in med.items()}
        # Odds API cancelled 2026-12-11: DraftKings' main line via ESPN fills every player the books above do not.
        # Check 2026-12-15 (981 frozen lines, 12-12 to 12-15, same weights): pts 5.264 -> 5.239, reb 2.139 -> 2.104
        # (96% of day resamples), ast 1.596 -> 1.575 (100%); on rows with both, as good as the old consensus or better.
        if ESPN_LINES.exists():
            E = pd.read_csv(ESPN_LINES, dtype={"game_id": str}).reindex(columns=["fetched_at", "game_id", "player", "stat", "line", "over", "under"])
            E = E[E.line.notna() & (E.fetched_at <= now.isoformat())]
            E = E.sort_values("fetched_at").drop_duplicates(["game_id", "player", "stat"], keep="last")
            for g, p, s, v, o, u in zip(E.game_id, E.player, E.stat, E.line, E.over, E.under):
                q = (1 / o) / (1 / o + 1 / u) if USE_PRICES and o > 1 and u > 1 else None  # False for a missing price
                if q or s in BLEND_W:
                    _PIN[now].setdefault((g, norm_name(p), s), (float(v), q))
    return _PIN[now]


def blend_market(proj, gid, now):
    """Blend points, rebounds, assists and their sum with the bookmakers' line read at its price (model value kept in r["model"]);
    ranges and X+ chances are recomputed. Where a line has a price, the chances of all five stats go through it
    (model/players.py through_price). Players without a line keep our projection."""
    from model import players as P
    pin = _pin_latest(now) if LINES.exists() or ESPN_LINES.exists() else {}
    for lst in proj.values():
        for r in lst:
            if r.get("out"):
                continue
            done, key = [], (str(gid), norm_name(r["name"]))
            ln, over = {}, {}
            for st in (*BLEND_W, "tpm", "pra"):
                ln[st], over[st] = pin.get((*key, st), (None, None))
            for st, w in BLEND_W.items():
                if ln[st] is None or r.get(st) is None:
                    continue
                p = min(max(over[st] or 0.5, 0.02), 0.98)
                new = round(w * r[st] + (1 - w) * (ln[st] + PRICE_C[st] * math.log(p / (1 - p))), 1)
                r.setdefault("model", {})[st] = r[st]
                r["model"].setdefault("pra", r["pra"])  # raw PRA, before any blend
                r["pra"] = round(r["pra"] + new - r[st], 1)
                r[st] = new
                done.append(st)
            if isinstance(r.get("disp"), dict):  # the tested shape of the chances (model/players.py chance_shape)
                raw = {st: (r.get("model") or {}).get(st, r.get(st)) for st in (*BLEND_W, "pra")}
                ch = P.chance_shape(raw, r, ln, r["disp"], BLEND_W, over)
                ch = P.through_price(ch, r, ln, over, r["disp"])
                if ln["pra"] is not None and over["pra"] and r.get("pra"):
                    p = min(max(over["pra"], 0.02), 0.98)
                    new = round(PRA_W * r["pra"] + (1 - PRA_W) * (ln["pra"] + PRA_C * math.log(p / (1 - p))), 1)
                    r.setdefault("model", {}).setdefault("pra", r["pra"])
                    f, *rest = ch.get("pra") or (1, 1, 0, 1)
                    ch["pra"], r["pra"] = [round(f * r["pra"] / new, 4), *rest], new  # the same curve, told from the new number
                if ch:
                    r["disp"]["ch"] = ch
                done += [st for st in ("ast", "tpm", "pra") if r.get(st) is not None and st in ch]
            for st in set(done + (["pra"] if done else [])):
                r["lines"][st] = P.lines_for(st, r[st], r["disp"])
                r["rng"][st] = P.quant_range(st, r[st], r["disp"])
    return proj
