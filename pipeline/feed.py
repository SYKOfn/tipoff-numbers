"""The Feed: short posts every 15 minutes (owner, 2026-12-12: "like Twitter"). Written by the data update itself from
what changed since the last run, so it costs nothing: status changes, projections that moved, finals against our
call, new stories, new videos from verified channels. The 30-minute news desk adds a few hand-written posts through
data/news/feed_written.json. The first run only takes a snapshot, so the feed never floods."""
import hashlib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT / "data" / "state"
FEED, SNAP = STATE / "feed.json", STATE / "feed_snap.json"
WRITTEN = ROOT / "data" / "news" / "feed_written.json"
KEEP_DAYS, CAP = 4, 300
STAR_MPG = 24  # players worth a post when their status changes


def _read(p, d):
    try:
        return json.loads(Path(p).read_text())
    except (OSError, ValueError):
        return d


def _write(p, x):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_text(json.dumps(x, ensure_ascii=False, separators=(",", ":")))


def _pid(*parts):
    return hashlib.sha1("|".join(map(str, parts)).encode()).hexdigest()[:12]


def _pct(p):
    return f"{round(100 * p)}%"


def posts(prev, players, results, articles, vids, tnames):
    """New posts from what changed between snapshot prev and now. Pure, for tests."""
    out = []
    st0, pr0 = prev.get("status", {}), prev.get("proj", {})
    seen_g, seen_n, seen_v = set(prev.get("finals", [])), set(prev.get("news", [])), set(prev.get("videos", []))
    for p in players:
        pid, mpg = p["id"], p.get("mpg") or 0
        if mpg < STAR_MPG:
            continue
        s0, s1 = st0.get(pid), p.get("status") or "Active"
        link = f"#/player/{pid}"
        if pid in st0 and s0 != s1:
            nxt = f" Our number for his next game: {p['next_pts']:.1f} points." if p.get("next_pts") and not p.get("out") else ""
            out.append({"kind": "status", "text": f"{p['name']} ({p['team']}): {s0} → {s1}.{nxt}", "link": link,
                        "team": p["team"], "player": pid, "key": ("status", pid, s1)})
        g, pts = p.get("next_game"), p.get("next_pts")
        old = pr0.get(pid)
        if g and pts and old and old[0] == g and abs(pts - old[1]) >= 2 and not p.get("out"):
            up = pts > old[1]
            out.append({"kind": "move", "text": f"{p['name']} projection {'up' if up else 'down'}: {old[1]:.1f} → {pts:.1f} points "
                        f"{'vs' if p.get('next_home') else 'at'} {p.get('next_opp', '')}.", "link": link,
                        "team": p["team"], "player": pid, "key": ("move", pid, g, round(pts))})
    for r in results:
        if r["id"] in seen_g or r.get("home_pts") is None:
            continue
        hw = r["home_pts"] > r["away_pts"]
        fav = r["home"] if r["win_home"] >= .5 else r["away"]
        ch = max(r["win_home"], 1 - r["win_home"])
        right = (r["win_home"] >= .5) == hw
        win, lose = (r["home"], r["away"]) if hw else (r["away"], r["home"])
        sc = f"{max(r['home_pts'], r['away_pts'])}–{min(r['home_pts'], r['away_pts'])}"
        verdict = f"We had {tnames.get(fav, fav)} at {_pct(ch)}." + ("" if right else " A miss.")
        out.append({"kind": "final", "text": f"Final: {tnames.get(win, win)} beat {tnames.get(lose, lose)} {sc}. {verdict}",
                    "link": f"#/game/{r['id']}", "team": win, "key": ("final", r["id"])})
    for a in articles:
        if a["id"] not in seen_n:
            out.append({"kind": "story", "text": a["title"], "link": f"#/news/{a['id']}", "team": a.get("team"),
                        "key": ("story", a["id"])})
    for v in vids:
        if v["id"] not in seen_v:
            out.append({"kind": "video", "text": v["title"], "video": {"id": v["id"], "channel": v["channel"]},
                        "key": ("video", v["id"])})
    return out


def snapshot(players, results, articles, vids, prev):
    keep = lambda xs, new: list(dict.fromkeys(list(new) + list(xs)))[:400]  # noqa: E731
    return {"status": {p["id"]: p.get("status") or "Active" for p in players},
            "proj": {p["id"]: [p["next_game"], p["next_pts"]] for p in players if p.get("next_game") and p.get("next_pts")},
            "finals": keep(prev.get("finals", []), [r["id"] for r in results if r.get("home_pts") is not None]),
            "news": keep(prev.get("news", []), [a["id"] for a in articles]),
            "videos": keep(prev.get("videos", []), [v["id"] for v in vids])}


def build(site, now=None, fetch_videos=True):
    """Update data/state/feed.json and write site/data/feed.json. Returns the number of new posts."""
    now = now or datetime.now(timezone.utc)
    site = Path(site)
    players = _read(site / "players.json", [])
    results = (_read(site / "schedule.json", {}) or {}).get("results", [])
    articles = (_read(site / "news.json", {}) or {}).get("articles", [])
    teams = _read(site / "teams.json", [])
    tnames = {t["abbr"]: t["short"] for t in teams}
    vids = []
    if fetch_videos:
        from pipeline import youtube
        vids = youtube.videos([p["name"] for p in players if (p.get("mpg") or 0) >= STAR_MPG], list(tnames.values()))[:15]
    prev = _read(SNAP, None)
    feed = _read(FEED, [])
    at = now.isoformat(timespec="minutes")
    new = []
    if prev is not None:  # first run: snapshot only
        have = {x["id"] for x in feed}
        for p in posts(prev, players, results, articles, vids, tnames):
            p["id"] = _pid(*p.pop("key"))
            if p["id"] not in have:
                p["at"] = at
                new.append(p)
    for w in _read(WRITTEN, []):  # the news desk's own posts
        wid = _pid("w", w.get("at"), w.get("text"))
        if w.get("text") and wid not in {x["id"] for x in feed + new}:
            new.append({"id": wid, "kind": "note", "text": w["text"][:280], "link": w.get("link"), "at": w.get("at") or at,
                        "team": w.get("team"), "player": w.get("player")})
    cut = (now - timedelta(days=KEEP_DAYS)).isoformat()
    feed = sorted([x for x in new + feed if x["at"] >= cut], key=lambda x: x["at"], reverse=True)[:CAP]
    _write(FEED, feed)
    _write(SNAP, snapshot(players, results, articles, vids, prev or {}))
    _write(site / "feed.json", {"updated": at, "posts": [{k: v for k, v in x.items() if v is not None} for x in feed]})
    return len(new)


if __name__ == "__main__":
    print(build(ROOT / "site" / "data"))
