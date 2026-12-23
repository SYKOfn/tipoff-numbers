"""The shape of the chances (research/model_plan.md 2026-12-23): a bookmaker's line is a median, points have short nights."""
from model import players as P

D = {"pts": 3.2, "reb": 1.45, "ast": 1.32, "pra": 3.3}
W = {"pts": 0.25, "reb": 0.5, "ast": 0.5}


def _p(raw, shown, lines):
    return {**D, "ch": P.chance_shape(raw, shown, lines, D, W)}


def test_line_is_the_even_point():
    # our own number agrees with the line's own mean: the over chance at the line must be 50%
    m = P._mean_at_line("pts", 21.5, D, P.SHORT_NIGHT["pts"])
    d = _p({"pts": m, "pra": m + 10}, {"pts": 21.9, "pra": 31.9}, {"pts": 21.5})
    assert abs(P.over_prob("pts", 21.5, 21.9, d) - 0.5) < 0.005


def test_chances_rise_at_the_line_and_stay_ordered():
    raw = {"pts": 22.0, "reb": 7.0, "ast": 5.0, "pra": 34.0}
    d = _p(raw, {"pts": 21.6, "reb": 7.0, "ast": 5.0, "pra": 33.6}, {"pts": 21.5, "reb": 7.5, "ast": 4.5})
    assert P.over_prob("pts", 21.5, 21.6, d) > P.over_prob("pts", 21.5, 21.6, D)
    ps = P.at_least("pts", 21.6, d)[1]
    assert all(a >= b for a, b in zip(ps, ps[1:])) and all(0 <= x <= 1 for x in ps)


def test_no_line_and_untested_stats_keep_the_old_chance():
    d = _p({"pts": 12.0, "reb": 4.0, "ast": 2.0, "pra": 18.0}, {"pts": 12.0, "reb": 4.0, "ast": 2.0, "pra": 18.0}, {})
    for st, mu in (("pts", 12.0), ("reb", 4.0), ("pra", 18.0)):
        assert P.over_prob(st, mu - 0.5, mu, d) == P.over_prob(st, mu - 0.5, mu, D)


def test_ranges_do_not_change():
    d = _p({"pts": 22.0, "ast": 5.0, "pra": 34.0}, {"pts": 21.6, "ast": 5.0, "pra": 33.6}, {"pts": 21.5, "ast": 4.5})
    assert P.quant_range("pts", 21.6, d) == P.quant_range("pts", 21.6, D)
