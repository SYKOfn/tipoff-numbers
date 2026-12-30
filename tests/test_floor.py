import pandas as pd

from model import onfloor as OF


def test_on_floor_tables_split_a_players_numbers_by_teammate():
    st = pd.DataFrame([{"game_id": "1", "period": 1, "start": 0.0, "dur": 600.0, "h_pts": 2, "a_pts": 0, "home_ids": "a;b", "away_ids": "x;y"},
                       {"game_id": "1", "period": 1, "start": 600.0, "dur": 300.0, "h_pts": 3, "a_pts": 0, "home_ids": "a;c", "away_ids": "x;y"}])
    ev = pd.DataFrame([{"game_id": "1", "t": 100.0, "kind": "fg", "pid": "a", "made": 1, "val": 2, "ast": "b"},
                       {"game_id": "1", "t": 700.0, "kind": "fg", "pid": "a", "made": 1, "val": 3, "ast": None},
                       {"game_id": "1", "t": 710.0, "kind": "dreb", "pid": "a", "made": 0, "val": 0, "ast": None},
                       {"game_id": "1", "t": 720.0, "kind": "ft", "pid": "a", "made": 0, "val": 1, "ast": None}])
    tot, mt = OF.game_tables(st, ev)
    a = tot[tot.pid == "a"].iloc[0]
    assert (a.dur, a.pts, a.reb) == (900.0, 5, 1) and tot[tot.pid == "b"].iloc[0].ast == 1
    with_b = mt[(mt.pid == "a") & (mt.mate == "b")].iloc[0]
    assert (with_b.dur, with_b.pts) == (600.0, 2)                      # only the minutes they shared
    assert mt[(mt.pid == "a") & (mt.mate == "c")].iloc[0].pts == 3 and not len(mt[(mt.pid == "a") & (mt.mate == "x")])  # opponents are not teammates


def _floor(pair_secs=9000.0):
    f = OF.Floor(None, pd.DataFrame())
    f.cum[("a", "T")] = OF.np.array([20000.0, 300.0, 100.0, 60.0])          # all his minutes: 60 assists
    f.pair[("a", "b", "T")] = OF.np.array([pair_secs, 135.0, 45.0, 9.0])     # with b on the floor: far fewer assists a minute
    f.usual["T"] = {"b": 30.0}
    return f


def test_floor_factor_rises_when_the_teammate_he_assists_more_without_sits():
    f = _floor()
    out = f.factors("T", {"a": 32.0})                 # b is not in tonight's list: out
    assert out["a"]["ast"] > 0.1 and abs(out["a"]["pts"]) < 0.05
    assert f.factors("T", {"a": 32.0, "b": 30.0}) == {}                      # b plays his usual minutes: nothing changes
    assert _floor(pair_secs=3000.0).factors("T", {"a": 32.0}) == {}          # too few shared minutes to say


def test_floor_is_live_for_assists_only_and_scales_only_the_named_stat(monkeypatch):
    from model import player_engine as PE

    class PT:
        floor = _floor()
    p = {"min": 32.0, "pts": 20.0, "reb": 6.0, "ast": 5.0, "pra": 31.0}
    assert PE.FLOOR == {"ast": 0.37}                                          # the approved setting: assists only
    monkeypatch.setattr(PE, "FLOOR", {})
    assert PE.floor_apply(PT, "T", [("a", p)]) == {} and p["ast"] == 5.0      # switched off: nothing moves
    monkeypatch.setattr(PE, "FLOOR", {"ast": 0.37})
    PE.floor_apply(PT, "T", [("a", p)])
    assert p["ast"] > 5.0 and p["pts"] == 20.0 and abs(p["pra"] - (26.0 + p["ast"])) < 1e-9
