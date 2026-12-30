"""Teammates on the floor (research/model_plan.md 2026-12-30): how a player produces in the minutes each teammate sits,
from stints and play-by-play, and what that says when a teammate's minutes change tonight.

game_tables(stints, events) -> per game, each player's seconds/points/rebounds/assists and the same with each teammate on.
factors(tot, mates, box, games, rows) -> for every projection row, f per stat = sum over teammates of
    [log rate with him off - log rate with him on] x (his usual minutes - his minutes tonight) / 48, earlier games only.
"""
import math

import numpy as np
import pandas as pd

ST = ("pts", "reb", "ast")
K = {"pts": 40.0, "reb": 16.0, "ast": 10.0}   # shrink, in expected units
MIN_SECS = 6000        # on and off the floor together, each, before a pair counts
USUAL_MIN = 12.0       # a teammate who matters: his average over the team's last 10 games
CHANGE = 0.05          # ignore changes under 5% of a game


def game_tables(st, ev):
    st = st[st.game_id.isin(set(ev.game_id))].reset_index(drop=True).reset_index().rename(columns={"index": "sid"})
    ev = ev[ev.game_id.isin(set(st.game_id))].sort_values("t", kind="stable")
    ev = pd.merge_asof(ev, st[["game_id", "start", "sid"]].sort_values("start"), left_on="t", right_on="start", by="game_id")
    sc = ev[ev.kind.isin(["fg", "ft"]) & (ev.made == 1)]
    rows = pd.concat([sc.assign(pts=sc.val.where(sc.kind == "fg", 1))[["sid", "pid", "pts"]],
                      ev[ev.kind.isin(["dreb", "oreb"])].assign(reb=1)[["sid", "pid", "reb"]],
                      sc[sc.ast.notna()].assign(pid=lambda d: d.ast, ast=1)[["sid", "pid", "ast"]]]).dropna(subset=["pid"]).fillna(0)
    rows["pid"] = rows.pid.astype(str)
    agg = rows.groupby(["sid", "pid"])[list(ST)].sum().reset_index()
    out_t, out_m = [], []
    for c in ("home_ids", "away_ids"):
        d = st[["sid", "game_id", "dur", c]].assign(pid=st[c].astype(str).str.split(";")).explode("pid").drop(columns=c)
        d = d.merge(agg, on=["sid", "pid"], how="left").fillna({s: 0 for s in ST})
        out_t.append(d.groupby(["game_id", "pid"])[["dur", *ST]].sum().reset_index())
        m = d.merge(d[["sid", "pid"]].rename(columns={"pid": "mate"}), on="sid")
        out_m.append(m[m.pid != m.mate].groupby(["game_id", "pid", "mate"])[["dur", *ST]].sum().reset_index())
    return pd.concat(out_t), pd.concat(out_m)


def _cum(tot, mates, box, games):
    key = box[["game_id", "player_id", "team"]].rename(columns={"player_id": "pid"}).astype(str).merge(games[["game_id", "date"]].astype({"game_id": str}), on="game_id")
    key["date"] = pd.to_datetime(key.date, utc=True)
    T = tot.astype({"game_id": str, "pid": str}).merge(key, on=["game_id", "pid"]).sort_values("date", kind="stable")
    M = mates.astype({"game_id": str, "pid": str, "mate": str}).merge(key, on=["game_id", "pid"]).sort_values("date", kind="stable")
    T[["c_dur", *["c_" + s for s in ST]]] = T.groupby(["pid", "team"])[["dur", *ST]].cumsum()
    M[["m_dur", *["m_" + s for s in ST]]] = M.groupby(["pid", "mate", "team"])[["dur", *ST]].cumsum()
    U = []  # each teammate's average minutes over the team's last 10 games, as it stood after each game
    T["season"] = T.date.dt.year + (T.date.dt.month >= 9)
    for (_, tm), x in T.groupby(["season", "team"]):
        pv = x.pivot_table(index="date", columns="pid", values="dur", aggfunc="sum").fillna(0).sort_index() / 60
        u = pv.rolling(10, min_periods=5).mean().stack().rename("usual").reset_index(); U.append(u[u.usual >= USUAL_MIN].assign(team=tm))
    return T, M, pd.concat(U).rename(columns={"pid": "mate", "date": "udate"})


