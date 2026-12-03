"""Spread/total record against Pinnacle and the daily top-3 X post."""
from datetime import datetime, timedelta, timezone

import pipeline.xpost as X
from pipeline.vsmarket import games_vs_pinnacle
from tests.test_xpost import drafts, game, setup


def g(margin, total, spread_home, pin_total, hp, ap):
    return {"payload": {"est": {"margin": margin, "total": total}}, "result": {"home_pts": hp, "away_pts": ap},
            "books_last": {"pinnacle": {"spread_home": spread_home, "total": pin_total}}}


def test_games_vs_pinnacle_counts_closer_ties_and_skips_missing_lines():
    r = games_vs_pinnacle([
        g(5, 220, -3, 210, 110, 104),   # margin 6: ours 1 off vs 3 -> ours; total 214: 6 vs 4 -> theirs
        g(2, 230, -2, 226, 100, 100),   # margin 0: tie; total 200: 30 vs 26 -> theirs
        {"payload": {"est": {"margin": 1, "total": 200}}, "result": {"home_pts": 1, "away_pts": 0}, "books_last": None},
    ])
    assert r["margin"] == {"n": 2, "closer": 1, "tie": 1, "miss": 1.5, "miss_pin": 2.5}
    assert r["total"]["n"] == 2 and r["total"]["closer"] == 0


def test_top3_post_once_a_day_and_short(tmp_path, monkeypatch):
    now = datetime(2026, 12, 2, 16, 0, tzinfo=timezone.utc)  # 11:00 ET
    games = [game(i, now + timedelta(hours=8)) for i in range(10)]
    for _, p in games:
        for x in p["players"]["home"]:
            x["name"] = "Firstname Lastname" + x["name"]
            x["tpm"] = 2.5
    setup(tmp_path, monkeypatch, games)
    X.run(now)
    X.run(now)
    t = [x for x in drafts(tmp_path) if "Who leads tonight" in x]
    assert len(t) == 1 and len(t[0]) <= 270 and "Threes:" in t[0]


def test_top3_chances_sum_to_one_and_respect_p_play():
    from pipeline import top3
    pl = [{"id": str(i), "name": f"A B{i}", "pts": 20.0, "reb": 5, "ast": 5, "tpm": 2, "p_play": pp,
           "disp": {"pts": 2.0}} for i, pp in enumerate((1.0, 1.0, 0.3))]
    r = top3.tonight([{"players": {"home": pl}, "home": {"abbr": "H"}}], n=20000)
    p = {x["id"]: x["p"] for x in r["pts"]}
    assert abs(sum(p.values()) - 1) < 0.01            # someone always leads
    assert p["2"] < 0.2 < p["0"]                       # same projection, 30% to play -> far less likely to lead
    assert [x["id"] for x in r["pts"]][:2] in (["0", "1"], ["1", "0"])
