"""tools/draw_home.py: the home page is published already drawn. It must show before any script runs, end up exactly like the page
the scripts draw on their own, and never appear on another page or when it is old."""
import re
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
pytest.importorskip("playwright.sync_api")
from tools import draw_home as D  # noqa: E402


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    from playwright.sync_api import sync_playwright
    site = tmp_path_factory.mktemp("drawn") / "site"
    shutil.copytree(ROOT / "site", site, ignore=shutil.ignore_patterns("data"))
    (site / "data").symlink_to(ROOT / "site" / "data")
    with sync_playwright() as pw:
        try:
            D.launch(pw).close()
        except Exception:
            pytest.skip("no browser on this machine")
    plain = (site / "index.html").read_text()
    said = D.apart(site)  # as the update runs it
    assert said.startswith("home drawn")
    srv, url = D.serve(site)
    with sync_playwright() as pw:
        b = D.launch(pw)

        def visit(route="", scripts=True, store=None, page=None):
            cx = b.new_context(viewport={"width": 390, "height": 844}, service_workers="block", reduced_motion="reduce", locale="en-US")
            cx.route("**/*.png*", lambda r: r.abort())
            if not scripts:
                cx.route("**/js/*.js", lambda r: r.abort())
            for k, v in (store or {}).items():
                cx.add_init_script(f"localStorage.setItem({k!r}, {v!r})")
            if page is not None:
                cx.route(re.compile(r"127\.0\.0\.1:\d+/(#.*)?$"), lambda r: r.fulfill(body=page, content_type="text/html"))
            pg = cx.new_page()
            pg.errs = []
            pg.on("pageerror", lambda e: pg.errs.append(str(e)[:200]))
            pg.goto(url + route)
            if scripts:
                pg.wait_for_selector("#app:not([data-drawn]) h1", state="attached")
            pg.wait_for_timeout(700)
            return pg
        yield visit, plain, (site / "index.html").read_text()
        b.close()
    srv.shutdown()


SEEN = "[...document.querySelectorAll('#app .gc')].filter(e => e.checkVisibility()).length"
HTML = "document.querySelector('#app').innerHTML"


def test_the_games_show_before_any_script_and_no_clock_time_does(world):
    visit, plain, drawn = world
    pg = visit(scripts=False)
    n = pg.evaluate(SEEN)
    if not n:
        assert "No games scheduled" in pg.inner_text("#app")
    assert not re.search(r"\b\d\d:\d\d\b", pg.inner_text("#app"))  # those are in the publishing machine's time zone
    assert "New here?" in pg.inner_text("#app")
    assert pg.evaluate("[...document.querySelectorAll('#app .hh')].every(e => getComputedStyle(e).visibility === 'hidden')")


def test_with_scripts_it_ends_up_exactly_like_the_page_drawn_live(world):
    visit, plain, drawn = world
    a, b = visit(), visit(page=plain)
    assert a.evaluate(HTML) == b.evaluate(HTML)
    assert not a.errs and not b.errs
    a.click('#board [data-stat="reb"]')  # and its buttons work
    a.wait_for_function("() => document.querySelector('#board [data-stat=\"reb\"]').getAttribute('aria-pressed') === 'true'")


def test_never_on_another_page_nor_when_old_and_the_note_stays_closed(world):
    visit, plain, drawn = world
    assert visit("#/standings", scripts=False).inner_text("#app").strip() == ""
    pg = visit("#/standings")
    assert pg.evaluate(SEEN) == 0 and "Conference" in pg.inner_text("#app") and not pg.errs
    old = re.sub(r'(name="drawn" content=")[^"]+', r"\g<1>2026-01-01T00:00Z", drawn)
    assert visit(scripts=False, page=old).inner_text("#app").strip() == ""
    assert "New here?" not in visit(scripts=False, store={"tipoff-hello": "9"}).inner_text("#app")


def test_a_changed_shell_is_refused_and_left_as_it_was(tmp_path):
    with pytest.raises(ValueError):
        D.with_home("<html><body><div id='app'></div></body></html>", "<p>x</p>", "2026-12-30T20:00Z")
    (tmp_path / "index.html").write_text("<html></html>")
    assert D.main([str(tmp_path)]) == 0 and (tmp_path / "index.html").read_text() == "<html></html>"


def test_a_hung_or_broken_browser_gives_the_plain_page_back_in_time(tmp_path):
    page, py = tmp_path / "index.html", lambda code: [sys.executable, "-c", f"from pathlib import Path; import sys, time; p = Path({str(tmp_path / 'index.html')!r}); " + code]
    page.write_text("plain")
    assert "within 1 s" in D.apart(tmp_path, limit=1, cmd=py("p.write_text('half done'); time.sleep(30)")) and page.read_text() == "plain"
    assert "not drawn" in D.apart(tmp_path, cmd=py("p.write_text('half done'); sys.exit(1)")) and page.read_text() == "plain"
    assert D.apart(tmp_path, cmd=py("p.write_text('drawn'); print('home drawn into index.html')")).startswith("home drawn") and page.read_text() == "drawn"
