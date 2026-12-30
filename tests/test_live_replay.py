"""The replay that judges every model idea must be the model visitors see (craft bar K5, plan 2026-12-30).

player_engine.lock_side is the replay's pre-game projection, player_engine.project_game the live one. Both are run here on this
season's real games, from the same state and the same inputs, for every team. The live path rounds to 0.1 up to four times,
which can move a number by 0.2 at most and has no direction; anything larger, or a lean one way, is a real difference."""
import random
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from model import engine, player_engine as PE  # noqa: E402
from pipeline import store  # noqa: E402

STATS = ("min", "pts", "reb", "ast", "tpm", "pra")
ROUNDING, LEAN = 0.2, 0.02


@pytest.fixture(scope="module")
def world():
    games, players = store.load_games(), store.load_players()
    if not len(games):
        pytest.skip("no stored games")
    cur = int(games.season.max())
    games = games[games.season == cur]
    if len(games) < 100:
        pytest.skip("too early in the season")
    players = players[players.game_id.astype(str).isin(set(games.game_id.astype(str)))]
    c = engine.build_context(games, players, [], stints=store.load_stints(cur))
    c.events = store.load_events(cur)
    pt, pe, disp, *_ = PE.walk(c, players, {}, cur)
    return pt, disp


def both_paths(pt, disp, seed=5):
    """[(player id, live row, replay row)] for 15 made-up games between all 30 teams, a different injury report for each."""
    rnd, teams, out = random.Random(seed), sorted(t for t in pt.team_games if pt.team_games[t] > 5), []
    rnd.shuffle(teams)
    for home, away in zip(teams[::2], teams[1::2]):
        sts, inj = {}, {}
        for team in (home, away):  # everyone the team has had this season, so also players out for weeks
            sts[team] = {pid: s for pid in sorted(p for p, q in pt.p.items() if q["team"] == team)
                         for s in [rnd.choices(["Out", "Doubtful", "Questionable", "Probable", None], [9, 3, 6, 4, 78])[0]] if s}
            inj[team] = [{"player_id": pid, "status": s, "weight": round(1 - PE.LOCK_PLAY[s], 3), "play": PE.LOCK_PLAY[s],
                          "min_ratio": PE.LOCK_MIN_RATIO.get(s)} for pid, s in sts[team].items()]
        margin = rnd.gauss(0, 7)
        ctx = {sd: {"b2b": rnd.random() < .2, "missing": round(rnd.random() * .3, 3)} for sd in ("home", "away")}
        live = PE.project_game(pt, {}, disp, {"home": home, "away": away}, ctx, inj, {}, exp_margin=margin)
        for side, team, opp in (("home", home, away), ("away", away, home)):
            rep, _ = PE.lock_side(pt, team, opp, side == "home", ctx[side]["b2b"], ctx[side]["missing"], {}, sts[team], exp_margin=margin)
            a, b = {r["id"]: r for r in live[side] if not r["out"]}, {r["id"]: r for r in rep}
            assert set(a) == set(b), f"{team}: the two paths disagree on who is in the projection"
            out += [(pid, a[pid], b[pid]) for pid in sorted(a)]
    return out


def test_the_live_and_replay_paths_give_the_same_projection(world):
    pt, disp = world
    rows = both_paths(pt, disp)
    assert len(rows) >= 200
    for st in STATS:
        d = [a[st] - b["proj"][st] for _, a, b in rows]
        far = [(a["name"], a[st], round(b["proj"][st], 2)) for _, a, b in rows if abs(a[st] - b["proj"][st]) > ROUNDING]
        assert not far, f"{st}: {len(far)} of {len(rows)} differ by more than rounding, first {far[:3]}"
        assert abs(sum(d) / len(d)) <= LEAN, f"{st} leans one way by {sum(d) / len(d):+.3f}"
    assert all(abs(a["p_play"] - b["p_play"]) < 0.0011 for _, a, b in rows), "the chance he plays differs"
