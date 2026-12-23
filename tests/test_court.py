"""The shot court: positions from ESPN, the ten areas, the packed shots and the drawing that reads them back."""
import json
import re
from pathlib import Path

import pandas as pd

from pipeline import events, profile, store

ROOT = Path(__file__).resolve().parent.parent


def test_every_shot_gets_a_position_that_agrees_with_its_distance():
    d = json.load(open(ROOT / "tests/fixtures/summary_finished.json"))
    fg = [e for e in events.build(d, "g") if e["kind"] == "fg"]
    assert len(fg) > 150 and all(isinstance(e["x"], int) and isinstance(e["y"], int) for e in fg)
    near = [abs(((e["x"] - 25) ** 2 + e["y"] ** 2) ** 0.5 - e["dist"]) <= 2.5 for e in fg if e["dist"] and e["dist"] > 5 and e["x"] >= 0]
    assert len(near) > 80 and sum(near) / len(near) > 0.95
    assert events._spot({"x": -214748340, "y": -214748365}) == (-99, -99) and events._spot(None) == (-99, -99)


def test_areas_split_the_court_and_left_stays_left():
    z = profile.court_zone
    assert [z(25, 1, 2), z(25, 10, 2), z(12, 8, 2), z(25, 18, 2), z(40, 8, 2)] == ["rim", "pt", "mL", "mC", "mR"]
    assert [z(2, 3, 3), z(7, 19, 3), z(25, 26, 3), z(43, 19, 3), z(48, 3, 3)] == ["cL", "wL", "tC", "wR", "cR"]
    assert set(profile.COURT) == {"rim", "pt", "mL", "mC", "mR", "cL", "wL", "tC", "wR", "cR"}


def test_packed_shots_survive_the_trip():
    ch = profile._CH
    for x, y, m in [(0, -5, 0), (50, 34, 1), (25, 0, 1), (12, 24, 0), (48, 3, 1)]:
        a, b = profile.pack(x, y, m)
        n = ch.index(a) * 64 + ch.index(b)
        assert (n // 2 // 40, n // 2 % 40 - 5, n % 2) == (x, y, m)
    js = (ROOT / "site/js/court.js").read_text()
    assert f'"{ch}"' in js  # the page reads with the same alphabet
    assert re.findall(r'"(\w+)"', re.search(r"const ORDER = \[(.*?)\]", js).group(1)) == list(profile.COURT)


def _shots(xs):
    return pd.DataFrame([{"game_id": "1", "t": i, "side": "home", "kind": "fg", "pid": "7", "made": m, "val": v, "dist": 5, "x": x, "y": y}
                         for i, (x, y, v, m) in enumerate(xs)])


def test_court_counts_and_waits_for_positions(monkeypatch):
    games = pd.DataFrame([{"game_id": "1", "season": 2027, "stype": 2, "home": "BOS", "away": "NYK"}])
    ev = _shots([(2, 3, 3, 1), (25, 1, 2, 1), (25, 60, 3, 0), (25, 2, 2, 0)])
    monkeypatch.setattr(profile, "load_events", lambda seasons=None: ev)
    p, t, lg = profile.court(games, 2027)
    assert p["7"]["z"] == {"rim": [2, 1], "cL": [1, 1]} and len(p["7"]["s"]) == 6  # the heave is left out
    assert p["7"]["s"] == profile.pack(25, 1, 1) + profile.pack(25, 2, 0) + profile.pack(2, 3, 1)  # area by area, in COURT order
    assert t["NYK"]["rim"] == [50.0, 1] and lg["cL"] == 100.0
    ev.loc[1:2, "x"] = None  # half the shots still without a position: the page keeps the plain table
    assert profile.court(games, 2027) == ({}, {}, {})
    monkeypatch.setattr(profile, "load_events", lambda seasons=None: ev.drop(columns=["x", "y"]))
    assert profile.court(games, 2027) == ({}, {}, {})


def test_events_file_keeps_positions(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "HIST", tmp_path)
    store.save_events(_shots([(25, 1, 2, 1), (2, 3, 3, 0)]).assign(ast=None, shot="x"), 2027)
    back = store.load_events(seasons=[2027])
    assert list(back.columns) == store.EVENT_COLS and list(back["x"]) == [25, 2]
