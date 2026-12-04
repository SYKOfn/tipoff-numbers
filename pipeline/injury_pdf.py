"""The NBA's official injury report (public PDFs, several per day) as a second source next to ESPN's injury list.

Cheap check 2026-12-04 (10 days, 226 regulars who sat): ESPN's list had 74% of them Out/Doubtful before tip-off,
the official report 30 minutes before tip 77%, the two together 81%. So the report only ever adds or upgrades a
player to Out/Doubtful; it never removes or softens what ESPN says.
"""
import io
import re
import unicodedata
import urllib.request
from datetime import timedelta
from zoneinfo import ZoneInfo

import pandas as pd

from .store import HIST

URL = "https://ak-static.cms.nba.com/referee/injury/Injury-Report_{d}_{hh:02d}_{mm:02d}{ap}.pdf"
STATUSES = "Out|Questionable|Doubtful|Probable|Available"
ROW = re.compile(r"([A-Z][A-Za-z'\.\-]*(?:Jr\.|Sr\.|II|III|IV)?),([A-Z][A-Za-z'\.\-]*)\s+(" + STATUSES + r")\b")
KEEP = {"Out": 1.0, "Doubtful": 0.75}


def key(name):
    """'Ernest Udeh Jr.' and the report's 'UdehJr.,Ernest' both become 'ernestudehjr'."""
    return re.sub(r"[^a-z]", "", unicodedata.normalize("NFKD", str(name)).encode("ascii", "ignore").decode().lower())


def parse(text):
    """[(name key, status)] from the report's text (names are printed 'Last,First', run together)."""
    return [(key(first + last), st) for last, first, st in ROW.findall(text or "")]


def fetch_latest(now_utc, hours_back=4):
    """Text of the newest report published in the last few hours (US Eastern time names), or None."""
    import pdfplumber
    et = now_utc.astimezone(ZoneInfo("America/New_York"))
    for back in range(hours_back * 4):
        t = et - timedelta(minutes=15 * back)
        t = t.replace(minute=t.minute - t.minute % 15)
        h12 = (t.hour - 1) % 12 + 1
        url = URL.format(d=t.strftime("%Y-%m-%d"), hh=h12, mm=t.minute, ap="AM" if t.hour < 12 else "PM")
        try:
            b = urllib.request.urlopen(url, timeout=15).read()
        except Exception:  # noqa: BLE001 (not published at that time)
            continue
        if b.startswith(b"%PDF"):
            with pdfplumber.open(io.BytesIO(b)) as pdf:
                return "\n".join(p.extract_text() or "" for p in pdf.pages)
    return None


def roster():
    """{name key: (player_id, team, name)} from the latest season's box scores (latest team wins)."""
    files = sorted(HIST.glob("players_20[0-9][0-9].csv"))
    if not files:
        return {}
    p = files[-1]
    d = pd.read_csv(p, usecols=["game_id", "team", "player_id", "name"], dtype={"player_id": str, "game_id": str})
    d = d.sort_values("game_id")
    return {key(r.name): (r.player_id, r.team, r.name) for r in d.itertuples()}


def merge(inj, rows, names):
    """Adds or upgrades to Out/Doubtful every player the official report lists that way. Returns (inj, changed)."""
    changed = 0
    for k, st in rows:
        if st not in KEEP or k not in names:
            continue
        pid, team, nm = names[k]
        lst = inj.setdefault(team, [])
        cur = next((i for i in lst if str(i.get("player_id")) == pid or key(i.get("name", "")) == k), None)
        if cur is None:
            lst.append({"player_id": pid, "name": nm, "status": st, "weight": KEEP[st], "detail": "official injury report",
                        "source": "nba"})
            changed += 1
        elif (cur.get("weight") or 0) < KEEP[st]:
            cur.update(status=st, weight=KEEP[st], source="nba")
            changed += 1
    return inj, changed

