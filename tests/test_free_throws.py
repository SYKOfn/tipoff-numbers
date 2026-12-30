"""Free throws in the stored play-by-play events add up to the box score.

Both free throws of a trip share the clock, the shooter and usually the result. The events file once kept one row per
(game, clock, kind, player, made, value), so the second make of a trip was dropped on save: a third of all free throws
were missing from 2023-24 to 2026-27 while field goals stayed right. The parser was never wrong; the save was.
"""
import json
from pathlib import Path

import pandas as pd
import pytest

from pipeline import events, store

FX = Path(__file__).parent / "fixtures" / "summary_finished.json"
pytestmark = pytest.mark.skipif(not FX.exists(), reason="no captured fixtures")
OLD_KEY = ["game_id", "t", "kind", "pid", "made", "val"]  # what the save de-duplicated on before rep


def _game():
    """(events of the fixture game, {player id: (free throws made, attempted)} from its box score)."""
    d = json.loads(FX.read_text())
    box = {}
    for t in d["boxscore"]["players"]:
        lab = t["statistics"][0]["labels"]
        for a in t["statistics"][0]["athletes"]:
            ft = dict(zip(lab, a.get("stats") or [])).get("FT")
            if ft and int(ft.split("-")[1]):
                box[a["athlete"]["id"]] = tuple(int(x) for x in ft.split("-"))
    return events.build(d, "g"), box


def _free_throws(ev):
    ft = ev[ev["kind"] == "ft"]
    return {pid: (int(m.sum()), len(m)) for pid, m in ft.groupby("pid")["made"]}


def test_stored_free_throws_match_the_box_score(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "HIST", tmp_path)
    rows, box = _game()
    assert (sum(m for m, _ in box.values()), sum(a for _, a in box.values())) == (40, 48)  # the fixture's box score
    store.save_events(pd.DataFrame(rows), 2027)
    back = store.load_events(seasons=[2027])
    assert _free_throws(back) == box  # every shooter, makes and attempts
    assert len(back) == len(rows) and list(back.columns) == store.EVENT_COLS
    assert (back.loc[back["kind"] == "ft", "rep"] > 0).sum() == 17  # the rows the old save lost (48 -> 31)


def test_a_game_fetched_twice_is_stored_once(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "HIST", tmp_path)
    rows, box = _game()
    store.save_events(pd.DataFrame(rows + rows), 2027)  # twice in one run
    once = store.load_events(seasons=[2027])
    assert len(once) == len(rows)
    store.save_events(store.add_events(once, rows), 2027)  # and again on a later run
    assert len(store.load_events(seasons=[2027])) == len(rows)


def test_games_stored_the_old_way_are_fetched_again(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "HIST", tmp_path)
    rows, box = _game()
    old = pd.DataFrame(rows).drop(columns=["rep"]).drop_duplicates(OLD_KEY, keep="last")
    none = pd.DataFrame([{"game_id": "nothing", "t": -1, "side": "", "kind": "none", "pid": ""}])  # ESPN has no plays
    store.save_events(pd.concat([old, old.assign(game_id="h"), none], ignore_index=True), 2027)
    kept = store.load_events(seasons=[2027])
    assert len(kept) == 2 * len(old) + 1  # rows without rep are left as they were
    assert sum(m for m, _ in _free_throws(kept[kept["game_id"] == "g"]).values()) < 40
    assert store.stale_event_games(kept) == {"g", "h"}
    store.save_events(store.add_events(kept, rows), 2027)  # g fetched again: its old rows go, the others stay
    back = store.load_events(seasons=[2027])
    assert _free_throws(back[back["game_id"] == "g"]) == box
    assert store.stale_event_games(back) == {"h"} and len(back) == len(rows) + len(old) + 1
    # a stale game ESPN no longer has plays for is marked and not asked again; its old rows stay
    gone = store.add_events(back, [{"game_id": "h", "t": -1, "side": "", "kind": "none", "pid": ""}])
    assert store.stale_event_games(gone) == set() and (gone["game_id"] == "h").sum() == len(old) + 1
