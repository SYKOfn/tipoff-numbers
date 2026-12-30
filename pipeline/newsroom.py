"""Newsroom, step 1: the reporter. Collects the day's story facts from our own published data only (results against
our calls, players far above or below their projection, tonight's key games and absences), so the writer works from
checked numbers and never invents one.

    python -m pipeline.newsroom [site_data_dir] > facts.json

Step 2 (the writer, a daily scheduled Claude task) turns these facts into ~600-word AI-assisted articles in
data/news/drafts.json. Step 3, `python -m pipeline.newsroom release`, checks each draft and moves the ones that pass to
data/news/approved.json (owner, 2026-12-11: publish automatically, no approval step), then publish() writes the site file.

    python -m pipeline.newsroom release
"""
import html
import json
import re
import sys
import urllib.request
from datetime import date, timedelta
from pathlib import Path

from .store import DATA, SITE, read_json, write_json

APPROVED = DATA / "news" / "approved.json"


def _fav(g):
    return (g["home"], g["win_home"]) if g["win_home"] >= .5 else (g["away"], 1 - g["win_home"])


QUOTE = re.compile(r"[\"\u201c]([^\"\u201d]{15,300})[\"\u201d]")


def recap(gid):
    """ESPN's game recap: headline, link, and real quotes (the sentences that carry them), for attribution.
    Early recaps often have no quotes yet; the writer quotes a player only when one is here."""
    try:
        req = urllib.request.Request(f"https://site.api.espn.com/apis/site/v2/sports/basketball/nba/summary?event={gid}",
                                     headers={"User-Agent": "Mozilla/5.0"})
        a = (json.loads(urllib.request.urlopen(req, timeout=30).read()).get("article") or {})
    except Exception:  # noqa: BLE001
        return None
    text = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", a.get("story") or ""))).strip()
    quotes = [s for s in re.split(r"(?<=[.!?\u201d\"])\s+(?=[A-Z\u201c\"])", text) if QUOTE.search(s)]
    return {"headline": a.get("headline"), "link": ((a.get("links") or {}).get("web") or {}).get("href"),
            "text": text[:1500], "quotes": quotes[:8]}


def facts(site=SITE, recaps=True):
    site = Path(site)
    sch = read_json(site / "schedule.json", {}) or {}
    res, up = sch.get("results") or [], sch.get("upcoming") or []
    out = {"night": None, "standouts": [], "tonight": []}
    if res:
        day = res[0]["day"]
        games = [g for g in res if g["day"] == day and g.get("home_pts") is not None]
        rows, stand = [], []
        for g in games:
            fav, p = _fav(g)
            win = g["home"] if g["home_pts"] > g["away_pts"] else g["away"]
            rows.append({"id": g["id"], "away": g["away"], "home": g["home"], "score": f'{g["away_pts"]}-{g["home_pts"]}',
                         "winner": win, "our_fav": fav, "our_chance": round(p, 2), "called": bool(g.get("hit"))})
            gj = read_json(site / "game" / f'{g["id"]}.json', {}) or {}
            proj = {q["name"]: (q, sd) for sd in ("home", "away") for q in (gj.get("players") or {}).get(sd, [])}
            for sd in ("home", "away"):
                for t in ((gj.get("result") or {}).get("top") or {}).get(sd, []):
                    q = proj.get(t["name"])
                    if q and q[0].get("pts") is not None and (t.get("min") or 0) >= 20:
                        stand.append({"id": q[0]["id"], "name": t["name"], "team": g[sd], "opp": g["away" if sd == "home" else "home"],
                                      "game": g["id"], "pts": t["pts"], "reb": t.get("reb"), "ast": t.get("ast"), "min": t.get("min"),
                                      "proj": round(q[0]["pts"], 1), "diff": round(t["pts"] - q[0]["pts"], 1)})
        out["night"] = {"day": day, "games": len(rows), "called": sum(r["called"] for r in rows), "results": rows,
                        "upsets": [r for r in rows if not r["called"] and r["our_chance"] >= .6]}
        stand.sort(key=lambda x: -abs(x["diff"]))
        out["standouts"] = stand[:6]
        if recaps:
            for gid in {r["id"] for r in out["night"]["upsets"]} | {x["game"] for x in out["standouts"]}:
                out.setdefault("recaps", {})[gid] = recap(gid)
    if up:
        d1 = up[0]["day"]
        for g in [g for g in up if g["day"] == d1]:
            fav, p = _fav(g)
            gj = read_json(site / "game" / f'{g["id"]}.json', {}) or {}
            outs = [q["name"] for sd in ("home", "away") for q in (gj.get("players") or {}).get(sd, []) if q.get("out")]
            out["tonight"].append({"id": g["id"], "away": g["away"], "home": g["home"], "tip": g["tip"], "fav": fav,
                                   "chance": round(p, 2), "total": round(g["total"]), "out": outs[:6]})
    return out


