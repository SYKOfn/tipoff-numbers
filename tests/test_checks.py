import json

from pipeline import checks


def _site(tmp_path, tickets):
    site = tmp_path / "data"
    (site / "game").mkdir(parents=True)
    for name in ("schedule.json", "players.json", "teams.json", "accuracy.json", "standings.json", "meta.json"):
        (site / name).write_text("{}")
    (site / "replay.json").write_text("{}")
    (site / "parlay.json").write_text(json.dumps({"today": {"game_tickets": tickets}}))
    return site


def _ticket(**kw):
    t = {"name": "BOS at TOR", "game": "1", "p": 0.4, "n_legs": 2, "fair": 2.5, "min_odds": 2.63,
         "legs": [{"game": "1", "p": 0.8, "desc": "A over 4.5 rebounds"}, {"game": "1", "p": 0.75, "desc": "B over 9.5 points"}]}
    t.update(kw)
    return t


def test_good_game_ticket_passes(tmp_path, monkeypatch):
    monkeypatch.setattr(checks, "SITE", _site(tmp_path, [_ticket()]))
    r = checks.run(compare=False)
    assert r["ok"], r["fails"]


def test_bad_game_tickets_fail(tmp_path, monkeypatch):
    bad = [_ticket(p=1.2),
           _ticket(name="two games", legs=[{"game": "1", "p": 0.8}, {"game": "2", "p": 0.8}]),
           _ticket(name="cheap", min_odds=2.0),
           _ticket(name="short", n_legs=5)]
    monkeypatch.setattr(checks, "SITE", _site(tmp_path, bad))
    fails = " | ".join(checks.run(compare=False)["fails"])
    assert "chance 1.2" in fails and "another game" in fails and "below fair" in fails and "2 legs, says 5" in fails


def test_missing_or_broken_core_file_fails(tmp_path, monkeypatch):
    site = _site(tmp_path, [_ticket()])
    (site / "schedule.json").unlink()
    (site / "players.json").write_text("{not json")
    monkeypatch.setattr(checks, "SITE", site)
    fails = " | ".join(checks.run(compare=False)["fails"])
    assert "schedule.json: missing" in fails and "players.json: not valid JSON" in fails


def _game(**est):
    return {"id": "9", "home": "BOS", "away": "TOR", "players": {"home": [], "away": []}, "est": {"win_home": 0.6, "margin": 3.0, "total": 220.0, **est}}


def test_a_blended_chance_lies_between_ours_and_the_markets_and_our_margin_is_kept(tmp_path, monkeypatch):
    site = _site(tmp_path, [_ticket()])
    monkeypatch.setattr(checks, "SITE", site)
    put = lambda **e: (site / "game" / "9.json").write_text(json.dumps(_game(**e))) and " | ".join(checks.run(compare=False)["fails"])
    assert put(win_home_model=0.66, win_home_market=0.56, margin_market=3.5, margin_model=2.1) == ""
    assert put(win_home_model=0.66) == ""  # no market line yet
    assert "not between ours" in put(win_home_model=0.75, win_home_market=0.7)
    assert "our own margin" in put(margin_market=3.5)
