"""Calibrated chance-he-plays for rotation regulars (plan A2, 2026-12-04).

Live play chances for each team's top 9 by projected minutes ran low: said 0.80 -> played 0.87, 0.60 -> 0.69,
0.40 -> 0.56 (4,830 frozen rows, 2026-11-11 to 12-04). A map from the stated chance to the share who played, fitted
each day on this season's frozen games only (walk-forward), cut the play Brier for regulars from 0.103 to 0.088 and
the expected-minutes miss from 5.32 to 4.86 (both halves of the sample). It is applied after the projections, so
minutes, points and win chances are unchanged; only the published chance he plays (and the top-3 draw) use it.
The raw chance stays as p_play_model.
"""
import glob
import json

import pandas as pd

from .store import HIST, ROOT, read_json, write_json

PRED = ROOT / "data" / "predictions"
CACHE = ROOT / "data" / "state" / "pplay_map.json"
RANKS = 9
EDGES = (0.0, 0.2, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.999)
MIN_N = 30


def _rows(season_dir, box):
    played = {(str(r.game_id), str(r.player_id)) for r in box.itertuples() if not pd.isna(r.min) and r.min > 0}
    gids = set(box.game_id.astype(str))
    out = []
    for f in glob.glob(str(season_dir / "*.json")):
        g = read_json(f)
        if not g.get("frozen") or str(g["game_id"]) not in gids:
            continue
        for side in ("home", "away"):
            pl = [p for p in ((g.get("payload") or {}).get("players") or {}).get(side, []) if not p.get("out")]
            for p in sorted(pl, key=lambda p: -(p.get("min") or 0))[:RANKS]:
                pp = p.get("p_play_model", p.get("p_play"))
                if pp is not None and pp < EDGES[-1]:
                    out.append((float(pp), (str(g["game_id"]), str(p["id"])) in played))
    return out


def fit(rows):
    """[(stated, played)] -> (x, y) knots: share who played per bin, made non-decreasing (pool adjacent violators)."""
    bins = []
    for lo, hi in zip(EDGES, EDGES[1:]):
        b = [(p, y) for p, y in rows if lo <= p < hi]
        if len(b) >= MIN_N:
            bins.append([sum(p for p, _ in b) / len(b), sum(y for _, y in b) / len(b), len(b)])
    i = 0
    while i < len(bins) - 1:
        if bins[i][1] > bins[i + 1][1]:
            a, b = bins[i], bins[i + 1]
            n = a[2] + b[2]
            bins[i:i + 2] = [[(a[0] * a[2] + b[0] * b[2]) / n, (a[1] * a[2] + b[1] * b[2]) / n, n]]
            i = max(i - 1, 0)
        else:
            i += 1
    return [round(b[0], 4) for b in bins], [round(b[1], 4) for b in bins]


def calibrate(pp, x, y):
    """Stated chance -> calibrated (linear between knots, flat beyond them; never below the stated chance's floor)."""
    if not x or pp >= EDGES[-1]:
        return pp
    if pp <= x[0]:
        v = y[0] * pp / x[0] if x[0] > 0 else y[0]
    elif pp >= x[-1]:
        v = y[-1] + (1.0 - y[-1]) * (pp - x[-1]) / (1.0 - x[-1]) if x[-1] < 1 else y[-1]
    else:
        j = next(k for k in range(1, len(x)) if pp <= x[k])
        v = y[j - 1] + (y[j] - y[j - 1]) * (pp - x[j - 1]) / (x[j] - x[j - 1])
    return round(min(max(v, 0.01), 0.995), 3)


def load(today, season):
    """The day's map, refitted once a day from this season's frozen games (before today only)."""
    try:
        c = read_json(CACHE)
        if c.get("day") == today:
            return c["x"], c["y"]
    except Exception:  # noqa: BLE001 (no cache yet)
        pass
    box = pd.read_csv(HIST / f"players_{season}.csv", usecols=["game_id", "player_id", "min"], dtype={"game_id": str, "player_id": str})
    rows = _rows(PRED / str(season), box)
    x, y = fit(rows) if len(rows) >= 500 else ([], [])
    write_json(CACHE, {"day": today, "n": len(rows), "x": x, "y": y})
    return x, y


STATS = ("min", "pts", "reb", "ast", "tpm", "stl", "blk", "tov", "pra", "fga", "fta")


def rescale(proj_players, x, y):
    """Team minutes budget with the calibrated chance he plays (plan A2, 2026-12-05). project_game scales each list
    to 240 expected minutes with the raw p_play, which undercounts regulars who play, so the scale-up was too big and
    regulars who played were projected about 1 minute high. Here each side's projections are scaled down by
    min(1, 240 / expected minutes with the calibrated chance for its top RANKS). Walk-forward on 2,946 frozen
    2026-27 player-games: minutes bias -1.0 -> +0.1 (regulars +0.19), average miss better on every stat in both halves
    (points 4.53 -> 4.48, minutes 4.81 -> 4.70 / 4.39 -> 4.38). Runs before the market blend; win chances use
    minute shares, so they are unchanged. Run before apply(): reads the raw p_play."""
    if not x:
        return proj_players
    for side in ("home", "away"):
        pl = sorted((p for p in proj_players.get(side, []) if not p.get("out")), key=lambda p: -(p.get("min") or 0))
        tot = sum((p.get("min") or 0) * (calibrate(p.get("p_play", 1.0), x, y) if i < RANKS else p.get("p_play", 1.0))
                  for i, p in enumerate(pl))
        f = min(1.0, 240.0 / tot) if tot > 0 else 1.0
        if f >= 0.999:
            continue
        from model import players as P
        for p in pl:
            for st in STATS:
                if p.get(st) is not None:
                    p[st] = round(p[st] * f, 1)
            if p.get("disp"):
                p["lines"] = {st: P.lines_for(st, p[st], p["disp"]) for st in ("pts", "reb", "ast", "tpm", "pra")}
                p["rng"] = {st: P.quant_range(st, p[st], p["disp"]) for st in ("pts", "reb", "ast", "tpm", "pra")}
            p["min_scale"] = round(f, 3)
    return proj_players


def apply(proj_players, x, y):
    """Calibrates p_play in place for each side's top RANKS by minutes (raw kept as p_play_model)."""
    for side in ("home", "away"):
        pl = [p for p in proj_players.get(side, []) if not p.get("out")]
        for p in sorted(pl, key=lambda p: -(p.get("min") or 0))[:RANKS]:
            pp = p.get("p_play")
            if pp is not None and pp < EDGES[-1]:
                p["p_play_model"] = pp
                p["p_play"] = calibrate(pp, x, y)
    return proj_players
