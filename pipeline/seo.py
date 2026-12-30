"""Findable, shareable pages (plan B7, 2026-12-04; real pages without a redirect since 2026-12-11). The app lives on hash routes (#/game/ID), which search engines
and link previews do not read, so each upcoming game and each regular player also gets a small static page with a
real title, description and preview tags. They carry the numbers as plain HTML and link to the app page. Plus sitemap.xml and robots.txt.
Files are only rewritten when their text changes, so the 15-minute data commits stay small."""
import html
import json
from datetime import datetime, timedelta, timezone

from .store import ROOT, SITE

WEB = ROOT / "site"
BASE = "https://sykofn.github.io/tipoff-numbers/"
IMG = BASE + "icons/og.png"
INDEXNOW_KEY = "3f99999f61a786a396e25b4c341825f3"  # site/<key>.txt holds it; IndexNow engines (Bing, Yandex, Seznam) check it before accepting pings


# Static pages load nothing from other sites except ESPN/NBA images; the app shell adds ESPN's API and YouTube (no-cookie).
CSP = ("default-src 'self'; img-src 'self' data: https://a.espncdn.com https://cdn.nba.com https://upload.wikimedia.org;"
       " style-src 'self' 'unsafe-inline'; script-src 'self'; object-src 'none'; base-uri 'self'; form-action 'self'")
CSP_META = f'<meta http-equiv="Content-Security-Policy" content="{CSP}">'
ORG = {"@type": "Organization", "name": "Tip-Off Numbers", "url": BASE}


def ld(obj):
    """schema.org JSON-LD (plan W1, 2026-12-19): a script tag safe to put in HTML."""
    return '<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", **obj}).replace("</", "<\\/") + "</script>"


