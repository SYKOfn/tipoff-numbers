"""Newsroom: only approved stories reach the site; the reporter reads our own data."""
import json
from pathlib import Path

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
    body = ["Doncic's night. " + "word " * 70] * 5
    good = {"id": "g", "date": "2026-12-11", "kind": "player", "team": "SA", "title": "t", "dek": "d", "body": body}
    short = {**good, "id": "s", "body": ["too short"]}
    quote = {**good, "id": "q", "body": body + ['He said "this is a made up quote from nobody at all".']}
    (tmp_path / "drafts.json").write_text(json.dumps([good, short, quote]))
    done, bad = newsroom.release(tmp_path)
    assert done == ["g"] and set(bad) == {"s", "q"}
    assert [a["id"] for a in json.loads((tmp_path / "news.json").read_text())["articles"]] == ["g"]
    assert {a["id"] for a in json.loads((tmp_path / "drafts.json").read_text())} == {"s", "q"}


def test_news_pages_are_full_and_indexable(tmp_path, monkeypatch):
    from pipeline import seo
    monkeypatch.setattr(seo, "SITE", tmp_path)
    monkeypatch.setattr(seo, "WEB", tmp_path / "web")
    art = {"id": "2026-12-11-x", "date": "2026-12-11", "kind": "player", "team": "SA", "title": "A <b> title",
           "dek": "Dek", "body": ["First para.", "Second para."], "stat": {"n": "33", "of": "points", "vs": "17.8"},
           "source": {"name": "ESPN", "link": "https://www.espn.com/x"}}
    (tmp_path / "news.json").write_text(json.dumps({"articles": [art]}))
    keep = set()
    assert seo.news_pages(keep, {"SA": {"color": "#c4ced4"}}) == [seo.BASE + "s/n/2026-12-11-x.html"]
    page = (tmp_path / "web" / "s" / "n" / "2026-12-11-x.html").read_text()
    assert "http-equiv=\"refresh\"" not in page and "<p>Second para.</p>" in page and "A &lt;b&gt; title" in page
    assert '"@type": "NewsArticle"' in page and "AI-assisted" in page and "https://www.espn.com/x" in page
    assert (tmp_path / "web" / "s" / "n" / "2026-12-11-x.png").stat().st_size > 10000


def test_game_and_player_pages_are_real_pages():
    from pipeline import seo
    page = seo._page("T", "D", "player/1", "s/p/1.html", seo.player_body(
        {"gp": 9, "ppg": 20.0, "bl": {"pts": [19.5, 0.55, 6, 10, 21.0]}},
        {"log": [{"day": "2026-12-01", "opp": "BOS", "home": True, "min": 30, "pts": 22, "reb": 5, "ast": 4, "proj": {"pts": 20.1}}]},
        lambda a: a))
    assert 'http-equiv="refresh"' not in page and "<table>" in page and "6/10" in page and "vs BOS" in page


def test_news_sitemap_keeps_two_days_and_rss_is_valid():
    import xml.dom.minidom
    from datetime import datetime, timezone
    from pipeline import seo
    arts = [{"id": "new", "date": "2026-12-11", "at": "2026-12-11T08:01:00+00:00", "title": "A & B", "dek": "d"},
            {"id": "old", "date": "2026-12-01", "title": "Old", "dek": "d"}]
    sm = seo.news_sitemap(arts, datetime(2026, 12, 12, tzinfo=timezone.utc))
    xml.dom.minidom.parseString(sm)
    assert "s/n/new.html" in sm and "s/n/old.html" not in sm and "2026-12-11T08:01:00+00:00" in sm
    feed = seo.rss(arts)
    xml.dom.minidom.parseString(feed)
    assert feed.count("<item>") == 2 and "A &amp; B" in feed


def test_chances_never_read_as_certain():
    from pipeline.seo import _pc
    assert [_pc(1.0), _pc(0.997), _pc(0.5), _pc(0.003), _pc(0.0), _pc(None)] == [">99%", ">99%", "50%", "<1%", "<1%", "–"]


