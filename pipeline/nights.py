"""Big nights: tonight's chance of a double-double, a triple-double, 40 points, 10 assists, 5 threes, and of the game's
first basket. Tested in backtest/milestones.py and backtest/firstbasket.py (research/model_plan.md 2026-12-24). All are "if he
plays"; the first basket is "if he starts". 25+ and 30+ points and 10+ rebounds missed the test's bar, so they aren't here."""
import json
import math
from pathlib import Path
from statistics import NormalDist

import numpy as np

from model.players import over_prob

MARKS = {"p40": ("pts", 39.5), "a10": ("ast", 9.5), "t5": ("tpm", 4.5)}
CATS = [("fb", "First basket"), ("dd", "Double-double"), ("td", "Triple-double"), ("p40", "40+ points"), ("a10", "10+ assists"), ("t5", "5+ threes")]
LOAD = (0.452, 0.610, 0.276)           # how far points, rebounds and assists rise and fall together (one shared factor)
FB = (0.024, 0.503, 0.113, 0.045, -0.562)  # points, early shots, rebounds, home, share of his points from threes
FB_K, FB_KEEP = 4, 0.99                # games of shrinkage, and how fast old starts fade
# his own rate over his last 100 games on top of ours, where that passed: (constant, ours, his own), and the league's rate
OWN = {"p40": (-0.134, 0.906, 0.092, 0.0057), "t5": (-0.008, 0.873, 0.100, 0.0359)}
MIN_MIN = 12
# the held-out test, 2025-26: average chance said, share that came true, cases
TEST = {"dd": (8.1, 8.4, 24222), "td": (0.4, 0.6, 24222), "p40": (0.8, 0.6, 24222), "a10": (2.2, 2.6, 24222), "t5": (4.6, 4.5, 24222), "fb": (13.3, 14.1, 1293)}
_ND = NormalDist()
_X, _W = np.polynomial.hermite_e.hermegauss(15)
_W = _W / _W.sum()


def joint(p3, load=LOAD):
    """(P(two or more), P(all three)) of three marks that share one factor."""
    q = [_ND.inv_cdf(min(max(1 - p, 1e-9), 1 - 1e-9)) for p in p3]
    two = three = 0.0
    for x, w in zip(_X, _W):
        a, b, c = (1 - _ND.cdf((qi - li * x) / math.sqrt(1 - li * li)) for qi, li in zip(q, load))
        t = a * b * c
        three += w * t
        two += w * (a * b + a * c + b * c - 2 * t)
    return two, three


def own_rates(played):
    """{player: {mark: his rate over his last 100 games, shrunk to the league's with 8 games}}, rows oldest first."""
    out = {}
    p = played[played["min"].fillna(0) > 0]
    for k, (_, _, _, base) in OWN.items():
        st, line = MARKS[k]
        last = (p[st].fillna(0) > line).groupby(p["player_id"].astype(str)).apply(lambda x: (x.tail(100).sum() + 8 * base) / (min(len(x), 100) + 8))
        for pid, v in last.items():
            out.setdefault(pid, {})[k] = float(v)
    return out


def _lg(p):
    p = min(max(p, 1e-4), 1 - 1e-4)
    return math.log(p / (1 - p))


def big(r, own=None):
    """{mark: chance} for one projected player."""
    out = {k: over_prob(st, line, r[st], r["disp"]) for k, (st, line) in MARKS.items()}
    for k, (a, b, c, base) in OWN.items():
        out[k] = 1 / (1 + math.exp(-(a + b * _lg(out[k]) + c * _lg((own or {}).get(k, base)))))
    out["dd"], out["td"] = joint([over_prob(st, 9.5, r[st], r["disp"]) for st in ("pts", "reb", "ast")])
    return {k: round(float(p), 3) for k, p in out.items()}