def _page(title, desc, route, path, body, img=None, data=None):
    t, d = html.escape(title), html.escape(desc)
    img = img or IMG
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{t}</title><meta name="description" content="{d}">
<link rel="canonical" href="{BASE}{path}"><meta name="robots" content="max-image-preview:large"><link rel="icon" href="../../favicon.svg" type="image/svg+xml">
<meta property="og:type" content="website"><meta property="og:site_name" content="Tip-Off Numbers">
<meta property="og:title" content="{t}"><meta property="og:description" content="{d}">
<meta property="og:url" content="{BASE}{path}"><meta property="og:image" content="{img}"><meta name="twitter:image" content="{img}">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{t}"><meta name="twitter:description" content="{d}">
{CSP_META}{ld(data) if data else ""}<style>{NEWS_CSS}{TABLE_CSS}</style>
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
    gday_of = {str(g["id"]): str(g.get("day") or "") for g in sched.get("upcoming") or []}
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
        _write(WEB / "s" / "g" / f"{g['id']}.html", _page(title, desc, f"game/{g['id']}", f"s/g/{g['id']}.html", body, img, data={
            "@type": "SportsEvent", "name": f"{a} at {h_}", "description": desc, "sport": "Basketball", "startDate": g.get("tip") or str(g["day"]),
            "eventStatus": "https://schema.org/EventScheduled", "url": f"{BASE}s/g/{g['id']}.html", "image": [img or IMG],
            "homeTeam": {"@type": "SportsTeam", "name": h_}, "awayTeam": {"@type": "SportsTeam", "name": a},
            "competitor": [{"@type": "SportsTeam", "name": h_}, {"@type": "SportsTeam", "name": a}], "organizer": {"@type": "SportsOrganization", "name": "NBA"}}), keep)
        urls.append(f"{BASE}s/g/{g['id']}.html")
    for p in json.loads((SITE / "players.json").read_text()):
        if (p.get("gp") or 0) < 5:
            continue
        team = name(p["team"])
        opp_ = name(p["next_opp"]) if p.get("next_opp") else ""
        gday = gday_of.get(str(p.get("next_game")), "")
        title = (f"{p['name']} points projection vs {sh(p['next_opp'])}, {_md(gday)}" if p.get("next_pts") is not None and not p.get("out")
                 and p.get("next_opp") else f"{p['name']} stats and projections, {team}")
        nxt = ""
        if p.get("next_pts") is not None and not p.get("out") and p.get("next_opp"):
            nxt = (f" Next game {'vs' if p.get('next_home') else 'at'} {name(p['next_opp'])}: {p['next_pts']:.1f} points,"
                   f" {p.get('next_reb') or 0:.1f} rebounds, {p.get('next_ast') or 0:.1f} assists projected.")
        desc = (f"{p['name']} averages {p.get('ppg') or 0:.1f} points, {p.get('rpg') or 0:.1f} rebounds and"
                f" {p.get('apg') or 0:.1f} assists in {p['gp']} games this season.{nxt}")
        pp_ = SITE / "player" / f"{p['id']}.json"
        body = (f"<p class=\"dek\">{html.escape(desc)}</p>" + player_qa(p, json.loads(pp_.read_text()) if pp_.exists() else None, name, gday)
                + player_body(p, json.loads(pp_.read_text()) if pp_.exists() else None, name)
                + f'<p><a href="../t/{html.escape(p["team"])}.html">{html.escape(team)}: playoff chances and projected wins</a></p>')
        img = None
        soon = p.get("next_tip") and (datetime.fromisoformat(str(p["next_tip"]).replace("Z", "+00:00")) - now).total_seconds() < 30 * 3600
        if nxt and soon:  # images only for players with a game in the next 30 hours (keeps the 15-minute run quick)
            rows = [(l, f"{p[k]:.1f}", p[k] / m, "mint") for k, l, m in (("next_pts", "Points", 40), ("next_reb", "Rebounds", 16),
                    ("next_ast", "Assists", 12), ("next_tpm", "Threes", 6)) if p.get(k) is not None]
            img = _img(f"p/{p['id']}", keep, lambda: _xc().card(
                p["name"], f"{'vs' if p.get('next_home') else 'at'} {sh(p['next_opp'])} · our projection for the next game", rows))
        _write(WEB / "s" / "p" / f"{p['id']}.html", _page(title, desc, f"player/{p['id']}", f"s/p/{p['id']}.html", body, img, data={
            "@type": "ProfilePage", "name": title, "description": desc, "url": f"{BASE}s/p/{p['id']}.html", "dateModified": now.isoformat(timespec="seconds"),
            "mainEntity": {"@type": "Person", "name": p["name"], "memberOf": {"@type": "SportsTeam", "name": team}}}), keep)
        urls.append(f"{BASE}s/p/{p['id']}.html")
    fresh = []
    urls += news_pages(keep, teams, fresh)
    urls += team_pages(keep, teams, sched)
    urls += report_pages(keep)
    urls += nights_page(keep, name, sh, now)
    arts = (json.loads((SITE / "news.json").read_text()) if (SITE / "news.json").exists() else {}).get("articles") or []
    _write(WEB / "news-sitemap.xml", news_sitemap(arts, now), set())
    _write(WEB / "feed.xml", rss(arts), set())
    for ab, tm in teams.items():  # per-team news feeds and calendars (research 2026-12-19: channels that hold no reader data)
        nm = (tm or {}).get("short") or ab
        _write(WEB / "feeds" / f"{ab}.xml", rss([a for a in arts if ab in (a.get("teams") or [a.get("team")])], f"Tip-Off Numbers: {nm}"), set())
        _write(WEB / "cal" / f"{ab}.ics", team_ics(ab, sched, teams), set())
    if fresh:
        indexnow(fresh + [BASE + "news-sitemap.xml"])
    for sub in ("g", "p", "n", "t", "r"):  # games played, players who left the list, stories no longer listed
        for f in [*(WEB / "s" / sub).glob("*.html"), *(WEB / "s" / sub).glob("*.png")]:
            if f.name not in keep:
                f.unlink()
    sm = ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
          + "".join(f"<url><loc>{html.escape(u)}</loc></url>\n" for u in urls) + "</urlset>\n")
    _write(WEB / "sitemap.xml", sm, set())
    _write(WEB / "robots.txt", f"User-agent: *\nAllow: /\nSitemap: {BASE}sitemap.xml\nSitemap: {BASE}news-sitemap.xml\n", set())
    return len(urls)


