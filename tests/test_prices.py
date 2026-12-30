"""The free feed's hidden prices (research/model_plan.md 2026-12-30): the side labelled, the line read at its price, the
chances through it, and only changes stored."""
import csv
import math
from datetime import datetime, timezone

import pytest

from model import players as P
from pipeline import espn_odds as E
from pipeline import vsmarket as V

NOW = datetime(2027, 1, 3, 22, 0, tzinfo=timezone.utc)


def item(ath, kind, line, dec, target=None):
    return {"type": {"name": kind}, "athlete": {"$ref": f"http://x/athletes/{ath}?lang=en"},
            "odds": {"total": {"value": f"{line}"}, "decimal": {"value": dec}},
            **({"current": {"target": {"value": target}}} if target else {})}


def test_the_n_plus_price_names_the_over():
    reply = {"items": [item(1, "Total Points", 20.5, 1.80), item(1, "Total Points", 20.5, 2.02), item(1, "Points Milestones", "21+", 2.02, 21.0),
                       item(1, "Total Points", 24.5, 3.1), item(1, "Total Points", 24.5, 1.35),       # an alternate, wider apart
                       item(2, "Total Rebounds", 7.5, 1.70, None), item(2, "Total Rebounds", 7.5, 2.15)]}  # no N+ price: first is the over
    assert sorted(E.props(reply, {"1": "A", "2": "B"})) == [("A", "pts", 20.5, 2.02, 1.80), ("B", "reb", 7.5, 1.70, 2.15)]


def test_no_price_where_the_listing_order_is_not_to_be_trusted():
    items = []
    for a in range(10, 22):  # twelve players whose N+ price sits on the second side
        items += [item(a, "Total Points", 20.5, 1.80), item(a, "Total Points", 20.5, 2.02), item(a, "Points Milestones", "21+", 2.02, 21.0)]
    items += [item(1, "Total Assists", 5.5, 1.70), item(1, "Total Assists", 5.5, 2.15)]
    out = {(n, s): v for n, s, *v in E.props({"items": items}, {})}
    assert out[("1", "ast")] == [5.5, "", ""] and out[("10", "pts")] == [20.5, 2.02, 1.80]


def player(**kw):
    disp = {"pts": 2.0, "reb": 1.4, "ast": 1.3, "tpm": 1.2, "pra": 2.5}
    return {"name": "A B", "out": False, "pts": 22.0, "reb": 7.0, "ast": 5.0, "tpm": 2.4, "pra": 34.0, "disp": disp, "lines": {}, "rng": {}, **kw}


def blend(tmp_path, monkeypatch, body, on=True):
    f = tmp_path / "espn.csv"
    f.write_text(body)
    monkeypatch.setattr(V, "LINES", tmp_path / "none.csv")
    monkeypatch.setattr(V, "ESPN_LINES", f)
    monkeypatch.setattr(V, "USE_PRICES", on)
    V._PIN.clear()
    r = player()
    V.blend_market({"home": [r]}, "9", NOW)
    V._PIN.clear()
    return r


HEAD = "fetched_at,game_id,player,stat,line,book,over,under\n"
ROWS = HEAD + "".join(f"2027-01-03T18:00:00+00:00,9,A B,{s},{ln},b,{o},{u}\n" for s, ln, o, u in
                      (("pts", 21.5, 1.70, 2.15), ("reb", 7.5, 2.10, 1.74), ("ast", 4.5, 1.90, 1.90), ("tpm", 2.5, 2.2, 1.67), ("pra", 33.5, 1.8, 2.0)))


def test_the_line_is_read_at_its_price(tmp_path, monkeypatch):
    lo = lambda o, u: math.log((1 / o) / (1 / u))
    r, off = blend(tmp_path, monkeypatch, ROWS), blend(tmp_path, monkeypatch, ROWS, on=False)
    assert off["pts"] == round(0.25 * 22 + 0.75 * 21.5, 1) and off["reb"] == 7.2 and "tpm" not in off["disp"].get("ch", {})
    assert r["pts"] == round(0.25 * 22 + 0.75 * (21.5 + 2.30 * lo(1.70, 2.15)), 1) > off["pts"]
    assert r["reb"] == round(0.5 * 7 + 0.5 * (7.5 + 1.35 * lo(2.10, 1.74)), 1) < off["reb"]
    assert r["ast"] == off["ast"] and r["tpm"] == 2.4                                       # even prices; threes are not blended
    assert r["pra"] == pytest.approx(34.0 + (r["pts"] - 22) + (r["reb"] - 7) + (r["ast"] - 5), abs=0.11)  # the parts still add up


