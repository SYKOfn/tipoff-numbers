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
    calls = []
    monkeypatch.setattr(E, "_get", lambda gid: calls.append(gid) or REPLY)
    now = datetime(2026, 12, 9, 12, tzinfo=timezone.utc)
    ups = [{"game_id": "1", "state": "pre", "date": (now + timedelta(hours=8)).isoformat()},
           {"game_id": "2", "state": "in", "date": now.isoformat()}]
    st = E.collect(ups, now)
    assert st == {"fetched": 1, "games": 1} and calls == ["1"]
    snap = E.read_json(tmp_path / "odds_latest.json")
    assert snap["1"]["books"]["draftkings"]["spread_home"] == 9.5
    E.collect(ups, now + timedelta(minutes=10))  # not due yet (every 30 min this far from tip-off)
    assert calls == ["1"]
    E.collect(ups, now + timedelta(minutes=31))
    assert calls == ["1", "1"]
