"""New NBA videos from verified YouTube channels, through YouTube's own public channel feeds (RSS). Titles, links and
descriptions only: we never fetch transcripts (owner, 2026-12-12: feeds and embeds only), so nothing we publish says
what is said in a video."""
import re
import urllib.request
import xml.etree.ElementTree as ET

CHANNELS = {"NBA": "UCWJ2lWNubArHWmf3FIHbfcQ", "ESPN": "UCiWLfSweyRNmLpgEHekhoAg",
            "House of Highlights": "UCqQo7ewe87aYAe7ub5UqXMw"}
ALL_NBA = {"NBA"}  # every video on these channels is NBA; the rest must name a team or a player we track
NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015",
      "m": "http://search.yahoo.com/mrss/"}


def _feed(cid):
    req = urllib.request.Request(f"https://www.youtube.com/feeds/videos.xml?channel_id={cid}",
                                 headers={"User-Agent": "tipoff-numbers-site/1.0 (NBA statistics site)"})
    return ET.fromstring(urllib.request.urlopen(req, timeout=20).read())


def videos(names=(), teams=()):
    """[{id, title, channel, published, desc, players: [names matched]}] newest first. names: player names we track."""
    words = [n for n in names if len(n) > 6]
    pat = re.compile(r"\b(NBA|" + "|".join(re.escape(t) for t in teams) + ")\b") if teams else re.compile(r"\bNBA\b")
    out = []
    for ch, cid in CHANNELS.items():
        try:
            root = _feed(cid)
        except Exception:  # noqa: BLE001  (one channel down never stops the rest)
            continue
        for e in root.findall("a:entry", NS):
            vid = e.findtext("yt:videoId", "", NS)
            title = e.findtext("a:title", "", NS)
            desc = (e.findtext("m:group/m:description", "", NS) or "")[:400]
            hit = [n for n in words if n in title]
            if not vid or (ch not in ALL_NBA and not hit and not pat.search(title)):
                continue
            out.append({"id": vid, "title": title, "channel": ch, "published": e.findtext("a:published", "", NS),
                        "desc": desc, "players": hit})
    return sorted(out, key=lambda v: v["published"], reverse=True)
