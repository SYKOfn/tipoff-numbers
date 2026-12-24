from tools.site_check import outside

ESPN = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/summary?event=1"


def test_espn_refusing_automated_browsers_is_not_our_error():
    assert outside(f"Access to fetch at '{ESPN}' from origin 'http://127.0.0.1:1' has been blocked by CORS policy", "")
    assert outside("Failed to load resource: net::ERR_FAILED", ESPN)


def test_real_errors_still_count():
    assert not outside(f"Refused to connect to '{ESPN}' because it violates the Content Security Policy", "")
    assert not outside("Failed to load resource: net::ERR_FAILED", "http://127.0.0.1:1/js/court.js")
    assert not outside("Uncaught TypeError: x is undefined", "http://127.0.0.1:1/js/nav.js")
