"""Everything a signed-in person can do, start to finish, in a real browser against the local stand-in (tests/standin)."""
import json
import struct
import sys
import zlib
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path += [str(ROOT / "tools"), str(ROOT / "tests" / "standin")]
pytest.importorskip("playwright.sync_api")
from accounts import FAN, ME, Accounts  # noqa: E402

chunk = lambda k, d: struct.pack(">I", len(d)) + k + d + struct.pack(">I", zlib.crc32(k + d))
PNG = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 8, 8, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress((b"\0" + b"\xff\x60\x20" * 8) * 8)) + chunk(b"IEND", b"")


@pytest.fixture(scope="module")
def world():
    from playwright.sync_api import sync_playwright
    from site_check import serve
    srv, url = serve()
    up = json.loads((ROOT / "site" / "data" / "schedule.json").read_text()).get("upcoming") or []
    iso = lambda t: datetime.fromisoformat(t.replace("Z", "+00:00"))
    now = min((iso(g["tip"]) for g in up), default=datetime.now(timezone.utc)) - timedelta(hours=1)  # always an hour before a game
    st = Accounts(signed_in=False, profile=False, games={g["id"]: g["tip"] for g in up}, now=now)
    with sync_playwright() as pw:
        try:
            b = pw.chromium.launch()
        except Exception:
            try:
                b = pw.chromium.launch(channel="chrome")
            except Exception:
                pytest.skip("no browser on this machine")
        cx = b.new_context(service_workers="block", reduced_motion="reduce", viewport={"width": 390, "height": 844}, accept_downloads=True)
        st.install(cx)
        pg = cx.new_page()
        pg.clock.set_fixed_time(now)
        pg.set_default_timeout(8000)
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        pg.on("dialog", lambda d: d.accept("spam") if d.type == "prompt" else d.accept())
        pg.goto(url + "#/account")
        yield pg, st, url, errs, bool(up)
        b.close()
    if hasattr(srv, "shutdown"):
        srv.shutdown()


def go(pg, h, sel):
    # the page before may hold the same kind of box, so wait until it is gone
    pg.evaluate("h => { document.querySelector('#app').firstElementChild.dataset.old = '1'; location.hash = h; }", h)
    pg.wait_for_function("() => !document.querySelector('#app [data-old]')")
    pg.wait_for_selector(sel)


def test_sign_in_and_pick_a_handle(world):
    pg, st, url, errs, _ = world
    pg.fill("#ac-em", "tester@example.test")
    pg.click("#ac-mail button")
    pg.wait_for_function("() => /Check your inbox/.test(document.querySelector('.ac-msg').textContent)")
    pg.evaluate("location.hash = '#access_token=test&refresh_token=test&expires_in=3600'")  # what the emailed link opens
    pg.wait_for_selector("#ac-hd")
    pg.check("#ac-18")
    for bad, says in (("FanDuel_fan", "Pick another handle"), ("test_fan", "taken")):
        pg.fill("#ac-hd", bad)
        pg.click("#ac-h button")
        pg.wait_for_function("s => document.querySelector('.ac-msg').textContent.includes(s)", arg=says)
    pg.fill("#ac-hd", "tester")
    pg.click("#ac-h button")
    pg.wait_for_selector("#px-edit")
    assert "@tester" in pg.inner_text("#app") and not errs


def test_post_like_reply_report_and_delete(world):
    pg, st, url, errs, _ = world
    go(pg, "#/feed", ".s-comp textarea")
    pg.fill(".s-comp textarea", "my parlay for tonight")
    pg.click(".s-comp button")
    pg.wait_for_function("() => /house rules/.test(document.querySelector('.s-msg').textContent)")
    pg.fill(".s-comp textarea", "First words here")
    assert pg.inner_text(".s-n") == str(280 - len("First words here"))
    pg.click(".s-comp button")
    pg.wait_for_function("() => [...document.querySelectorAll('.f-list .f-txt')].some(x => x.textContent === 'First words here')")
    mine = next(p for p in st.t["posts"] if p["user_id"] == ME)
    like = f'[data-like="{mine["id"]}"]'
    pg.click(like)
    pg.wait_for_function("s => document.querySelector(s).textContent === 'Liked 1'", arg=like)
    pg.click(like)
    pg.wait_for_function("s => document.querySelector(s).textContent === 'Like'", arg=like)
    assert st.t["likes"] == []
    pg.click('[data-fk="people"]')  # our own posts push an older one off the first page on a busy night
    pg.click('[data-srep="1"]')
    pg.wait_for_function("() => document.querySelector('[data-srep=\"1\"]').textContent === 'Reported'")
    assert st.t["reports"][0]["reason"] == "spam"
    go(pg, f"#/post/{mine['id']}", ".s-comp textarea")
    pg.evaluate("() => { navigator.share = d => { window._shared = d; return Promise.resolve(); }; }")
    pg.click("[data-fshare]")  # found 2026-12-30: this button did nothing on a post opened from a link
    assert pg.evaluate("_shared.url").endswith(f"#/post/{mine['id']}")
    pg.fill(".s-comp textarea", "And a reply")
    pg.click(".s-comp button")
    pg.wait_for_function("() => /And a reply/.test(document.querySelector('#app').innerText)")
    reply = next(p for p in st.t["posts"] if p["parent_id"] == mine["id"])
    pg.click(f'[data-sdel="{reply["id"]}"]')
    pg.wait_for_function("() => !/And a reply/.test(document.querySelector('#app').innerText)")
    assert reply not in st.t["posts"] and not errs


