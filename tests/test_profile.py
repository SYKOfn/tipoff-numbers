"""Player-page extras (pipeline/profile.py): games played, position rank, next opponent's rest and last results."""
import pandas as pd

import pipeline.profile as PR


def test_attach_rest_last5_rank(monkeypatch):
    monkeypatch.setattr(PR, "zones", lambda games, cur: ({}, {}, {}))
    games = pd.DataFrame([
        {"game_id": "1", "day": "2026-11-28", "date": "2026-11-29T00:00Z", "season": 2027, "home": "AAA", "away": "BBB", "home_pts": 100, "away_pts": 90},
        {"game_id": "2", "day": "2026-11-30", "date": "2026-12-01T00:00Z", "season": 2027, "home": "CCC", "away": "BBB", "home_pts": 95, "away_pts": 99},
    ])
    ep = pd.DataFrame([{"season": 2027, "stype": 2, "min": 30, "player_id": pid, "team": "AAA", "game_id": "1",
                        "pts": pts, "reb": 5, "ast": 3, "tpm": 1} for pid, pts in (("p1", 20), ("p2", 25))])
    pages = {"p1": {"name": "One", "pos": "G", "team": "AAA", "next": {"opp": "BBB", "tip": "2026-12-04T00:30Z", "home": True}},
             "p2": {"name": "Two", "pos": "G", "team": "AAA", "next": None}}
    PR.attach(pages, ep, {"BBB": {"G": {"pts": 40, "rank": 3}}}, games, 2027, {"p1": pages["p1"]["next"]})
    p = pages["p1"]
    assert p["gp"] == [1, 1] and p["pos_rank"]["pts"] == [2, 2]
    assert p["opp"]["rest"] == 2 and p["opp"]["g8"] == 2            # last game 30 Nov, plays 3 Dec (US date)
    assert p["opp"]["last5"][-1] == ["2026-11-30", "CCC", False, 99, 95]
    assert p["opp"]["dvp"]["rank"] == 3 and pages["p2"]["opp"] is None
