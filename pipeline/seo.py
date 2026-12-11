"""Findable, shareable pages (plan B7, 2026-12-04; real pages without a redirect since 2026-12-11). The app lives on hash routes (#/game/ID), which search engines
and link previews do not read, so each upcoming game and each regular player also gets a small static page with a
real title, description and preview tags. They carry the numbers as plain HTML and link to the app page. Plus sitemap.xml and robots.txt.
Files are only rewritten when their text changes, so the 15-minute data commits stay small."""
import html
import json
from datetime import datetime, timezone

from .store import ROOT, SITE

WEB = ROOT / "site"
BASE = "https://sykofn.github.io/tipoff-numbers/"
IMG = BASE + "icons/icon-512.png"
INDEXNOW_KEY = "3f99999f61a786a396e25b4c341825f3"  # site/<key>.txt holds it; IndexNow engines (Bing, Yandex, Seznam) check it before accepting pings


def _page(title, desc, route, path, body, img=None):
    t, d = html.escape(title), html.escape(desc)
    card = "summary_large_image" if img else "summary"
    img = img or IMG
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{t}</title><meta name="description" content="{d}">
<link rel="canonical" href="{BASE}{path}"><meta name="robots" content="max-image-preview:large">
<meta property="og:type" content="website"><meta property="og:site_name" content="Tip-Off Numbers">
<meta property="og:title" content="{t}"><meta property="og:description" content="{d}">
<meta property="og:url" content="{BASE}{path}"><meta property="og:image" content="{img}"><meta name="twitter:image" content="{img}">
<meta name="twitter:card" content="{card}"><meta name="twitter:title" content="{t}"><meta name="twitter:description" content="{d}">
<style>{NEWS_CSS}{TABLE_CSS}</style>
</head><body><header><a class="k" href="../../">Tip-Off Numbers</a><h1>{t}</h1></header><main>{body}
<a class="go" href="../../#/{route}">Open with live numbers</a></main>
<footer>Predictions, not betting advice. Estimates are frozen at tip-off and scored afterwards on our public track record.</footer></body></html>
"""


def _xc():
    from . import xcard
    return xcard


def _img(stem, keep, render):
    """Writes the link-preview image site/s/<stem>.png; returns its URL (versioned by content, previews cache hard) or
    None if it cannot be drawn (the site icon is used instead)."""
    import hashlib
    try:
        b = render()
    except Exception:  # noqa: BLE001 (missing font or bad colour: fall back to the icon)
        return None
    f = WEB / "s" / f"{stem}.png"
    keep.add(f.name)
    if not f.exists() or f.read_bytes() != b:
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(b)
    return f"{BASE}s/{stem}.png?v={hashlib.sha1(b).hexdigest()[:8]}"


def _write(path, text, keep):
    keep.add(path.name)
    if not path.exists() or path.read_text() != text:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)


def write(now=None):
    """Writes site/s/g/<game>.html, site/s/p/<player>.html, site/sitemap.xml and site/robots.txt; removes stale pages."""
    now = now or datetime.now(timezone.utc)
    teams = {t["abbr"]: t for t in json.loads((SITE / "teams.json").read_text())}
    name = lambda a: (teams.get(a) or {}).get("name", a)
    sh = lambda a: (teams.get(a) or {}).get("short", a)
    col = lambda a: (teams.get(a) or {}).get("color", "#555555")
    sched = json.loads((SITE / "schedule.json").read_text())
    urls = [BASE]
    keep = set()
    for g in sched.get("upcoming") or []:
        if g.get("win_home") is None:
            continue
        a, h_ = name(g["away"]), name(g["home"])
        fav, p = (h_, g["win_home"]) if g["win_home"] >= 0.5 else (a, 1 - g["win_home"])
        hp, ap = (g["total"] + g["margin"]) / 2, (g["total"] - g["margin"]) / 2
        title = f"{a} at {h_}, {g['day']}: win chances and projected score"
        desc = (f"{fav} win {round(p * 100)}% of the time in our model. Projected score {a} {ap:.0f}, {h_} {hp:.0f}"
                f" (total {g['total']:.1f}).{' ' + g['story'] if g.get('story') else ''}")
        gp_ = SITE / "game" / f"{g['id']}.json"
        body = (f"<p class=\"dek\">{html.escape(desc)}</p><p>Estimates from team ratings, rest, travel and availability, frozen at tip-off and scored afterwards.</p>"
                + game_body(g, json.loads(gp_.read_text()) if gp_.exists() else None, name))
        img = _img(f"g/{g['id']}", keep, lambda: _xc().team_split(
            sh(g["away"]), sh(g["home"]), 1 - g["win_home"], g["win_home"], (col(g["away"]), col(g["home"])),
            when=str(g["day"]), proj=(round(ap), round(hp))))
        _write(WEB / "s" / "g" / f"{g['id']}.html", _page(title, desc, f"game/{g['id']}", f"s/g/{g['id']}.html", body, img), keep)
        urls.append(f"{BASE}s/g/{g['id']}.html")
    for p in json.loads((SITE / "players.json").read_text()):
        if (p.get("gp") or 0) < 5:
            continue
        team = name(p["team"])
        title = f"{p['name']} projections and stats, {team}"
        nxt = ""
        if p.get("next_pts") is not None and not p.get("out") and p.get("next_opp"):
            nxt = (f" Next game {'vs' if p.get('next_home') else 'at'} {name(p['next_opp'])}: {p['next_pts']:.0f} points,"
                   f" {p.get('next_reb') or 0:.0f} rebounds, {p.get('next_ast') or 0:.0f} assists projected.")
        desc = (f"{p['name']} averages {p.get('ppg') or 0:.1f} points, {p.get('rpg') or 0:.1f} rebounds and"
                f" {p.get('apg') or 0:.1f} assists in {p['gp']} games this season.{nxt}")
        pp_ = SITE / "player" / f"{p['id']}.json"
        body = f"<p class=\"dek\">{html.escape(desc)}</p>" + player_body(p, json.loads(pp_.read_text()) if pp_.exists() else None, name)
        img = None
        soon = p.get("next_tip") and (datetime.fromisoformat(str(p["next_tip"]).replace("Z", "+00:00")) - now).total_seconds() < 30 * 3600
        if nxt and soon:  # images only for players with a game in the next 30 hours (keeps the 15-minute run quick)
            rows = [(l, f"{p[k]:.1f}", p[k] / m, "mint") for k, l, m in (("next_pts", "Points", 40), ("next_reb", "Rebounds", 16),
                    ("next_ast", "Assists", 12), ("next_tpm", "Threes", 6)) if p.get(k) is not None]
            img = _img(f"p/{p['id']}", keep, lambda: _xc().card(
                p["name"], f"{'vs' if p.get('next_home') else 'at'} {sh(p['next_opp'])} · our projection for the next game", rows))
        _write(WEB / "s" / "p" / f"{p['id']}.html", _page(title, desc, f"player/{p['id']}", f"s/p/{p['id']}.html", body, img), keep)
        urls.append(f"{BASE}s/p/{p['id']}.html")
    fresh = []
    urls += news_pages(keep, teams, fresh)
    arts = (json.loads((SITE / "news.json").read_text()) if (SITE / "news.json").exists() else {}).get("articles") or []
    _write(WEB / "news-sitemap.xml", news_sitemap(arts, now), set())
    _write(WEB / "feed.xml", rss(arts), set())
    if fresh:
        indexnow(fresh + [BASE + "news-sitemap.xml"])
    for sub in ("g", "p", "n"):  # games played, players who left the list, stories no longer listed
        for f in [*(WEB / "s" / sub).glob("*.html"), *(WEB / "s" / sub).glob("*.png")]:
            if f.name not in keep:
                f.unlink()
    sm = ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
          + "".join(f"<url><loc>{html.escape(u)}</loc></url>\n" for u in urls) + "</urlset>\n")
    _write(WEB / "sitemap.xml", sm, set())
    _write(WEB / "robots.txt", f"User-agent: *\nAllow: /\nSitemap: {BASE}sitemap.xml\nSitemap: {BASE}news-sitemap.xml\n", set())
    return len(urls)


TABLE_CSS = ("table{border-collapse:collapse;width:100%;font-size:16px;margin:16px 0;font-variant-numeric:tabular-nums}"
             "th,td{padding:8px 6px;border-bottom:1px solid #dfe2e6;text-align:right}th:first-child,td:first-child{text-align:left}"
             "th{font:500 12px ui-monospace,monospace;text-transform:uppercase;letter-spacing:.05em;color:#5b6169}"
             "h2{font-size:24px;letter-spacing:-.02em;margin:28px 0 4px}"
             "@media (prefers-color-scheme:dark){th,td{border-color:#26282c}th{color:#8f959d}}")


def _table(head, rows):
    e = lambda v: html.escape(str(v))
    return ("<table><thead><tr>" + "".join(f"<th>{e(x)}</th>" for x in head) + "</tr></thead><tbody>"
            + "".join("<tr>" + "".join(f"<td>{e(x)}</td>" for x in r) + "</tr>" for r in rows) + "</tbody></table>")


def _f(x, d=1):
    return "–" if x is None else f"{x:.{d}f}"


def game_body(g, payload, name):
    """Readable content for a game page: the estimate plus each side's projected players."""
    out = ""
    for side in ("away", "home"):
        pl = [x for x in ((payload or {}).get("players") or {}).get(side, []) if not x.get("out") and x.get("pts") is not None]
        pl.sort(key=lambda x: -(x.get("pts") or 0))
        if pl:
            out += f"<h2>{html.escape(name(g[side]))}: projected players</h2>" + _table(
                ["Player", "Min", "Pts", "Reb", "Ast", "3PM"],
                [[x["name"], _f(x.get("min"), 0), _f(x.get("pts")), _f(x.get("reb")), _f(x.get("ast")), _f(x.get("tpm"))] for x in pl[:8]])
    return out


