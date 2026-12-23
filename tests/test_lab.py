"""The Lab's data (pipeline/lab.py) and the Cup final's place in the standings."""
import pandas as pd

from model.features import is_cup_final
from pipeline import lab


def _game(i, home, away, hp, ap, **k):
    box = {f"{s}_{c}": v for s in "ha" for c, v in dict(fgm=40, fga=88, tpm=12, tpa=36, ftm=18, fta=22, oreb=10, reb=44, ast=25, tov=13).items()}
    return {"game_id": str(i), "day": f"2026-11-{10 + i:02d}", "season": 2027, "stype": 2, "home": home, "away": away, "home_pts": hp, "away_pts": ap, "ot": 0, **box, **k}


def test_cup_final_does_not_count():
    assert is_cup_final({"game_id": "401909456", "season": 2027, "stype": 2, "day": "2026-12-11", "neutral": 1})
    assert is_cup_final({"game_id": "9", "season": 2028, "stype": 2, "day": "2027-12-14", "neutral": 1})
    assert not is_cup_final({"game_id": "9", "season": 2028, "stype": 2, "day": "2027-12-14", "neutral": 0})
    assert not is_cup_final({"game_id": "9", "season": 2027, "stype": 2, "day": "2026-11-05", "neutral": 1})


def test_team_rates_are_per_100_possessions():
    g = pd.DataFrame([_game(1, "BOS", "NY", 110, 100), _game(2, "NY", "BOS", 105, 99)])
    d = lab.team_rows(g)
    assert len(d) == 4 and abs(d.poss.iloc[0] - (88 - 10 + 13 + .44 * 22)) < 1e-9
    b = lab.team_rates(d[d.team == "BOS"])
    assert (b["w"], b["l"], b["gp"]) == (1, 1, 2)
    assert abs(b["ortg"] - 100 * 209 / (2 * d.poss.iloc[0])) < 0.06
    assert b["efg"] == b["d_efg"] == round(100 * 46 / 88, 1) and b["orb"] == round(100 * 10 / 44, 1)


def test_lineups_split_on_and_off():
    g = pd.DataFrame([_game(1, "BOS", "NY", 110, 100)])
    five, sub, opp = "1;2;3;4;5", "1;2;3;4;6", "11;12;13;14;15"
    st = pd.DataFrame([dict(game_id="1", period=1, start=0, dur=60 * 65, h_pts=80, a_pts=60, home_ids=five, away_ids=opp),
                       dict(game_id="1", period=2, start=0, dur=60 * 65, h_pts=30, a_pts=40, home_ids=sub, away_ids=opp)])
    out, oo = lab.lineups(st, g)
    assert [u[0] for u in out["BOS"]["units"]] == [["1", "2", "3", "4", "5"], ["1", "2", "3", "4", "6"]]
    on, off = oo[("BOS", "5")]
    assert on > 0 > off and ("BOS", "1") not in oo  # he never sat, so there is no "off"