RUMOUR = re.compile(r"trade|rumou?r|sources|reportedly|deal|request|interest|intel|buzz|front office", re.I)


def reported(limit=50):
    """Trade news and rumours as REPORTED by ESPN (headline, summary, byline, link). The writer may only repeat what
    these say, attributed and linked; our own view is labelled as opinion. Never invent a rumour."""
    req = urllib.request.Request(f"https://site.api.espn.com/apis/site/v2/sports/basketball/nba/news?limit={limit}",
                                 headers={"User-Agent": "tipoff-numbers-site/1.0 (NBA statistics site)"})
    out = []
    for x in json.load(urllib.request.urlopen(req, timeout=20)).get("articles", []):
        t = f"{x.get('headline', '')} {x.get('description', '')}"
        link = ((x.get("links") or {}).get("web") or {}).get("href")
        if RUMOUR.search(t) and link and "/video/" not in link:
            out.append({"headline": x.get("headline"), "summary": x.get("description"), "by": x.get("byline"),
                        "date": (x.get("published") or "")[:10], "link": link})
    return out


def _link(a):
    s = a.get("source")
    return s if isinstance(s, str) else (s or {}).get("link")


NEED = ("id", "date", "kind", "team", "title", "dek", "body")


ROBOT = re.compile(r"\b(start with|worth (unpacking|saying|noting|asking)|on paper|in a sport where|it is worth|make no mistake|"
                   r"here is the thing|let us|let's be clear|at the end of the day|the reasons it lands)\b", re.I)
CONTRACT = re.compile(r"\b\w+(n't|'s|'re|'ve|'ll|'d)\b", re.I)


def robot(a, recent=()):
    """Owner, 2026-12-19: news must not read robotic. Why a draft reads robotic, or "" (stock phrases, the model in
    every line, no contractions, yesterday's opening, too long)."""
    body = " ".join(a["body"]); words = len(body.split())
    hit = ROBOT.search(body)
    if hit:
        return f"stock phrase '{hit.group(0)}'"
    if len(re.findall(r"\bour model\b", body, re.I)) > 2:
        return "'our model' more than twice"
    if words >= 120 and not CONTRACT.search(body.replace("\u2019", "'")):
        return "no contractions (write it, don't, that's)"
    first = re.split(r"(?<=[.!?])\s", a["body"][0].strip())[0].lower()
    if any(first[:40] == r[:40] for r in recent):
        return "same opening as a recent story"
    if re.match(r"(our model|our numbers|the model)\b", first):
        return "opens with the model; lead with a player or a moment"
    if words > (350 if a["kind"] in SHORT else 420):
        return f"too long ({words} words)"
    return ""


def check(a, known=(), recent=()):
    """Why a draft cannot go live, or "" if it can. Quotes only with a source link (never invented)."""
    miss = [k for k in NEED if not a.get(k)]
    if miss:
        return f"missing {miss}"
    if a["id"] in known:
        return "duplicate id"
    words = sum(len(p.split()) for p in a["body"])
    if words < (150 if a["kind"] in SHORT else 220):
        return f"too short ({words} words)"
    if a["kind"] in ("trade", "news") and not _link(a):
        return "trade story without a linked report"
    if a["kind"] == "video" and not (a.get("video") or {}).get("id"):
        return "video story without its video"
    if any(QUOTE.search(p) for p in a["body"]) and not _link(a):
        return "quote without a linked source"
    if re.search(r"\b(bet on|lock of|take the over|take the under|hammer)\b", " ".join(a["body"]), re.I):
        return "reads as betting advice"
    return robot(a, recent)


def release(site=SITE):
    """Move every draft that passes check() to approved.json and publish. Returns (released ids, rejected {id: why})."""
    drafts_f = APPROVED.parent / "drafts.json"
    drafts, live = read_json(drafts_f, []) or [], read_json(APPROVED, []) or []
    known, done, bad, keep = {a["id"] for a in live}, [], {}, []
    recent = [re.split(r"(?<=[.!?])\s", (x.get("body") or [""])[0].strip())[0].lower() for x in live[-12:]]
    for a in drafts:
        why = check(a, known, recent)
        if why:
            bad[a.get("id", "?")] = why
            keep.append(a)
        else:
            a = {k: v for k, v in a.items() if k != "words"}
            a.setdefault("at", __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(timespec="seconds"))  # exact release time for the news sitemap and RSS
            live.append(a)
            known.add(a["id"])
            done.append(a["id"])
    write_json(APPROVED, live)
    write_json(drafts_f, keep)
    publish(site)
    return done, bad


