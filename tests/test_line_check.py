"""The line check and My card (site/js/check.js) in a real browser: the numbers match what the site publishes, prices are
read in every common form, and saved lines are scored from the box score."""
import json
import math
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "site" / "data"
sys.path.insert(0, str(ROOT / "tools"))
pytest.importorskip("playwright.sync_api")


@pytest.fixture(scope="module")
def world():
    from playwright.sync_api import sync_playwright
    from site_check import serve
    who = next((p for p in json.loads((DATA / "players.json").read_text()) if (p.get("bl") or {}).get("pts") and not p.get("out")), None)
    if not who:
        pytest.skip("no lines published right now")
    pl = json.loads((DATA / "player" / f"{who['id']}.json").read_text())
    now = datetime.fromisoformat(who["next_tip"].replace("Z", "+00:00")) - timedelta(hours=1)
    srv, url = serve()
    with sync_playwright() as pw:
        try:
            b = pw.chromium.launch()
        except Exception:
            try:
                b = pw.chromium.launch(channel="chrome")
            except Exception:
                pytest.skip("no browser on this machine")
        pg = b.new_context(service_workers="block", reduced_motion="reduce", locale="en-US", viewport={"width": 390, "height": 844}, accept_downloads=True).new_page()
        pg.set_default_timeout(8000)
        pg.clock.set_fixed_time(now)
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        pg.goto(url + "#/check")
        pg.wait_for_selector(".ck-n")
        yield pg, who, pl, errs
        b.close()
    if hasattr(srv, "shutdown"):
        srv.shutdown()


def at_least(ge, n):
    return 1 if n < ge[0] else (ge[1] + [0] * 400)[n - ge[0]]


def nums(pg):
    return pg.evaluate("[...document.querySelectorAll('.ck-n b')].map(x => x.textContent)")


def test_pick_a_player_and_read_the_published_chance(world):
    pg, who, pl, errs = world
    pg.click("#ckq")
    pg.fill("#ckq", who["name"][:-1].lower())
    pg.wait_for_selector("#ckl [data-id]")
    pg.keyboard.press("Enter")
    pg.wait_for_function("n => document.querySelector('.ck-o h2').textContent.startsWith(n)", arg=who["name"])
    line, ge = who["bl"]["pts"][0], pl["next"]["ge"]["pts"]
    assert pg.input_value("#ckn") == (str(int(line)) if line == int(line) else str(line))
    over, under = at_least(ge, math.floor(line) + 1), 1 - at_least(ge, math.ceil(line))
    pct = lambda p: f"{math.floor(p * 100 + .5)}%"
    assert nums(pg)[0] == pct(over / (over + under))
    pg.click('[data-side="under"]')
    assert nums(pg)[0] == pct(under / (over + under))
    assert pg.evaluate("location.hash") == f"#/check/{who['id']}/pts/under/{pg.input_value('#ckn')}" and not errs


def test_the_whole_curve_agrees_with_the_chance_shown_beside_each_line(world):
    # the props page shows bl[1], the line check reads the curve: the same line must never show two chances
    pg, who, pl, errs = world
    for st, b in who["bl"].items():
        if b[0] != int(b[0]):
            assert abs(at_least(pl["next"]["ge"][st], math.ceil(b[0])) - b[1]) <= .0011, st


def test_every_common_way_to_write_a_price(world):
    pg, who, pl, errs = world
    for typed, need in (("1.91", "52%"), ("1,91", "52%"), ("-110", "52%"), ("−110", "52%"), ("10/11", "52%"), ("+150", "40%"), ("150", "40%"), ("3", "33%"), ("-400", "80%")):
        pg.fill("#ckp", typed)
        assert nums(pg)[1] == need, typed
    for bad in ("", "abc", "0.8", "-50", "1"):
        pg.fill("#ckp", bad)
        assert nums(pg)[1:] == ["–", "–"], bad
    assert not errs


def test_save_a_line_and_score_it_after_the_final(world):
    pg, who, pl, errs = world
    pg.fill("#ckp", "2.00")
    pg.click("[data-save]")
    pg.wait_for_function("() => document.querySelector('[data-save]').textContent === 'On My card'")
    pg.click("[data-save]")  # twice is still once
    c = pg.evaluate("JSON.parse(localStorage.getItem('tipoff-card'))")
    assert len(c) == 1 and c[0]["g"] == who["next_game"] and c[0]["d"] == 2
    g = next(x for x in pl["log"] if x["min"] > 0)  # a finished game: 0.5 below his points comes in, 0.5 above misses, level is neither
    old = [{**c[0], "g": g["id"], "tp": f"{g['day']}T23:00Z", "sd": "over", "l": g["pts"] + d, "p": .6} for d in (-.5, .5, 0)]
    pg.evaluate("a => localStorage.setItem('tipoff-card', JSON.stringify(a))", c + old)
    pg.evaluate("location.hash = '#/card'")
    pg.wait_for_selector(".ck-l")
    got = pg.evaluate("[...document.querySelectorAll('.ck-l em')].map(x => x.textContent)")
    assert got[1:] == [f"{g['pts']} · came in", f"{g['pts']} · missed", f"{g['pts']} · on the line"]
    assert pg.evaluate("[...document.querySelectorAll('.ck-t b')].map(x => x.textContent)") == ["1 of 2", "1.2", "1.0"]
    with pg.expect_download() as dl:
        pg.click("[data-csv]")
    assert len(Path(dl.value.path()).read_text().splitlines()) == 5
    for left in (3, 2, 1):
        pg.click("[data-rm-card]")
        pg.wait_for_function("n => document.querySelectorAll('[data-rm-card]').length === n", arg=left)
    pg.click("[data-rm-card]")
    pg.wait_for_function("() => /my card is empty/i.test(document.querySelector('#app').innerText)")
    assert not errs
