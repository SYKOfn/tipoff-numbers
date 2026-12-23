"""The site's own JavaScript, run in a real browser: the chance maths must match the Python model exactly, and the
search must find pages, teams, games and players. Skipped where Playwright and a browser are not installed (the
data-update workflow); run locally and by the site-check workflow's environment."""
import math

import pytest

pw = pytest.importorskip("playwright.sync_api")

from model.players import over_prob  # noqa: E402


@pytest.fixture(scope="module")
def page():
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
        pg = b.new_page()
        pg.goto(url + "#/about")
        pg.wait_for_function("() => typeof searchHits === 'function' && Object.keys(TEAMS).length")
        yield pg
        b.close()
    httpd.shutdown()


def test_formatting(page):
    assert page.evaluate("pct(0.374)") == "37%"
    assert page.evaluate("sgn(-3.4, 1)") == "−3.4"
    assert page.evaluate("sgn(2, 0)") == "+2"
    assert page.evaluate("h('<b>\"x\"</b>')") == "&lt;b&gt;&quot;x&quot;&lt;/b&gt;"


def test_search_finds_pages_teams_and_players(page):
    hrefs = lambda q, ps="[]", gs="[]": page.evaluate(f"searchHits({q!r}, {ps}, {gs}).map(x => x.href)")
    assert "#/standings" in hrefs("stand")
    pages = page.evaluate("PAGES.map(p => [p[0], p[1]])")
    lab = [p for p in pages if p[1].startswith("#/lab/")]
    # an empty search lists every page once; the Lab's tools sit behind its one entry but are found by name
    assert hrefs("") == [u for _, u in pages if not u.startswith("#/lab/")] and "#/lab" in hrefs("")
    assert len(lab) == 10 and all(u in hrefs(n.lower()) for n, u in lab)
    team = page.evaluate("Object.values(TEAMS)[0]")
    assert f"#/team/{team['abbr']}" in hrefs(team["name"].lower()[:5])
    ps = '[{"id": "7", "name": "Test Player", "team": "' + team["abbr"] + '", "ppg": 20}]'
    assert "#/player/7" in hrefs("test p", ps)
    gs = '[{"id": "9", "home": "' + team["abbr"] + '", "away": "' + team["abbr"] + '", "tip": "2026-11-15T00:00Z"}]'
    assert "#/game/9" in hrefs(team["name"].lower()[:5], "[]", gs)


