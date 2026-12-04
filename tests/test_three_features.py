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


def test_blend_market_uses_consensus_line_before_now(tmp_path, monkeypatch):
    import pipeline.vsmarket as V
    f = tmp_path / "lines.csv"
    f.write_text("fetched_at,game_id,day,player,stat,line,over,under,book,phase\n"
                 "2026-12-03T20:00:00+00:00,1,d,A B,pts,20.5,1.9,1.9,pinnacle,open\n"
                 "2026-12-03T23:00:00+00:00,1,d,A B,pts,24.5,1.9,1.9,pinnacle,close\n"
                 "2026-12-03T21:00:00+00:00,1,d,A B,reb,7.5,1.9,1.9,pinnacle,open\n"
                 "2026-12-03T21:00:00+00:00,1,d,A B,ast,9.5,1.9,1.9,pinnacle,open\n"
                 "2026-12-03T21:30:00+00:00,1,d,A B,pts,22.5,1.9,1.9,fanduel,open\n"
                 "2026-12-03T21:30:00+00:00,1,d,A B,pts,30.5,4.0,1.2,fanduel,open\n"
                 "2026-12-03T21:30:00+00:00,1,d,A B,pts,21.5,1.9,1.9,draftkings,open\n")
    monkeypatch.setattr(V, "LINES", f); V._PIN.clear()
    disp = {"pts": 2.0, "reb": 1.4, "ast": 1.3, "tpm": 1.2, "pra": 2.5}
    r = {"name": "A B", "out": False, "pts": 16.5, "reb": 5.5, "ast": 4.0, "tpm": 1.0, "pra": 26.0, "disp": disp,
         "lines": {}, "rng": {}}
    from datetime import datetime, timezone
    V.blend_market({"home": [r]}, "1", datetime(2026, 12, 3, 22, 0, tzinfo=timezone.utc))
    # points: median of each book's main line (20.5 Pinnacle, 22.5 FanDuel (not its 30.5 alt), 21.5 DraftKings); 24.5 not out yet
    assert r["pts"] == 20.2 and r["reb"] == 6.5 and r["ast"] == 6.8
    assert r["model"] == {"pts": 16.5, "reb": 5.5, "ast": 4.0, "pra": 26.0} and r["pra"] == 33.5  # raw PRA kept for scoring
    assert set(r["rng"]) == {"pts", "reb", "ast", "pra"}
