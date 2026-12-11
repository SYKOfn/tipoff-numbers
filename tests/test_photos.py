"""Wikimedia photos: only clearly free licences, always with a credit; current-team photo preferred."""
from pipeline import photos


def _info(lic, artist='<a href="x">Jane Doe</a>'):
    return {"imageinfo": [{"thumburl": "https://upload.wikimedia.org/a.jpg?utm=1", "thumbwidth": 640, "thumbheight": 800,
                           "descriptionurl": "https://commons.wikimedia.org/wiki/File:A.jpg",
                           "extmetadata": {"LicenseShortName": {"value": lic}, "Artist": {"value": artist}}}]}


def test_entry_keeps_free_licences_with_credit():
    e = photos.entry(_info("CC BY-SA 4.0"))
    assert e["by"] == "Jane Doe" and e["lic"] == "CC BY-SA 4.0" and e["src"].endswith("a.jpg") and e["page"]
    assert photos.entry(_info("Public domain"))
    assert photos.entry(_info("CC0"))


def test_entry_drops_unclear_or_non_free():
    assert photos.entry(_info("Fair use")) is None
    assert photos.entry(_info("")) is None
    assert photos.entry({"imageinfo": [{}]}) is None


def test_rank_puts_current_team_first():
    a = {"page": "https://commons.wikimedia.org/wiki/File:Ant_college.jpg"}
    b = {"page": "https://commons.wikimedia.org/wiki/File:Anthony_Edwards_Timberwolves_2025.jpg"}
    assert photos.rank([a, b], ["Timberwolves"]) == [b, a]
    assert photos.rank([a, b], [""]) == [a, b]


def test_card_story_names_only_likely_absentees():
    from pipeline.run import card_story
    side = {"short": "Spurs", "missing": 0.2, "missing_list": [
        {"name": "Keldon Johnson", "weight": 1.0}, {"name": "Victor Wembanyama", "weight": 0.07}, {"name": "Luke Kornet", "weight": 1.0}]}
    s = card_story({"away": side, "home": {"short": "Celtics"}})
    assert "Keldon Johnson and Luke Kornet" in s and "Wembanyama" not in s


def test_missing_text_does_not_call_a_likely_player_out():
    from model.explain import spot_text
    f = {"missing": 0.16, "missing_list": [{"name": "Keldon Johnson", "weight": 1.0}, {"name": "Victor Wembanyama", "weight": 0.07}]}
    s = spot_text("missing", f, "SA", "BOS")
    assert "Keldon Johnson out" in s and "Victor Wembanyama likely to play" in s


def test_book_view_counts_last_ten_over_the_line():
    from pipeline.player_pages import book_view
    log = [{"min": 30, "pts": p} for p in (30, 10, 25, 22, 19, 21, 0, 18, 26, 24, 40)] 
    log[6]["min"] = 0  # did not play: not counted
    log[0]["opp"] = log[1]["opp"] = "BOS"
    v = book_view({"bl": {"pts": [20.5, 0.55, 19.5]}, "proj": {"pts": 21.3}, "opp": "BOS"}, log, gp=4)["bl"]["pts"]
    # last 10, projection, last 5, last 20, season (first 4 played), vs BOS, opening line
    assert v == [20.5, 0.55, 7, 10, 21.3, 3, 5, 7, 10, 3, 4, 1, 2, 19.5]
    assert book_view({"bl": {"pts": [20.5, 0.5]}, "out": True}, log) == {}


def test_free_espn_lines_feed_the_prop_blend(tmp_path, monkeypatch):
    from pipeline import oddsapi, espn_odds
    f = tmp_path / "espn.csv"
    f.write_text("fetched_at,game_id,player,stat,line,book\n2026-12-11T10:00,9,A B,pts,20.5,draftkings\n"
                 "2026-12-11T18:00,9,A B,pts,21.5,draftkings\n")
    monkeypatch.setattr(espn_odds, "PROPS_CSV", f)
    monkeypatch.setattr(oddsapi, "PROPS_CSV", tmp_path / "none.csv")
    lp = oddsapi.latest_props()[("9", oddsapi.norm_name("A B"), "pts")]
    assert float(lp["line"]) == 21.5 and lp["over"] == lp["under"]
    op, cl = oddsapi.first_last_props()[("9", oddsapi.norm_name("A B"), "pts")]
    assert (float(op["line"]), float(cl["line"])) == (20.5, 21.5)
