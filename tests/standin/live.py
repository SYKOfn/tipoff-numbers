"""A stand-in for games in play: ESPN's answer about a game (site.api.espn.com .../summary?event=ID) in the shape the site reads,
checked against six real games on 2026-12-31, and the site's own files as they are an hour after tip-off.

Live pages could only be seen while games were on, so no check ever saw them, and three faults stayed for weeks: the last minute of
every quarter was read as an hour, live scores stood under the word "projected", and the LIVE mark lay behind the logo."""
import json
import math
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / "site" / "data"
ORDER = {1: "1st", 2: "2nd", 3: "3rd", 4: "4th", 5: "OT", 6: "2OT"}


def summary(game, period=4, clock="4:51", home=102, away=88, final=False):
    """ESPN's answer. The players are the page's own, at the share of our projection that fits the time played."""
    left = sum(float(x) * 60 ** i for i, x in enumerate(reversed(clock.split(":"))))
    played = period * 720 - left if period <= 4 else 2880 + 300 * (period - 4) - left
    plays = []
    for t in range(0, int(played) + 1, 24):
        q = min(int(t // 720) + 1, 4) if t < 2880 else 5 + int((t - 2880) // 300)
        c = q * 720 - t if q <= 4 else 2880 + 300 * (q - 4) - t
        k, w = t / max(played, 1), 5 * math.sin(t / 210) * (1 - t / max(played, 1))
        plays.append({"period": {"number": q}, "clock": {"displayValue": f"{c // 60}:{c % 60:02d}" if c >= 60 else f"{c}.0"},
                      "homeScore": max(0, round(home * k + w)), "awayScore": max(0, round(away * k - w))})
    share = min(played, 2880) / 2880
    n = lambda v: str(round((v or 0) * share))
    people = [{"athlete": {"id": str(p["id"])}, "stats": [n(p.get("min")), n(p.get("pts")), "4-9", f"{n(p.get('tpm'))}-5", "2-2", n(p.get("reb")), n(p.get("ast"))]}
              for side in ("away", "home") for p in (game.get("players") or {}).get(side) or [] if not p.get("out")]
    team = lambda side, pts: {"homeAway": side, "score": str(pts), "team": {"abbreviation": game[side]["abbr"]}}
    return {"header": {"competitions": [{"status": {"period": period, "displayClock": clock,
                                                    "type": {"state": "post" if final else "in", "completed": final, "shortDetail": "Final" if final else f"{clock} - {ORDER[period]}"}},
                                         "competitors": [team("home", home), team("away", away)]}]},
            "boxscore": {"players": [{"statistics": [{"athletes": people}]}]}, "plays": plays}


class Live:
    """The first games of the schedule are in play. now: what ESPN answers for each, by position; change it and the page follows."""

    def __init__(self, *now):
        self.now = list(now) or [dict(period=4, clock="4:51", home=102, away=88), dict(period=2, clock="45.2", home=50, away=57)]
        self.sch = json.loads((DATA / "schedule.json").read_text())
        self.on = True  # False: ESPN does not answer
        tip = (datetime.now(timezone.utc) - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%MZ")
        self.games = {}
        for g in (self.sch.get("upcoming") or [])[:len(self.now)]:
            old = {"tip": tip, "live": {"home_pts": 41, "away_pts": 39, "detail": "7:02 - 2nd"}}  # as the last data update saw it
            g.update(old)
            self.games[str(g["id"])] = {**json.loads((DATA / "game" / f"{g['id']}.json").read_text()), **old, "result": None, "kind": "estimate"}
        self.ids = list(self.games)
        for i, g in enumerate(self.sch["upcoming"][len(self.now):], 1):  # the others are still to come
            later = (datetime.now(timezone.utc) + timedelta(hours=min(i, 9))).strftime("%Y-%m-%dT%H:%MZ")
            g.update(live=None, tip=max(g["tip"] or later, later))

    def install(self, cx):
        send = lambda r, d: r.fulfill(body=json.dumps(d), content_type="application/json", headers={"access-control-allow-origin": "*"})
        cx.route("**/data/schedule.json*", lambda r: send(r, self.sch))
        cx.route(re.compile(r"/data/(game|lite)/(%s)\.json" % "|".join(self.ids or ["none"])), lambda r: send(r, self.games[re.search(r"/(\w+)\.json", r.request.url).group(1)]))

        def espn(r):
            i = r.request.url.split("event=")[-1]
            send(r, summary(self.games[i], **self.now[self.ids.index(i)])) if self.on and i in self.games else r.abort()
        cx.route("**/site.api.espn.com/**", espn)
        return self
