"""Walk every stored player-game once: pre-game projections (to measure the player effects and keep a
track record), then project every rotation player for upcoming games."""
import math
from collections import defaultdict

from . import players as P
from pipeline.store import PLAYER_STATS

STORY = {
    "former_team": "Faces the {opp}, a former team.",
    "returning": "Among his first games back after a long absence.",
    "contract_year": "Playing for his next contract (final year).",
}


# Teammates on the floor (research/model_plan.md 2026-12-30): {stat: weight}. Assists live since 2026-12-30 (owner approved;
# full replay t +4.8 on 2025-26, better in all four seasons). Points failed its bar (t +2.1) and stays off.
# FLOOR="" switches it off for a comparison run; FLOOR="ast:0.37,pts:0.27" tries other weights.
import os as _os
_FL = _os.environ.get("FLOOR")
FLOOR = {"ast": 0.37} if _FL is None else {k: float(v) for k, v in (x.split(":") for x in _FL.split(",") if x)}


def floor_apply(pt, team, items):
    """items: [(player id, projection dict)] for one team, minutes final. Scales the FLOOR stats in place."""
    fl = getattr(pt, "floor", None)
    if not FLOOR or fl is None:
        return {}
    ff = fl.factors(team, {pid: p["min"] for pid, p in items})
    for pid, p in items:
        for st, b in FLOOR.items():
            d = p[st] * b * ff.get(pid, {}).get(st, 0.0)
            p[st] += d
            if "pra" in p:
                p["pra"] += d
    return ff


def rotation_pbp(stints):
    """Fourth-quarter (and overtime) court time from the play-by-play lineups, per (game, player):
    (seconds on court while the game was close, seconds the game was close, same two for blowouts).
    Close = within CLOSE points at the start of the stint, blowout = BLOW or more."""
    out = {}
    if stints is None or not len(stints):
        return out
    for gid, d in stints.groupby(stints["game_id"].astype(str), sort=False):
        d = d.sort_values(["period", "start"])
        m = (d["h_pts"] - d["a_pts"]).cumsum().shift(fill_value=0).abs().to_numpy()
        acc = defaultdict(lambda: [0.0, 0.0, 0.0, 0.0])
        tot = [0.0, 0.0]
        for (per, dur, hi, ai), mm in zip(d[["period", "dur", "home_ids", "away_ids"]].itertuples(index=False), m):
            if per < 4 or not dur or dur <= 0:
                continue
            k = 0 if mm <= P.ROT_CLOSE else 1 if mm >= P.ROT_BLOW else None
            if k is None:
                continue
            tot[k] += dur
            for ids in (hi, ai):
                for pid in str(ids).split(";"):
                    acc[pid][2 * k] += dur
        out[(str(gid), None)] = (0.0, tot[0], 0.0, tot[1])  # players who sat all of it
        for pid, a in acc.items():
            out[(str(gid), pid)] = (a[0], tot[0], a[2], tot[1])
    return out


def rows_by_game(df):
    out = defaultdict(lambda: defaultdict(list))
    if df is None or not len(df):
        return out
    cols = ["game_id", "team", "player_id", "name", "pos", "jersey", "starter", "dnp_reason"] + PLAYER_STATS
    cols = [c for c in cols if c in df.columns]
    for r in df[cols].to_dict("records"):
        for k in PLAYER_STATS:
            v = r.get(k)
            missing = v is None or (isinstance(v, float) and math.isnan(v))
            # minutes/points/rebounds/assists are always there; the rest was not stored in the first runs:
            # keep those as None so they are never read as zeros
            r[k] = (0.0 if k in ("min", "pts", "reb", "ast") else None) if missing else float(v)
        r["player_id"] = str(r["player_id"])
        out[str(r["game_id"])][r["team"]].append(r)
    return out


MIN_TEAM = 240.0


MAX_MIN = 40.0  # no regular-season projection above this: stars rarely play more, even with teammates out


