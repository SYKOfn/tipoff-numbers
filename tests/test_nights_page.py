import json
from datetime import datetime, timezone

from pipeline import seo


def test_big_nights_search_page(tmp_path, monkeypatch):
    monkeypatch.setattr(seo, "SITE", tmp_path / "data"); monkeypatch.setattr(seo, "WEB", tmp_path)
    (tmp_path / "data").mkdir()
    now, sh = datetime(2026, 12, 25, tzinfo=timezone.utc), lambda a: a
    assert seo.nights_page(set(), sh, sh, now) == []
    r = {"id": "1", "name": "A <b>", "team": "NY", "opp": "SA", "home": True, "p": 0.154, "seen": [8, 30]}
    d = {"day": "2026-12-25", "cats": [{"k": k, "n": k, "rows": [r]} for k in ("fb", "dd", "td", "p40")], "test": {"dd": [8.1, 8.4, 24222], "fb": [13.3, 14.1, 1293]}}
    (tmp_path / "data" / "nights.json").write_text(json.dumps(d))
    keep = set()
    assert seo.nights_page(keep, sh, sh, now)[0].endswith("s/r/big-nights.html") and "big-nights.html" in keep
    page = (tmp_path / "s" / "r" / "big-nights.html").read_text()
    assert "A &lt;b&gt;" in page and "15%" in page and "8 of 30" in page and "<td>A <b>" not in page  # names are escaped in the page itself