BOOK_NAMES = re.compile(r"\b(DraftKings|FanDuel|BetMGM|Caesars Sportsbook|ESPN BET|Pinnacle|Winamax)\b")


def nobook(o):
    """Owner, 2026-12-19: the site uses the books' lines but never names a bookmaker. Rewords stories at publish
    time, keeping the sentence grammatical ("DraftKings has" -> "the bookmaker has")."""
    if isinstance(o, list):
        return [nobook(x) for x in o]
    if isinstance(o, dict):
        return {k: nobook(v) for k, v in o.items()}
    if not isinstance(o, str) or not BOOK_NAMES.search(o):
        return o
    o = re.sub(r"\b[Tt]he (?=(?:DraftKings|FanDuel|BetMGM|Caesars Sportsbook|ESPN BET|Pinnacle|Winamax)\b)", "", o)
    o = BOOK_NAMES.sub(lambda m: "the bookmaker", o)
    o = re.sub(r"the bookmaker(?:(?:,| and| or) the bookmaker)+", "the bookmakers", o)
    return re.sub(r"(^|[.!?]\s+|\n)the bookmaker", lambda m: m.group(1) + "The bookmaker", o)


def picture(a, names, finals):
    """A story without a player's picture gets one (2026-12-30): the player its title names, or, for a night story, how
    many of our calls landed. names: {player id: name}; finals: the schedule's results."""
    if a.get("player") or a.get("stat"):
        return a
    title = html.unescape(a.get("title") or "")
    for i in a.get("players") or []:
        last = re.sub(r" (Jr\.?|Sr\.?|I{2,3}|IV)$", "", names.get(str(i)) or "").split(" ")[-1]
        if len(last) > 2 and re.search(rf"\b{re.escape(last)}\b", title):
            return {**a, "player": str(i)}
    if a.get("kind") == "night":
        day = str(date.fromisoformat(a["date"]) - timedelta(days=1))
        g = [x for x in finals if x.get("day") == day and x.get("home_pts") is not None and x.get("win_home") is not None]
        if g:
            hits = sum((x["win_home"] >= .5) == (x["home_pts"] > x["away_pts"]) for x in g)
            return {**a, "stat": {"n": f"{hits}/{len(g)}", "of": "calls landed"}}
    return a


def publish(site=SITE):
    """Copy the approved articles to the site. Drafts never reach site/."""
    arts = nobook(read_json(APPROVED, []) or [])
    names = {str(p["id"]): p["name"] for p in read_json(Path(site) / "players.json", []) or []}
    finals = (read_json(Path(site) / "schedule.json", {}) or {}).get("results") or []
    arts = [picture(a, names, finals) for a in arts]
    order = sorted(range(len(arts)), key=lambda i: (arts[i]["date"], i), reverse=True)  # newest day, latest released first
    write_json(Path(site) / "news.json", {"articles": [arts[i] for i in order][:40]})
    return len(arts)


DESK = DATA / "news" / "desk.json"
NEWSY = re.compile(r"trade|rumou?r|sources|reportedly|deal|request|interest|injur|surgery|out for|return|suspend|fine[ds]?\b|"
                   r"sign|waive|extension|fired|hire|record|milestone", re.I)
SHORT = {"recap", "news", "video"}  # quick desk stories (150-350 words); the rest 220-420 (owner, 2026-12-19: less text)


