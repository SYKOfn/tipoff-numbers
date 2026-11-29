import json

import pandas as pd

from pipeline import depth


def frame():
    rows = []
    for i in range(6):
        gid = str(i)
        for nm, pid, pos, pts, opp in (("Star", 1, "G", 30, "DEN"), ("Mate", 2, "F", 10 + i, "DEN"), ("Big", 3, "C", 8, "DEN")):
            if nm == "Star" and i >= 3:
                continue
            rows.append({"game_id": gid, "player_id": pid, "name": nm, "pos": pos, "team": "LAL", "opp": opp,
                         "pts": pts, "reb": 5, "ast": 2, "season": 2027, "stype": 2, "day": f"2026-11-0{i + 1}"})
    return pd.DataFrame(rows)


def test_ctx():
    idx = depth.ctx_index(frame(), 2027)
    c = depth.player_ctx(idx, 2, "DEN")
    assert c["l5"] == [11, 12, 13, 14, 15] and c["szn"] == 12.5 and c["vs"] == [12.5, 6]
    assert depth.player_ctx(idx, 2, "BOS")["vs"] is None


def test_def_vs_pos():
    d = depth.def_vs_pos(frame(), 2027)["DEN"]
    assert d["C"]["pts"] == 8.0 and d["G"]["pts"] == 15.0 and d["G"]["rank"] == 1


def test_without():
    w = depth.without(frame(), 2027, "LAL", [{"name": "Star", "share": 0.3}])
    assert w == [{"out": "Star", "mates": [{"name": "Mate", "pts": 14.0, "n": 3}, {"name": "Big", "pts": 8.0, "n": 3}]}]
    assert depth.without(frame(), 2027, "LAL", [{"name": "Mate", "share": 0.1}]) == []


def test_accuracy(tmp_path):
    for i in range(6):
        p = {"id": "2", "pts": 12.0, "out": False, "rng": {"pts": [8, 14]}}
        (tmp_path / f"{i}.json").write_text(json.dumps({"game_id": str(i), "frozen": True, "payload": {"players": {"home": [p], "away": []}}}))
    a = depth.accuracy(frame(), str(tmp_path / "*.json"))["2"]
    assert a["n"] == 6 and a["rng_hit"] == 0.83 and a["pts_mae"] == 1.5


def test_rotation():
    rows = [{"game_id": "9", "team": "LAL", "player_id": i, "name": f"P{i}", "min": 30 - i, "season": 2027, "day": "2026-11-01"} for i in (1, 2)]
    st = pd.DataFrame([{"game_id": 9, "period": 1, "start": 0.0, "dur": 90.0, "home_ids": "1;5", "away_ids": "7;8"},
                       {"game_id": 9, "period": 1, "start": 90.0, "dur": 30.0, "home_ids": "2;5", "away_ids": "7;8"}])
    r = depth.rotation(st, pd.DataFrame(rows), 2027)["LAL"]
    assert r["games"] == 1 and [p["id"] for p in r["players"]] == [1, 2]
    assert r["grid"][0][:3] == [1.0, 0.5, 0.0] and r["grid"][1][:3] == [0.0, 0.5, 0.5] and len(r["grid"][0]) == 48
