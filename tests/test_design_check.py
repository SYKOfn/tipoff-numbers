"""The overlap part of the design check (tools/design_check.py, D11): pure geometry, no browser."""
import pytest

on_top = pytest.importorskip("tools.design_check").on_top


def line(x0, y0, x1, y1, text):
    return [x0, y0, x1, y1, "", 1, 14, 400, text, ""]


def test_text_over_other_text_is_found_and_neighbours_are_not():
    name, team, day = line(34, 100, 185, 118, "Giannis Antetokounmpo"), line(189, 101, 216, 116, "MIA"), line(195, 100, 270, 118, "Sun 27 Dec")
    assert on_top([name, team, day]) == ["'Sun 27 Dec' and 'MIA'"] or on_top([name, team, day]) == ["'MIA' and 'Sun 27 Dec'"]
    assert on_top([name, line(190, 100, 270, 118, "Sun 27 Dec"), line(34, 119, 90, 137, "next row")]) == []


def test_a_name_cut_short_is_not_an_overlap():
    assert on_top([line(40, 10, 180, 29, "Julian Champagnie"), line(40, 10, 176, 29, "Julian Champagnie")]) == []
