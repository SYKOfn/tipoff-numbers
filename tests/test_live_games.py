"""The site while games are on (stand-in: tests/standin/live.py). Visitors come at that hour, and until 2026-12-31 no check saw it."""
import re

import pytest

pw = pytest.importorskip("playwright.sync_api")
from tests.standin.live import Live  # noqa: E402



@pytest.fixture(scope="module")
def browser():
    from tools.site_check import serve
    httpd, url = serve()
    with pw.sync_playwright() as p:
        try:
            b = p.chromium.launch(channel="chrome")
        except Exception:
            try:
                b = p.chromium.launch()
            except Exception as e:  # no browser on this machine
                httpd.shutdown()
                pytest.skip(f"no browser: {e}")
        yield b, url
        b.close()
    httpd.shutdown()


@pytest.fixture
def visit(browser):
    b, url = browser
    cx = b.new_context(viewport={"width": 390, "height": 844}, service_workers="block", reduced_motion="reduce")
    errs = []

    def go(live, route=""):
        live.install(cx)
        pg = cx.new_page()
        pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        pg.goto(url + route)
        pg.wait_for_selector("#app:not([data-drawn]) h1", state="attached")
        return pg
    yield go
    cx.close()
    assert not errs


def lines(loc):
    return [x.strip() for x in loc.inner_text().lower().split("\n") if x.strip()]


def test_the_clock_is_read_right_in_the_last_minute_of_a_quarter(visit):
    # ESPN writes "1:01", then "59.8". That was read as 59.8 minutes: a player went from 17 points on pace to 46
    pg = visit(Live(), "#/about")
    if not pg.evaluate("typeof wpNow === 'function'"):
        pg.wait_for_function("() => typeof wpNow === 'function'")
    clocks = [f"{m}:{s:02d}" for m in range(12, 0, -1) for s in range(59 if m < 12 else 0, -1, -1)] + [f"{x / 10}" for x in range(599, -1, -1)]
    left = pg.evaluate("cs => [1, 2, 3, 4].flatMap(q => cs.map(c => paceLeft({period: q, dclock: c})))", clocks)
    assert left[0] == 1 and left[-1] == 0 and all(a >= b for a, b in zip(left, left[1:]))
    assert abs(pg.evaluate("paceLeft({period: 4, dclock: '45.2'})") * 48 * 60 - 45.2) < 1e-6
    p = pg.evaluate("cs => cs.map(c => wpAt({est: {margin: 2}}, 4, c, 3)[1])", clocks)
    assert all(b >= a - 1e-9 for a, b in zip(p, p[1:])) and p[0] < .75 and p[-1] == .999  # three up, and time only helps
    assert pg.evaluate("wpAt({est: {margin: 2}}, 4, '0.0', 3, true)[1]") == 1
    assert pg.evaluate("[wpAt({}, 5, '5:00', 0)[0], wpAt({}, 6, '0.0', 1)[0]]") == [2880, 3480]


def test_a_live_card_has_the_score_now_with_its_clock_and_never_says_projected(visit):
    live = Live(dict(period=3, clock="5:48", home=80, away=71))
    if not live.ids:
        pytest.skip("no games ahead")
    live.on = False  # ESPN does not answer yet: the score of the last data update, with the clock of that moment
    pg = visit(live)
    card = lambda i: lines(pg.locator(".gc").nth(i))
    pg.wait_for_selector(".gc .live")
    first, c = 0, card(0)
    assert c[1] == "7:02 - 2nd" and "39" in c and "41" in c and "before tip-off" in c and "projected" not in " ".join(c)
    assert pg.evaluate("""() => { const m = document.querySelector('.gc .live').getBoundingClientRect(), k = document.querySelector('.gc .live').closest('.gc').getBoundingClientRect();
        return m.width > 20 && m.x >= k.x && m.right <= k.right && m.y >= k.y && m.bottom <= k.bottom; }""")  # it used to lie behind the logo
    for i in range(1, pg.locator(".gc").count()):
        assert "projected" in card(i)[1] and "before tip-off" not in card(i)  # also on national TV
    live.on = True
    pg.evaluate("location.hash = '#/standings'")
    pg.wait_for_function("() => !document.querySelector('.gc')")
    pg.evaluate("location.hash = '#/'")
    pg.wait_for_function("() => [...document.querySelectorAll('.gc')].some(c => /5:48/.test(c.innerText))")
    c = card(first)
    assert c[1] == "5:48 - 3rd" and "71" in c and "80" in c and "39" not in c
    pg.evaluate("for (const g of Object.values(PACE)) g.final = true; cardFill()")
    assert card(first)[0] == "final" and "80" in card(first) and "5:48" not in " ".join(card(first))


def test_the_live_game_page_agrees_with_itself(visit):
    live = Live(dict(period=4, clock="45.2", home=109, away=88))
    if not live.ids:
        pytest.skip("no games ahead")
    pg = visit(live, f"#/game/{live.ids[0]}")
    pg.wait_for_selector("#livepj table")
    top, box = " ".join(lines(pg.locator("#gslab"))), " ".join(lines(pg.locator("#livepj")))
    assert "88 – 109" in top and "45.2 - 4th" in top and "45.2 - 4th" in box and "41" not in top.split()  # one score, one clock
    assert "frozen at tip-off" in top and "updates until" not in top
    assert ">99% live" in box and not re.search(r"\b100% live", box)  # not over yet
    pts = pg.evaluate("document.querySelector('.wp-svg polyline').getAttribute('points').split(' ').map(p => +p.split(',')[0])")
    assert len(pts) > 60 and pts[0] < 12 and all(b >= a for a, b in zip(pts, pts[1:]))  # the line starts at tip-off, on the first look
    live.now[0].update(final=True, clock="0.0")
    pg.evaluate("location.hash = '#/standings'")
    pg.wait_for_function("() => !document.querySelector('#livepj')")
    pg.evaluate(f"location.hash = '#/game/{live.ids[0]}'")
    pg.wait_for_function("() => /final/i.test((document.querySelector('#gslab') || {}).innerText || '')")
    assert "100% live" not in " ".join(lines(pg.locator("#livepj"))) and "won" in " ".join(lines(pg.locator("#livepj")))
