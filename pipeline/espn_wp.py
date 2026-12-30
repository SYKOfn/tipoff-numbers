"""ESPN's own win chance before tip-off, kept next to ours, so that both can be scored on what they said before the game.

ESPN's feed also answers for finished games, but on 2026-12-30 every one of 345 such answers had been changed that same day: they may
know more than a prediction could. Only a chance fetched before tip-off counts. The record page shows the two once MIN_GAMES are in."""
import statistics
from datetime import datetime

from . import espn

URL = "https://sports.core.api.espn.com/v2/sports/basketball/leagues/nba/events/{0}/competitions/{0}/predictor?lang=en&region=us"
AHEAD, EVERY = 6 * 3600, 3600  # games of the next six hours, asked again once an hour
MIN_GAMES = 100


def read(doc):
    """The home team's chance, 0 to 1, or None when ESPN gives none."""
    for side in ("homeTeam", "awayTeam"):
        for x in (doc.get(side) or {}).get("statistics") or []:
            if x.get("name") == "gameProjection" and x.get("value") is not None:
                return round(x["value"] / 100 if side == "homeTeam" else 1 - x["value"] / 100, 4)
    return None


def latest(gid, tip, old, now, fetch=espn.fetch):
    """The stored {"home", "at"}; a fresh one when the game is near and the stored one is an hour old. Never after tip-off."""
    if not 0 < (tip - now).total_seconds() <= AHEAD or (old and (now - datetime.fromisoformat(old["at"])).total_seconds() < EVERY):
        return old
    p = read(fetch(URL.format(gid), retries=1, timeout=8) or {})
    return old if p is None else {"home": p, "at": now.isoformat()}


def compare(scored):
    """Our published win chance and ESPN's on the same finished games: Brier each, and how sure the gap is (t, ours better when positive)."""
    d = []
    for g in scored:
        e, w = (g.get("espn_wp") or {}), (g["payload"].get("est") or {}).get("win_home")
        if e.get("home") is None or w is None or e["at"] >= g["tip"].replace("Z", "+00:00"):
            continue
        y = 1.0 if g["result"]["home_pts"] > g["result"]["away_pts"] else 0.0
        d.append(((w - y) ** 2, (e["home"] - y) ** 2))
    if len(d) < 2:
        return None
    gap = [b - a for a, b in d]
    sd = statistics.stdev(gap)
    return {"n": len(d), "ours": round(statistics.mean(a for a, _ in d), 4), "espn": round(statistics.mean(b for _, b in d), 4),
            "t": round(statistics.mean(gap) / (sd / len(d) ** 0.5), 2) if sd else None, "enough": len(d) >= MIN_GAMES}