TABLE_CSS = (".tw{overflow-x:auto;margin:16px 0}table{border-collapse:collapse;width:100%;font-size:16px;font-variant-numeric:tabular-nums}"
             "td{white-space:nowrap}td:first-child,td:nth-child(2){white-space:normal}"
             "@media (max-width:600px){table{font-size:14px}th,td{padding:7px 4px;white-space:normal}}"
             "th,td{padding:8px 6px;border-bottom:1px solid #dfe2e6;text-align:right}th:first-child,td:first-child{text-align:left}"
             "th{font:500 12px ui-monospace,monospace;text-transform:uppercase;letter-spacing:.05em;color:#5b6169}"
             "h2{font-size:24px;letter-spacing:-.02em;margin:28px 0 4px}"
             "@media (prefers-color-scheme:dark){th,td{border-color:#26282c}th{color:#8f959d}}")


def _table(head, rows):
    e = lambda v: html.escape(str(v))
    return ('<div class="tw"><table><thead><tr>' + "".join(f"<th>{e(x)}</th>" for x in head) + "</tr></thead><tbody>"
            + "".join("<tr>" + "".join(f"<td>{e(x)}</td>" for x in r) + "</tr>" for r in rows) + "</tbody></table></div>")


def _f(x, d=1):
    return "–" if x is None else f"{x:.{d}f}"


def game_body(g, payload, name):
    """Readable content for a game page: the estimate plus each side's projected players."""
    out = ""
    for side in ("away", "home"):
        pl = [x for x in ((payload or {}).get("players") or {}).get(side, []) if not x.get("out") and x.get("pts") is not None]
        pl.sort(key=lambda x: -(x.get("pts") or 0))
        if pl:
            out += f'<h2><a href="../t/{html.escape(g[side])}.html">{html.escape(name(g[side]))}</a>: projected players</h2>' + _table(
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
<link rel="canonical" href="{BASE}{path}"><meta name="robots" content="max-image-preview:large"><link rel="icon" href="../../favicon.svg" type="image/svg+xml"><link rel="alternate" type="application/rss+xml" title="Tip-Off Numbers news" href="{BASE}feed.xml">
<meta property="og:type" content="article"><meta property="og:site_name" content="Tip-Off Numbers">
<meta property="og:title" content="{t}"><meta property="og:description" content="{d}"><meta property="og:url" content="{BASE}{path}">
<meta property="og:image" content="{img}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{t}"><meta name="twitter:description" content="{d}"><meta name="twitter:image" content="{img}">
<script type="application/ld+json">{ld}</script>{CSP_META}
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


def team_ics(ab, sched, teams):
    """A calendar to subscribe to (webcal): the team's games in the next two weeks with our win chance, rebuilt every run."""
    def esc(s):
        return str(s).replace("\\", "\\\\").replace(",", "\\,").replace(";", "\\;")
    short = lambda a: (teams.get(a) or {}).get("short", a)
    stamp, ev = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"), []
    for g in (sched or {}).get("upcoming") or []:
        if ab not in (g.get("home"), g.get("away")) or not g.get("tip"):
            continue
        t0 = datetime.fromisoformat(g["tip"].replace("Z", "+00:00"))
        wh = g.get("win_home")
        d = (f"Our chance: {short(g['home'])} {round(wh * 100)}%, {short(g['away'])} {round((1 - wh) * 100)}%. "
             if wh is not None else "") + "Predictions, not betting advice."
        ev.append(f"BEGIN:VEVENT\r\nUID:game-{g['id']}@tipoff-numbers\r\nDTSTAMP:{stamp}\r\nDTSTART:{t0.strftime('%Y%m%dT%H%M%SZ')}\r\n"
                  f"DTEND:{(t0 + timedelta(minutes=150)).strftime('%Y%m%dT%H%M%SZ')}\r\nSUMMARY:{esc(short(g['away']) + ' at ' + short(g['home']))}\r\n"
                  f"DESCRIPTION:{esc(d)}\r\nURL:{BASE}#/game/{g['id']}\r\nEND:VEVENT\r\n")
    return (f"BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//Tip-Off Numbers//EN\r\nX-WR-CALNAME:{esc(short(ab))} games (Tip-Off Numbers)\r\n"
            "REFRESH-INTERVAL;VALUE=DURATION:PT12H\r\nX-PUBLISHED-TTL:PT12H\r\n" + "".join(ev) + "END:VCALENDAR\r\n")


def rss(arts, title="Tip-Off Numbers news"):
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
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>' + e(title) + '</title>'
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


MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]


