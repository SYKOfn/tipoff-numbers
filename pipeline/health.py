"""Which optional parts of the update failed (owner, Nov 2026: a broken feed must not stay silent).

note(part, err) records a failure during this run; save() writes data/state/health.json with, per part, how many runs
in a row it has failed. A part that did not fail this run is cleared. pipeline/notify.py sends a phone alert once a
part has failed 3 runs in a row; the accuracy page shows the list.
"""
import json
from datetime import datetime, timezone

from .store import ROOT

FILE = ROOT / "data" / "state" / "health.json"
_now = {}


def note(part, err):
    _now[part] = str(err)[:200]
    print(f"{part} skipped:", err)


def save():
    old = (json.loads(FILE.read_text()) if FILE.exists() else {}).get("parts", {})
    at = datetime.now(timezone.utc).isoformat(timespec="minutes")
    parts = {p: {"runs": old.get(p, {}).get("runs", 0) + 1, "since": old.get(p, {}).get("since", at), "error": e}
             for p, e in _now.items()}
    FILE.parent.mkdir(parents=True, exist_ok=True)
    FILE.write_text(json.dumps({"at": at, "parts": parts}, indent=1))
    (ROOT / "site" / "data" / "health.json").write_text(json.dumps({"at": at, "parts": parts}))
    return parts
