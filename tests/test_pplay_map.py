from pipeline import pplay_map as M


def test_fit_is_monotone_and_calibrate_interpolates():
    rows = [(0.2, i < 70) for i in range(100)] + [(0.4, i < 60) for i in range(100)] + [(0.8, i < 90) for i in range(100)]
    x, y = M.fit(rows)
    assert y == sorted(y) and len(x) == 2  # 0.2 (70%) and 0.4 (60%) pooled into one knot
    assert M.calibrate(0.999, x, y) == 0.999  # certain players untouched
    assert x[0] <= 0.3 <= x[-1] and y[0] <= M.calibrate(0.5, x, y) <= y[-1]


def test_apply_only_top_nine_and_keeps_raw():
    side = [{"id": i, "min": 40 - i, "p_play": 0.5} for i in range(12)] + [{"id": 99, "min": 50, "p_play": 0.5, "out": True}]
    M.apply({"home": side, "away": []}, [0.5], [0.9])
    assert [p["p_play"] for p in side[:9]] == [0.9] * 9 and all(p["p_play_model"] == 0.5 for p in side[:9])
    assert all(p["p_play"] == 0.5 and "p_play_model" not in p for p in side[9:])


def test_rescale_budgets_with_calibrated_chance():
    # 10 players x 30 min x raw 0.8 = 240 (no scale in project_game); calibrated 0.8 -> 0.9 for the top 9 = 267 -> x 0.899
    side = [{"id": i, "min": 30.0, "pts": 10.0, "pra": 20.0, "p_play": 0.8} for i in range(10)]
    away = [{"id": 50 + i, "min": 24.0, "pts": 8.0, "pra": 15.0, "p_play": 1.0} for i in range(10)]
    pm = M.rescale({"home": side, "away": away}, [0.8], [0.9])
    f = 240 / (9 * 30 * 0.9 + 30 * 0.8)
    assert all(abs(p["min"] - round(30 * f, 1)) < 1e-9 and abs(p["pts"] - round(10 * f, 1)) < 1e-9 for p in side)
    assert all(p["min"] == 24.0 and "min_scale" not in p for p in away)  # certain players: nothing to recalibrate, 240 already
    M.apply(pm, [0.8], [0.9])
    assert 239 <= sum(p["min"] * p["p_play"] for p in side) <= 241  # the safety check's budget
    assert M.rescale({"home": [dict(p) for p in away]}, [], []) is not None  # no map yet: untouched