def player_body(p, page, name):
    """Readable content for a player page: season averages, tonight's lines and his last 10 games against our numbers."""
    out = "<h2>This season</h2>" + _table(["Games", "Min", "Pts", "Reb", "Ast", "3PM"],
                                          [[p.get("gp"), _f(p.get("mpg")), _f(p.get("ppg")), _f(p.get("rpg")), _f(p.get("apg")), _f(p.get("tpm"))]])
    lab = {"pts": "Points", "reb": "Rebounds", "ast": "Assists", "tpm": "Threes"}
    if p.get("bl"):
        out += "<h2>Next game: the books' main lines</h2>" + _table(
            ["Stat", "Line", "Our number", "Our chance over", "Last 10 over"],
            [[lab.get(k, k), _f(b[0]), _f(b[4]), f"{round(b[1] * 100)}%", f"{b[2]}/{b[3]}"] for k, b in p["bl"].items()])
    log = [x for x in (page or {}).get("log") or [] if x.get("min")][:10]
    if log:
        out += "<h2>Last 10 games against our numbers</h2>" + _table(
            ["Date", "Opponent", "Min", "Pts", "Our pts", "Reb", "Ast"],
            [[x["day"], ("vs " if x.get("home") else "at ") + name(x["opp"]), x["min"], x["pts"], _f((x.get("proj") or {}).get("pts")),
              x["reb"], x["ast"]] for x in log])
    return out


