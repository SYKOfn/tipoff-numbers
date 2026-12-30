"""ESPN's win chance is stored before tip-off only, and compared on the same games."""
from datetime import datetime, timedelta, timezone

from pipeline import espn_wp as W

NOW = datetime(2026, 12, 31, 20, 0, tzinfo=timezone.utc)
say = lambda p, side="homeTeam": (lambda url, **k: {side: {"statistics": [{"name": "teamPredPtDiff", "value": 3}, {"name": "gameProjection", "value": p}]}})


def never(url, **k):
    raise AssertionError("asked ESPN when it should not")


def test_asked_once_an_hour_and_only_before_tip_off():
    tip = NOW + timedelta(hours=3)
    got = W.latest("9", tip, None, NOW, say(61.25))
    assert got == {"home": 0.6125, "at": NOW.isoformat()}
    assert W.latest("9", tip, got, NOW + timedelta(minutes=45), never) is got
    assert W.latest("9", tip, got, NOW + timedelta(minutes=75), say(40, "awayTeam"))["home"] == 0.6
    assert W.latest("9", tip, got, tip + timedelta(minutes=1), never) is got  # after tip-off nothing changes any more
    assert W.latest("9", NOW + timedelta(hours=9), None, NOW, never) is None  # too early to ask
    assert W.latest("9", tip, got, NOW + timedelta(hours=2), lambda url, **k: {}) is got  # no answer: the last one stays


def game(i, w, e, home_won, at="2026-12-31T22:00:00+00:00"):
    return {"game_id": str(i), "tip": "2026-12-31T23:00Z", "payload": {"est": {"win_home": w}}, "espn_wp": {"home": e, "at": at} if e is not None else None,
            "result": {"home_pts": 100 + home_won, "away_pts": 100 + (not home_won)}}


def test_same_games_and_nothing_fetched_after_tip_off():
    games = [game(1, 0.8, 0.6, True), game(2, 0.3, 0.4, False), game(3, 0.5, None, True), game(4, 0.1, 0.99, True, at="2027-01-01T02:00:00+00:00")]
    got = W.compare(games)
    assert (got["n"], got["ours"], got["espn"], got["enough"]) == (2, round((0.04 + 0.09) / 2, 4), round((0.16 + 0.16) / 2, 4), False) and got["t"] > 0
    assert W.compare(games[:1]) is None
