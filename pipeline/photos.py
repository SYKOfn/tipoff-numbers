"""Player images.

1. Main image: the official NBA.com headshot cutout (1040x760, current team kit, transparent background), shown on
   the team colour. It needs NBA.com's player id, found through Wikidata (ESPN id P3685 -> NBA.com id P3647).
   site/data/photos.json: {as_of, nba: {espn_id: nba_id}}
2. Gallery: free, high-resolution photos from the player's Wikimedia Commons category (Wikidata P373), photos that
   mention his current team first. Each carries its author and licence, which the site must show.
   site/data/gallery/{espn_id}.json: {as_of, photos: [{src, w, h, by, lic, page}]}  (loaded only on the player page)
Both refresh weekly; galleries a few dozen players per run, and on HTTP 429 the run stops asking.
"""
import html
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

from .store import SITE, STATE, read_json, write_json

OUT = STATE / "photos.json"  # copied into site/data by pipeline.run
GAL = SITE / "gallery"
UA = {"User-Agent": "tipoff-numbers-site/1.0 (NBA statistics site)"}
NBAQ = "SELECT ?espn ?nba WHERE { ?p wdt:P3685 ?espn . ?p wdt:P3647 ?nba }"
CATS = "SELECT ?espn ?cat WHERE { ?p wdt:P3685 ?espn . ?p wdt:P373 ?cat }"
FREE = re.compile(r"^(CC BY(-SA)? [\d.]+( \w+)?|CC0|Public domain|PD.*)$", re.I)
IMG = re.compile(r"\.(jpe?g|png|webp)$", re.I)
WIDTH, PER, MINPX = 640, 24, 1600  # thumbnail width, photos kept, smallest original side accepted


def _get(url, timeout=40):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return json.loads(r.read())


def _sparql(q):
    return _get("https://query.wikidata.org/sparql?format=json&query=" + urllib.parse.quote(q))["results"]["bindings"]


def _plain(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s or "")).strip()


def _age(d, now):
    return now - datetime.fromisoformat(d["as_of"]) if d.get("as_of") else timedelta(days=9999)


def entry(info):
    """One Commons imageinfo record -> a gallery entry, or None when it is not clearly free to reuse."""
    ii = (info.get("imageinfo") or [{}])[0]
    meta = ii.get("extmetadata") or {}
    lic = _plain((meta.get("LicenseShortName") or {}).get("value"))
    if not ii.get("thumburl") or not FREE.match(lic):
        return None
    by = _plain((meta.get("Artist") or {}).get("value")) or "Unknown author"
    return {"src": ii["thumburl"].split("?")[0], "w": ii.get("thumbwidth"), "h": ii.get("thumbheight"),
            "by": by[:80], "lic": lic, "page": ii.get("descriptionurl")}


def collect(ids, now=None, force=False):
    """NBA.com ids for these ESPN player ids (weekly)."""
    now = now or datetime.now(timezone.utc)
    old = read_json(OUT, {}) or {}
    want = {str(i) for i in ids}
    if not force and _age(old, now) < timedelta(days=7) and want <= set(old.get("nba", {})):
        return "fresh"
    nba = {b["espn"]["value"]: b["nba"]["value"] for b in _sparql(NBAQ) if b["espn"]["value"] in want}
    if len(nba) < 0.5 * len(old.get("nba", {})):
        return f"kept old: only {len(nba)} ids"
    write_json(OUT, {"as_of": now.isoformat(timespec="seconds"), "nba": {**old.get("nba", {}), **nba}})
    return f"{len(nba)} ids"


def rank(photos, names):
    """Photos naming the player's current team first (file names like 'X Timberwolves 2025.jpg'), else newest first."""
    keys = [k.lower().replace(" ", "_") for k in names if k]
    hit = lambda g: any(k in urllib.parse.unquote(g["page"]).lower() for k in keys)
    return [g for g in photos if hit(g)] + [g for g in photos if not hit(g)]


def galleries(players, now=None, batch=40):
    """players: {espn_id: [team names]}. Refreshes the `batch` stalest galleries (weekly each)."""
    now = now or datetime.now(timezone.utc)
    GAL.mkdir(parents=True, exist_ok=True)
    age = {e: _age(read_json(GAL / f"{e}.json", {}) or {}, now) for e in players}
    todo = sorted((e for e in players if age[e] > timedelta(days=7)), key=lambda e: -age[e])[:batch]
    if not todo:
        return "fresh"
    cat = {}
    for b in _sparql(CATS):
        cat.setdefault(b["espn"]["value"], b["cat"]["value"])
    done = n = 0
    for e in todo:
        out = []
        if e in cat:
            q = urllib.parse.urlencode({"action": "query", "format": "json", "generator": "categorymembers", "gcmtype": "file",
                                        "gcmlimit": 50, "gcmsort": "timestamp", "gcmdir": "desc", "gcmtitle": "Category:" + cat[e],
                                        "prop": "imageinfo", "iiprop": "url|size|extmetadata", "iiurlwidth": WIDTH,
                                        "iiextmetadatafilter": "Artist|LicenseShortName"})
            try:
                pages = (_get("https://commons.wikimedia.org/w/api.php?" + q).get("query") or {}).get("pages") or {}
            except urllib.error.HTTPError as err:
                if err.code == 429:  # asked to slow down: the rest waits for the next run
                    break
                continue
            except Exception:  # noqa: BLE001
                continue
            for pg in sorted(pages.values(), key=lambda x: x.get("index", 0)):
                ii = (pg.get("imageinfo") or [{}])[0]
                if IMG.search(pg.get("title", "")) and max(ii.get("width") or 0, ii.get("height") or 0) >= MINPX:
                    x = entry(pg)
                    if x:
                        out.append(x)
            time.sleep(1.0)
        out = rank(out, players[e])[:PER]
        write_json(GAL / f"{e}.json", {"as_of": now.isoformat(timespec="seconds"), "photos": out})
        done, n = done + 1, n + len(out)
    return f"{done} players, {n} photos"