def test_follow_someone_and_see_them_under_following(world):
    pg, st, url, errs, _ = world
    go(pg, "#/u/test_fan", "[data-sfollow]")
    pg.click("[data-sfollow]")
    pg.wait_for_function("() => document.querySelector('[data-sfollow]').textContent === 'Following'")
    assert [(f["follower"], f["followee"]) for f in st.t["follows"]] == [(ME, FAN)]
    go(pg, "#/feed", '[data-fk="following"]')
    pg.click('[data-fk="following"]')
    txt = pg.inner_text(".f-list")
    assert "Hello from a made-up account" in txt and "A second made-up post" not in txt and not errs


def test_edit_the_profile_and_its_picture(world):
    pg, st, url, errs, _ = world
    go(pg, "#/account", "#px-edit")
    pg.click("#px-edit")
    pg.fill("#px-n", "Test Person")
    pg.fill("#px-b", "A made-up bio")
    pg.set_input_files("#px-img", {"name": "me.png", "mimeType": "image/png", "buffer": PNG})
    pg.wait_for_function("() => /Picture ready/.test(document.querySelector('.ac-msg').textContent)")
    pg.click("#px-f button[type=submit]")
    pg.wait_for_function("() => document.querySelector('.px-h')?.innerText === 'Test Person'")
    assert "A made-up bio" in pg.inner_text("#app")
    assert pg.evaluate("async () => { const i = document.querySelector('.px-top img'); await i.decode(); return i.naturalWidth; }") == 256
    assert not errs


def test_make_change_and_take_back_a_call(world):
    pg, st, url, errs, games = world
    if not games:
        pytest.skip("no games on the schedule")
    go(pg, "#/calls", '[data-cm="win"]')
    home, away = '[data-cm="win"][data-cs="home"]', '[data-cm="win"][data-cs="away"]'
    on = "s => document.querySelector(s).getAttribute('aria-pressed') === 'true'"
    pg.click(home)
    pg.wait_for_function(on, arg=home)
    pg.click(away)
    pg.wait_for_function(on, arg=away)
    assert [c["side"] for c in st.t["calls"]] == ["away"]
    pg.click(away)
    pg.wait_for_function("s => document.querySelector(s).getAttribute('aria-pressed') === 'false'", arg=away)
    assert st.t["calls"] == []
    pg.click(home)
    pg.wait_for_function(on, arg=home)
    assert not errs


def test_own_page_tabs_download_sign_out_and_delete(world):
    pg, st, url, errs, games = world
    st.t["likes"].append({"post_id": next(p["id"] for p in st.t["posts"] if p["user_id"] == ME), "user_id": FAN, "created": st.now.isoformat()})
    go(pg, "#/account", "[data-pt]")
    for tab, says in (("posts", "First words here"), ("calls", "Waiting for the final" if games else "No calls yet"), ("scored", "Scored calls show here"), ("alerts", "liked your post")):
        pg.click(f'[data-pt="{tab}"]')
        pg.wait_for_function("s => document.querySelector('#px-body').innerText.includes(s)", arg=says)
    pg.click('[data-pt="settings"]')
    with pg.expect_download() as dl:
        pg.click("#ac-csv")
    rows = Path(dl.value.path()).read_text().splitlines()
    assert rows[0] == "game_id,market,side,made_at,hit,model_hit" and len(rows) == 1 + len(st.t["calls"])
    pg.click("#ac-out")
    pg.wait_for_selector("#ac-em")
    pg.evaluate("location.hash = '#access_token=test&refresh_token=test&expires_in=3600'")
    pg.wait_for_selector("[data-pt]")
    pg.click('[data-pt="settings"]')
    pg.click("#ac-del")
    pg.wait_for_selector("#ac-em")
    left = [k for k, rows in st.t.items() for r in rows if ME in r.values()]
    assert left == [] and not errs