def dated(players, games):
    """Box-score rows with their season, oldest first."""
    g = games.assign(game_id=games["game_id"].astype(str)).set_index("game_id")
    gid = players["game_id"].astype(str)
    return players.assign(season=gid.map(g["season"]), day=gid.map(g["day"])).dropna(subset=["season"]).sort_values("day", kind="stable")


def early_history(events, players):
    """({player: (starts, shots)}, {player: [first baskets, starts] this season}): his share of his team's first four shots
    in his starts, older starts fading, and how often he scored a game's first basket."""
    e = events[events["kind"] == "fg"].reset_index(drop=True)
    e = e.assign(game_id=e["game_id"].astype(str), pid=e["pid"].astype(str)).sort_values(["game_id", "t"], kind="stable")
    early = e[e.groupby(["game_id", "side"]).cumcount() < 4].groupby(["game_id", "pid"]).size().to_dict()
    first = e[e["made"].astype(float) == 1].groupby("game_id")["pid"].first().to_dict()
    st = players[(players["starter"].fillna(0).astype(int) == 1) & players["game_id"].astype(str).isin(first)]
    cur, hist, firsts = players["season"].max(), {}, {}
    for gid, pid, season in st[["game_id", "player_id", "season"]].astype({"game_id": str, "player_id": str}).itertuples(index=False):
        n, c = hist.get(pid, (0.0, 0.0))
        hist[pid] = (n * FB_KEEP + 1, c * FB_KEEP + early.get((gid, pid), 0))
        if season == cur:
            f = firsts.setdefault(pid, [0, 0])
            f[0] += first[gid] == pid
            f[1] += 1
    return hist, firsts


def fives(rows, listed):
    """Tonight's five: ESPN's list when we trust it, else last game's starters who are expected to play, topped up by minutes."""
    ok = [r for r in rows if not r.get("out") and r.get("disp") and (r.get("p_play") or 0) >= 0.5]
    if listed:
        ok = [r for r in rows if str(r["id"]) in listed and r.get("disp")]
    return sorted(ok, key=lambda r: (-int(bool(r.get("started"))), -r["min"]))[:5]


def first_basket(side_rows, hist):
    """{player: chance} over the ten starters. side_rows = {"home": five rows, "away": five rows}."""
    u = {}
    for side, rows in side_rows.items():
        tot = sum(r["pts"] for r in rows) or 1
        for r in rows:
            n, c = hist.get(str(r["id"]), (0.0, 0.0))
            share = (c + 4 * FB_K * r["pts"] / tot * 0.93) / (4 * n + 4 * FB_K)
            x = (math.log(max(r["pts"], 1)), math.log(max(share, 0.005)), math.log(max(r["reb"], 0.5)), side == "home",
                 min(1.0, 3 * r["tpm"] / max(r["pts"], 1)))
            u[str(r["id"])] = math.exp(sum(w * v for w, v in zip(FB, x)))
    s = sum(u.values())
    return {k: round(v / s, 3) for k, v in u.items()}


def attach(proj, hist, listed=None, own=None):
    """Adds "big" to each player row of one game, before it is published and frozen."""
    for side in ("home", "away"):
        for r in proj.get(side) or []:
            if not r.get("out") and r.get("disp") and r["min"] >= MIN_MIN:
                r["big"] = big(r, (own or {}).get(str(r["id"])))
    five = {side: fives(proj.get(side) or [], (listed or {}).get(side)) for side in ("home", "away")}
    if all(len(v) == 5 for v in five.values()):
        fb = first_basket(five, hist)
        for rows in five.values():
            for r in rows:
                r.setdefault("big", {})["fb"] = fb[str(r["id"])]


def hit(k, a, firsts=None):
    """Did it happen? a = his box score."""
    v = [float(a.get(s) or 0) for s in ("pts", "reb", "ast")]
    if k == "dd":
        return sum(x >= 10 for x in v) >= 2
    if k == "td":
        return min(v) >= 10
    st, line = MARKS[k]
    return float(a.get(st) or 0) > line


