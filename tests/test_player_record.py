"""The download of every player projection with its result (pipeline/player_record.py)."""
import csv

import pandas as pd

import pipeline.vsmarket as V
from model.players import over_prob
from pipeline import player_record as R

DISP = {"pts": 2.0, "reb": 1.4, "ast": 1.3, "tpm": 1.2, "pra": 2.5}


def player(i, name, **kw):
    return {"id": i, "name": name, "min": 30.0, "pts": 20.0, "reb": 5.0, "ast": 4.0, "tpm": 2.0, "pra": 29.0, "p_play": 1.0, "disp": DISP,
            "rng": {"pts": [10, 31]}, **kw}


def game(gid, day, home, away):
    return {"game_id": gid, "tip": f"{day}T23:00Z", "home": "HOU", "away": "LAL", "payload": {"day": day, "players": {"home": home, "away": away}}}


def test_one_row_a_player_in_a_fixed_order_with_what_he_did(tmp_path, monkeypatch):
    f = tmp_path / "espn.csv"
    f.write_text("fetched_at,game_id,player,stat,line,book,over,under\n2026-12-20T20:00:00+00:00,2,A B,pts,18.5,DraftKings,1.9,1.9\n"
                 "2026-12-20T22:00:00+00:00,2,A B,pts,19.5,DraftKings,1.9,1.9\n2026-12-20T23:30:00+00:00,2,A B,pts,30.5,DraftKings,1.9,1.9\n")
    monkeypatch.setattr(V, "LINES", tmp_path / "none.csv")
    monkeypatch.setattr(V, "ESPN_LINES", f)
    games = [game("2", "2026-12-20", [player("7", "A B"), player("8", "C D", p_play=0.4)], [player("9", "E F", out=True)]),
             game("1", "2026-12-19", [], [player("7", "A B")])]
    box = pd.DataFrame([{"game_id": "2", "player_id": "7", "min": 33.0, "pts": 24, "reb": 6, "ast": 3, "tpm": 1},
                        {"game_id": "1", "player_id": "7", "min": 28.0, "pts": 11, "reb": 2, "ast": 9, "tpm": 3}])
    out = tmp_path / "x" / "player_record.csv"
    assert R.write(games, box, out) == {"rows": 3, "games": 2, "since": "2026-12-19", "to": "2026-12-20"}
    text = out.read_text()
    rows = list(csv.DictReader(text.splitlines()))
    assert [(r["game_id"], r["player"], r["team"], r["opp"], r["home"]) for r in rows] == [("1", "A B", "LAL", "HOU", "0"), ("2", "A B", "HOU", "LAL", "1"), ("2", "C D", "HOU", "LAL", "1")]
    ab, cd = rows[1], rows[2]
    assert (ab["played"], ab["our_pts"], ab["pts"], ab["pra"], ab["pts_low"], ab["pts_high"]) == ("1", "20.0", "24", "33", "10", "31")
    assert float(ab["pts_line"]) == 19.5 and abs(float(ab["our_pts_over"]) - over_prob("pts", 19.5, 20.0, DISP)) < 0.001  # the last one before tip-off
    assert (cd["played"], cd["pts"], cd["our_chance_plays"], cd["pts_line"]) == ("0", "", "0.4", "")
    assert "draftkings" not in text.lower()  # the bookmakers stay unnamed
    first = text
    R.write(games + [game("3", "2026-12-21", [player("7", "A B")], [])], box, out)
    assert out.read_text().startswith(first)  # it only grows at the end


def test_nothing_finished_yet(tmp_path, monkeypatch):
    monkeypatch.setattr(V, "LINES", tmp_path / "none.csv")
    monkeypatch.setattr(V, "ESPN_LINES", tmp_path / "none.csv")
    assert R.write([], pd.DataFrame(columns=["game_id", "player_id", "min"]), tmp_path / "p.csv") is None


def test_said_and_came_counts_only_what_stood_at_tip_off():
    said = [{"line": 19.5, "over": 0.55}, {"line": 24.5, "over": 0.24}]
    a = player("7", "A B", lines={"pts": said}, ctx={"szn": 18.0})
    doubt = player("8", "C D", p_play=0.6, lines={"pts": said}, ctx={"szn": 10.0})
    games = [game("2", "2026-12-20", [a, doubt], [player("9", "E F", out=True, lines={"pts": said})]),
             game("1", "2026-12-01", [a], [])]  # before today's rule for ranges and chances
    box = pd.DataFrame([{"game_id": "2", "player_id": "7", "min": 33.0, "pts": 24, "reb": 6, "ast": 3, "tpm": 1},
                        {"game_id": "2", "player_id": "8", "min": 20.0, "pts": 33, "reb": 1, "ast": 1, "tpm": 0},
                        {"game_id": "1", "player_id": "7", "min": 28.0, "pts": 11, "reb": 2, "ast": 9, "tpm": 3}])
    got = R.said_and_came(games, box)
    assert got["points"] == {"n": 3, "ours": round((4 + 13 + 9) / 3, 2), "season": round((6 + 23 + 7) / 3, 2)}
    assert got["ranges"] == {"n": 2, "inside": 0.5}  # 24 is inside 10 to 31, 33 is not; the game of 1 December is not counted
    assert (got["chances"]["n"], got["chances"]["games"]) == (2, 1)  # nobody in doubt
    assert got["chances"]["bands"] == [{"p": 0.24, "hit": 0.0, "n": 1}, {"p": 0.55, "hit": 1.0, "n": 1}]


def test_said_and_came_with_nothing_to_count():
    assert R.said_and_came([], pd.DataFrame(columns=["game_id", "player_id", "min"])) == {"points": None, "ranges": None, "chances": None}
