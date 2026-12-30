"""History on disk: one CSV of games, one of player lines, plus small JSON state files."""
import json
import os
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
HIST = DATA / "history"
STATE = DATA / "state"
PRED = DATA / "predictions"
OVR = DATA / "overrides"
SITE = ROOT / "site" / "data"

BOX = ["fgm", "fga", "tpm", "tpa", "ftm", "fta", "oreb", "reb", "ast", "tov", "stl", "blk"]
GAME_COLS = (["game_id", "date", "day", "season", "stype", "home", "away", "home_pts", "away_pts", "ot",
              "neutral", "national_tv", "venue", "box", "q", "refs"]
             + [f"h_q{i}" for i in range(1, 5)] + [f"a_q{i}" for i in range(1, 5)]
             + [f"h_{c}" for c in BOX] + [f"a_{c}" for c in BOX])
PLAYER_STATS = ["min", "pts", "reb", "ast", "fgm", "fga", "tpm", "tpa", "ftm", "fta", "oreb", "stl", "blk", "tov", "pf", "pm"]
PLAYER_COLS = ["game_id", "team", "player_id", "name", "pos", "jersey", "starter", "dnp_reason"] + PLAYER_STATS


def _hist_files(prefix):
    """History files for a prefix, plain or gzipped (past seasons are stored as .csv.gz); gz wins if both exist."""
    fs = {}
    for f in sorted(HIST.glob(prefix + "_*.csv")) + sorted(HIST.glob(prefix + "_*.csv.gz")):
        fs[f.name.split(".csv")[0]] = f
    return [fs[k] for k in sorted(fs)]


def _season_of(f):
    return int(f.name.split(".csv")[0].rsplit("_", 1)[1])


def _read(path, cols):
    if path.exists() and path.stat().st_size > 0:
        df = pd.read_csv(path, dtype={"game_id": str, "player_id": str})
        for c in cols:
            if c not in df.columns:
                df[c] = pd.NA
        return df[cols]
    return pd.DataFrame(columns=cols)


def load_games(min_season=None):
    """Live seasons from games.csv plus older seasons kept in games_archive_<season>.csv (written once by
    the history backfill and never touched by the regular runs). min_season: drop older seasons."""
    parts = [_read(f, GAME_COLS) for f in _hist_files("games_archive")] + [_read(HIST / "games.csv", GAME_COLS)]
    parts = [x for x in parts if len(x)]
    df = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=GAME_COLS)
    if len(df):
        df = df.drop_duplicates("game_id", keep="last")
        df["season"] = df["season"].astype(int)
        df["stype"] = df["stype"].astype(int)
        df["box"] = df["box"].fillna(0).astype(int)
        df["q"] = df["q"].fillna(0).astype(int)
        if min_season is not None:
            df = df[df["season"] >= int(min_season)]
    return df.sort_values(["date", "game_id"]).reset_index(drop=True)


def archived_seasons():
    return {_season_of(f) for f in _hist_files("games_archive")}


def save_games(df):
    HIST.mkdir(parents=True, exist_ok=True)
    df = df.drop_duplicates("game_id", keep="last").sort_values(["date", "game_id"])
    old = archived_seasons()
    if old:
        df = df[~df["season"].astype(int).isin(old)]
    df[GAME_COLS].to_csv(HIST / "games.csv", index=False)


def save_archive(df, season):
    """Older seasons (history backfill only)."""
    HIST.mkdir(parents=True, exist_ok=True)
    df = df.drop_duplicates("game_id", keep="last").sort_values(["date", "game_id"])
    df[GAME_COLS].to_csv(HIST / f"games_archive_{season}.csv", index=False)


STINT_COLS = ["game_id", "period", "start", "dur", "h_pts", "a_pts", "home_ids", "away_ids"]


def load_stints(min_season=None):
    parts = []
    for f in _hist_files("stints"):
        s_ = _season_of(f)
        if min_season is None or s_ >= min_season:
            parts.append(pd.read_csv(f, dtype={"game_id": str, "home_ids": str, "away_ids": str}))
    parts = [x for x in parts if len(x)]
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=STINT_COLS)


def save_stints(df, season):
    HIST.mkdir(parents=True, exist_ok=True)
    df = df.drop_duplicates(["game_id", "period", "start"], keep="last").sort_values(["game_id", "period", "start"])
    if (HIST / f"stints_{season}.csv.gz").exists():
        return  # archived past season: never changes
    df[STINT_COLS].to_csv(HIST / f"stints_{season}.csv", index=False)


EVENT_COLS = ["game_id", "t", "side", "kind", "pid", "made", "val", "dist", "ast", "shot", "x", "y", "rep"]
# One stored row per play. rep (0 for a play, 1 for the next one that is otherwise the same row; events.build) has to be
# in the key: free throws of one trip share the clock, the shooter and usually the result, and without it the save kept
# one of them (a third of all free throws lost).
EVENT_KEY = ["game_id", "t", "kind", "pid", "made", "val", "rep"]