def test_the_chance_at_the_main_line_is_a_quarter_ours(tmp_path, monkeypatch):
    r = blend(tmp_path, monkeypatch, ROWS)
    for st, ln, o, u in (("pts", 21.5, 1.70, 2.15), ("reb", 7.5, 2.10, 1.74), ("tpm", 2.5, 2.2, 1.67), ("pra", 33.5, 1.8, 2.0)):
        said, price = P.over_prob(st, ln, r[st], r["disp"]), (1 / o) / (1 / o + 1 / u)
        assert abs(said - price) < 0.06, (st, said, price)
        steps = [P.over_prob(st, k + 0.5, r[st], r["disp"]) for k in range(0, 60)]
        assert all(a >= b for a, b in zip(steps, steps[1:]))                                # never more likely at a higher number


def test_a_file_without_prices_still_works(tmp_path, monkeypatch):
    old = "fetched_at,game_id,player,stat,line,book\n2027-01-03T18:00:00+00:00,9,A B,pts,21.5,b\n2027-01-03T18:00:00+00:00,9,A B,tpm,2.5,b\n"
    r = blend(tmp_path, monkeypatch, old)
    assert r["pts"] == round(0.25 * 22 + 0.75 * 21.5, 1) and r["tpm"] == 2.4


def test_only_changes_are_stored(tmp_path):
    f = tmp_path / "l.csv"
    f.write_text("fetched_at,game_id,player,stat,line,book\n" + "".join(f"t{i},9,A,pts,{ln},b\n" for i, ln in enumerate([20.5, 20.5, 21.5, 21.5, 20.5, 20.5])))
    assert E.keep_changes(f, E.PROP_COLS, ("game_id", "player", "stat"), ("line", "over", "under"), 0.02) == (6, 3)
    rows = list(csv.DictReader(open(f)))
    assert [r["fetched_at"] for r in rows] == ["t0", "t2", "t4"] and rows[0]["over"] == "" and list(rows[0]) == E.PROP_COLS
    assert not E.moved(["20.5", "1.91", "1.87"], ["20.5", "1.92", "1.86"], 0.02) and E.moved(["20.5", "1.91", "1.87"], ["20.5", "1.95", "1.83"], 0.02)
    assert E.moved(["20.5", "", ""], ["20.5", "1.91", "1.87"], 0.02)                       # a price where there was none counts


def test_the_line_for_the_sum_moves_the_number_and_not_its_chances(tmp_path, monkeypatch):
    r = blend(tmp_path, monkeypatch, ROWS)
    parts = blend(tmp_path, monkeypatch, "".join(x for x in ROWS.splitlines(True) if ",pra," not in x))
    p = (1 / 1.8) / (1 / 1.8 + 1 / 2.0)
    assert parts["pra"] == pytest.approx(parts["pts"] + parts["reb"] + parts["ast"], abs=0.11)
    assert r["pra"] == pytest.approx(0.25 * parts["pra"] + 0.75 * (33.5 + 4.5 * math.log(p / (1 - p))), abs=0.06)
    assert (r["pts"], r["reb"], r["ast"], r["model"]["pra"]) == (parts["pts"], parts["reb"], parts["ast"], 34.0)
    monkeypatch.setattr(V, "PRA_W", 1.0)
    still = blend(tmp_path, monkeypatch, ROWS)  # our parts added up, the chances through the price as before
    for ln in (24.5, 33.5, 44.5):
        assert P.over_prob("pra", ln, r["pra"], r["disp"]) == pytest.approx(P.over_prob("pra", ln, still["pra"], still["disp"]), abs=0.002)
    assert abs(r["rng"]["pra"][0] - still["rng"]["pra"][0]) <= 1 and abs(r["rng"]["pra"][1] - still["rng"]["pra"][1]) <= 1
