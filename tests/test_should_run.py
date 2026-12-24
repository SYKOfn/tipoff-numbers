from datetime import datetime, timezone

from pipeline.should_run import decide

UPS = [{"date": "2026-12-26T00:30Z", "home": "BOS", "away": "LAL"}]


def at(h, m):
    return datetime(2026, 12, 26 if h < 12 else 25, h, m, tzinfo=timezone.utc)


def last(t):
    return f"{int(t.timestamp())} Data update x"


def test_the_last_slot_before_tip_runs_even_right_after_an_update():
    assert decide(at(0, 15), UPS, last=last(at(0, 12)))[0]      # 15 minutes to tip: starters are listed about now
    assert not decide(at(0, 15), UPS, last=last(at(0, 15)))[0]  # but not twice in the same minute
    assert not decide(at(23, 30), UPS, last=last(at(23, 25)))[0]  # an hour out the 10-minute rule still holds
    assert not decide(at(0, 45), UPS, last=last(at(0, 40)))[0]  # nor once the game is on


def test_a_story_as_the_newest_commit_does_not_hide_how_old_the_data_is(monkeypatch):
    from pipeline import should_run
    news = f"{int(at(18, 0).timestamp())} News: a story"
    old = {"updated": "2026-12-25T05:31:00+00:00"}
    monkeypatch.setattr(should_run, "read_json", lambda p, d=None: old if str(p).endswith("meta.json") else d)
    assert decide(at(18, 1), [], last=news)[0]
    old["updated"] = "2026-12-25T17:30:00+00:00"
    assert not decide(at(18, 1), [], last=news)[0]