def capped_factors(mins, k, cap=MAX_MIN, caps=None):
    """Per-player scale factors bringing the team towards its 240 minutes with factor k, never lifting a player
    above `cap`; minutes a capped player cannot take go to the others (two passes)."""
    f = [k] * len(mins)
    if k <= 1.0:
        return f
    target = sum(m * k for m in mins)
    capped = set()
    for _ in range(3):
        cap_of = lambda i: min(cap, (caps or {}).get(i, cap))
        new = {i for i, m in enumerate(mins) if i not in capped and m * f[i] > cap_of(i) + 1e-9}
        if not new:
            break
        capped |= new
        for i in capped:
            f[i] = min(max(1.0, cap / mins[i]), max(cap_of(i) / mins[i], 0.0)) if mins[i] > 0 else 1.0
        free = [i for i in range(len(mins)) if i not in capped]
        base = sum(mins[i] for i in free)
        if not free or base <= 0:
            break
        kk = min((target - sum(mins[i] * f[i] for i in capped)) / base, 1.15)
        for i in free:
            f[i] = kk
    return f


def team_minutes_scale(total, lo=0.85, hi=1.15):
    """Factor that brings a team's projected minutes to the 240 available."""
    return max(lo, min(hi, MIN_TEAM / total)) if total > 0 else 1.0


# SCALE_HI: the most the pre-game list's minutes are scaled up to fill the team's 240 (project_game, lock_side).
# The list's expected minutes weight each player by p_play (recent participation x report), which undercounts who
# plays (players back from an absence, Probable, Questionable), so the scale sat at its 1.15 limit for 35% of teams
# and players who played were projected +1.4 min too high (2020-24, leak-free lists). Research switch:
# backtest/tickets.py MIN_SCALE_HI; 1.02 fitted on 2020-24 (minutes RMSE 6.55 -> 6.31). Live default unchanged.
# STAR_NOSCALE (backlog 11, research switch, off live): when the list is scaled UP (k > 1), players projected
# >= STAR_NOSCALE minutes before the scale keep factor 1 and the others absorb the same team total (existing caps
# kept). Used by project_game and lock_side only; backtest/tickets.py STAR_NOSCALE env.
STAR_NOSCALE = None
# STAR_FAV_CUT (backlog 12, live 0.10 since 2026-11-30, skeptic: ship): players projected >= 30 min (both teams) get minutes and
# stats x (1 - STAR_FAV_CUT * max(0, f - 0.6)), f = favourite's pre-game win chance from the model's results-only
# margin, norm_cdf(|exp_margin| / FAV_SD). Minutes removed are not redistributed. backtest/tickets.py STAR_FAV_CUT env.
STAR_FAV_CUT = 0.10
FAV_SD = 13.45  # the game model's margin SD (c.eff.sd_margin, Nov 2026)


def fav_cut(m, exp_margin):
    """STAR_FAV_CUT factor for a player projected m minutes in a game with this expected margin (1.0 when off)."""
    if not STAR_FAV_CUT or exp_margin is None or m < 30:
        return 1.0
    f = 0.5 * (1.0 + math.erf(abs(exp_margin) / FAV_SD / math.sqrt(2.0)))
    return 1.0 - STAR_FAV_CUT * max(0.0, f - 0.6)


def star_caps(mins, k, caps=None):
    """caps for capped_factors with STAR_NOSCALE: stars held at their pre-scale minutes when k > 1."""
    if not STAR_NOSCALE or k <= 1.0:
        return caps
    out = dict(caps or {})
    for i, m in enumerate(mins):
        if m >= STAR_NOSCALE:
            out[i] = min(m, out.get(i, m))
    return out


SCALE_HI = 1.05  # Nov 2026: was 1.15; leak-free 9-season replay, pre-registered rule, skeptic: ship (starters' minutes ran ~2 min high)


