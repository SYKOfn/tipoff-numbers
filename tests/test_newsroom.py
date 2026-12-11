"""Newsroom: only approved stories reach the site; the reporter reads our own data."""
import json

from pipeline import newsroom


def test_publish_copies_only_approved(tmp_path, monkeypatch):
    monkeypatch.setattr(newsroom, "APPROVED", tmp_path / "approved.json")
    (tmp_path / "drafts.json").write_text(json.dumps([{"id": "d", "date": "2026-12-11"}]))
    assert newsroom.publish(tmp_path) == 0
    assert json.loads((tmp_path / "news.json").read_text()) == {"articles": []}
    (tmp_path / "approved.json").write_text(json.dumps([{"id": "a", "date": "2026-12-10"}, {"id": "b", "date": "2026-12-11"}]))
    assert newsroom.publish(tmp_path) == 2
    assert [a["id"] for a in json.loads((tmp_path / "news.json").read_text())["articles"]] == ["b", "a"]


def test_facts_from_site_data(tmp_path):
    (tmp_path / "game").mkdir()
    (tmp_path / "schedule.json").write_text(json.dumps({"results": [
        {"id": "1", "day": "2026-12-10", "home": "SAC", "away": "MIN", "home_pts": 109, "away_pts": 106, "win_home": 0.23, "hit": False}],
        "upcoming": []}))
    f = newsroom.facts(tmp_path, recaps=False)
    assert f["night"]["games"] == 1 and f["night"]["called"] == 0
    assert f["night"]["upsets"][0]["our_fav"] == "MIN" and f["night"]["upsets"][0]["our_chance"] == 0.77


def test_release_moves_only_checked_drafts(tmp_path, monkeypatch):
    monkeypatch.setattr(newsroom, "APPROVED", tmp_path / "approved.json")
    body = ["word " * 120] * 5
    good = {"id": "g", "date": "2026-12-11", "kind": "player", "team": "SA", "title": "t", "dek": "d", "body": body}
    short = {**good, "id": "s", "body": ["too short"]}
    quote = {**good, "id": "q", "body": body + ['He said "this is a made up quote from nobody at all".']}
    (tmp_path / "drafts.json").write_text(json.dumps([good, short, quote]))
    done, bad = newsroom.release(tmp_path)
    assert done == ["g"] and set(bad) == {"s", "q"}
    assert [a["id"] for a in json.loads((tmp_path / "news.json").read_text())["articles"]] == ["g"]
    assert {a["id"] for a in json.loads((tmp_path / "drafts.json").read_text())} == {"s", "q"}