NEWS_CSS = ("body{font:19px/1.6 Inter,system-ui,sans-serif;margin:0;color:#0d0e10;background:#f3f4f5}"
            "header,main,footer{max-width:68ch;margin:0 auto;padding:0 20px}header{padding-top:28px}"
            "a{color:#c2410c}.k{font:500 13px ui-monospace,monospace;letter-spacing:.06em;text-transform:uppercase;color:#5b6169}"
            "h1{font-size:clamp(34px,6vw,56px);line-height:1.02;letter-spacing:-.035em;margin:10px 0 14px}"
            ".dek{font-size:21px;color:#3f444b}.go{display:inline-block;margin:18px 0;padding:12px 18px;background:#0d0e10;color:#fff;text-decoration:none}"
            "footer{padding:24px 20px 48px;color:#5b6169;font-size:15px;border-top:1px solid #dfe2e6;margin-top:32px}"
            "@media (prefers-color-scheme:dark){body{background:#060607;color:#eeeff1}.dek{color:#b4b9c0}.k,footer{color:#8f959d}.go{background:#eeeff1;color:#0d0e10}a{color:#ff6a2b}}")


def news_pages(keep, teams, new=None):
    """Each published story as a real, readable page (full text, no redirect) so search engines index it, with a
    NewsArticle schema and its own preview image. The app page stays the main reading place for visitors."""
    arts = (json.loads((SITE / "news.json").read_text()) if (SITE / "news.json").exists() else {}).get("articles") or []
    urls = []
    for a in arts:
        sid = a["id"]
        path = f"s/n/{sid}.html"
        kind = {"night": "Last night"}.get(a.get("kind"), str(a.get("kind") or "Story").capitalize())
        st = a.get("stat") or {}
        f = WEB / "s" / "n" / f"{sid}.png"
        keep.add(f.name)
        if not f.exists():  # stories never change after release: draw once
            try:
                b = _xc().news_card(f"{kind} · {a['date']}", a["title"], (teams.get(a.get("team")) or {}).get("color"),
                                    st.get("n"), (st.get("of") or "") + (f" · our number {st['vs']}" if st.get("vs") else ""))
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_bytes(b)
            except Exception:  # noqa: BLE001
                pass
        img = f"{BASE}s/n/{sid}.png" if f.exists() else IMG
        src = a.get("source")
        link = src if isinstance(src, str) else (src or {}).get("link")
        sname = "the ESPN recap" if isinstance(src, str) else f"the report by {(src or {}).get('name', 'ESPN')}"
        t, d = html.escape(a["title"]), html.escape(a.get("dek") or "")
        ld = json.dumps({"@context": "https://schema.org", "@type": "NewsArticle", "headline": a["title"][:110],
                         "description": a.get("dek"), "image": [img], "datePublished": a["date"],
                         "author": {"@type": "Organization", "name": "Tip-Off Numbers"},
                         "publisher": {"@type": "Organization", "name": "Tip-Off Numbers"},
                         "mainEntityOfPage": BASE + path}).replace("</", "<\\/")
        body = "".join(f"<p>{html.escape(p)}</p>" for p in a.get("body") or [])
        page = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{t} · Tip-Off Numbers</title><meta name="description" content="{d}">
