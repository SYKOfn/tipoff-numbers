"""Our projection at the moment each prop-line snapshot was taken (data/props/ours_at_lines.csv).

A betting test must compare a line with what we projected when it was offered, not with the tip-off projection, which
already knows the later injury news. oddsapi.archive_props leaves a marker (data/state/props_snapped.json); the next
projection step saves every player's numbers for that game once per snapshot."""
import csv
import json

from .store import ROOT

OUT = ROOT / "data" / "props" / "ours_at_lines.csv"
SNAP = ROOT / "data" / "state" / "props_snapped.json"
DONE = ROOT / "data" / "state" / "ours_logged.json"
STATS = ("pts", "reb", "ast", "tpm", "pra")
COLS = ["line_at", "ours_at", "game_id", "phase", "player_id", "name", "stat", "mu", "disp", "p_play"]


def log(gid, players, now):
    snap = (json.loads(SNAP.read_text()) if SNAP.exists() else {}).get(str(gid))
    if not snap:
        return 0
    key = f"{gid}:{snap['phase']}:{snap['at']}"
    done = json.loads(DONE.read_text()) if DONE.exists() else []
    if key in done:
        return 0
    rows = []
    for side in ("home", "away"):
        for x in players.get(side) or []:
            if x.get("out"):
                continue
            d = x.get("disp") or {}
            for st in STATS:
                if x.get(st) is not None:
                    rows.append([snap["at"], now.isoformat(), str(gid), snap["phase"], x["id"], x["name"], st,
                                 round(float(x[st]), 2), round(float(d.get(st, 0) or 0), 3), x.get("p_play")])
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
