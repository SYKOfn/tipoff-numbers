from pipeline.lite import lite_game


def test_lite_keeps_only_what_home_reads():
    out = {"home": {"abbr": "MIA", "missing": 0.1, "missing_list": [{"name": "A"}, {"name": "B"}], "record": "1-0"},
           "away": {"abbr": "WSH", "missing": 0.0},
           "players": {"home": [{"id": "1", "name": "X", "pts": 20.1, "reb": 5, "ast": 3, "rng": {"pts": [12, 29], "tpm": [0, 3]}, "lines": {}},
                                {"id": "2", "name": "Bench", "pts": 2.0}],
                       "away": []}}
    o = lite_game(out)
    assert o["home"] == {"abbr": "MIA", "missing": 0.1, "missing_list": [{"name": "A"}]}
    assert o["players"]["home"] == [{"id": "1", "name": "X", "pts": 20.1, "reb": 5, "ast": 3, "rng": {"pts": [12, 29]}}]
    assert o["players"]["away"] == []
