from pipeline import misses as MS


def _p(pts=20.0, mn=32.0, **k):
    return {"id": "1", "name": "A", "pts": pts, "min": mn, "p_play": 0.95, "out": False, **k}


def test_causes():
    assert MS._cause(_p(), None, 5)[0] == "scratch"
    assert MS._cause(_p(), {"min": 20, "pf": 6}, 5)[0] == "fouls"
    assert MS._cause(_p(), {"min": 20, "pf": 1}, 25)[0] == "blowout"
    assert MS._cause(_p(), {"min": 20, "pf": 1}, 5)[0] == "minutes"
    k, why = MS._cause(_p(), {"min": 31, "fgm": 3, "fga": 15}, 5)
    assert k == "shooting" and "3 of 15" in why


def test_build():
    sc = [{"game_id": "9", "home": "BOS", "away": "NY", "result": {"home_pts": 90, "away_pts": 110},
           "payload": {"day": "2026-12-11", "est": {"win_home": 0.7, "margin": 6.0},
                       "players": {"home": [_p(), _p(pts=5, id="2")], "away": []}}}]
    byg = {"9": {"BOS": [{"player_id": "1", "min": 33, "pts": 8, "fgm": 3, "fga": 14}]}}
    out = MS.build(sc, byg)
    n = out["nights"][0]
    assert n["games"][0]["wrong"] and n["games"][0]["miss"] == 26.0
    assert [p["id"] for p in n["players"]] == ["1"] and n["players"][0]["err"] == -12.0
    assert out["causes"] == {"shooting": 1}
