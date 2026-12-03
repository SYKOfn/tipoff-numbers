import json
from datetime import datetime, timezone

from pipeline import ours_at_lines as O


def test_logs_once_per_snapshot(tmp_path, monkeypatch):
    for k, v in (("OUT", "ours.csv"), ("SNAP", "snap.json"), ("DONE", "done.json")):
        monkeypatch.setattr(O, k, tmp_path / v)
    now = datetime(2026, 12, 3, 18, tzinfo=timezone.utc)
    players = {"home": [{"id": "1", "name": "A", "pts": 20.0, "reb": 5.0, "ast": 3.0, "tpm": 2.0, "pra": 28.0,
                         "disp": {"pts": 1.5}, "p_play": 1.0}], "away": [{"id": "2", "name": "B", "out": True}]}
    assert O.log("g1", players, now) == 0  # no snapshot yet
    O.SNAP.write_text(json.dumps({"g1": {"phase": "open", "at": "2026-12-03T17:50:00+00:00"}}))
    assert O.log("g1", players, now) == 5
    assert O.log("g1", players, now) == 0  # same snapshot: not again
    lines = O.OUT.read_text().splitlines()
    assert lines[0].startswith("line_at") and len(lines) == 6 and ",open,1,A,pts,20.0,1.5," in lines[1]
