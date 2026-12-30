"""Our over/under chances against every bookmaker's (plan A4/A8, 2026-12-04), for the accuracy page.

For each frozen player projection this season and each book's last line before tip-off (players who played,
pushes left out): our chance of the over as published (the site's negative binomial around the published mean, which
blends points, rebounds and assists with the books' consensus line since 2026-12-04), the model alone, and the
book's de-vigged chance, scored with log loss (lower is better; 0.693 is a coin flip). No picks, scoring only.
"""
import math

import pandas as pd

from model.players import over_prob

from .oddsapi import norm_name
from .store import PRED, read_json
from .vsmarket import ESPN_LINES, LINES

NAMES = {"pinnacle": "Pinnacle", "draftkings": "Main US book", "fanduel": "FanDuel", "betmgm": "BetMGM",
         "williamhill_us": "Caesars", "betrivers": "BetRivers", "bovada": "Bovada", "betonlineag": "BetOnline",
         "fanatics": "Fanatics"}


def _ll(p, y):
    p = min(max(p, 0.01), 0.99)
    return -math.log(p if y else 1 - p)


def _t(xs):
    """t statistic over games (+ = ours ahead); lines in one game share minutes and pace, so the game is the unit."""
    n = len(xs)
    if n < 20:
        return None
    m = sum(xs) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1))
    return round(m / (sd / math.sqrt(n)), 2) if sd else None


def board(players, season, min_n=200):
    """[{book, name, n, ours, book_ll, closer, to (last day with lines)}] sorted by n, or None before there is enough data. The paid feed
    ended on 2026-12-11; the free feed's prices are stored since 2026-12-30 and count as the main US book, whose lines they are."""
    if not LINES.exists() and not ESPN_LINES.exists():
        return None
    box = players[players.season == season] if "season" in players else players
    act = {(str(r.game_id), str(r.player_id)): r for r in box.itertuples() if not pd.isna(r.min) and r.min > 0}
    ours, tips = {}, {}
    for f in (PRED / str(season)).glob("*.json"):
        g = read_json(f)
        if not g.get("frozen"):
            continue
        gid = str(g["game_id"])
        tips[gid] = str(g.get("tip") or "")
        for side in ("home", "away"):
            for p in ((g.get("payload") or {}).get("players") or {}).get(side, []):
                a = act.get((gid, str(p.get("id"))))
                if a is not None and not p.get("out") and p.get("disp"):
                    ours[(gid, norm_name(p["name"]))] = (p, a)
    cols = ["fetched_at", "game_id", "player", "stat", "line", "over", "under", "book"]
    L = [pd.read_csv(f, dtype={"game_id": str}).reindex(columns=cols) for f in (LINES, ESPN_LINES) if f.exists()]
    if ESPN_LINES.exists():
        L[-1]["book"] = "draftkings"
    L = pd.concat(L).dropna(subset=["over", "under", "line"])
    L = L[L.game_id.isin(tips)]
    L = L[[f < tips[g] for f, g in zip(L.fetched_at, L.game_id)]]
    L = L.sort_values("fetched_at").drop_duplicates(["game_id", "player", "stat", "book", "line"], keep="last")
    acc, to = {}, {}
    for r in L.itertuples():
        hit = ours.get((r.game_id, norm_name(r.player)))
        if hit is None:
            continue
        p, a = hit
        st = r.stat
        mu, raw = p.get(st), (p.get("model") or {}).get(st, p.get(st))  # published mean (consensus blend) and model alone
        if mu is None or raw is None or st not in p["disp"]:
            continue
        y = (a.pts + a.reb + a.ast) if st == "pra" else getattr(a, st, None)
        if y is None or pd.isna(y) or y == r.line:
            continue
        q, qr = over_prob(st, r.line, mu, p["disp"]), over_prob(st, r.line, raw, {k: v for k, v in p["disp"].items() if k != "ch"})
        io, iu = 1 / float(r.over), 1 / float(r.under)
        b = io / (io + iu)
        s = acc.setdefault(r.book, [0, 0.0, 0.0, 0, 0.0, {}])
        to[r.book] = max(to.get(r.book, ""), tips[r.game_id][:10])
        lq, lb = _ll(q, y > r.line), _ll(b, y > r.line)
        s[0] += 1
        s[1] += lq
        s[2] += lb
        s[3] += lq < lb
        s[4] += _ll(qr, y > r.line)
        gd = s[5].setdefault(r.game_id, [0.0, 0])
        gd[0] += lb - lq
        gd[1] += 1
    out = [{"book": k, "name": NAMES.get(k, k), "n": n, "ours": round(a / n, 4), "model": round(m / n, 4),
            "book_ll": round(b / n, 4), "closer": round(c / n, 3), "t": _t([v / k_ for v, k_ in gs.values()]), "to": to[k]}
           for k, (n, a, b, c, m, gs) in acc.items() if n >= min_n]
    return sorted(out, key=lambda x: -x["n"]) or None