# Replay research (backtest/tickets.py, LOCK_STATUS=1): for the replayed season, who is in a projection comes from the
# NBA's injury report at the ticket lock (backtest/injury_reports.py) instead of who actually got minutes.
# LOCK = (statuses {(day, team): {"st": {pid: status}, "unsub": bool}}, days with a report). The walk still learns
# from the box score exactly as live does; only the logged pre-game projections change.
LOCK = None
LOCK_SEASONS = None  # research: seasons that get lock projections (default: the replayed one)
PRE_HOOK = None  # research: called as PRE_HOOK(pt, g, ctx, exp_margin) before each game is learned
# chance a rotation player plays and his minutes if he does, by status at the 16:00 ET report
# (rotation players, 2022-23 and 2023-24, backtest/injury_reports.py fit_rates; n = 3,174 Out, 280 Doubtful,
# 2,443 Questionable, 952 Probable; 2024-26 gives the same within 0.03). weight = 1 - play, out when >= 0.5, and
# minutes scaled when the ratio is below 1, as pipeline/injury_log.apply does for the live list
LOCK_PLAY = {"Out": 0.002, "Doubtful": 0.039, "Questionable": 0.552, "Probable": 0.965}
LOCK_MIN_RATIO = {"Questionable": 0.98}
LOCK_LISTED = ("Doubtful", "Questionable", "Probable")  # live these carry an injury status (no prop legs)
# Backlog 2c (research switch, default off): p_play from a measured table instead of recent participation x LOCK_PLAY.
# Share of rotation players who played, by lock status x share of the team's last 5 games he played (0, <=0.4, <=0.8,
# >0.8); fitted on 2019-20 to 2022-23 lock lists only (backtest/pplay_cal.py; n 109,000 unlisted, 2,148 Probable,
# 5,324 Questionable, 685 Doubtful). Live statuses map by their report key; Available counts as unlisted.
PPLAY_CAL = False
PPLAY_TABLE = {None: [0.113, 0.55, 0.781, 0.964], "Probable": [0.782, 0.858, 0.906, 0.928],
               "Questionable": [0.53, 0.486, 0.532, 0.493], "Doubtful": [0.083, 0.05, 0.043, 0.022]}
PPLAY_LIVE_KEY = {None: None, "probable": "Probable", "questionable": "Questionable", "day-to-day": "Questionable",
                  "doubtful": "Doubtful"}


# Backlog 10 (research switch, default off; backtest/tickets.py REPLACE=1): an absent rotation player's minutes go
# to teammates by measured replacement shares (model/replace.py, play-by-play lineups, walk-forward) instead of in
# proportion to their usual minutes; the other stats follow the minutes through the per-minute rates.
REPLACE = False

# Backlog 13 (research switch, default off; backtest/tickets.py STARTERS_ROLE=1): when tonight's starting five is
# known (live: g["starters"], posted ~30 min before tip; replay: the box-score starters), the minutes model's
# "started" input is tonight's role (1 for the five, 0 for the rest) instead of last game's, for that game only.
# Live, it replaces the role_minutes() step for the posted five.
STARTERS_ROLE = False


def replace_minutes(pt, team, rows, absent, get, put):
    """Move minutes between the present rows (REPLACE); get(r) -> (pid, minutes), put(r, factor) scales his stats."""
    from . import replace as R
    dl = R.deltas(pt, team, [get(r)[0] for r in rows], absent)
    for r in rows:
        pid, m = get(r)
        if dl.get(pid) and m > 0:
            put(r, max(0.0, m + dl[pid]) / m)


def pplay_cal(status, seen):
    """The table's chance he plays; status None for unlisted (or Available), else Probable/Questionable/Doubtful."""
    row = PPLAY_TABLE.get(status, PPLAY_TABLE[None]) if status != "Out" else None
    if row is None:
        return 0.0
    return row[0 if seen <= 0 else 1 if seen <= 0.4 + 1e-9 else 2 if seen <= 0.8 + 1e-9 else 3]