def _md(day):
    """'2026-12-11' -> 'Dec 11' (the US game date)."""
    try:
        return f"{MONTHS[int(day[5:7]) - 1][:3]} {int(day[8:10])}"
    except (ValueError, IndexError):
        return day


def _pc(x):
    """A chance as a percentage; simulated near-certainties read >99% / <1%, never a flat 100% or 0%."""
    if x is None:
        return "–"
    return ">99%" if x >= 0.995 and x < 1 or x == 1 else "<1%" if 0 < x <= 0.005 or x == 0 else f"{round(x * 100)}%"


def player_qa(p, page, name, gday):
    """Plain questions and answers in the words people search with, answered from our published numbers."""
    e, out = html.escape, []
    nx = (page or {}).get("next") or {}
    if p.get("next_pts") is not None and not p.get("out") and p.get("next_opp"):
        opp, rng = name(p["next_opp"]), (nx.get("rng") or {}).get("pts")
        a = f"Our projection is {p['next_pts']:.1f} points against the {opp} on {_md(gday)}"
        a += f", with a likely range of {rng[0]} to {rng[1]}." if rng else "."
        b = (p.get("bl") or {}).get("pts")
        if b:
            a += (f" The bookmaker's main line is {b[0]:g}; our chance of him going over it is {round(b[1] * 100)}%."
                  f" He scored more than {b[0]:g} in {b[2]} of his last {b[3]} games.")
        out.append((f"How many points will {p['name']} score against the {opp}?", a))
        st, pp = nx.get("status"), nx.get("p_play")
        out.append((f"Is {p['name']} playing against the {opp}?",
                    (f"He is listed as {st}" if st else "He is not on the injury report")
                    + (f"; we give him a {round(pp * 100)}% chance to play." if pp is not None else ".")))
    if p.get("l5") is not None and p.get("ppg") is not None:
        d = p["l5"] - p["ppg"]
        out.append((f"How has {p['name']} played lately?",
                    f"{p['l5']:.1f} points a game over his last 5, against {p['ppg']:.1f} for the season"
                    + (" (hotter than usual)." if d >= 3 else " (cooler than usual)." if d <= -3 else ".")))
    return "".join(f"<h2>{e(q)}</h2><p>{e(a)}</p>" for q, a in out)


