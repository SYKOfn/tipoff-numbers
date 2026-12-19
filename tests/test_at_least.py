"""The search box's "chance of N or more" numbers (design 2026-12-19) must be the ladder's own numbers."""
from model.players import at_least, lines_for, over_prob


def test_at_least_matches_ladder_and_falls():
    for stat, proj, disp in (("pts", 27.4, 2.2), ("reb", 8.1, 1.4), ("ast", 6.3, 1.3), ("tpm", 2.6, 1.1), ("pra", 41.0, 2.5)):
        k0, ps = at_least(stat, proj, {stat: disp})
        assert ps == sorted(ps, reverse=True) and 0 < ps[-1] <= ps[0] < 1
        for i, p in enumerate(ps):
            assert p == round(over_prob(stat, k0 + i - 0.5, proj, {stat: disp}), 3)
        for ln in lines_for(stat, proj, {stat: disp}):
            i = int(ln["line"] + 0.5) - k0
            if 0 <= i < len(ps):
                assert ps[i] == ln["over"]


def test_why_adds_up_to_published():
    from pipeline.run import _why
    pl = {"pts": 33.3, "model": {"pts": 32.7}, "reb": 6.4, "why": {"pts": [32.61, 1.27, 0.0, 0.18, -0.93], "reb": [6.42, 0.1, 0, 0, -0.08]}}
    w = _why(pl)
    for st, v in w.items():
        assert len(v) == 7 and abs(sum(v) - pl[st]) < 1e-9
    assert w["pts"][6] == 0.6 and w["reb"][6] == 0.0
    assert _why({"out": True, "why": pl["why"]}) is None


def test_steady_rule():
    from pipeline.player_pages import steady
    glog = [{"min": 30, "pts": 22, "reb": 3, "ast": 1}] * 18 + [{"min": 30, "pts": 12, "reb": 3, "ast": 1}] * 2
    ge = {"pts": [1, [1.0] * 9 + [0.97] * 5 + [0.95] * 6 + [0.88] * 5], "reb": [1, [0.2]], "ast": [1, [0.3]]}
    out = steady({"ge": ge}, glog)["next_steady"]
    assert out == [{"stat": "pts", "k": 20, "over": 0.95, "hits": 18}]      # 20+ cleared 18 of 20, ours 95% vs 90%
    ge["pts"][1][19] = 0.80                                                   # ours more than 5 points below: dropped
    assert steady({"ge": ge}, glog) == {}
    assert steady({"ge": ge}, glog[:19]) == {} and steady({"ge": ge, "out": True}, glog) == {}


def test_no_bookmaker_names_in_stories():
    from pipeline.newsroom import nobook
    assert nobook("Denver is favoured: DraftKings has the Nuggets by 5.5.") == "Denver is favoured: the bookmaker has the Nuggets by 5.5."
    assert nobook(["The DraftKings prices moved.", {"b": "FanDuel and Pinnacle agree."}]) == ["The bookmaker prices moved.", {"b": "The bookmakers agree."}]


def test_team_calendar():
    from pipeline.seo import team_ics
    s = team_ics("DEN", {"upcoming": [{"id": "1", "tip": "2026-12-20T02:00Z", "home": "DEN", "away": "LAL", "win_home": 0.6}]},
                 {"DEN": {"short": "Nuggets"}, "LAL": {"short": "Lakers"}})
    assert "DTSTART:20261220T020000Z" in s and "SUMMARY:Lakers at Nuggets" in s and "Nuggets 60%\\, Lakers 40%" in s
