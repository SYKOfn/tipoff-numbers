"""Backlog 10 (research switch player_engine.REPLACE, default off): who replaces whom.

When a rotation player is out, his minutes go to teammates by measured replacement shares instead of in proportion
to their usual minutes. Share of teammate i when j sits: how much more i is on the floor in j's usual minutes
(48 one-minute bins of regulation, j's average occupancy as weights) in games j missed than in games j played,
over the team's play-by-play lineups (data/history/stints_*.csv), walk-forward: only games before that day.
Each share is shrunk toward the proportional split with weight n/(n+K), n = team games with him out."""
from collections import defaultdict

import numpy as np

K = 10.0
WINDOW = 15  # a game counts as "him out" when he played for the team within its previous 15 games (pt.rotation)


def occupancy(d, ids_col):
    """{pid: 48 minute-bins of court time (0..1)} for one side of one game's stints."""
    occ = {}
    for per, st, dur, ids in zip(d["period"], d["start"], d["dur"], d[ids_col]):
        if per > 4 or not dur or dur <= 0 or not isinstance(ids, str):
            continue
        s0, s1 = float(st), min(float(st) + float(dur), 2880.0)  # start: seconds since tip-off
        b0, b1 = int(s0 // 60), min(int(np.ceil(s1 / 60.0)), 48)
        for pid in ids.split(";"):
            v = occ.get(pid)
            if v is None:
                v = occ[pid] = np.zeros(48, dtype=np.float32)
            for b in range(b0, b1):
                ov = min(s1, (b + 1) * 60.0) - max(s0, b * 60.0)
                if ov > 0:
                    v[b] += ov / 60.0
    return occ


class Tracker:
    def __init__(self, stints):
        self.by_gid = {}
        if stints is not None and len(stints):
            for gid, d in stints.groupby(stints["game_id"].astype(str), sort=False):
                self.by_gid[gid] = d
        self.n = defaultdict(int)  # team -> games stored
        self.pl = defaultdict(lambda: defaultdict(lambda: ([], [])))  # team -> pid -> (game idx, vecs)
        self.pending = []

    def add(self, gid, day, home, away):
        d = self.by_gid.pop(str(gid), None)
        if d is not None:
            self.pending.append((day, d, home, away))

    def flush_before(self, day=None):
        keep = []
        for it in self.pending:
            if day is not None and it[0] >= day:
                keep.append(it)
                continue
            _, d, home, away = it
            for team, col in ((home, "home_ids"), (away, "away_ids")):
                t = self.n[team]
                for pid, v in occupancy(d, col).items():
                    a = self.pl[team][pid]
                    a[0].append(t)
                    a[1].append(v)
                self.n[team] += 1
        self.pending = keep

    def shares(self, team, j, present):
        """({i: measured share}, n games with j out) over the present teammates; ({}, 0) when unmeasured."""
        pj = self.pl.get(team, {}).get(j)
        if not pj or not pj[0]:
            return {}, 0
        jg = np.asarray(pj[0])
        u = np.mean(np.asarray(pj[1], dtype=np.float64), axis=0)
        played = set(pj[0])
        nt = self.n[team]
        jout = set()
        for t in range(int(jg[0]) + 1, nt):
            if t not in played and np.any((jg >= t - WINDOW) & (jg < t)):
                jout.add(t)
        if not jout:
            return {}, 0
        r = {}
        for i in present:
            pi = self.pl[team].get(i)
            if not pi or not pi[0]:
                continue
            dv = (np.asarray(pi[1], dtype=np.float64) * u).sum(axis=1)
            o = [x for t, x in zip(pi[0], dv) if t in jout]
            n_ = [x for t, x in zip(pi[0], dv) if t in played]
            if o and n_:
                r[i] = max(float(np.mean(o) - np.mean(n_)), 0.0)
        tot = sum(r.values())
        if tot <= 0:
            return {}, len(jout)
        return {i: v / tot for i, v in r.items()}, len(jout)


def deltas(pt, team, present, absent):
    """Minutes change per present pid: freed minutes of each absent rotation player moved from the proportional
    split to the shrunk measured one (sums to zero)."""
    tr = getattr(pt, "rep", None)
    rot = pt.rotation(team)
    present = [p for p in present if p in rot]
    if tr is None or not present:
        return {}
    recent = list(pt.team_hist[team])[-5:]
    avail_of = lambda k: (sum(k in s for s in recent) / len(recent)) if recent else 1.0
    base = sum(rot[p] for p in present) or 1.0
    out = defaultdict(float)
    for j in absent:
        if j not in rot:
            continue
        mj = rot[j] * avail_of(j)
        if mj <= 0:
            continue
        s, n = tr.shares(team, j, present)
        if not s:
            continue
        w = n / (n + K)
        for p in present:
            out[p] += mj * w * (s.get(p, 0.0) - rot[p] / base)
    return out