def team_pages(keep, teams, sched):
    """One page per team in the words people search with: playoff chances, projected wins, seed, next games."""
    if not (SITE / "standings.json").exists():
        return []
    st = json.loads((SITE / "standings.json").read_text())
    players = json.loads((SITE / "players.json").read_text())
    arts = (json.loads((SITE / "news.json").read_text()) if (SITE / "news.json").exists() else {}).get("articles") or []
    months = sorted((json.loads((SITE / "accuracy.json").read_text()).get("months") or {}) if (SITE / "accuracy.json").exists() else [])
    name = lambda a: (teams.get(a) or {}).get("name", a)
    e, season, urls = html.escape, st.get("season", ""), []
    for conf in ("East", "West"):
        for r in st.get(conf) or []:
            ab, o = r["abbr"], r.get("odds") or {}
            nm = name(ab)
            title = f"{nm} playoff chances {season}: projected wins and seed"
            desc = (f"The {nm} are {r['w']}-{r['l']}, {_ord(r['seed'])} in the {conf}. Our model gives them a {_pc(o.get('playoffs'))} chance"
                    f" of reaching the playoffs (top six {_pc(o.get('top6'))}, play-in {_pc(o.get('playin'))}) and projects"
                    f" {o.get('wins', 0):.0f} wins.")
            body = (f"<p class=\"dek\">{e(desc)}</p>"
                    + _table(["Record", "Seed", "Last 10", "Streak"], [[f"{r['w']}-{r['l']}", r["seed"], r.get("l10", ""), r.get("streak", "")]])
                    + _table(["Projected wins", "Playoffs", "Top six", "Play-in", "1st seed"],
                             [[f"{o.get('wins', 0):.1f}", _pc(o.get("playoffs")), _pc(o.get("top6")), _pc(o.get("playin")), _pc(o.get("seed1"))]]))
            body += ("<p>Chances come from simulating the rest of the season thousands of times with our team ratings."
                     " Playoffs includes getting in through the play-in.</p>")
            nxt = [g for g in sched.get("upcoming") or [] if ab in (g["home"], g["away"]) and g.get("win_home") is not None][:5]
            if nxt:
                body += "<h2>Next games</h2>" + _table(["Date", "Opponent", "Win chance"], [[
                    _md(str(g["day"])), ("vs " if g["home"] == ab else "at ") + name(g["away"] if g["home"] == ab else g["home"]),
                    _pc(g["win_home"] if g["home"] == ab else 1 - g["win_home"])] for g in nxt])
            top = sorted([x for x in players if x["team"] == ab and (x.get("gp") or 0) >= 5], key=lambda x: -(x.get("ppg") or 0))[:8]
            if top:
                body += ('<h2>Top scorers</h2><div class="tw"><table><thead><tr><th>Player</th><th>Pts</th><th>Reb</th><th>Ast</th></tr></thead><tbody>'
                         + "".join(f'<tr><td><a href="../p/{e(x["id"])}.html">{e(x["name"])}</a></td><td>{_f(x.get("ppg"))}</td>'
                                   f'<td>{_f(x.get("rpg"))}</td><td>{_f(x.get("apg"))}</td></tr>' for x in top) + "</tbody></table></div>")
            st_ = [a for a in arts if ab in (a.get("teams") or [a.get("team")])][:5]
            if st_:
                body += "<h2>Stories</h2><ul>" + "".join(f'<li><a href="../n/{e(a["id"])}.html">{e(a["title"])}</a></li>' for a in st_) + "</ul>"
            if months:
                body += f'<p><a href="../r/{months[-1]}.html">How our model has done this month</a></p>'
            _write(WEB / "s" / "t" / f"{ab}.html", _page(title, desc, f"team/{ab}", f"s/t/{ab}.html", body, data={
                "@type": "SportsTeam", "name": nm, "sport": "Basketball", "description": desc, "url": f"{BASE}s/t/{ab}.html",
                "memberOf": {"@type": "SportsOrganization", "name": "NBA"}}), keep)
            urls.append(f"{BASE}s/t/{ab}.html")
    return urls


def _ord(k):
    k = int(k)
    return f"{k}{'th' if 11 <= k % 100 <= 13 else {1: 'st', 2: 'nd', 3: 'rd'}.get(k % 10, 'th')}"