def desk(site=SITE, now=None, cap=2):
    """Story leads not covered yet, for the 30-minute news desk (owner, 2026-12-12: "newspapers don't publish once a
    day"). Cheap by design: no leads -> the writer is never started. Each lead is marked taken when handed out, so a
    lead the writer skips does not come back every half hour. Order: ESPN reports, notable finished games, the night
    wrap, players far off our projection, the day's best preview."""
    from datetime import datetime, timedelta, timezone
    now = now or datetime.now(timezone.utc)
    site = Path(site)
    st = read_json(DESK, {}) or {}
    taken = st.setdefault("taken", {})
    live = read_json(APPROVED, []) or []
    used_links = {_link(a) for a in live if _link(a)}
    used = {(a["kind"], a.get("game")) for a in live} | {("player", a.get("player")) for a in live if a.get("kind") == "player"}
    f = facts(site, recaps=False)
    leads = []
    try:
        req = urllib.request.Request("https://site.api.espn.com/apis/site/v2/sports/basketball/nba/news?limit=40",
                                     headers={"User-Agent": "tipoff-numbers-site/1.0 (NBA statistics site)"})
        arts = json.load(urllib.request.urlopen(req, timeout=20)).get("articles", [])
    except Exception:  # noqa: BLE001
        arts = []
    for x in arts:
        link = ((x.get("links") or {}).get("web") or {}).get("href")
        t = f"{x.get('headline', '')} {x.get('description', '')}"
        pub = x.get("published") or ""
        if not link or "/video/" in link or link in used_links or not NEWSY.search(t) or re.search(r"live updates|buzz:", t, re.I):
            continue
        try:
            if now - datetime.fromisoformat(pub.replace("Z", "+00:00")) > timedelta(hours=18):
                continue
        except ValueError:
            continue
        kind = "trade" if RUMOUR.search(t) else "news"
        leads.append({"key": f"report:{link}", "kind": kind, "report": {"headline": x.get("headline"), "summary": x.get("description"),
                      "by": x.get("byline"), "published": pub, "link": link}})
    n = f.get("night")
    if n:
        notable = {r["id"] for r in n["upsets"]} | {s["game"] for s in f["standouts"] if abs(s["diff"]) >= 10}
        for r in n["results"]:
            if r["id"] in notable and ("recap", r["id"]) not in used and ("night", r["id"]) not in used:
                leads.append({"key": f"recap:{r['id']}", "kind": "recap", "game": r,
                              "standouts": [s for s in f["standouts"] if s["game"] == r["id"]], "espn_recap": None})
        still = [g for g in f.get("tonight", []) if g.get("tip", "")[:10] <= n["day"]]
        if not still and not any(a["kind"] == "night" and a["date"] >= n["day"] for a in live):
            leads.append({"key": f"night:{n['day']}", "kind": "night", "night": n, "standouts": f["standouts"]})
        for s in f["standouts"][:3]:
            if abs(s["diff"]) >= 12 and ("player", s["id"]) not in used:
                leads.append({"key": f"player:{s['id']}:{n['day']}", "kind": "player", "standout": s})
    for g in sorted(f.get("tonight", []), key=lambda g: abs(g["chance"] - .5))[:2]:
        try:
            left = datetime.fromisoformat(g["tip"].replace("Z", "+00:00")) - now
        except (KeyError, ValueError):
            continue
        if timedelta(hours=1) <= left <= timedelta(hours=10) and ("preview", g["id"]) not in used:
            leads.append({"key": f"preview:{g['id']}", "kind": "preview", "game": g})
    day = now.date().isoformat()
    try:  # one video story a day: the newest NBA-channel clip about a player we track (title and link only)
        from pipeline import youtube
        pl = read_json(site / "players.json", []) or []
        names = {p["name"]: p for p in pl if (p.get("mpg") or 0) >= 24}
        for v in youtube.videos(list(names), ()):
            if v["channel"] == "NBA" and v["players"] and not any(a["kind"] == "video" and a["date"] == day for a in live):
                p = names[v["players"][0]]
                leads.append({"key": f"video:{v['id']}", "kind": "video", "video": v,
                              "player": {k: p.get(k) for k in ("id", "name", "team", "ppg", "l5", "next_pts", "next_opp",
                                                               "next_tip", "next_game", "status", "next_best")}})
                break
    except Exception:  # noqa: BLE001
        pass
    if now.hour >= 12 and not any(a["kind"] == "take" and a["date"] == day for a in live):
        leads.append({"key": f"take:{day}", "kind": "take", "facts": {k: f.get(k) for k in ("tonight", "standouts", "night")}})
    out = [l for l in leads if l["key"] not in taken][:cap]
    for l in out:
        taken[l["key"]] = now.isoformat(timespec="minutes")
        gid = (l.get("game") or {}).get("id") or (l.get("standout") or {}).get("game")
        if l["kind"] in ("recap", "player") and gid:
            l["espn_recap"] = recap(gid)
    cut = (now - timedelta(days=4)).isoformat()
    st["taken"] = {k: v for k, v in taken.items() if v >= cut}
    write_json(DESK, st)
    return out


if __name__ == "__main__":
    if sys.argv[1:2] == ["desk"]:
        ls = desk()
        print(json.dumps(ls, indent=1) if ls else "NONE")
        raise SystemExit
    if sys.argv[1:2] == ["release"]:
        print(json.dumps(dict(zip(("released", "rejected"), release())), indent=1))
        raise SystemExit
    print(json.dumps(facts(sys.argv[1] if len(sys.argv) > 1 else SITE), indent=1))
