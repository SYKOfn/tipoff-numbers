"""tools/design_check.py: the readability bar (D11) compares words with the pixels really behind them."""
import sys
from pathlib import Path

import pytest

Image = pytest.importorskip("PIL.Image")
pytest.importorskip("playwright.sync_api")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.design_check import _rgba, hard_to_read  # noqa: E402


def line(col, x0=0, x1=100, size=14, weight=400, opacity=1):
    return [x0, 0, x1, 20, col, opacity, size, weight, "words", ".x"]


def test_colours_in_every_form_the_browser_reports():
    assert _rgba("rgb(255, 0, 10)") == [255, 0, 10, 1]
    assert _rgba("rgba(255, 255, 255, 0.5)") == [255, 255, 255, .5]
    assert _rgba("color(srgb 1 0 0 / 0.25)") == [255, 0, 0, .25]
    assert _rgba("oklch(0.7 0.1 30)") is None


def test_words_are_judged_against_the_picture_behind_them():
    im = Image.new("RGB", (100, 20), (10, 10, 10))
    assert not hard_to_read(im, [line("rgb(255, 255, 255)")])
    assert hard_to_read(im, [line("rgb(30, 30, 30)")])[0][0] == 1  # black on black, what the old check let through
    im.paste((255, 255, 255), (80, 0, 100, 20))  # a white jersey under the last fifth of the line
    assert hard_to_read(im, [line("rgb(255, 255, 255)")])[0][0] == pytest.approx(.2, abs=.05)
    assert not hard_to_read(im, [line("rgb(255, 255, 255)", x1=78)])


def test_large_words_need_less_and_faded_words_count_as_faded():
    im = Image.new("RGB", (100, 20), (255, 255, 255))
    grey = "rgb(140, 140, 140)"  # 3.4:1 on white
    assert hard_to_read(im, [line(grey)]) and not hard_to_read(im, [line(grey, size=24)]) and not hard_to_read(im, [line(grey, size=19, weight=700)])
    assert not hard_to_read(im, [line("rgb(0, 0, 0)")]) and hard_to_read(im, [line("rgb(0, 0, 0)", opacity=.4)])