def lock_side(pt, team, opp, is_home, b2b, missing, notes, sts, exp_margin=None, five=None):
    """A team's projections as project_game makes them at the lock from the report statuses {pid: status}
    (no news, posted fives or effects, which the walk's logged projections never had)."""
    rot = pt.rotation(team)
    absent = {pid for pid in rot if 1.0 - LOCK_PLAY.get(sts.get(pid), 1.0) >= 0.5}
    recent = list(pt.team_hist[team])[-5:]
    lst = []
    for pid in sorted(rot, key=lambda k: -rot[k]):
        if pid in absent:
            continue
        proj, x = pt.project(pid, team, opp, is_home, b2b, absent - {pid}, missing, notes.get(pid), exp_margin=exp_margin,
                             starts=(pid in five) if (STARTERS_ROLE and five) else None)
        s = sts.get(pid)
        if LOCK_MIN_RATIO.get(s):
            proj = {k: v * LOCK_MIN_RATIO[s] for k, v in proj.items()}
        if proj["min"] < 6:
            continue
        seen = (sum(pid in s_ for s_ in recent) / len(recent)) if recent else 1.0
        lst.append({"id": pid, "name": pt.p[pid]["name"], "proj": proj, "status": s if s in LOCK_LISTED else None,
                    "p_play": round(pplay_cal(s, seen) if PPLAY_CAL else max(0.05, seen) * LOCK_PLAY.get(s, 1.0), 3), "raw_min": proj["min"], "seen": seen,
                    "back3": pt.first3_back(pid, team)})
    if REPLACE:
        replace_minutes(pt, team, lst, absent, lambda r: (r["id"], r["proj"]["min"]),
                        lambda r, f: r.__setitem__("proj", {kk: v * f for kk, v in r["proj"].items()}))
    k = team_minutes_scale(sum(r["proj"]["min"] * r["p_play"] for r in lst), hi=SCALE_HI)
    mins_ = [r["proj"]["min"] for r in lst]
    for r, kp in zip(lst, capped_factors(mins_, k, caps=star_caps(mins_, k))):
        r["proj"] = {kk: v * kp for kk, v in r["proj"].items()}
    if STAR_FAV_CUT:
        for r in lst:
            fc = fav_cut(r["proj"]["min"], exp_margin)
            r["proj"] = {kk: v * fc for kk, v in r["proj"].items()}
    if FLOOR:  # as live; missing here until the parity test found it (tests/test_live_replay.py)
        floor_apply(pt, team, [(r["id"], r["proj"]) for r in lst])
    return lst, absent


def notes_by_id(raw, players, games):
    """{player id: note}: the notes file may give a name instead of an id. Two players of one name: the one who appeared last. (Until
    2026-12-30 the names came from a first walk through every season, which was then walked again: a minute of every update.)"""
    if not raw or not len(players):
        return {}
    d = players[["game_id", "player_id", "name"]].assign(day=players["game_id"].astype(str).map(dict(zip(games["game_id"].astype(str), games["day"]))))
    d = d[d["day"].notna()].sort_values("day", kind="stable")
    name = dict(zip(d["player_id"], d["name"]))
    by = {str(name[pid] or "").lower(): pid for pid in d["player_id"].drop_duplicates()}
    got = {(k if k in name else by.get(str(k).lower())): v for k, v in raw.items()}
    return {pid: v for pid, v in got.items() if pid}


