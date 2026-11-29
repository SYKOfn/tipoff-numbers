"""The X poster: drafts unless live, the daily cap, no repeats, the one-time intro, and failures reach health."""
import json
from datetime import datetime, timedelta, timezone

import pipeline.health as H
import pipeline.xpost as X


def game(i, tip, win=0.7, result=None, out=()):
    pl = [{"name": f"P{i}{k}", "pts": 20 - k, "reb": 5 + k, "ast": 3 + k, "out": f"P{i}{k}" in out} for k in range(4)]
    p = {"day": tip.astimezone(X.ET).date().isoformat(), "tip": tip.isoformat().replace("+00:00", "Z"),
         "home": {"abbr": f"H{i}", "short": f"Home{i}"}, "away": {"abbr": f"A{i}", "short": f"Away{i}"},
         "est": {"win_home": win, "home_pts": 112, "away_pts": 105}, "players": {"home": pl, "away": []}}
    return {"game_id": i, "tip": p["tip"], "result": result}, p


def setup(tmp_path, monkeypatch, games):
    monkeypatch.setattr(X, "STATE", tmp_path / "s.json")
    monkeypatch.setattr(X, "DRAFTS", tmp_path / "d.jsonl")
    monkeypatch.setattr(X, "PAGE", tmp_path / "x")
    monkeypatch.setattr(H, "FILE", tmp_path / "h.json")
    monkeypatch.setattr(H, "ROOT", tmp_path)
    (tmp_path / "site" / "data").mkdir(parents=True, exist_ok=True)
    H._now.clear()
    monkeypatch.delenv("X_POST_LIVE", raising=False)
    monkeypatch.setattr(X, "_games", lambda day, season: [g for g in games if g[1]["day"] == day])


def drafts(tmp_path):
    f = tmp_path / "d.jsonl"
    return [json.loads(l)["text"] for l in f.read_text().splitlines()] if f.exists() else []


def test_drafts_cap_and_no_repeats(tmp_path, monkeypatch):
    now = datetime(2026, 12, 2, 23, 0, tzinfo=timezone.utc)  # 18:00 ET
    games = [game(i, now + timedelta(minutes=30)) for i in range(20)]
    setup(tmp_path, monkeypatch, games)
    X.run(now)
    X.run(now)  # a second update must not repeat anything
    t = drafts(tmp_path)
    assert len(t) == X.CAP and len(set(t)) == len(t)
    assert sum("Tip-Off Numbers is live" in x for x in t) == 1
    assert all(len(x) <= 270 for x in t)
    assert not any(w in " ".join(t).lower() for w in ("odds", "bet", "pick", "lock "))


def test_failed_live_post_is_retried_and_noted(tmp_path, monkeypatch):
    now = datetime(2026, 12, 2, 23, 0, tzinfo=timezone.utc)
    setup(tmp_path, monkeypatch, [game(1, now + timedelta(hours=3))])
    monkeypatch.setattr(X, "_send", lambda text, image=None: (H.note("x posts", "401"), False)[1])
    X.run(now)
    st = json.loads((tmp_path / "s.json").read_text())
    assert "intro" not in st.get("_once", []) and st["2026-12-02"]["n"] == 0  # nothing marked as posted
    assert H.save()["x posts"]["runs"] == 1


def test_health_counts_runs_in_a_row_and_clears(tmp_path, monkeypatch):
    monkeypatch.setattr(H, "FILE", tmp_path / "h.json")
    monkeypatch.setattr(H, "ROOT", tmp_path)
    (tmp_path / "site" / "data").mkdir(parents=True)
    for _ in range(3):
        H._now.clear(); H.note("feed", "down")
        parts = H.save()
    assert parts["feed"]["runs"] == 3
    H._now.clear()
    assert H.save() == {}
