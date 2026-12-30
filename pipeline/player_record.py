"""Every player projection we froze, with what he did, in one file anyone can download: site/data/player_record.csv (2026-12-30).

One row per player and finished game, in a fixed order, so the file only grows at the end. For points, rebounds, assists, threes and
their sum: our number, what came, the range we gave, the bookmakers' last line before tip-off (unnamed) and our chance of going over it.
Everything of ours is as it stood at tip-off; a player who did not play has played = 0 and no result.
"""
import csv
import io

import pandas as pd

from model.players import over_prob

from .oddsapi import norm_name
from .store import SITE
from .vsmarket import closing_lines

STATS = ("pts", "reb", "ast", "tpm", "pra")
COLS = ["day", "game_id", "player_id", "player", "team", "opp", "home", "our_chance_plays", "played", "our_min", "min"] + [
    c for s in STATS for c in (f"our_{s}", s, f"{s}_low", f"{s}_high", f"{s}_line", f"our_{s}_over")]


SINCE = "2026-12-05"  # the first day under today's rule for ranges and chances


def _played(scored, box):
    ids = {str(g["game_id"]) for g in scored}
    return {(str(r.game_id), str(r.player_id)): r for r in box[box.game_id.astype(str).isin(ids)].itertuples() if r.min and not pd.isna(r.min)}


def rows(scored, box):
    """scored: frozen games with their result; box: the box scores (any seasons)."""
    act, lines = _played(scored, box), closing_lines({str(g["game_id"]): g.get("tip") or "" for g in scored})
    for g in sorted(scored, key=lambda g: (g["payload"].get("day") or "", str(g["game_id"]))):
        gid = str(g["game_id"])
        for side, opp in (("away", "home"), ("home", "away")):
            for p in (g["payload"].get("players") or {}).get(side, []):
                if p.get("out") or p.get("min") is None:
                    continue
                a = act.get((gid, str(p["id"])))
                out = [g["payload"].get("day"), gid, p["id"], p["name"], g[side], g[opp], int(side == "home"), p.get("p_play"), int(a is not None),
                       p["min"], None if a is None else round(float(a.min), 1)]
                for s in STATS:
                    came = None if a is None else a.pts + a.reb + a.ast if s == "pra" else getattr(a, s)
                    low, high = (p.get("rng") or {}).get(s) or (None, None)
                    line = lines.get((gid, norm_name(p["name"]), s), (None,))[0]
                    chance = None if line is None or p.get(s) is None or s not in (p.get("disp") or {}) else round(over_prob(s, line, p[s], p["disp"]), 3)
                    out += [p.get(s), None if came is None or pd.isna(came) else int(came), low, high, line, chance]
                yield out


def write(scored, box, path=None):
    """Writes the file; returns what the record page says about it."""
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(COLS)
    R = list(rows(scored, box))
    w.writerows(R)
    path = path or SITE / "player_record.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(buf.getvalue())
    return {"rows": len(R), "games": len({r[1] for r in R}), "since": R[0][0], "to": R[-1][0]} if R else None


def said_and_came(scored, box):
    """The record page's player numbers, all from what stood at tip-off: our average miss on points beside the season average's, how many
    results fell inside the range we gave, and how often the chances we stated came true, in ten-point bands (players not in doubt)."""
    act, pts, inside, bands, games, n = _played(scored, box), [0, 0.0, 0.0], [0, 0], {}, set(), 0
    for g in scored:
        gid, now_rule = str(g["game_id"]), (g.get("tip") or "") >= SINCE
        for p in [p for side in ("home", "away") for p in (g["payload"].get("players") or {}).get(side, []) if not p.get("out")]:
            a = act.get((gid, str(p["id"])))
            if a is None:
                continue
            szn = (p.get("ctx") or {}).get("szn")
            if szn is not None and p.get("pts") is not None:
                pts = [pts[0] + 1, pts[1] + abs(a.pts - p["pts"]), pts[2] + abs(a.pts - szn)]
            for s in STATS if now_rule else ():
                came = a.pts + a.reb + a.ast if s == "pra" else getattr(a, s)
                if pd.isna(came):
                    continue
                if (p.get("rng") or {}).get(s):
                    inside = [inside[0] + 1, inside[1] + (p["rng"][s][0] <= came <= p["rng"][s][1])]
                for it in ((p.get("lines") or {}).get(s) or []) if (p.get("p_play") or 1) >= 0.99 else ():
                    if it.get("over") is not None:
                        b = bands.setdefault(min(9, int(it["over"] * 10)), [0, 0.0, 0])
                        b[0], b[1], b[2] = b[0] + 1, b[1] + it["over"], b[2] + int(came > it["line"])
                        games.add(gid)
                        n += 1
    return {"points": {"n": pts[0], "ours": round(pts[1] / pts[0], 2), "season": round(pts[2] / pts[0], 2)} if pts[0] else None,
            "ranges": {"n": inside[0], "inside": round(inside[1] / inside[0], 4)} if inside[0] else None,
            "chances": {"n": n, "games": len(games), "since": SINCE,
                        "bands": [{"p": round(t / k, 4), "hit": round(h / k, 4), "n": k} for _, (k, t, h) in sorted(bands.items())]} if n else None}