def load_events(min_season=None, seasons=None):
    """Player events from play-by-play (pipeline/events.py), one gzipped file per season."""
    parts = []
    for f in sorted(HIST.glob("events_*.csv.gz")):
        s_ = int(f.name.split("_")[1].split(".")[0])
        if (min_season is None or s_ >= min_season) and (seasons is None or s_ in seasons):
            parts.append(pd.read_csv(f, dtype={"game_id": str, "pid": str, "ast": str}))
    parts = [x for x in parts if len(x)]
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=EVENT_COLS)


def stale_event_games(ev):
    """Games whose stored events have no rep: saved by the old rule that dropped repeats sharing a clock, so they
    are short of free throws and are fetched again. A game ESPN has no plays for (a "none" row) is not."""
    ev = ev.reindex(columns=EVENT_COLS)
    gid, real = ev["game_id"].astype(str), ev["kind"] != "none"
    return set(gid[real]) - set(gid[real & ev["rep"].notna()]) - set(gid[~real])


def add_events(old, new):
    """Stored events plus newly fetched rows (list of dicts); a game fetched again replaces its old rows."""
    again = {str(x["game_id"]) for x in new if x["kind"] != "none"}
    return pd.concat([old[~old["game_id"].astype(str).isin(again)], pd.DataFrame(new)], ignore_index=True)


def save_events(df, season):
    HIST.mkdir(parents=True, exist_ok=True)
    df = df.reindex(columns=EVENT_COLS)
    df = df.drop_duplicates(EVENT_KEY, keep="last").sort_values(["game_id", "t"])
    df = df.astype({"x": "Int64", "y": "Int64", "rep": "Int64"})
    df.to_csv(HIST / f"events_{season}.csv.gz", index=False, compression="gzip")


def load_players():
    """Player lines, one file per season (old seasons never change, so the repository stays small)."""
    parts = [_read(f, PLAYER_COLS) for f in _hist_files("players")]
    if (HIST / "players.csv").exists():  # older single-file layout
        parts.append(_read(HIST / "players.csv", PLAYER_COLS))
    parts = [p for p in parts if len(p)]
    if not parts:
        return pd.DataFrame(columns=PLAYER_COLS)
    df = pd.concat(parts, ignore_index=True)
    return df.drop_duplicates(["game_id", "team", "player_id"], keep="last").reset_index(drop=True)


def save_players(df):
    HIST.mkdir(parents=True, exist_ok=True)
    df = df.drop_duplicates(["game_id", "team", "player_id"], keep="last").sort_values(["game_id", "team"])
    g = load_games()
    season = df["game_id"].astype(str).map(dict(zip(g["game_id"].astype(str), g["season"])))
    season = pd.to_numeric(season, errors="coerce").fillna(0).astype(int)
    for s, part in df.groupby(season):
        if int(s) <= 0:
            continue  # a line whose game is unknown is not stored
        if (HIST / f"players_{s}.csv.gz").exists():
            continue  # archived past season: never changes
        part[PLAYER_COLS].to_csv(HIST / f"players_{s}.csv", index=False)
    old = HIST / "players.csv"
    if old.exists():
        old.unlink()


def read_json(path, default=None):
    path = Path(path)
    if path.exists():
        with open(path) as f:
            return json.load(f)
    return default


def clean(o):
    """NaN/NA -> None, numpy scalars -> Python, so the JSON is valid for browsers."""
    import math
    if isinstance(o, dict):
        return {k: clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    if isinstance(o, float):
        return None if math.isnan(o) or math.isinf(o) else o
    if o is pd.NA:
        return None
    try:
        import numpy as np
        if isinstance(o, np.integer):
            return int(o)
        if isinstance(o, np.floating):
            return clean(float(o))
        if isinstance(o, np.bool_):
            return bool(o)
    except ImportError:
        pass
    return o


def write_json(path, obj, compact=True):
    path = Path(path)
    obj = clean(obj)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = str(path) + ".tmp"
    with open(tmp, "w") as f:
        if compact:
            json.dump(obj, f, separators=(",", ":"), ensure_ascii=False, default=_default, allow_nan=False)
        else:
            json.dump(obj, f, indent=1, ensure_ascii=False, default=_default, allow_nan=False)
    os.replace(tmp, path)


def _default(o):
    try:
        import numpy as np
        if isinstance(o, (np.integer,)):
            return int(o)
        if isinstance(o, (np.floating,)):
            return None if np.isnan(o) else round(float(o), 4)
        if isinstance(o, np.ndarray):
            return o.tolist()
    except ImportError:
        pass
    if o is pd.NA:
        return None
    raise TypeError(f"not serialisable: {type(o)}")
