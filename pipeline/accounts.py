"""Accounts and the predictions game (docs/plans/2026-12-19-accounts-design.md). Runs after pipeline.run in the data
update: puts tonight's games and our main lines in Supabase (calls lock at tip in the database), scores finished
calls, and writes site/data/leaders.json. Needs SUPABASE_URL and SUPABASE_SERVICE_KEY (GitHub secrets); without them
it does nothing. The service key is never written anywhere.

    python -m pipeline.accounts
"""
import json
import os
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site" / "data"
STATS = ("pts", "reb", "ast", "tpm")
MIN_CALLS = 20
BADH = __import__("re").compile(r"draftkings|fanduel|betmgm|caesars|pinnacle|winamax|bet365|http|www|casino|tipster", __import__("re").I)


def _req(method, path, body=None, prefer=None):
    url, key = os.environ["SUPABASE_URL"].rstrip("/") + "/rest/v1/" + path, os.environ["SUPABASE_SERVICE_KEY"]
    h = {"apikey": key, "Authorization": f"Bearer {key}", "Content-Type": "application/json"}
    if prefer:
        h["Prefer"] = prefer
    r = urllib.request.Request(url, data=None if body is None else json.dumps(body).encode(), method=method, headers=h)
    with urllib.request.urlopen(r, timeout=30) as f:
        t = f.read()
    return json.loads(t) if t else None


def _list(v):
    if isinstance(v, str):
        import ast
        try:
            return ast.literal_eval(v)
        except (ValueError, SyntaxError):
            return []
    return v or []


def game_rows(schedule, players):
    """Tonight's games with the main lines we show (players.json next_best), keyed "<pid>|<stat>|<line>"."""
    lines = defaultdict(dict)
    for p in players:
        for b in _list(p.get("next_best")):
            if b.get("stat") in STATS and p.get("next_game"):
                lines[str(p["next_game"])][f"{p['id']}|{b['stat']}|{b['line']}"] = {"name": p["name"], "our_over": b["over"]}
    return [{"game_id": str(g["id"]), "tip": g["tip"].replace("Z", "+00:00"), "home": g["home"], "away": g["away"],
             "win_home": g.get("win_home"), "lines": lines.get(str(g["id"]), {})} for g in schedule.get("upcoming") or []]


def score(market, side, game, final):
    """(hit, model_hit) for one call; (None, None) when it can't be settled (player didn't play, line landed exactly)."""
    if market == "win":
        if final.get("home_pts") is None:
            return None, None
        won = "home" if final["home_pts"] > final["away_pts"] else "away"
        ours = "home" if (game.get("win_home") or 0.5) >= 0.5 else "away"
        return side == won, ours == won
    pid, stat, line = market.split("|")
    v = (final.get("players") or {}).get(pid, {}).get(stat)
    if v is None or float(v) == float(line):
        return None, None
    went = "over" if float(v) > float(line) else "under"
    ours = "over" if ((game.get("lines") or {}).get(market, {}).get("our_over") or 0.5) >= 0.5 else "under"
    return side == went, ours == went


def leaders(calls, handles, now):
    """Leaderboard rows: handle, calls, hits, hit rate, our model's hits on the same calls; min MIN_CALLS."""
    out = {}
    for span, days in (("month", 30), ("season", 400)):
        cut = now - timedelta(days=days)
        agg = defaultdict(lambda: [0, 0, 0])
        for c in calls:
            if c.get("hit") is None or datetime.fromisoformat(c["made_at"]) < cut:
                continue
            a = agg[c["user_id"]]
            a[0] += 1; a[1] += bool(c["hit"]); a[2] += bool(c["model_hit"])
        rows = [{"handle": handles[u], "calls": n, "hits": hi, "rate": round(hi / n, 3), "model_hits": m}
                for u, (n, hi, m) in agg.items() if n >= MIN_CALLS and u in handles and not BADH.search(handles[u])]
        out[span] = sorted(rows, key=lambda r: (-r["rate"], -r["calls"]))[:100]
    return out


def finals(gids):
    """Final scores and box lines for finished games, from the store."""
    from .store import load_games, load_players
    g, p = load_games(), load_players()
    g = g[g.game_id.astype(str).isin(gids)]
    p = p[p.game_id.astype(str).isin(gids) & (p["min"].fillna(0) > 0)]
    out = {str(r.game_id): {"home_pts": int(r.home_pts), "away_pts": int(r.away_pts), "players": {}} for r in g.itertuples()
           if r.home_pts == r.home_pts}
    for r in p.itertuples():
        if str(r.game_id) in out:
            out[str(r.game_id)]["players"][str(r.player_id)] = {s: int(getattr(r, s)) for s in STATS if getattr(r, s) == getattr(r, s)}
    return out


def main(now=None):
    if not (os.environ.get("SUPABASE_URL") and os.environ.get("SUPABASE_SERVICE_KEY")):
        print("accounts: not configured, skipped")
        return
    now = now or datetime.now(timezone.utc)
    sched = json.loads((SITE / "schedule.json").read_text())
    players = json.loads((SITE / "players.json").read_text())
    rows = game_rows(sched, players)
    if rows:
        _req("POST", "games?on_conflict=game_id", rows, "resolution=merge-duplicates")
    open_ = _req("GET", f"games?select=game_id,win_home,lines&final=is.null&tip=lt.{(now - timedelta(hours=3)).isoformat()}") or []
    fin = finals({g["game_id"] for g in open_}) if open_ else {}
    settled = 0
    for g in open_:
        f = fin.get(g["game_id"])
        if not f:
            continue
        for c in _req("GET", f"calls?select=market,side&game_id=eq.{g['game_id']}&hit=is.null") or []:
            hit, mh = score(c["market"], c["side"], g, f)
            if hit is not None:
                q = urllib.parse.quote(c["market"], safe="")
                _req("PATCH", f"calls?game_id=eq.{g['game_id']}&market=eq.{q}&side=eq.{c['side']}", {"hit": hit, "model_hit": mh})
                settled += 1
        _req("PATCH", f"games?game_id=eq.{g['game_id']}", {"final": f})
    calls = _req("GET", "calls?select=user_id,hit,model_hit,made_at&hit=not.is.null&limit=100000") or []
    handles = {p["id"]: p["handle"] for p in _req("GET", "profiles?select=id,handle&limit=100000") or []}
    (SITE / "leaders.json").write_text(json.dumps({"at": now.isoformat(timespec="seconds"), **leaders(calls, handles, now)}))
    print(f"accounts: {len(rows)} games offered, {settled} call groups scored, {len(handles)} players")


if __name__ == "__main__":
    main()