def test_desk_short_kinds():
    from pipeline import newsroom as N
    a = {"id": "x", "date": "2026-12-12", "kind": "recap", "team": "BOS", "title": "t", "dek": "d", "body": ["it's " + "w " * 180]}
    assert N.check(a) == ""
    assert N.check({**a, "kind": "player"}).startswith("too short")
    assert N.check({**a, "kind": "news"}) == "trade story without a linked report"


def test_robot_check():
    from pipeline.newsroom import robot
    ok = {"kind": "preview", "body": ["Jokic hasn't lost at home since November. " + "word " * 240]}
    assert robot(ok) == ""
    assert "stock phrase" in robot({**ok, "body": ok["body"] + ["Start with the season."]})
    assert "contractions" in robot({**ok, "body": ["Jokic has not lost. " + "word " * 240]})
    assert "opens with the model" in robot({**ok, "body": ["Our model has Denver at 56%. It's close. " + "word " * 240]})
    assert "too long" in robot({**ok, "body": ok["body"] * 2})
    assert "same opening" in robot(ok, recent=["jokic hasn't lost at home since november."])


def test_accounts_scoring():
    from datetime import datetime, timezone
    from pipeline import accounts as A
    g = {"win_home": 0.6, "lines": {"1|pts|20.5": {"our_over": 0.7}}}
    f = {"home_pts": 100, "away_pts": 110, "players": {"1": {"pts": 18}}}
    assert A.score("win", "away", g, f) == (True, False)
    assert A.score("1|pts|20.5", "under", g, f) == (True, False)
    assert A.score("2|pts|20.5", "over", g, f) == (None, None)  # didn't play
    now = datetime(2026, 12, 19, tzinfo=timezone.utc)
    calls = [{"user_id": "u", "hit": i % 2 == 0, "model_hit": True, "made_at": "2026-12-10T00:00:00+00:00"} for i in range(20)]
    lb = A.leaders(calls, {"u": "ann"}, now)
    assert lb["month"][0] == {"handle": "ann", "calls": 20, "hits": 10, "rate": 0.5, "model_hits": 20}
    assert A.leaders(calls, {"u": "fanduel_ann"}, now)["month"] == []


def test_a_story_without_a_picture_gets_the_player_in_its_title_or_the_nights_calls():
    names = {"1": "Rudy Gobert", "2": "Nikola Jokic", "3": "Gary Trent Jr."}
    a = {"kind": "recap", "date": "2026-12-29", "title": "Rudy Gobert took 20 rebounds in Denver", "players": ["2", "1"]}
    assert newsroom.picture(a, names, [])["player"] == "1"
    assert newsroom.picture({**a, "title": "Trent made seven threes", "players": ["1", "3"]}, names, [])["player"] == "3"
    assert newsroom.picture({**a, "player": "9"}, names, [])["player"] == "9"  # the desk's own choice stands
    g = lambda w, hp, ap, day="2026-12-29": {"day": day, "win_home": w, "home_pts": hp, "away_pts": ap}
    night = {"kind": "night", "date": "2026-12-30", "title": "Two misses in three", "players": []}
    out = newsroom.picture(night, names, [g(.6, 100, 90), g(.6, 90, 100), g(.4, 90, 99), g(.9, 1, 2, "2026-12-28")])
    assert out["stat"] == {"n": "2/3", "of": "calls landed"}
    assert newsroom.picture(night, names, []) == night


def test_a_story_photo_has_a_size_before_it_loads():
    """Without one it is 0 px wide and sits outside its frame, so a phone never fetches it (8 of 14 cards on 2026-12-30)."""
    js = (Path(__file__).resolve().parents[1] / "site" / "js" / "news.js").read_text()
    cut = next(line for line in js.splitlines() if line.startswith("const cut = "))
    assert 'loading="lazy"' in cut and 'width="520" height="380"' in cut
