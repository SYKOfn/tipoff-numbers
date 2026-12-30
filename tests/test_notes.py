"""Player notes given by name or id are matched before the one walk through the seasons."""
import pandas as pd

from model.player_engine import notes_by_id

G = pd.DataFrame([{"game_id": 1, "day": "2020-01-01"}, {"game_id": 2, "day": "2026-01-01"}, {"game_id": 3, "day": "2026-02-01"}])
P = pd.DataFrame([{"game_id": "3", "player_id": "20", "name": "Jay Will"}, {"game_id": "1", "player_id": "10", "name": "Jay Will"},
                  {"game_id": "2", "player_id": "30", "name": "Old Name"}, {"game_id": "3", "player_id": "30", "name": "New Name"}])


def test_names_and_ids_become_ids():
    got = notes_by_id({"jay will": 1, "New Name": 2, "10": 3, "Nobody": 4, "Old Name": 5}, P, G)
    assert got == {"20": 1, "30": 2, "10": 3}  # two of one name: the one who came last; a changed name: the current one


def test_nothing_to_match():
    assert notes_by_id({}, P, G) == {} and notes_by_id({"x": 1}, P.iloc[:0], G) == {}
