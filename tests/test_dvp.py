import pandas as pd

from pipeline import dvp


def test_dvp_ranks_what_each_defence_allows_by_position():
    games = pd.DataFrame([{"game_id": "1", "day": "2026-12-01", "home": "AAA", "away": "BBB"},
                          {"game_id": "2", "day": "2026-12-02", "home": "CCC", "away": "AAA"}])
    box = pd.DataFrame([
        {"game_id": "1", "team": "BBB", "name": "G1", "pos": "G", "min": 30, "pts": 30, "reb": 4, "ast": 6, "tpm": 4},
        {"game_id": "1", "team": "AAA", "name": "G2", "pos": "PG", "min": 30, "pts": 10, "reb": 2, "ast": 3, "tpm": 1},
        {"game_id": "2", "team": "CCC", "name": "C1", "pos": "C", "min": 25, "pts": 12, "reb": 11, "ast": 1, "tpm": 0},
        {"game_id": "2", "team": "AAA", "name": "F1", "pos": "SF", "min": 0, "pts": 0, "reb": 0, "ast": 0, "tpm": 0},
        {"game_id": "2", "team": "AAA", "name": "C2", "pos": "C", "min": 10, "pts": 4, "reb": 2, "ast": 0, "tpm": 0}])
    d = dvp.build(box, games, 2027)
    assert d["teams"]["AAA"]["G"]["pts"] == [30.0, 1] and d["teams"]["BBB"]["G"]["pts"] == [10.0, 2]
    assert d["teams"]["AAA"]["C"]["reb"] == [11.0, 1] and "F" not in d["teams"].get("CCC", {})  # 0-minute rows ignored
    # attack: made a game over the team's own games (a position it did not use that night counts as 0), rank, share
    assert d["attack"]["AAA"]["G"]["pts"] == [5.0, 2, 71] and d["attack"]["AAA"]["C"]["pts"] == [2.0, 2, 29]
    assert d["attack"]["BBB"]["G"]["ast"] == [6.0, 1, 100] and d["attack"]["CCC"]["C"]["reb"] == [11.0, 1, 100]
    assert d["recent"]["AAA"]["G"][0][:4] == ["G1", "BBB", "2026-12-01", 30]


def test_archive_alt_one_row_per_rung(tmp_path, monkeypatch):
    from datetime import datetime, timezone
    import pandas as pd
    from pipeline import oddsapi
    monkeypatch.setattr(oddsapi, "ALT_DIR", tmp_path)
    mk = lambda b, pr: {"key": b, "markets": [{"key": "player_points_alternate", "outcomes": [
        {"name": "Over", "description": "A B", "point": 24.5, "price": pr}, {"name": "Under", "description": "A B", "point": 24.5, "price": 1.7}]}]}
    ev = {"bookmakers": [mk("fanduel", 2.1), mk("draftkings", 2.3), mk("betmgm", 2.0)]}
    for ph in ("alt", "alt_lock"):
        oddsapi.archive_alt(ev, {"game_id": "1", "day": "2026-12-05"}, datetime(2026, 12, 5, tzinfo=timezone.utc), ph)
    d = pd.read_csv(tmp_path / "2026-12-05.csv.gz")
    assert len(d) == 2 and d.iloc[0][["median", "low", "high", "books", "best_book"]].tolist() == [2.1, 2.0, 2.3, 3, "draftkings"]
