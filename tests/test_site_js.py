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




def test_a_failed_load_can_be_tried_again(page):
    # the signal drops, the page says so in plain words, and "Try again" works once it is back
    page.route("**/data/standings.json*", lambda r: r.abort())
    page.evaluate("delete cache['standings.json']; location.hash = '#/standings'")
    page.wait_for_selector("[data-again]")
    txt = page.inner_text("#app .none")
    assert "no connection" in txt.lower() and "fetch" not in txt.lower()
    page.unroute("**/data/standings.json*")
    page.click("[data-again]")
    page.wait_for_selector("#app table")
    # an address with nothing behind it offers a way on, not a retry
    page.evaluate("location.hash = '#/player/0'")
    page.wait_for_function("() => /nothing at this address/i.test(document.querySelector('#app').innerText)")
    assert page.query_selector("[data-again]") is None


def test_one_dropped_request_does_not_break_a_page(page):
    # found 2026-12-30: when the small file with the update time failed once, the record page showed an error instead
    n = []
    page.route("**/data/standings.json*", lambda r: (n.append(1), r.abort() if len(n) == 1 else r.continue_()))
    page.evaluate("delete cache['standings.json']; location.hash = '#/standings'")
    page.wait_for_selector("#app table")
    assert len(n) == 2 and page.query_selector("[data-again]") is None
    page.unroute("**/data/standings.json*")
    page.evaluate("() => { window._m = META; META = {}; location.hash = '#/accuracy'; }")
    page.wait_for_function("() => /Track record/.test(document.querySelector('#app').innerText)")
    page.evaluate("() => { META = window._m; }")


def test_pressing_a_link_starts_the_load(page):
    page.evaluate("location.hash = '#/players'")
    page.wait_for_selector('#app a[href^="#/player/"]')
    href = page.evaluate("""() => { const a = document.querySelector('#app a[href^="#/player/"]');
        a.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, button: 0 })); return a.getAttribute('href'); }""")
    assert page.evaluate("k => k in cache", href[2:] + ".json")


def test_a_slow_page_never_covers_the_one_you_moved_to(page):
    # found 2026-12-23: a player whose data came late was drawn over the next page, under that page's address
    page.evaluate("location.hash = '#/teams'")
    page.wait_for_function("() => document.querySelector('#app h1')?.innerText === 'Teams'")
    pid = page.evaluate("fetch('data/players.json').then(r => r.json()).then(p => p[p.length - 1].id)")
    page.evaluate("""pid => { window._f = window.fetch; delete cache[`player/${pid}.json`];
        window.fetch = (u, ...a) => String(u.url || u).includes(`player/${pid}.json`) ? new Promise(r => setTimeout(() => r(_f(u, ...a)), 900)) : _f(u, ...a); }""", pid)
    page.evaluate(f"location.hash = '#/player/{pid}'")
    page.wait_for_timeout(150)
    page.evaluate("location.hash = '#/standings'")
    page.wait_for_timeout(1900)
    got = page.evaluate("""() => { window.fetch = window._f; return [document.querySelector('#app h1').innerText, document.getElementById('announce').textContent,
        document.activeElement.id, location.hash]; }""")
    assert got == ["Standings", "Standings, page loaded", "app", "#/standings"]


def test_court_shows_every_shot_and_works_from_the_keyboard(page):
    from pipeline.profile import COURT, pack
    shots = {"rim": [(25, 1, 1), (25, 1, 0), (26, 2, 1)], "mL": [(12, 8, 0)], "cR": [(48, 3, 1), (49, 2, 0)]}
    p = {"gp": [2, 2], "next": {"game": "1"}, "opp": {"abbr": "BOS", "court": {"rim": [61.0, 2]}},
         "court": {"z": {k: [len(v), sum(m for *_, m in v)] for k, v in shots.items()}, "lg": {k: 40.0 for k in COURT},
                   "s": "".join(pack(*t) for k in COURT for t in shots.get(k, []))}}
    page.evaluate("""async p => { await need('js/court.js'); const d = document.createElement('div'); d.id = 'ctest'; document.body.appendChild(d); courtPanel(d, p); }""", p)
    seen = page.evaluate("""() => Object.fromEntries([...document.querySelectorAll('#ctest .z')].map(z => { z.focus();
        z.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true }));
        return [z.dataset.z, [document.querySelectorAll('#ctest .dots circle').length, document.querySelectorAll('#ctest .dots .in').length, z.getAttribute('aria-pressed'), z.getAttribute('aria-label')]]; }))""")
    assert set(seen) == set(COURT)
    for k in COURT:
        n, m = p["court"]["z"].get(k, [0, 0])
        assert seen[k][:3] == [n, m, "true"], k
    assert seen["cR"][3] == "Right corner three: 1 of 2 made, 33% of his shots" and "no shots" in seen["tC"][3]
    page.evaluate("document.getElementById('ctest').remove()")
