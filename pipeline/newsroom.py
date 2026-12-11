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


def check(a, known=()):
    """Why a draft cannot go live, or "" if it can. Quotes only with a source link (never invented)."""
    miss = [k for k in NEED if not a.get(k)]
    if miss:
        return f"missing {miss}"
    if a["id"] in known:
        return "duplicate id"
    words = sum(len(p.split()) for p in a["body"])
    if words < 450:
        return f"too short ({words} words)"
    if a["kind"] == "trade" and not _link(a):
        return "trade story without a linked report"
    if any(QUOTE.search(p) for p in a["body"]) and not _link(a):
        return "quote without a linked source"
    if re.search(r"\b(bet on|lock of|take the over|take the under|hammer)\b", " ".join(a["body"]), re.I):
        return "reads as betting advice"
    return ""


def release(site=SITE):
    """Move every draft that passes check() to approved.json and publish. Returns (released ids, rejected {id: why})."""
    drafts_f = APPROVED.parent / "drafts.json"
    drafts, live = read_json(drafts_f, []) or [], read_json(APPROVED, []) or []
    known, done, bad, keep = {a["id"] for a in live}, [], {}, []
    for a in drafts:
        why = check(a, known)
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


def publish(site=SITE):
    """Copy the approved articles to the site. Drafts never reach site/."""
    arts = read_json(APPROVED, []) or []
    order = sorted(range(len(arts)), key=lambda i: (arts[i]["date"], i), reverse=True)  # newest day, latest released first
    write_json(Path(site) / "news.json", {"articles": [arts[i] for i in order][:40]})
    return len(arts)


if __name__ == "__main__":
    if sys.argv[1:2] == ["release"]:
        print(json.dumps(dict(zip(("released", "rejected"), release())), indent=1))
        raise SystemExit
    print(json.dumps(facts(sys.argv[1] if len(sys.argv) > 1 else SITE), indent=1))
