"""Our projection at the moment each prop-line snapshot was taken (data/props/ours_at_lines.csv).

A betting test must compare a line with what we projected when it was offered, not with the tip-off projection, which
already knows the later injury news. oddsapi.archive_props leaves a marker (data/state/props_snapped.json); the next
projection step saves the numbers that changed since the last stored snapshot of that game and phase (all of them before
2026-12-30: 81% were repeats)."""
import csv
import json

from .espn_odds import keep_changes, last_rows, moved
from .store import ROOT

OUT = ROOT / "data" / "props" / "ours_at_lines.csv"
SNAP = ROOT / "data" / "state" / "props_snapped.json"
DONE = ROOT / "data" / "state" / "ours_logged.json"
STATS = ("pts", "reb", "ast", "tpm", "pra")
KEY, VALS = ("game_id", "phase", "player_id", "stat"), ("mu", "disp", "p_play")
MAX_BYTES = 20_000_000  # above this the file is rewritten without repeats (GitHub refuses files over 100 MB)
COLS = ["line_at", "ours_at", "game_id", "phase", "player_id", "name", "stat", "mu", "disp", "p_play"]


def log(gid, players, now):
    snap = (json.loads(SNAP.read_text()) if SNAP.exists() else {}).get(str(gid))
    if not snap:
        return 0
    key = f"{gid}:{snap['phase']}:{snap['at']}"
    done = json.loads(DONE.read_text()) if DONE.exists() else []
    if key in done:
        return 0
    if OUT.exists() and OUT.stat().st_size > MAX_BYTES:
        print("ours_at_lines.csv: rows kept", keep_changes(OUT, COLS, KEY, VALS))
    rows, seen = [], last_rows(OUT, KEY, VALS)
    for side in ("home", "away"):
        for x in players.get(side) or []:
            if x.get("out"):
                continue
            d = x.get("disp") or {}
            for st in STATS:
                if x.get(st) is not None:
                    v = [round(float(x[st]), 2), round(float(d.get(st, 0) or 0), 3), x.get("p_play")]
                    k = (str(gid), snap["phase"], str(x["id"]), st)
                    if k not in seen or moved(seen[k], ["" if y is None else str(y) for y in v]):
                        rows.append([snap["at"], now.isoformat(), str(gid), snap["phase"], x["id"], x["name"], st, *v])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    new = not OUT.exists()
    with open(OUT, "a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(COLS)
        w.writerows(rows)
    DONE.parent.mkdir(parents=True, exist_ok=True)
    DONE.write_text(json.dumps((done + [key])[-500:]))
    return len(rows)
