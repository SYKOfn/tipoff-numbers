"""Phone alarms for outages (ntfy, NTFY_TOPIC secret). Standard library only: it must work when the update failed
before the packages were installed.

    python -m pipeline.alarm failed   # update.yml, if: failure(): the data update broke
    python -m pipeline.alarm ok       # update.yml, last step: back to normal after a failure
    python -m pipeline.alarm stale    # watchdog.yml: data older than STALE_MIN while a game is within 3 hours

One alarm per outage: a run alerts only when the previous finished run of the same workflow did not fail
(GitHub API, GITHUB_TOKEN). The stale check exits 1 while stale, so its own run history marks the outage."""
import json
import os
import subprocess
import sys
import urllib.request
from datetime import datetime, timezone

from pipeline import should_run as SR

STALE_MIN = 45
SITE = "https://sykofn.github.io/tipoff-numbers/"


def send(title, message, priority=4):
    topic = os.environ.get("NTFY_TOPIC", "").strip()
    if not topic:
        print("alarm: no NTFY_TOPIC set; not sent:", title)
        return False
    body = {"topic": topic, "title": title, "message": message, "priority": priority, "click": SITE}
    req = urllib.request.Request("https://ntfy.sh/", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=20) as r:
        print("alarm: sent", title, r.status)
    return True


def previous_conclusion():
    """'success' / 'failure' of the last finished run of this workflow before this one (skipping cancelled runs),
    or None when it cannot be read (then the alarm is sent: better twice than never)."""
    repo, run_id, token = (os.environ.get(k, "") for k in ("GITHUB_REPOSITORY", "GITHUB_RUN_ID", "GITHUB_TOKEN"))
    wf = os.environ.get("ALARM_WORKFLOW", "")
    if not (repo and token and wf):
        return None
    url = f"https://api.github.com/repos/{repo}/actions/workflows/{wf}/runs?status=completed&per_page=20"
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            runs = json.load(r).get("workflow_runs", [])
    except Exception as e:  # noqa: BLE001
        print("alarm: cannot read run history:", e)
        return None
    for run in runs:
        if str(run.get("id")) != run_id and run.get("conclusion") in ("success", "failure"):
            return run["conclusion"]
    return None


def stale_reason(now, ups, last):
    """Why the data counts as stale now, or None: a game tips within 3 hours (or is under way) and the last data
    update is older than STALE_MIN minutes."""
    _, near = SR._games_near(now, ups)
    age = SR.data_age_min(now, last)
    if near and (age is None or age > STALE_MIN):
        return f"Last data update {'unknown' if age is None else f'{age:.0f} minutes ago'}; {near}."
    return None


def last_data_commit():
    out = subprocess.run(["git", "log", "-1", "--grep=^Data update", "--format=%ct %s"], capture_output=True, text=True)
    return out.stdout.strip()


def main(mode):
    if mode == "failed":
        if previous_conclusion() != "failure":
            send("Tip-Off Numbers: data update failed",
                 "The 15-minute update broke; the site keeps its last good version. Details: GitHub, Actions, update.")
        return 0
    if mode == "ok":
        if previous_conclusion() == "failure":
            send("Tip-Off Numbers: back to normal", "The data update works again.", priority=3)
        return 0
    if mode == "stale":
        now = datetime.now(timezone.utc)
        ups = SR.read_json(SR.STATE / "upcoming.json", []) or []
        why = stale_reason(now, ups, last_data_commit())
        if not why:
            print("alarm: data fresh enough")
            return 0
        print("alarm: stale:", why)
        if previous_conclusion() != "failure":
            send("Tip-Off Numbers: data is stale before games", why + " Updates may have stopped.")
        return 1
    print("usage: python -m pipeline.alarm failed|ok|stale")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else ""))
