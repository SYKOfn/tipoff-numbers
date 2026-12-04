"""Findable, shareable pages (plan B7, 2026-12-04). The app lives on hash routes (#/game/ID), which search engines
and link previews do not read, so each upcoming game and each regular player also gets a small static page with a
real title, description and preview tags. It sends readers on to the app page. Plus sitemap.xml and robots.txt.
Files are only rewritten when their text changes, so the 15-minute data commits stay small."""
import html
import json
from datetime import datetime, timezone

from .store import ROOT, SITE

WEB = ROOT / "site"
BASE = "https://sykofn.github.io/tipoff-numbers/"
IMG = BASE + "icons/icon-512.png"


def _page(title, desc, route, path, body, img=None):
    t, d = html.escape(title), html.escape(desc)
    card = "summary_large_image" if img else "summary"
    img = img or IMG
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{t}</title><meta name="description" content="{d}">
<link rel="canonical" href="{BASE}{path}">
<meta property="og:type" content="website"><meta property="og:site_name" content="Tip-Off Numbers">
<meta property="og:title" content="{t}"><meta property="og:description" content="{d}">
<meta property="og:url" content="{BASE}{path}"><meta property="og:image" content="{img}"><meta name="twitter:image" content="{img}">
<meta name="twitter:card" content="{card}"><meta name="twitter:title" content="{t}"><meta name="twitter:description" content="{d}">
<meta http-equiv="refresh" content="0; url=../../#/{route}">
<style>body{{font:16px/1.5 system-ui,sans-serif;max-width:640px;margin:40px auto;padding:0 16px;color:#1b1209;background:#f6efe2}}a{{color:#8a4b14}}</style>
</head><body><h1>{t}</h1>{body}<p><a href="../../#/{route}">Open in Tip-Off Numbers</a></p></body></html>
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
        body = f"<p>{html.escape(desc)}</p><p>Estimates from team ratings, rest, travel and availability, frozen at tip-off and scored afterwards.</p>"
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
        body = f"<p>{html.escape(desc)}</p><p>Projections with likely ranges, the last 10 games against our numbers, shot zones and the next matchup.</p>"
        img = None
        soon = p.get("next_tip") and (datetime.fromisoformat(str(p["next_tip"]).replace("Z", "+00:00")) - now).total_seconds() < 30 * 3600
        if nxt and soon:  # images only for players with a game in the next 30 hours (keeps the 15-minute run quick)
            rows = [(l, f"{p[k]:.1f}", p[k] / m, "mint") for k, l, m in (("next_pts", "Points", 40), ("next_reb", "Rebounds", 16),
                    ("next_ast", "Assists", 12), ("next_tpm", "Threes", 6)) if p.get(k) is not None]
            img = _img(f"p/{p['id']}", keep, lambda: _xc().card(
                p["name"], f"{'vs' if p.get('next_home') else 'at'} {sh(p['next_opp'])} · our projection for the next game", rows))
        _write(WEB / "s" / "p" / f"{p['id']}.html", _page(title, desc, f"player/{p['id']}", f"s/p/{p['id']}.html", body, img), keep)
        urls.append(f"{BASE}s/p/{p['id']}.html")
    for sub in ("g", "p"):  # games that have been played and players who left the list
        for f in [*(WEB / "s" / sub).glob("*.html"), *(WEB / "s" / sub).glob("*.png")]:
            if f.name not in keep:
                f.unlink()
    sm = ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
          + "".join(f"<url><loc>{html.escape(u)}</loc></url>\n" for u in urls) + "</urlset>\n")
    _write(WEB / "sitemap.xml", sm, set())
    _write(WEB / "robots.txt", f"User-agent: *\nAllow: /\nSitemap: {BASE}sitemap.xml\n", set())
    return len(urls)
