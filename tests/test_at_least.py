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