def record(pred_dir, box, first):
    """{mark: [chances added up, came true, cases]} over frozen pages that carried these chances. first = {game: scorer}."""
    out = {}
    for f in Path(pred_dir).glob("*.json"):
        raw = f.read_text()
        if '"big"' not in raw or '"result"' not in raw:
            continue
        d = json.loads(raw)
        if not d.get("frozen") or not d.get("result"):
            continue
        gid = str(d["game_id"])
        for rows in (d["payload"].get("players") or {}).values():
            for r in rows:
                a = box.get((gid, str(r["id"])))
                for k, p in (r.get("big") or {}).items():
                    if k == "fb":
                        if gid not in first or not a or not a.get("starter"):
                            continue
                        y = first[gid] == str(r["id"])
                    elif not a or not (a.get("min") or 0) > 0:
                        continue
                    else:
                        y = hit(k, a)
                    o = out.setdefault(k, [0.0, 0, 0])
                    o[0], o[1], o[2] = o[0] + p, o[1] + int(y), o[2] + 1
    return {k: [round(v[0], 1), v[1], v[2]] for k, v in out.items()}


def build(day, games, players, events, pred_dir, top=15):
    """The page's data: {"day", "cats": [...], "games": [...], "rec", "test"}. games = [(game, payload)] of that day."""
    cur = players["season"].max()
    p = players[(players["season"] == cur) & (players["min"].fillna(0) > 0)]
    box = {(str(r["game_id"]), str(r["player_id"])): r for r in p[["game_id", "player_id", "min", "starter", "pts", "reb", "ast", "tpm"]].to_dict("records")}
    e = events[(events["kind"] == "fg") & (events["made"].astype(float) == 1) & events["game_id"].astype(str).isin({k[0] for k in box})]
    first = e.sort_values(["game_id", "t"], kind="stable").groupby(e["game_id"].astype(str))["pid"].first().astype(str).to_dict()
    seen = {}
    for (gid, pid), a in box.items():
        s = seen.setdefault(pid, {k: [0, 0] for k, _ in CATS})
        for k, _ in CATS:
            if k == "fb":
                if a.get("starter") == 1 and gid in first:
                    s[k][0] += first[gid] == pid
                    s[k][1] += 1
            else:
                s[k][0] += hit(k, a)
                s[k][1] += 1
    rows, out_games = {k: [] for k, _ in CATS}, []
    for g, pay in games:
        fb = {}
        for side, opp in (("home", g["away"]), ("away", g["home"])):
            for r in (pay.get("players") or {}).get(side) or []:
                for k, ch in (r.get("big") or {}).items():
                    if ch < 0.01 or r.get("out"):
                        continue
                    proj = [r["pts"], r["reb"], r["ast"]] if k in ("dd", "td") else [] if k == "fb" else [r[MARKS[k][0]]]
                    x = {"id": str(r["id"]), "name": r["name"], "team": g[side], "opp": opp, "home": side == "home", "gid": str(g["game_id"]),
                         "p": ch, "proj": proj, "seen": seen.get(str(r["id"]), {}).get(k, [0, 0]), "play": r.get("p_play"), "status": r.get("status")}
                    rows[k].append(x)
                    if k == "fb":
                        fb.setdefault(side, []).append({"id": x["id"], "name": x["name"], "pos": r.get("pos"), "p": ch, "seen": x["seen"]})
        if fb:
            out_games.append({"gid": str(g["game_id"]), "tip": g["date"], "home": g["home"], "away": g["away"], "listed": bool(g.get("starters")),
                              "fb": {s: sorted(v, key=lambda x: -x["p"]) for s, v in fb.items()}})
    return {"day": day, "cats": [{"k": k, "n": n, "rows": sorted(rows[k], key=lambda x: -x["p"])[:top]} for k, n in CATS],
            "games": sorted(out_games, key=lambda x: x["tip"]), "rec": record(pred_dir, box, first), "test": TEST}
