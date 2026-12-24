import numpy as np
import pandas as pd

from pipeline import nights

DISP = {"pts": 3.2, "reb": 1.45, "ast": 1.32, "tpm": 1.22}


def row(i, pts, reb, ast, tpm=1.5, **k):
    return {"id": str(i), "name": f"P{i}", "pos": "G", "pts": pts, "reb": reb, "ast": ast, "tpm": tpm, "min": 30, "disp": DISP, "p_play": 1.0, "started": 1, **k}


def test_joint_matches_a_simulation_and_the_independent_case():
    p = [0.8, 0.45, 0.3]
    two, three = nights.joint(p, (0, 0, 0))
    assert abs(three - 0.8 * 0.45 * 0.3) < 1e-6
    rng = np.random.default_rng(0); f = rng.normal(size=400000); hits = []
    for pi, li in zip(p, nights.LOAD):
        hits.append(li * f + np.sqrt(1 - li * li) * rng.normal(size=400000) > nights._ND.inv_cdf(1 - pi))
    n = np.sum(hits, axis=0); two, three = nights.joint(p)
    assert abs(two - np.mean(n >= 2)) < 0.004 and abs(three - np.mean(n == 3)) < 0.004


def test_first_basket_adds_to_one_and_follows_early_shots():
    five = lambda k: [row(k + i, 15, 5, 4) for i in range(5)]
    fb = nights.first_basket({"home": five(0), "away": five(5)}, {"0": (40.0, 80.0), "1": (40.0, 4.0)})
    assert abs(sum(fb.values()) - 1) < 0.01 and fb["0"] > fb["2"] > fb["1"]


def test_attach_uses_the_listed_five_and_skips_players_who_are_out():
    proj = {"home": [row(i, 20 - i, 5, 4) for i in range(7)] + [row(9, 30, 12, 8, out=True)], "away": [row(20 + i, 15, 5, 4) for i in range(6)]}
    nights.attach(proj, {}, {"home": ["0", "1", "2", "3", "6"], "away": None})
    fb = [r["id"] for r in proj["home"] if "fb" in r.get("big", {})]
    assert fb == ["0", "1", "2", "3", "6"] and "big" not in proj["home"][-1]
    b = nights.big(row(1, 24, 12, 9))
    assert b["dd"] > b["td"] > 0 and b["dd"] > nights.big(row(1, 12, 5, 3))["dd"]


def test_early_history_and_page():
    ev = pd.DataFrame([{"game_id": "g1", "t": t, "side": "home", "kind": "fg", "pid": p, "made": m} for t, p, m in ((5, "0", 0), (9, "1", 1), (20, "0", 1))])
    pl = pd.DataFrame([{"game_id": "g1", "player_id": p, "season": 2027, "starter": 1, "min": 30, "pts": 12, "reb": 11, "ast": 3, "tpm": 5} for p in ("0", "1")])
    hist, firsts = nights.early_history(ev, pl)
    assert hist["0"] == (1.0, 2.0) and firsts == {"0": [0, 1], "1": [1, 1]}
    proj = {"home": [row(i, 20, 9, 8) for i in range(5)], "away": [row(20 + i, 15, 5, 4) for i in range(5)]}
    nights.attach(proj, hist)
    g = {"game_id": "g2", "date": "2026-12-25T17:00Z", "home": "NY", "away": "BOS"}
    d = nights.build("2026-12-25", [(g, {"players": proj})], pl, ev, "/nonexistent")
    dd = next(c for c in d["cats"] if c["k"] == "dd")["rows"]
    assert dd[0]["p"] >= dd[-1]["p"] and next(r for r in dd if r["id"] == "0")["seen"] == [1, 1]
    assert len(d["games"][0]["fb"]["home"]) == 5 and d["games"][0]["listed"] is False


def test_own_history_lifts_forty_point_nights():
    pl = pd.DataFrame([{"player_id": "1", "min": 35, "pts": 42 if i % 2 else 25, "tpm": 1} for i in range(40)] + [{"player_id": "2", "min": 30, "pts": 20, "tpm": 1}] * 40)
    own = nights.own_rates(pl)
    r = row(1, 29, 8, 7)
    assert 0.35 < own["1"]["p40"] < 0.5 and own["2"]["p40"] < 0.01
    assert nights.big(r, own["1"])["p40"] > nights.big(r)["p40"] > nights.big(r, own["2"])["p40"]
