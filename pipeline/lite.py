"""Slim copy of each upcoming game for the home page (speed plan, 2026-12-04). Home used to download every full game
file (18-72 KB each, up to ~0.9 MB on a busy night) for a handful of fields; this keeps only those fields."""

PK = ("id", "name", "status", "out", "p_play", "pts", "reb", "ast")


def lite_game(out):
    """{home/away: abbr, missing, first missing player; players: home/away rows with points, rebounds, assists and their
    ranges}. Bench players projected under 5 points are left out (home lists the top scorers only)."""
    o = {}
    for sd in ("home", "away"):
        t = out.get(sd) or {}
        o[sd] = {"abbr": t.get("abbr"), "missing": t.get("missing"), "missing_list": (t.get("missing_list") or [])[:1]}
    pl = out.get("players") or {}
    o["players"] = {}
    for sd in ("home", "away"):
        rows = []
        for p in pl.get(sd) or []:
            if p.get("pts") is None or p["pts"] < 5:
                continue
            r = {k: p[k] for k in PK if k in p}
            rng = p.get("rng") or {}
            r["rng"] = {k: rng[k] for k in ("pts", "reb", "ast") if rng.get(k)}
            rows.append(r)
        o["players"][sd] = rows
    return o