def factors(tot, mates, box, games, rows, mode="all"):
    """rows: gid, pid, team, date, pmin (every player projected for that game; a teammate without a row counts as 0 minutes)."""
    T, M, U = _cum(tot, mates, box, games)
    R = rows.astype({"gid": str, "pid": str}).copy(); R["date"] = pd.to_datetime(R.date, utc=True)
    gm = R[["gid", "team", "date"]].drop_duplicates().sort_values("date", kind="stable")
    last = U[["team", "udate"]].drop_duplicates().sort_values("udate", kind="stable")
    gm = pd.merge_asof(gm, last.assign(date=last.udate), on="date", by="team", allow_exact_matches=False).dropna(subset=["udate"])
    ch = gm.merge(U, on=["team", "udate"]).merge(R[["gid", "pid", "pmin"]].rename(columns={"pid": "mate"}), on=["gid", "mate"], how="left").fillna({"pmin": 0})
    ch["d"] = (ch.usual - ch.pmin) / 48
    ch = ch[ch.d.abs() > CHANGE]
    ch = ch[ch.pmin <= 0] if mode == "out" else ch[ch.pmin > 0] if mode == "in" else ch
    Z = R[["gid", "pid", "team", "date"]].merge(ch[["gid", "team", "mate", "d", "usual"]], on=["gid", "team"]); Z = Z[Z.pid != Z.mate].sort_values("date", kind="stable")
    Z = pd.merge_asof(Z, M[["date", "pid", "mate", "team", "m_dur", *["m_" + s for s in ST]]], on="date", by=["pid", "mate", "team"], allow_exact_matches=False)
    Z = pd.merge_asof(Z, T[["date", "pid", "team", "c_dur", *["c_" + s for s in ST]]], on="date", by=["pid", "team"], allow_exact_matches=False).fillna(0)
    ok = (Z.m_dur > MIN_SECS) & (Z.c_dur - Z.m_dur > MIN_SECS)
    for s in ST:
        r = Z["c_" + s] / Z.c_dur.clip(lower=1)
        e = np.log((Z["c_" + s] - Z["m_" + s] + K[s]) / (r * (Z.c_dur - Z.m_dur) + K[s])) - np.log((Z["m_" + s] + K[s]) / (r * Z.m_dur + K[s]))
        Z["e_" + s] = e.where(ok, 0); Z["f_" + s] = Z["e_" + s] * Z.d
    return Z.groupby(["gid", "pid"])[["f_" + s for s in ST]].sum().reset_index(), Z


class Floor:
    """The same factor, kept game by game inside the engine's walk (live and replay share it)."""

    def __init__(self, stints, events=None):
        self.g_tot, self.g_pair = {}, {}
        if events is None and stints is not None and len(stints):  # no stints (tests, demo): nothing to build
            from pipeline.store import load_events
            events = load_events()
        if stints is not None and len(stints) and events is not None and len(events):
            tot, mt = game_tables(stints, events)
            for gid, pid, *v in tot[["game_id", "pid", "dur", *ST]].itertuples(index=False, name=None):
                self.g_tot.setdefault(str(gid), {})[str(pid)] = np.array(v, dtype=float)
            for gid, pid, mate, *v in mt[["game_id", "pid", "mate", "dur", *ST]].itertuples(index=False, name=None):
                self.g_pair.setdefault(str(gid), []).append((str(pid), str(mate), np.array(v, dtype=float)))
        self.cum, self.pair = {}, {}          # (pid, team) and (pid, mate, team) -> [seconds, pts, reb, ast]
        self.recent, self.usual = {}, {}      # team -> (season, last 10 games' minutes) and the average in force

    def note(self, gid, season, sides):
        """sides: {team: [player ids in the box score]}. Call after the game has been projected."""
        gt = self.g_tot.get(str(gid))
        if not gt:
            return
        team_of = {str(p): t for t, ps in sides.items() for p in ps}
        for pid, v in gt.items():
            t = team_of.get(pid)
            if t is not None:
                self.cum[(pid, t)] = self.cum.get((pid, t), 0) + v
        for pid, mate, v in self.g_pair.get(str(gid), ()):
            t = team_of.get(pid)
            if t is not None:
                self.pair[(pid, mate, t)] = self.pair.get((pid, mate, t), 0) + v
        for t in sides:
            sea, games = self.recent.get(t, (season, []))
            if sea != season:
                games = []
            games = (games + [{p: gt[p][0] / 60 for p in gt if team_of.get(p) == t}])[-10:]
            self.recent[t] = (season, games)
            if len(games) >= 5:
                tot = {}
                for gm in games:
                    for p, m in gm.items():
                        tot[p] = tot.get(p, 0.0) + m
                self.usual[t] = {p: m / len(games) for p, m in tot.items() if m / len(games) >= USUAL_MIN}

    def factors(self, team, pmins):
        """pmins: {player id: minutes we project tonight} for the team (absent players left out). -> {pid: {stat: f}}"""
        out = {}
        for mate, usual in (self.usual.get(team) or {}).items():
            d = (usual - float(pmins.get(mate, 0.0))) / 48
            if abs(d) <= CHANGE:
                continue
            for pid in pmins:
                c, m = self.cum.get((str(pid), team)), self.pair.get((str(pid), mate, team))
                if pid == mate or c is None or m is None or m[0] <= MIN_SECS or c[0] - m[0] <= MIN_SECS:
                    continue
                f = out.setdefault(pid, dict.fromkeys(ST, 0.0))
                for i, s in enumerate(ST, 1):
                    r = c[i] / max(c[0], 1.0)
                    f[s] += (math.log((c[i] - m[i] + K[s]) / (r * (c[0] - m[0]) + K[s])) - math.log((m[i] + K[s]) / (r * m[0] + K[s]))) * d
        return out
