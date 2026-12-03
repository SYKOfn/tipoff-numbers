"""Top 3 tonight: each player's chance to lead the whole night in points, rebounds, assists and threes.

Each player's stat is drawn from the same negative binomial as the player ranges (mean = projection, variance =
disp x mean), times a draw for whether he plays (p_play). The chance to lead is the share of simulated nights in
which he tops every other player on the slate (ties split at random). The list is ranked by that chance.

Checked on 23 frozen nights (2026-11 to 2026-12-02): the actual leader was in the top 3 about as often as the chances
said (points 10 vs 9.5 said, rebounds 12 vs 10.2, assists 10 vs 9.0, threes 5 vs 6.1). Scored nightly in public by
score(): the same simulation on each finished night's frozen projections against the box scores.
"""
import json

import numpy as np

STATS = ("pts", "reb", "ast", "tpm")
# median player dispersion on frozen 2026-27 rows, for the few rows stored without one
DISP0 = {"pts": 3.26, "reb": 1.42, "ast": 1.32, "tpm": 1.22}
N_SIM = 20000


def _pool(payloads):
    out = []
    for p in payloads:
        for sd in ("home", "away"):
            for x in (p.get("players") or {}).get(sd) or []:
                pp = 1.0 if x.get("p_play") is None else float(x["p_play"])
                if not x.get("out") and pp >= 0.2:
                    out.append({**x, "_pp": pp, "_team": (p.get(sd) or {}).get("abbr")})
    return out


def chances(pool, stat, n=N_SIM, seed=0):
    """Chance each player in the pool leads the night in this stat."""
    if not pool:
        return np.array([])
    rng = np.random.default_rng(seed)
    mu = np.array([max(float(x.get(stat) or 0), 0.05) for x in pool])
    d = np.array([max(float(((x.get("disp") or {}) if isinstance(x.get("disp"), dict) else {}).get(stat) or DISP0[stat]), 1.02)
                  for x in pool])
    pp = np.array([x["_pp"] for x in pool])
    sim = rng.negative_binomial((mu / (d - 1))[:, None], (1 / d)[:, None], size=(len(pool), n)).astype(float)
    sim *= rng.random(sim.shape) < pp[:, None]
    sim += rng.random(sim.shape) * 1e-3  # split ties at random
    return np.bincount(sim.argmax(0), minlength=len(pool)) / n


def tonight(payloads, n=N_SIM):
    """{stat: [{id, name, team, v, p}] x3} for one slate, ranked by chance to lead."""
    pool = _pool(payloads)
    out = {}
    for i, s in enumerate(STATS):
        c = chances(pool, s, n, seed=i)
        out[s] = [{"id": pool[j].get("id"), "name": pool[j].get("name"), "team": pool[j]["_team"],
                   "v": round(float(pool[j].get(s) or 0), 1), "p": round(float(c[j]), 3)} for j in np.argsort(-c)[:3]]
    return out if pool else None


def score(nights, box, cache_path, n=4000):
    """Finished nights only: for each stat, nights scored, nights the leader was in our top 3 and the chances we gave
    those top 3 (the hits expected). nights = {day: [frozen payloads]}, box = box scores (game_id, player_id, min,
    stats). Each night is simulated once and cached."""
    cache = json.loads(cache_path.read_text()) if cache_path.exists() else {}
    played = box[box["min"].fillna(0) > 0]
    gids_done = set(played["game_id"].astype(str))
    for day, pays in sorted(nights.items()):
        if day in cache or len(pays) < 2 or not all(str(p.get("id")) in gids_done for p in pays):
            continue
        act = played[played["game_id"].astype(str).isin({str(p.get("id")) for p in pays})]
        pool = _pool(pays)
        row = {}
        for i, s in enumerate(STATS):
            c = chances(pool, s, n, seed=i)
            top = np.argsort(-c)[:3]
            lead = set(act.loc[act[s] == act[s].max(), "player_id"].astype(str))
            row[s] = [int(bool(lead & {str(pool[j].get("id")) for j in top})), round(float(c[top].sum()), 3)]
        cache[day] = row
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(json.dumps(cache, sort_keys=True))
    return {s: {"n": len(cache), "hits": sum(r[s][0] for r in cache.values()),
                "said": round(sum(r[s][1] for r in cache.values()), 1)} for s in STATS} if cache else None
