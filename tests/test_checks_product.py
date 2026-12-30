"""The product safety net catches each fault that once reached the live site."""
import json

import pipeline.checks as C


def site(tmp_path, monkeypatch, color="#007A33", gid="401900001", name="Real Player", pts=20, rng=(12, 30)):
    d = tmp_path / "site" / "data"
    (d / "game").mkdir(parents=True)
    (d / "teams.json").write_text(json.dumps([{"abbr": "BOS", "color": color}]))
    rows = [{"name": name if i == 0 else f"Real {i}", "pts": pts, "rng": {"pts": list(rng)}} for i in range(60)]
    (d / "game" / f"{gid}.json").write_text(json.dumps({"kind": "estimate", "players": {"home": rows, "away": []}}))
    monkeypatch.setattr(C, "SITE", d)
    monkeypatch.setattr(C, "_real_names", lambda: {"Real Player"} | {f"Real {i}" for i in range(60)})
    return d


def test_clean_site_passes(tmp_path, monkeypatch):
    site(tmp_path, monkeypatch)
    assert C.product_checks([]) == []


def test_catches_each_fault(tmp_path, monkeypatch):
    site(tmp_path, monkeypatch, color="")
    assert any("team colours" in f for f in C.product_checks([]))


def test_catches_demo_game(tmp_path, monkeypatch):
    site(tmp_path, monkeypatch, gid="500003924")
    assert any("demo game" in f for f in C.product_checks([]))


def test_catches_fake_players(tmp_path, monkeypatch):
    site(tmp_path, monkeypatch)
    monkeypatch.setattr(C, "_real_names", lambda: {"Somebody Else"})
    assert any("real box scores" in f for f in C.product_checks([]))


def test_catches_range_miss(tmp_path, monkeypatch):
    site(tmp_path, monkeypatch, pts=40, rng=(12, 30))
    assert any("outside his range" in f for f in C.product_checks([]))


def test_a_file_on_its_way_to_githubs_limit_is_reported(tmp_path):
    (tmp_path / "props").mkdir()
    (tmp_path / "props" / "big.csv").write_bytes(b"x" * 2_000_000)
    (tmp_path / "small.csv").write_bytes(b"x")
    assert C.big_files(tmp_path) == [] and C.big_files(tmp_path, warn_mb=1) == ["props/big.csv is 2 MB; GitHub refuses files over 100 MB"]