def nights_page(keep, name, sh, now):
    """One page that is refreshed every game day: first basket, double-double, triple-double, 40 points (site/s/r/big-nights.html)."""
    f = SITE / "nights.json"
    d = json.loads(f.read_text()) if f.exists() else None
    if not d or not any(c["rows"] for c in d["cats"]):
        return []
    day, cats = _md(d["day"]), {c["k"]: c for c in d["cats"]}
    pc = lambda p: f"{p * 100:.1f}%" if p < 0.095 else f"{int(p * 100 + 0.5)}%"  # halves up, as the site rounds
    lead = [f"{cats[k]['rows'][0]['name']} {pc(cats[k]['rows'][0]['p'])} for {w}" for k, w in (("fb", "the first basket"), ("dd", "a double-double"),
            ("td", "a triple-double"), ("p40", "40 points")) if cats.get(k, {}).get("rows")]
    title = f"First basket, double-double and triple-double chances, {day}"
    desc = f"Highest chances on {day}: {'; '.join(lead)}. From a model tested on games it had not seen."
    body = f'<p class="dek">{html.escape(desc)}</p>'
    for c in d["cats"]:
        if c["rows"]:
            body += f"<h2>{html.escape(c['n'])}</h2>" + _table(["Player", "Game", "Chance", "This season"], [
                [r["name"], f"{sh(r['team'])} {'vs' if r['home'] else 'at'} {sh(r['opp'])}", pc(r["p"]), f"{r['seen'][0]} of {r['seen'][1]}"] for r in c["rows"][:10]])
    t = d["test"]
    body += (f"<p>Each chance assumes the player plays (first basket: that he starts). On {t['dd'][2]:,} player games from 2025-26 the model had not seen, we"
             f" said {t['dd'][0]}% for a double-double on average and {t['dd'][1]}% came true. The first basket is mostly luck: our top name scored it in"
             f" {t['fb'][1]}% of {t['fb'][2]:,} games, against 10% for a blind guess.</p>")
    path = "s/r/big-nights.html"
    _write(WEB / "s" / "r" / "big-nights.html", _page(title, desc, "nights", path, body, None, data={
        "@type": "Article", "headline": title, "description": desc, "url": BASE + path, "dateModified": now.isoformat(timespec="seconds"),
        "author": {"@type": "Organization", "name": "Tip-Off Numbers"}}), keep)
    return [BASE + path]


