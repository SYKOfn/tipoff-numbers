"""Our biggest misses, with the likely cause (public mistakes page, 2026-12-12).

From the frozen pre-game predictions (what we published) against the box scores: per night, the games and the
players we missed by most, each tagged with a cause read from the box score - minutes, a late scratch, foul
trouble, a blowout, or shooting on normal minutes. Causes are descriptions of what happened, not excuses: the
miss counts the same in every score."""
from collections import Counter

MIN_PROJ = 10.0     # only players we projected for 10+ points (role players' misses are small and noisy)
MIN_PLAY = 0.8      # and expected to play (chance he plays at the freeze)


def _cause(pr, row, margin):
    if row is None or (row.get("min") or 0) <= 0:
        return "scratch", "Did not play. He was expected to play when the numbers were frozen."
    m, pm = row["min"], pr.get("min") or 0
    pf = row.get("pf") or 0
    if m - pm <= -8:
        if pf >= 5:
            return "fouls", f"Foul trouble: {int(pf)} fouls, {m:.0f} minutes against {pm:.0f} expected."
        if abs(margin) >= 20:
            return "blowout", f"Blowout ({abs(margin):.0f} points): {m:.0f} minutes against {pm:.0f} expected."
        return "minutes", f"Fewer minutes: {m:.0f} against {pm:.0f} expected."
    if m - pm >= 8:
        return "minutes", f"More minutes: {m:.0f} against {pm:.0f} expected."
    fga, fgm = row.get("fga"), row.get("fgm")
    shot = f" Shot {int(fgm)} of {int(fga)}." if fga else ""
    return "shooting", f"Normal minutes ({m:.0f}).{shot}"


def build(scored, byg, nights=7, top_players=6, top_games=3):
    """scored: frozen prediction files with a result (pipeline/run.py live_scored). byg: box rows by game."""
    days = sorted({str(p["payload"]["day"]) for p in scored}, reverse=True)[:nights]
    out, causes = [], Counter()
    for d in days:
        games, players = [], []
        for p in (x for x in scored if str(x["payload"]["day"]) == d):
            e, r, pay = p["payload"]["est"], p["result"], p["payload"]
            margin = r["home_pts"] - r["away_pts"]
            games.append({"id": p["game_id"], "home": p["home"], "away": p["away"], "win_home": e["win_home"],
                          "margin": e["margin"], "home_pts": r["home_pts"], "away_pts": r["away_pts"],
                          "wrong": (e["win_home"] >= 0.5) != (margin > 0), "miss": round(abs(margin - e["margin"]), 1)})
            rows = {str(x["player_id"]): x for t in byg.get(str(p["game_id"]), {}).values() for x in t}
            for side, ab in (("home", p["home"]), ("away", p["away"])):
                for pr in (pay.get("players") or {}).get(side, []):
                    if pr.get("out") or (pr.get("p_play") or 0) < MIN_PLAY or (pr.get("pts") or 0) < MIN_PROJ:
                        continue
                    row = rows.get(str(pr["id"]))
                    act = (row or {}).get("pts") or 0
                    key, why = _cause(pr, row, margin)
                    players.append({"id": str(pr["id"]), "name": pr["name"], "team": ab, "game": p["game_id"],
                                    "proj": round(pr["pts"], 1), "pts": round(act), "err": round(act - pr["pts"], 1),
                                    "cause": key, "why": why})
        players.sort(key=lambda x: -abs(x["err"]))
        games.sort(key=lambda x: (-x["wrong"] * max(x["win_home"], 1 - x["win_home"]), -x["miss"]))
        causes.update(x["cause"] for x in players[:top_players])
        out.append({"day": d, "games": games[:top_games], "players": players[:top_players]})
    return {"nights": out, "causes": dict(causes)}