def walk(c, players_df, notes, cur, use_mm=True, ev=None, opp_mode="team", norm=True):
    """ev: optional dict filled with out-of-sample errors per season and stat (for model tests)."""
    pt = P.PlayerTracker()
    pt.lock_rows = {}
    pt.lock_sq = {}
    pt.use_mm = use_mm
    pt.opp_mode = opp_mode
    pt.pbp = rotation_pbp(getattr(c, "stints", None)) if P.ROT_PBP else {}
    if REPLACE:
        from . import replace as R
        pt.rep = R.Tracker(getattr(c, "stints", None))
    if FLOOR or (ev is not None and "floor" in ev):
        from . import onfloor as OF
        pt.floor = OF.Floor(getattr(c, "stints", None), getattr(c, "events", None))
    byg = rows_by_game(players_df)
    rows_eff, logs = [], {}
    sq = defaultdict(float)
    sp = defaultdict(float)
    acc = defaultdict(float)
    season_sum = defaultdict(lambda: [0.0, 0])
    for g in c.games.to_dict("records"):
        gid = str(g["game_id"])
        if REPLACE:  # replacement shares from games before this day only
            pt.rep.flush_before(g["day"])
            pt.rep.add(gid, g["day"], g["home"], g["away"])
        rows = byg.get(gid)
        if not rows:
            pt.post_game(g, {})
            continue
        ctx = c.ctxs.get(gid)
        b = c.base.get(gid)
        em = (b[0] - b[1]) if b else None
        done, mrows, wo_upd, dsp_upd = [], [], [], []
        if PRE_HOOK is not None:
            PRE_HOOK(pt, g, ctx, em)
        if LOCK is not None and int(g["season"]) in (LOCK_SEASONS or {cur}) and g["day"] in LOCK[1]:
            ml = getattr(c, "miss_lock", {}).get(gid) or {}
            for team, opp, side in ((g["home"], g["away"], "home"), (g["away"], g["home"], "away")):
                e = LOCK[0].get((g["day"], team)) or {"st": {}}
                five = {r_["player_id"] for r_ in rows.get(team, []) if r_.get("starter") in (1, True)} if STARTERS_ROLE else None
                lst, _ = lock_side(pt, team, opp, side == "home", ctx[side]["b2b"] if ctx else 0,
                                   ml.get(side, ctx[side]["missing"] if ctx else 0.0), notes, e["st"], exp_margin=em,
                                   five=five if five and len(five) == 5 else None)
                for r_ in lst:
                    r_["proj"] = {k: round(v, 1) for k, v in r_["proj"].items() if k in ("min", "pts", "reb", "ast", "tpm", "pra")}
                    r_["dsp"] = dict(pt.p[r_["id"]].get("dsp") or {})  # his own spread before the game
                pt.lock_rows[(gid, side)] = lst
                # starters (started their last game) of the rotation Questionable or worse at the lock: conviction L4
                pt.lock_sq[(gid, side)] = sum(1 for pid in pt.rotation(team) if pt.p[pid].get("started")
                                              and e["st"].get(pid) in ("Questionable", "Doubtful", "Out"))
        for team, opp, side in ((g["home"], g["away"], "home"), (g["away"], g["home"], "away")):
            trs = rows.get(team, [])
            played = {r["player_id"] for r in trs if r["min"] > 0}
            absent = set(pt.rotation(team)) - played
            team_proj = []
            for r in trs:
                pid = r["player_id"]
                if r["min"] <= 0 or pid not in pt.p or pt.p[pid]["gp"] < 3:
                    continue
                if ev is not None and "pg" in ev:  # research: the inputs each projection saw, recorded before it
                    q_ = pt.p[pid]
                    ev.setdefault("pgx", {})[(gid, pid)] = {
                        "of": {st_: pt.opp_raw(opp, st_) for st_ in ("pts", "reb", "ast", "tpm")},
                        "back_left": q_["back_left"], "gap": pt.team_games[team] - q_["last_team_game"].get(team, pt.team_games[team]),
                        "gp": q_["gp"], "exp_tp": (b[0] if side == "home" else b[1]) if b else None,
                        "exp_op": (b[1] if side == "home" else b[0]) if b else None, "pos": q_["pos"]}
                proj, x = pt.project(pid, team, opp, side == "home", ctx[side]["b2b"] if ctx else 0, absent,
                                     ctx[side]["missing"] if ctx else 0.0, notes.get(pid), exp_margin=em)
                if ev is not None and "pgx" in ev:
                    ev["pgx"][(gid, pid)]["ret"] = x["returning"]
                team_proj.append((r, pid, proj, x, pt.last_mf))
            if norm:  # scale the team's projected minutes to the 240 available (newcomers counted at 12)
                k = team_minutes_scale(sum(t[2]["min"] for t in team_proj) + 12.0 * (len(played) - len(team_proj)))
                fs = capped_factors([t[2]["min"] for t in team_proj], k)
                team_proj = [(r, pid, {kk: v * f_ for kk, v in proj.items()}, x, mf) for (r, pid, proj, x, mf), f_ in zip(team_proj, fs)]
            if getattr(pt, "floor", None) is not None:
                ff_ = floor_apply(pt, team, [(t[1], t[2]) for t in team_proj]) if FLOOR else pt.floor.factors(team, {t[1]: t[2]["min"] for t in team_proj})
                if ev is not None and "floor" in ev:
                    ev["floor"].update({(gid, k): v for k, v in ff_.items()})
            keys_out = pt.key_absent(team, absent)
            for r, pid, proj, x, mf in team_proj:
                mrows.append((mf, r["min"]))
                if keys_out:
                    wo_upd.append((pid, keys_out, r["pts"], proj["pts"], r["min"], proj["min"]))
                if ev is not None:
                    for st in ("min", "pts", "reb", "ast", "tpm", "pra"):
                        a = (r["pts"] + r["reb"] + r["ast"]) if st == "pra" else r[st]
                        if a is None:
                            continue
                        e = ev.setdefault((int(g["season"]), st), [0, 0.0, 0.0])
                        e[0] += 1
                        e[1] += abs(a - proj[st])
                        e[2] += (a - proj[st]) ** 2
                rows_eff.append((x, {st: (r[st] if st != "min" else r["min"], proj[st]) for st in P.EFFECT_STATS}))
                dsp_upd.append((pid, r, proj))
                if ev is not None:
                    ev.setdefault("rows", []).append(int(g["season"]))
                    if "pg" in ev:  # player-games with their out-of-sample projection (simulation research)
                        ev["pg"].append((int(g["season"]), gid, team, side, pid, int(r.get("starter") or 0),
                                         {st: r[st] for st in ("min", "pts", "reb", "ast", "tpm")},
                                         {st: proj[st] for st in ("min", "pts", "reb", "ast", "tpm")}))
                act_pra = r["pts"] + r["reb"] + r["ast"]
                for st in P.SHOW + ["pra"]:
                    a = act_pra if st == "pra" else r[st]
                    if a is None:
                        continue
                    sq[st] += (a - proj[st]) ** 2
                    sp[st] += proj[st]
                if int(g["season"]) == cur:
                    logs[(gid, pid)] = {k: round(v, 1) for k, v in proj.items() if k in ("min", "pts", "reb", "ast", "tpm", "pra")}
                    pt.dsp_log[(gid, pid)] = dict(pt.p[pid].get("dsp") or {})  # his own spread before the game
                    key = (cur, pid)
                    if season_sum[key][1] >= 1:
                        acc["n"] += 1
                        acc["mae"] += abs(r["pts"] - proj["pts"])
                        acc["mae_base"] += abs(r["pts"] - season_sum[key][0] / season_sum[key][1])
                done.append((pid, r["pts"], proj["pts"], opp))
        for team in (g["home"], g["away"]):
            for r in rows.get(team, []):
                if r["min"] > 0:
                    s = season_sum[(int(g["season"]), r["player_id"])]
                    s[0] += r["pts"]
                    s[1] += 1
        if getattr(pt, "floor", None) is not None:
            pt.floor.note(gid, int(g["season"]), {t: [r["player_id"] for r in rows.get(t, [])] for t in (g["home"], g["away"])})
        pt.post_game(g, rows)
        for pid, a, prj in dsp_upd:
            P.note_disp(pt.p[pid], a, prj)
        for f, y in mrows:
            pt.mm.add(f, y)
        for u in wo_upd:
            pt.note_without(*u)
        for pid, a, p, o in done:
            pt.note_result(pid, a, p, o)
    if REPLACE:
        pt.rep.flush_before(None)
    pe = P.estimate_effects(rows_eff)
    if ev is not None:
        ev["rows_eff"] = rows_eff
    disp = {st: (sq[st] / sp[st]) if sp[st] else 1.5 for st in sp}
    track = None
    if acc["n"]:
        track = {"n": int(acc["n"]), "mae_pts": round(acc["mae"] / acc["n"], 2), "mae_pts_base": round(acc["mae_base"] / acc["n"], 2)}
    return pt, pe, disp, logs, track, byg


