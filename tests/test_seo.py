import json

from pipeline import seo


def test_share_pages_sitemap_and_cleanup(tmp_path, monkeypatch):
    data = tmp_path / "data"
    data.mkdir()
    (data / "teams.json").write_text(json.dumps([{"abbr": "ATL", "name": "Atlanta Hawks"}, {"abbr": "PHI", "name": "Philadelphia 76ers"}]))
    (data / "schedule.json").write_text(json.dumps({"upcoming": [{"id": "9", "day": "2026-12-04", "home": "ATL", "away": "PHI",
                                                                  "win_home": 0.64, "margin": 4.8, "total": 226.9}]}))
    (data / "players.json").write_text(json.dumps([{"id": "1", "name": "A <B>", "team": "ATL", "gp": 10, "ppg": 20.0, "rpg": 5, "apg": 4},
                                                   {"id": "2", "name": "C", "team": "ATL", "gp": 2}]))
    monkeypatch.setattr(seo, "SITE", data)
    monkeypatch.setattr(seo, "WEB", tmp_path)
    (tmp_path / "s" / "g").mkdir(parents=True)
    (tmp_path / "s" / "g" / "old.html").write_text("x")
    assert seo.write() == 3
    g = (tmp_path / "s" / "g" / "9.html").read_text()
    assert "Atlanta Hawks win 64%" in g and 'href="../../#/game/9"' in g and "og:title" in g
    assert "A &lt;B&gt;" in (tmp_path / "s" / "p" / "1.html").read_text() and not (tmp_path / "s" / "p" / "2.html").exists()
    assert not (tmp_path / "s" / "g" / "old.html").exists()
    assert "s/p/1.html" in (tmp_path / "sitemap.xml").read_text() and "Sitemap:" in (tmp_path / "robots.txt").read_text()
    import re
    for f, kind in (("s/g/9.html", "SportsEvent"), ("s/p/1.html", "ProfilePage")):
        h = (tmp_path / f).read_text()
        blob = re.search(r'<script type="application/ld\+json">(.*?)</script>', h, re.S).group(1)
        d = json.loads(blob)
        assert d["@context"] == "https://schema.org" and d["@type"] == kind and "</" not in blob
        assert 'http-equiv="Content-Security-Policy"' in h
    assert json.loads(re.search(r'ld\+json">(.*?)</script>', (tmp_path / "s/p/1.html").read_text()).group(1))["mainEntity"]["name"] == "A <B>"
