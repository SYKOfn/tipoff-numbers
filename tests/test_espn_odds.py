from datetime import datetime, timedelta, timezone

from pipeline import espn_odds as E

REPLY = {"items": [
    {"provider": {"name": "DraftKings Live Odds"}, "homeTeamOdds": {"current": {"moneyLine": {"decimal": 9.0}}}},
    {"provider": {"name": "DraftKings"},
     "current": {"total": {"american": "218.5"}, "over": {"decimal": 1.89}, "under": {"decimal": 1.92}},
     "homeTeamOdds": {"current": {"pointSpread": {"american": "+9.5"}, "spread": {"decimal": 1.9}, "moneyLine": {"decimal": 4.22}}},
     "awayTeamOdds": {"current": {"pointSpread": {"american": "-9.5"}, "spread": {"decimal": 1.9}, "moneyLine": {"decimal": 1.24}}}}]}


def test_parse_skips_live_book_and_reads_home_spread_total_and_prices():
    o = E.parse(REPLY)
    assert o["provider"] == "DraftKings"
    assert (o["spread_home"], o["total"], o["ml_home"], o["ml_away"]) == (9.5, 218.5, 4.22, 1.24)
    assert E.parse({}) is None


def test_market_prefers_pinnacle_then_espn_book():
    dk = E.parse(REPLY)
    assert E.market({"draftkings": dk}) is dk
    assert E.market({"pinnacle": {"ml_home": 2.0}, "draftkings": dk}) == {"ml_home": 2.0}
    assert E.market(None) == {}
    old = {"ml_home": 2.0, "last_update": "2026-11-09T22:59:39Z"}  # left over from before a postponement
    assert E.market({"pinnacle": old, "draftkings": {**dk, "last_update": "2026-12-09T21:57:33+00:00"}})["provider"] == "DraftKings"


def test_collect_merges_into_snapshot_and_refetches_only_when_due(tmp_path, monkeypatch):
    monkeypatch.setattr(E, "STATE", tmp_path)
    monkeypatch.setattr(E, "DATA", tmp_path)
    monkeypatch.setattr(E, "PROPS_CSV", tmp_path / "espn_lines.csv")  # never the real file
    calls = []
    monkeypatch.setattr(E, "_get", lambda gid, path="odds": (calls.append(gid) or REPLY) if path == "odds" else {})
    now = datetime(2026, 12, 9, 12, tzinfo=timezone.utc)
    ups = [{"game_id": "1", "state": "pre", "date": (now + timedelta(hours=8)).isoformat()},
           {"game_id": "2", "state": "in", "date": now.isoformat()}]
    st = E.collect(ups, now)
    assert (st["fetched"], st["games"]) == (1, 1) and calls == ["1"]
    snap = E.read_json(tmp_path / "odds_latest.json")
    assert snap["1"]["books"]["draftkings"]["spread_home"] == 9.5
    E.collect(ups, now + timedelta(minutes=10))  # not due yet (every 30 min this far from tip-off)
    assert calls == ["1"]
    E.collect(ups, now + timedelta(minutes=31))
    assert calls == ["1", "1"]


def test_traded_player_moves_to_espn_roster_team():
    from model.players import PlayerTracker
    pt = PlayerTracker.__new__(PlayerTracker)
    pt.team_games = {"NO": 24, "PHX": 25}
    pt.p = {"7": {"team": "NO", "last_team_game": {"NO": 22}}, "8": {"team": "PHX", "last_team_game": {"PHX": 25}}}
    assert pt.apply_rosters({"7": {"team": "PHX"}, "8": {"team": "PHX"}}) == [("7", "NO", "PHX")]
    assert pt.p["7"]["team"] == "PHX" and pt.p["7"]["last_team_game"]["PHX"] == 23  # still 2 team games since he played


def test_props_main_line_is_the_balanced_pair_and_skips_one_sided_lines():
    ref = {"$ref": "http://x/athletes/42?lang=en"}
    it = lambda line, dec, t="Total Points": {"type": {"name": t}, "athlete": ref,
                                             "odds": {"total": {"value": str(line)}, "decimal": {"value": str(dec)}}}
    reply = {"items": [it(24.5, 1.87), it(24.5, 1.95), it(22.5, 1.4), it(22.5, 3.0), it(30, 4.5), it(5.5, 1.9, "Total Assists")]}
    assert E.props(reply, {"42": "A Player"}) == [("A Player", "pts", 24.5, 1.87, 1.95)]
