"""Player events from ESPN play-by-play: every shot (with distance, value, made, assisted by whom), free throw,
rebound and turnover, timed in game seconds so it can be matched to the lineup on the floor (stints).

Used for: teammate on/off effects (how a player's shots, assists and rebounds change with a given teammate on or
off the floor) and shot quality (makes expected from shot distance and type, to tell real form from luck)."""
import re
from collections import Counter

from .stints import _plen, _pstart, _secs

COLS = ["game_id", "t", "side", "kind", "pid", "made", "val", "dist", "ast", "shot", "x", "y", "rep"]
_DIST = re.compile(r"(\d+)-foot")
_CLOSE = ("layup", "dunk", "tip", "putback", "alley oop", "finger roll")


def _from_xy(c):
    """Distance in feet from ESPN's court coordinate (basket near x=25, y=0); None when the coordinate is a filler."""
    try:
        x, y = float(c["x"]), float(c["y"])
    except (TypeError, KeyError, ValueError):
        return None
    if abs(x) > 100 or abs(y) > 100:
        return None
    return int(round(((x - 25) ** 2 + y ** 2) ** 0.5))


def _spot(c):
    """(x, y) in feet: x across the court from the shooter's left (0) to his right (50) as he faces the basket, which is
    at (25, 0); y is the distance out from it. (-99, -99) when ESPN has none, so the game is not asked for again.
    Direction checked on shots everybody remembers: Leonard 2019 (right), Allen 2013 (right), Irving 2016 (right),
    Doncic 2020 (left)."""
    d = _from_xy(c)
    return (-99, -99) if d is None else (int(round(float(c["x"]))), int(round(float(c["y"]))))


def build(summary, game_id=None):
    """Raw ESPN summary JSON -> list of event dicts (COLS). rep counts plays that are otherwise the same row (0 = the
    first): both free throws of a trip share the clock, the shooter and often the result, and rep is what keeps the
    second one when the file is saved (store.EVENT_KEY)."""
    plays = summary.get("plays") or []
    comps = ((summary.get("header") or {}).get("competitions") or [{}])[0].get("competitors") or []
    side_of = {str(c.get("id") or (c.get("team") or {}).get("id")): c.get("homeAway") for c in comps}
    out, seen = [], Counter()
    for p in plays:
        try:
            n = int((p.get("period") or {}).get("number") or 0)
        except (TypeError, ValueError):
            continue
        if n <= 0:
            continue
        side = side_of.get(str((p.get("team") or {}).get("id")))
        ids = [str((x.get("athlete") or {}).get("id")) for x in (p.get("participants") or []) if x.get("athlete")]
        if not side or not ids:
            continue
        t = round(_pstart(n) + _plen(n) - _secs(p.get("clock")), 1)
        typ = str((p.get("type") or {}).get("text") or "")
        text = str(p.get("text") or "").lower()
        row = {"game_id": str(game_id or ""), "t": t, "side": side, "pid": ids[0], "made": 0, "val": 0, "dist": None,
               "ast": None, "shot": None, "x": None, "y": None}
        if "Free Throw" in typ:
            row.update(kind="ft", made=int(bool(p.get("scoringPlay"))), val=1)
        elif p.get("shootingPlay"):
            val = p.get("pointsAttempted") or (3 if "three point" in text else 2)
            m = _DIST.search(text)
            dist = int(m.group(1)) if m else (1 if any(k in text for k in _CLOSE) else _from_xy(p.get("coordinate")))
            made = int(bool(p.get("scoringPlay")))
            row.update(kind="fg", made=made, val=int(val), dist=dist, shot=typ[:40],
                       ast=ids[1] if made and len(ids) > 1 else None)
            row["x"], row["y"] = _spot(p.get("coordinate"))
        elif "Offensive Rebound" in typ:
            row.update(kind="oreb")
        elif "Defensive Rebound" in typ:
            row.update(kind="dreb")
        elif "Turnover" in typ or typ == "Traveling":  # ESPN's one turnover type without the word
            row.update(kind="tov")
        else:
            continue
        same = (row["t"], row["kind"], row["pid"], row["made"], row["val"])
        row["rep"] = seen[same]
        seen[same] += 1
        out.append(row)
    return out
