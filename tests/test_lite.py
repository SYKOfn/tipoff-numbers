from pipeline.lite import lite_game


def test_lite_keeps_only_what_home_reads():
    out = {"home": {"abbr": "MIA", "missing": 0.1, "missing_list": [{"name": "A"}, {"name": "B"}], "record": "1-0"},
           "away": {"abbr": "WSH", "missing": 0.0},
           "players": {"home": [{"id": "1", "name": "X", "pts": 20.1, "reb": 5, "ast": 3, "rng": {"pts": [12, 29], "tpm": [0, 3], "stl": [0, 2]}, "lines": {}},
                                {"id": "2", "name": "Bench", "pts": 2.0}],
                       "away": []}}
    o = lite_game(out)
    assert o["home"] == {"abbr": "MIA", "missing": 0.1, "missing_list": [{"name": "A"}]}
    assert o["players"]["home"] == [{"id": "1", "name": "X", "pts": 20.1, "reb": 5, "ast": 3, "rng": {"pts": [12, 29], "tpm": [0, 3]}}]  # board stats only, no lines
    assert o["players"]["away"] == []


def test_form10_needs_five_projected_games():
    from pipeline.player_pages import form10
    g = [{"pts": 20, "reb": 5, "ast": 5, "proj": {"pts": 15.0, "pra": 25.0}} for _ in range(4)]
    assert form10(g) is None
    g += [{"pts": 10, "reb": 5, "ast": 5, "proj": {"pts": 15.0, "pra": 25.0}}, {"pts": 9, "proj": None}]
    assert form10(g) == [5, 3.0, 3.0, 4]


def test_formlist_oldest_first():
    from pipeline.player_pages import formlist
    g = [{"pts": 20, "proj": {"pts": 15.0}}, {"pts": 10, "proj": {"pts": 15.4}}, {"pts": 12, "proj": None}, {"pts": 9, "proj": {"pts": 9.0}}]
    assert formlist(g) == [0, -5, 5] and formlist(g[:2]) is None


def test_seo_page_large_image_card():
    from pipeline import seo
    t = seo._page("T", "D", "game/1", "s/g/1.html", "<p>x</p>", "https://x/s/g/1.png?v=1")
    assert 'twitter:card" content="summary_large_image"' in t and 'og:image" content="https://x/s/g/1.png?v=1"' in t
    plain = seo._page("T", "D", "game/1", "s/g/1.html", "")  # falls back to the 1200x630 brand card
    assert 'twitter:card" content="summary_large_image"' in plain and "icons/og.png" in plain


def test_add_form_annotates_lite(tmp_path):
    import json
    from pipeline.lite import add_form
    (tmp_path / "1.json").write_text(json.dumps({"players": {"home": [{"id": "7"}], "away": [{"id": "8"}]}}))
    add_form(tmp_path, [{"id": "7", "fl": [1, -2, 3], "f10": [10, 1.5, 0, 6]}])
    g = json.loads((tmp_path / "1.json").read_text())
    assert g["players"]["home"][0]["fl"] == [1, -2, 3] and "fl" not in g["players"]["away"][0]