def report_pages(keep):
    """Monthly report card: how our game predictions did that month, misses included."""
    acc = json.loads((SITE / "accuracy.json").read_text()) if (SITE / "accuracy.json").exists() else {}
    teams = {t["abbr"]: t for t in json.loads((SITE / "teams.json").read_text())}
    name = lambda a: (teams.get(a) or {}).get("name", a)
    gp, e, urls = acc.get("games_vs_pin") or {}, html.escape, []
    mos = sorted(acc.get("months") or {})
    for mo in mos:
        m = acc["months"][mo]
        if (m.get("n") or 0) < 10:
            continue
        label = f"{MONTHS[int(mo[5:7]) - 1]} {mo[:4]}"
        right = round(m["hit"] * m["n"])
        so_far = " so far" if mo == mos[-1] else ""
        title = f"How our NBA model did in {label}{so_far}: {right} of {m['n']} games called right"
        desc = (f"Every win chance was frozen at tip-off and scored afterwards. In {label}{so_far} our favourite won {right} of"
                f" {m['n']} games ({round(m['hit'] * 100)}%). Misses included.")
        body = f"<p class=\"dek\">{e(desc)}</p>" + _table(["Measure", "Our model", "Simple baseline"], [
            ["Games called right", f"{round(m['hit'] * 100)}%", "–"],
            ["Win-chance score (Brier, lower is better)", f"{m['brier']:.3f}", f"{m['brier_base']:.3f}"],
            ["Margin miss, points", f"{m['mae_m']:.1f}", f"{m['mae_m_base']:.1f}"],
            ["Total points miss", f"{m['mae_t']:.1f}", f"{m['mae_t_base']:.1f}"]])
        lose = [lab for lab, a, b in (("the win-chance score", m["brier"], m["brier_base"]), ("the margin", m["mae_m"], m["mae_m_base"]),
                                      ("total points", m["mae_t"], m["mae_t_base"])) if a >= b]
        body += ("<p>The baseline uses only each team's season point difference and home court. A useful model should beat it on"
                 " every line. " + (f"This month it did not on {' and '.join(lose)}: the baseline was closer." if lose
                                    else "This month it did on all three.") + "</p>")
        body += "<h2>Did our chances come true?</h2>" + _table(["Our favourite's chance", "Came true", "Games"], [
            [f"{round(c['p'] * 100)}%", f"{round(c['hit'] * 100)}%", c["n"]] for c in m.get("calibration") or []])
        body += "<p>A well-calibrated model's 70% favourites win about 70% of the time. Small groups swing a lot.</p>"
        if m.get("misses"):
            short = lambda a: (teams.get(a) or {}).get("short", a)
            body += "<h2>Biggest misses</h2>" + _table(["Game", "Our favourite", "Result"], [[
                f"{_md(str(x['day']))}: {short(x['away'])} at {short(x['home'])}",
                f"{short(x['home'] if x['win_home'] >= 0.5 else x['away'])} {_pc(max(x['win_home'], 1 - x['win_home']))}",
                f"{short(x['home'] if x['home_pts'] > x['away_pts'] else x['away'])} won"
                f" {max(x['home_pts'], x['away_pts'])}-{min(x['home_pts'], x['away_pts'])}"] for x in m["misses"]])
        if (gp.get("margin") or {}).get("n"):
            g = gp["margin"]
            t_ = gp.get("total") or {}
            verdict = ("The bookmakers are still more accurate, and we publish that rather than hide it."
                       if g["miss_pin"] < g["miss"] or (t_.get("miss_pin") or 99) < (t_.get("miss") or 0) else "We matched or beat them.")
            body += (f"<h2>Against the bookmakers (season)</h2><p>Over {g['n']} games our margin missed by {g['miss']:.2f} points a game,"
                     f" the bookmakers' spread by {g['miss_pin']:.2f}"
                     + (f"; our total missed by {t_['miss']:.2f}, theirs by {t_['miss_pin']:.2f}" if t_.get("n") else "")
                     + f". {verdict}</p>")
        body += '<p><a href="../../data/record.csv">Download every game prediction (CSV)</a> or <a href="../../data/player_record.csv">every player projection (CSV)</a>, each with its result.</p>'
        _write(WEB / "s" / "r" / f"{mo}.html", _page(title, desc, "accuracy", f"s/r/{mo}.html", body, data={"@graph": [{
            "@type": "Article", "headline": title[:110], "description": desc, "image": [IMG], "url": f"{BASE}s/r/{mo}.html",
            "datePublished": f"{mo}-01", "dateModified": datetime.now(timezone.utc).isoformat(timespec="seconds"), "author": ORG, "publisher": ORG},
            {"@type": "Dataset", "name": "Tip-Off Numbers NBA prediction record",
             "description": "Every NBA game and player prediction Tip-Off Numbers froze at tip-off: win chance and score for each game; "
                            "points, rebounds, assists and threes for each player, with ranges; the bookmakers' numbers and the results.",
             "url": f"{BASE}#/accuracy", "creator": ORG, "isAccessibleForFree": True,
             "distribution": [{"@type": "DataDownload", "encodingFormat": "text/csv", "name": n, "contentUrl": f"{BASE}data/{f}"}
                              for n, f in (("Games", "record.csv"), ("Players", "player_record.csv"))]}]}), keep)
        urls.append(f"{BASE}s/r/{mo}.html")
    return urls
