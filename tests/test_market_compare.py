"""The comparison with the bookmakers keeps running when a feed ends (it stood still from 2026-12-12 to 12-30, and win chances ran
without the line): the free line stands in for Pinnacle's everywhere, and a comparison that stops is reported."""
import json

import pandas as pd

import pipeline.books_board as B
import pipeline.run as R
import pipeline.vsmarket as V
from pipeline import espn_odds, health

FREE = {"provider": "x", "ml_home": 1.5, "ml_away": 2.8, "spread_home": -5.5, "total": 221.5}


def test_the_free_line_stands_in_and_pinnacle_wins_where_we_have_it():
    assert espn_odds.line(None, FREE)["ml_home"] == 1.5 and espn_odds.line(None, None) == {}
    both = espn_odds.line({"pinnacle": {"ml_home": 1.6, "ml_away": 2.4, "spread_home": None}}, FREE)
    assert (both["ml_home"], both["ml_away"], both["spread_home"], both["total"]) == (1.6, 2.4, -5.5, 221.5)


def test_a_stored_game_knows_the_market_chance():
    p = R._market_home({"payload": {"est": {"win_home_market": None}}, "odds_last": FREE})
    assert abs(p - (1 / 1.5) / (1 / 1.5 + 1 / 2.8)) < 1e-9
    assert R._market_home({"payload": {"est": {"win_home_market": 0.4}}, "odds_last": FREE}) == 0.4
    assert R._market_home({"payload": {"est": {}}, "odds_last": None}) is None


def test_the_margin_is_scored_against_the_free_spread_too():
    r = V.games_vs_pinnacle([{"payload": {"est": {"margin": 4, "total": 220}}, "result": {"home_pts": 110, "away_pts": 104}, "books_last": None, "odds_last": FREE}])
    assert r["margin"] == {"n": 1, "closer": 0, "tie": 0, "miss": 2.0, "miss_pin": 0.5}


def files(tmp_path, monkeypatch):
    head = "fetched_at,game_id,day,player,stat,line,over,under,book,phase\n"
    (tmp_path / "lines.csv").write_text(head + "2026-12-10T23:00:00+00:00,1,2026-12-10,A B,pts,20.5,2.0,1.8,pinnacle,close\n")
    free = "fetched_at,game_id,player,stat,line,book,over,under\n"
    (tmp_path / "espn.csv").write_text(free + "2026-12-10T22:00:00+00:00,1,A B,pts,22.5,b,,\n"      # Pinnacle's stands for this one
                                       "2026-12-28T20:00:00+00:00,2,A B,pts,18.5,b,,\n2026-12-28T22:00:00+00:00,2,A B,pts,19.5,b,1.9,1.9\n"
                                       "2026-12-29T01:00:00+00:00,2,A B,pts,30.5,b,1.9,1.9\n")       # after tip-off: never used
    pred = tmp_path / "pred" / "2027"
    pred.mkdir(parents=True)
    for g, day, tip in (("1", "2026-12-10", "2026-12-11T00:00Z"), ("2", "2026-12-28", "2026-12-29T00:00Z")):
        row = {"id": 7, "name": "A B", "out": False, "pts": 21.0, "disp": {"pts": 2.0}}
        (pred / f"{g}.json").write_text(json.dumps({"game_id": g, "tip": tip, "frozen": True, "payload": {"day": day, "players": {"home": [row], "away": []}}}))
    for m in (V, B):
        monkeypatch.setattr(m, "LINES", tmp_path / "lines.csv")
        monkeypatch.setattr(m, "ESPN_LINES", tmp_path / "espn.csv")
        monkeypatch.setattr(m, "PRED", tmp_path / "pred")
    return pd.DataFrame([{"season": 2027, "game_id": g, "player_id": "7", "min": 30.0, "pts": v, "reb": 1, "ast": 1, "tpm": 1} for g, v in (("1", 25), ("2", 12))])


def test_player_lines_from_both_feeds_are_scored(tmp_path, monkeypatch):
    s = V.summary(files(tmp_path, monkeypatch), 2027)
    assert (s["n"], s["games"], s["since"], s["to"]) == (2, 2, "2026-12-10", "2026-12-28")
    p = s["by_stat"]["pts"]  # 21 against 20.5 (25 came: right) and against 19.5 (12 came: wrong)
    assert (p["lean"], p["lean_wins"], p["priced"], p["priced_wins"]) == (2, 1, 2, 1)
    assert abs(p["need"] - (1 / 2.0 + 1 / 1.9) / 2) < 1e-3


def test_the_chances_table_goes_on_with_the_free_prices(tmp_path, monkeypatch):
    b = {r["book"]: r for r in B.board(files(tmp_path, monkeypatch), 2027, min_n=1)}
    assert b["pinnacle"]["to"] == "2026-12-11" and b["draftkings"]["to"] == "2026-12-29" and b["draftkings"]["n"] == 1


def test_a_comparison_that_stops_is_reported(monkeypatch):
    monkeypatch.setattr(health, "_now", {})
    R._watch_market([{"win_home_market": 0.5}, {}, {}], {"to": "2026-12-26"}, "2026-12-29")
    assert health._now == {}
    R._watch_market([{}, {}, {"win_home_market": None}], {"to": "2026-12-12"}, "2026-12-29")
    assert set(health._now) == {"market line in win chances", "comparison with the bookmakers"}