# Minutes when his starting role changes, from his projection before the change (fitted on player-games whose
# role flipped, 2022-25; held out on 2025-26 and 2026-27: minutes error on those games fell 30-50%)
ROLE_START = (16.7, 0.53)   # moved into the starting five
ROLE_BENCH = (-3.3, 0.96)   # moved to the bench


def role_minutes(proj_min, starts):
    a, b = ROLE_START if starts else ROLE_BENCH
    return min(MAX_MIN, a + b * proj_min)


def match_injury(pt, team, injured):
    """{pid: injury dict} for a team's injury list, matched by id, then by name."""
    out = {}
    by_name = {(q["name"] or "").lower(): pid for pid, q in pt.p.items() if q["team"] == team}
    for inj in injured or []:
        pid = str(inj.get("player_id") or "")
        if pid not in pt.p:
            pid = by_name.get((inj.get("name") or "").lower())
        if pid:
            out[pid] = inj
    return out


def project_game(pt, pe, disp, g, ctx, injuries, notes, news=True, exp_margin=None, signals=None):
    """signals: news facts for tonight by normalized player name (pipeline/news.py). Applied: "rest" (he sits) and
    "min_cap" (minutes limit; teammates absorb the rest). "start"/"bench" set the measured minutes for a role change. Others ("returning") are shown and
    logged, and only change projections once their effect has been measured."""
    from pipeline.oddsapi import norm_name
    sig_of = lambda name: (signals or {}).get(norm_name(name or ""))
    out = {}
    for team, opp, side in ((g["home"], g["away"], "home"), (g["away"], g["home"], "away")):
        rot = pt.rotation(team)
        inj = match_injury(pt, team, (injuries or {}).get(team)) if news else {}
        # out when he is more likely to miss than to play (measured rates once the injury log has enough cases)
        absent = {pid for pid, i in inj.items() if (i.get("weight") or 0) >= 0.5}
        rested = {pid for pid in rot if (sig_of(pt.p[pid]["name"]) or {}).get("rest")}
        absent |= rested
        five = set(((g.get("starters") or {}).get(team)) or [])
        if five:  # starting five posted: a starter plays whatever the report said
            absent -= five
            inj = {k: {**v, "weight": 0.0, "play": 1.0, "min_ratio": None} if k in five else v for k, v in inj.items()}
        lst = []
        for pid in sorted(rot, key=lambda k: -rot[k]):
            q = pt.p[pid]
            status = inj.get(pid)
            sg = sig_of(q["name"]) or {}
            if pid in absent and pid not in five:
                st_ = status or {}
                lst.append({"id": pid, "name": q["name"], "pos": q["pos"], "out": True,
                            "status": st_.get("status") or ("Resting (news)" if pid in rested else None),
                            "detail": st_.get("detail") or (sg.get("quote") if pid in rested else None), "news": sg or None})
                continue
            proj, x = pt.project(pid, team, opp, side == "home", ctx[side]["b2b"], absent - {pid}, ctx[side]["missing"],
                                 notes.get(pid), pe, exp_margin=exp_margin,
                                 starts=(pid in five) if (STARTERS_ROLE and five) else None)
            ratio = (status or {}).get("min_ratio")
            if ratio:  # listed but playing: measured minutes for that status
                proj = {k: v * ratio for k, v in proj.items()}
            if sg.get("min_cap") and proj["min"] > float(sg["min_cap"]):  # minutes limit from the news
                r_ = float(sg["min_cap"]) / proj["min"]
                proj = {k: v * r_ for k, v in proj.items()}
            # starting role changed (posted five, or a start/bench report): measured minutes for a role change
            role = (None if STARTERS_ROLE else pid in five) if five else (True if sg.get("start") else False if sg.get("bench") else None)
            if role is not None and role != bool(q.get("started")) and proj["min"] > 0:
                r_ = max(0.3, role_minutes(proj["min"], role)) / proj["min"]
                proj = {k: v * r_ for k, v in proj.items()}
            if proj["min"] < 6:
                continue
            spots = []
            for k, v in x.items():
                if not v or k in ("home",):
                    continue
                c = pe.get("pts", {}).get("coef", {}).get(k, 0.0) if ("pts" in pe and P.usable(pe["pts"], k) and k in P.APPLY) else 0.0
                if k == "hot" and abs(v) < 1.5:
                    continue
                if k == "usage" and v < 0.5:
                    continue
                if k == "vs_opp" and abs(v) < 1.0:
                    continue
                if k == "without_min" or (k == "without" and abs(v) < 1.0):
                    continue
                txt = STORY.get(k, "").format(opp=opp) if k in STORY else (
                    ("Hot: last 5 games " if v > 0 else "Cold: last 5 games ") + f"{abs(v) * 10:.0f}% {'above' if v > 0 else 'below'} projection." if k == "hot"
                    else f"Teammates out: {v * 10:.0f}% of the team's production missing." if k == "usage"
                    else f"Against the {opp} he has scored {abs(v) * 10:.0f}% {'more' if v > 0 else 'less'} than projected (shrunk for sample size)." if k == "vs_opp"
                    else f"Without today's missing teammates he has scored {abs(v) * 10:.0f}% {'more' if v > 0 else 'less'} than projected (shrunk for sample size)." if k == "without"
                    else "Second night of a back-to-back." if k == "b2b" else "")
                se = pe.get("pts", {}).get("se", {}).get(k)
                label = ("Hot streak" if v > 0 else "Cold streak") if k == "hot" else P.FACTORS[k][1]
                spots.append({"key": k, "layer": P.FACTORS[k][0], "label": label, "text": txt,
                              "pct": round(100 * c * v, 1), "evidence": P.eff_mod.evidence(c, se) if se else "none"})
            if five:
                if pid in five:
                    row_lineup = "starting"
                elif q.get("started"):
                    row_lineup = "not in the starting five"  # halving him was worse than the bench line (backtest/five.py)
                else:
                    row_lineup = None
            else:
                row_lineup = None
            of = pt.opp_factor(opp, "pts")
            matchup = "soft" if of >= 1.03 else "tough" if of <= 0.97 else None
            wo_names = [pt.p[b]["name"] for b in pt.key_absent(team, absent - {pid}) if (pt.p[pid].get("wo") or {}).get(b)]
            row = {"id": pid, "name": q["name"], "pos": q["pos"], "out": False, "lineup": row_lineup,
                   "matchup": matchup, "without_names": wo_names[:2], "started": int(bool(q.get("started"))),
                   "status": status.get("status") if status else None, "detail": status.get("detail") if status else None,
                   "play": status.get("play") if status else None, "spots": spots, "news": sg or None,
                   "why": {st: [round(v, 2) for v in w] for st, w in (getattr(pt, "last_why", None) or {}).items()}}
            for st in ("min", "pts", "reb", "ast", "tpm", "stl", "blk", "tov", "pra", "fga", "fta"):
                row[st] = round(proj[st], 1)
            recent = list(pt.team_hist[team])[-5:]
            seen = (sum(pid in s_ for s_ in recent) / len(recent)) if recent else 1.0
            # chance he plays: recent participation (fringe players rarely do) x the injury report
            row["p_play"] = round(max(0.05, seen if pid not in five else 1.0) * (row["play"] if row["play"] is not None else 1.0), 3)
            rk = (status or {}).get("report")
            if PPLAY_CAL and pid not in five and rk in PPLAY_LIVE_KEY:  # backlog 2c switch (off live)
                row["p_play"] = round(pplay_cal(PPLAY_LIVE_KEY[rk], seen), 3)
            lst.append(row)
        # the team has 240 minutes: scale projections so expected minutes add up (tested: better on every stat)
        if REPLACE and getattr(pt, "rep", None) is not None:
            replace_minutes(pt, team, [r for r in lst if not r["out"]], {r["id"] for r in lst if r["out"]},
                            lambda r: (r["id"], r["min"]),
                            lambda r, f: r.update({st: r[st] * f for st in ("min", "pts", "reb", "ast", "tpm", "stl", "blk", "tov", "pra", "fga", "fta")}))
        k = team_minutes_scale(sum(r["min"] * r["p_play"] for r in lst if not r["out"]), hi=SCALE_HI)
        live = [r for r in lst if not r["out"]]
        caps = {i: float(r["news"]["min_cap"]) for i, r in enumerate(live) if (r.get("news") or {}).get("min_cap")}
        mins_ = [r["min"] for r in live]
        for r, kp in zip(live, capped_factors(mins_, k, caps=star_caps(mins_, k, caps))):
            for st in ("min", "pts", "reb", "ast", "tpm", "stl", "blk", "tov", "pra", "fga", "fta"):
                r[st] = round(r[st] * kp, 1)
        if STAR_FAV_CUT:
            for r in live:
                fc = fav_cut(r["min"], exp_margin)
                for st in ("min", "pts", "reb", "ast", "tpm", "stl", "blk", "tov", "pra", "fga", "fta"):
                    r[st] = round(r[st] * fc, 1)
        if FLOOR:  # teammates on the floor: same function as the replay
            floor_apply(pt, team, [(r["id"], r) for r in live])
            for r in live:
                for st in (*FLOOR, "pra"):
                    r[st] = round(r[st], 1)
        for r in lst:
            if r["out"]:
                continue
            r["disp"] = {k: round(v, 3) for k, v in P.player_disp(pt.p[r["id"]], disp).items()}
            r["lines"] = {st: P.lines_for(st, r[st], r["disp"]) for st in ("pts", "reb", "ast", "tpm", "pra")}
            r["rng"] = {st: P.quant_range(st, r[st], r["disp"]) for st in ("pts", "reb", "ast", "tpm", "pra")}  # likely range, 90%+ (RANGE_TAIL)
        out[side] = lst
    return out