<link rel="canonical" href="{BASE}{path}"><meta name="robots" content="max-image-preview:large"><link rel="alternate" type="application/rss+xml" title="Tip-Off Numbers news" href="{BASE}feed.xml">
<meta property="og:type" content="article"><meta property="og:site_name" content="Tip-Off Numbers">
<meta property="og:title" content="{t}"><meta property="og:description" content="{d}"><meta property="og:url" content="{BASE}{path}">
<meta property="og:image" content="{img}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{t}"><meta name="twitter:description" content="{d}"><meta name="twitter:image" content="{img}">
<script type="application/ld+json">{ld}</script>
<style>{NEWS_CSS}</style></head><body>
<header><a href="../../#/news">Tip-Off Numbers · News</a></header>
<main><article><p class="k">{html.escape(kind)} · {html.escape(a['date'])} · AI-assisted</p><h1>{t}</h1><p class="dek">{d}</p>
<a class="go" href="../../#/news/{html.escape(sid)}">Read with our live numbers</a>
{body}</article></main>
<footer>By Tip-Off Numbers. AI-assisted, from our published numbers{f'; facts from <a href="{html.escape(link)}" rel="noopener">{html.escape(sname)}</a>' if link else ''}. Predictions, not betting advice.</footer>
</body></html>
"""
        if new is not None and not (WEB / "s" / "n" / f"{sid}.html").exists():
            new.append(BASE + path)
        _write(WEB / "s" / "n" / f"{sid}.html", page, keep)
        urls.append(BASE + path)
    return urls


def news_sitemap(arts, now):
    """Google News sitemap: stories from the last 2 days only (Google's rule), with title and publication date."""
    from datetime import timedelta
    cut = (now.date() - timedelta(days=2)).isoformat()
    e = html.escape
    items = "".join(f"<url><loc>{BASE}s/n/{e(a['id'])}.html</loc><news:news><news:publication><news:name>Tip-Off Numbers</news:name>"
                    f"<news:language>en</news:language></news:publication><news:publication_date>{e(a.get('at') or a['date'])}"
                    f"</news:publication_date><news:title>{e(a['title'])}</news:title></news:news></url>\n"
                    for a in arts if str(a.get("date", "")) >= cut)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
            'xmlns:news="http://www.google.com/schemas/sitemap-news/0.9">\n' + items + "</urlset>\n")


def rss(arts):
    """RSS 2.0 feed of the latest 30 stories for news readers and aggregators."""
    from email.utils import format_datetime
    e = html.escape

    def when(a):
        try:
            return format_datetime(datetime.fromisoformat(str(a.get("at") or a["date"] + "T08:00:00+00:00")))
        except ValueError:
            return ""
    items = "".join(f"<item><title>{e(a['title'])}</title><link>{BASE}s/n/{e(a['id'])}.html</link>"
                    f"<guid isPermaLink=\"true\">{BASE}s/n/{e(a['id'])}.html</guid><pubDate>{when(a)}</pubDate>"
                    f"<description>{e(a.get('dek') or '')}</description></item>\n" for a in arts[:30])
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>Tip-Off Numbers news</title>'
            f"<link>{BASE}#/news</link><description>NBA stories built on our published numbers. AI-assisted. "
            "Predictions, not betting advice.</description><language>en</language>\n" + items + "</channel></rss>\n")


def indexnow(urls):
    """Tells IndexNow search engines (Bing, Yandex, Seznam, Naver) about new pages at once. Google does not take part.
    Best effort: a failure only means they find the pages through the sitemap later."""
    import urllib.request
    body = json.dumps({"host": "sykofn.github.io", "key": INDEXNOW_KEY, "keyLocation": f"{BASE}{INDEXNOW_KEY}.txt",
                       "urlList": urls[:100]}).encode()
    try:
        req = urllib.request.Request("https://api.indexnow.org/indexnow", data=body,
                                     headers={"Content-Type": "application/json; charset=utf-8"})
        urllib.request.urlopen(req, timeout=20).close()
    except Exception:  # noqa: BLE001
        pass
