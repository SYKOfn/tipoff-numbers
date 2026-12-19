from pipeline import feed, newsroom


def test_posts_from_changes():
    prev = {"status": {"1": "Active"}, "proj": {"1": ["g1", 20.0]}, "finals": [], "news": ["old"], "videos": []}
    pl = [{"id": "1", "name": "A B", "team": "BOS", "mpg": 30, "status": "Questionable", "next_game": "g1", "next_pts": 23.0,
           "next_opp": "NY", "next_home": True},
          {"id": "2", "name": "Bench", "team": "BOS", "mpg": 10, "status": "Out"}]
    res = [{"id": "g0", "home": "BOS", "away": "NY", "win_home": .7, "home_pts": 99, "away_pts": 101}]
    arts = [{"id": "old", "title": "x"}, {"id": "new", "title": "Fresh story", "team": "BOS"}]
    vids = [{"id": "v1", "title": "Highlights", "channel": "NBA"}]
    ps = feed.posts(prev, pl, res, arts, vids, {"BOS": "Celtics", "NY": "Knicks"})
    kinds = [p["kind"] for p in ps]
    assert kinds == ["status", "move", "final", "story", "video"]
    assert "Active → Questionable" in ps[0]["text"]
    assert ps[2]["text"] == "Final: Knicks beat Celtics 101–99. We had Celtics at 70%. A miss."
    assert not feed.posts(feed.snapshot(pl, res, arts, vids, prev), pl, res, arts, vids, {})


def test_video_story_needs_video():
    a = {"id": "x", "date": "2026-12-12", "kind": "video", "team": "BOS", "title": "t", "dek": "d", "body": ["it's " + "w " * 300]}
    assert newsroom.check(a) == "video story without its video"
    assert newsroom.check({**a, "video": {"id": "abc"}}) == ""
