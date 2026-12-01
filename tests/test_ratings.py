import pandas as pd

from pipeline.player_pages import ratings


def _rows(n=30):
    r = []
    for i in range(n):
        r.append({"pid": str(i), "min": 300, "fgm": 50, "fga": 100, "tpm": i, "tpa": 3 * i + 10, "ftm": 20, "fta": 25,
                  "reb": 10 + i, "ast": 40, "tov": 15, "stl": 5, "blk": 5})
    r.append({"pid": "few", "min": 40, "fgm": 4, "fga": 8, "tpm": 3, "tpa": 4, "ftm": 1, "fta": 1, "reb": 2, "ast": 1, "tov": 1, "stl": 0, "blk": 0})
    return pd.DataFrame(r)


def test_ratings_rank_and_range():
    out = ratings(_rows())
    assert out["29"]["reb"] > out["0"]["reb"] and out["29"]["threes"] > out["0"]["threes"]
    assert all(1 <= v[k] <= 99 for v in out.values() for k in ("threes", "inside", "ft", "reb", "play", "def"))
    assert out["29"]["ranked"] and not out["few"]["ranked"]


def test_small_samples_are_shrunk():
    out = ratings(_rows())
    assert out["few"]["threes"] < 99  # 3 of 4 from three is not elite on 4 attempts


def test_too_few_players_gives_nothing():
    assert ratings(_rows(5)) == {}
