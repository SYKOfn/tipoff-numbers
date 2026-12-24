from datetime import datetime, timezone

import pandas as pd

from pipeline import espn, fives

A, B = [str(i) for i in range(5)], [str(i) for i in range(5, 10)]
NOW = datetime(2026, 12, 26, 0, 40, tzinfo=timezone.utc)


def box(gid, starters):
    return pd.DataFrame([{"game_id": gid, "player_id": p, "starter": 1} for p in starters] + [{"game_id": gid, "player_id": "99", "starter": 0}])


def log(n, right):
    return {f"g{i}": {"seen": f"2026-12-2{i % 5}", "fives": {"BOS": A, "NY": B}, "right": right} for i in range(n)}


def test_lists_are_trusted_only_after_ten_games_at_95_percent():
    assert not fives.trusted({})
    assert not fives.trusted(log(9, 10))
    assert fives.trusted(log(10, 10))
    assert not fives.trusted(log(12, 9))


def test_a_saved_list_is_checked_against_the_real_starters():
    l = {"1": {"fives": {"BOS": A, "NY": B}}, "2": {"fives": {"BOS": A, "NY": B}}}
    fives.settle(l, box("1", A + B[:4] + ["77"]))
    assert l["1"]["right"] == 9 and "right" not in l["2"]


def test_starters_reach_the_game_only_when_trusted(monkeypatch, tmp_path):
    monkeypatch.setattr(fives, "FILE", tmp_path / "fives.json")
    monkeypatch.setattr(espn, "starting_fives", lambda gid, teams: {"BOS": A, "NY": B})
    g = {"game_id": "7", "home": "BOS", "away": "NY"}
    fives.attach([(g, 0.3)], box("0", A), NOW)
    assert "starters" not in g and fives.read_json(fives.FILE)["7"]["min_to_tip"] == 18
    fives.write_json(fives.FILE, log(10, 10))
    fives.attach([(g, 0.3)], box("0", A), NOW)
    assert g["starters"]["NY"] == B


def test_espn_list_needs_five_starters_on_both_sides(monkeypatch):
    def roster(n):
        return {"entries": [{"playerId": i, "starter": i <= n} for i in range(1, 13)]}
    monkeypatch.setattr(espn, "fetch", lambda url, **k: roster(5))
    assert espn.starting_fives("1", ("BOS", "NY"))["BOS"] == ["1", "2", "3", "4", "5"]
    monkeypatch.setattr(espn, "fetch", lambda url, **k: roster(4 if "/18/" in url else 5))
    assert espn.starting_fives("1", ("BOS", "NY")) is None
    monkeypatch.setattr(espn, "fetch", lambda url, **k: None)
    assert espn.starting_fives("1", ("BOS", "NY")) is None
