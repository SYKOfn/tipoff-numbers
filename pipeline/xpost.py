"""Posts for the X account (owner-approved formats, at most 16 a day, no betting). Runs at the end of each update.

Live only when X_POST_LIVE=1 and the four keys are set (GitHub secrets X_API_KEY, X_API_SECRET, X_ACCESS_TOKEN,
X_ACCESS_SECRET); otherwise each post is written to data/state/x_drafts.jsonl instead. Formats:
  morning (1): tonight's games with each team's chance to win, after 10:00 ET;
  pregame (1 a game, within 90 minutes of tip): the win chance, projected score and 3 key projections;
  news (up to 4): a player projected 12+ points this morning is now out, and how his teammates moved;
  night (up to 3): the day's finals against the model's favourite, once every game is over.
"""
import base64, hashlib, hmac, json, os, time, urllib.parse, urllib.request, uuid
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from .store import PRED, ROOT
from .xcard import card, team_split

ET = ZoneInfo("America/New_York")
STATE = ROOT / "data" / "state" / "x_posts.json"
DRAFTS = ROOT / "data" / "state" / "x_drafts.jsonl"
PAGE = ROOT / "site" / "data" / "x"  # inside the folder the GitHub update saves (site/x made every save fail)
CAP, NEWS_CAP, NIGHT_CAP = 16, 4, 3
URL = "https://api.x.com/2/tweets"
MEDIA = "https://api.x.com/2/media/upload"


def _q(s):
    return urllib.parse.quote(str(s), safe="~-._")


def _auth(k, url):
    """OAuth 1.0a header for a POST whose body is JSON or multipart (body not signed)."""
    o = {"oauth_consumer_key": k["X_API_KEY"], "oauth_nonce": uuid.uuid4().hex, "oauth_signature_method": "HMAC-SHA1",
         "oauth_timestamp": str(int(time.time())), "oauth_token": k["X_ACCESS_TOKEN"], "oauth_version": "1.0"}
    base = "&".join(["POST", _q(url), _q("&".join(f"{_q(a)}={_q(b)}" for a, b in sorted(o.items())))])
    key = f"{_q(k['X_API_SECRET'])}&{_q(k['X_ACCESS_SECRET'])}"
    o["oauth_signature"] = base64.b64encode(hmac.new(key.encode(), base.encode(), hashlib.sha1).digest()).decode()
    return "OAuth " + ", ".join(f'{_q(a)}="{_q(b)}"' for a, b in sorted(o.items()))


def _upload(k, png):
    """The card to X's media upload; its media id, or None (the post then goes out as text only)."""
    bd = uuid.uuid4().hex
    body = (f"--{bd}\r\nContent-Disposition: form-data; name=\"media_category\"\r\n\r\ntweet_image\r\n"
            f"--{bd}\r\nContent-Disposition: form-data; name=\"media\"; filename=\"card.png\"\r\n"
            f"Content-Type: image/png\r\n\r\n").encode() + png + f"\r\n--{bd}--\r\n".encode()
    req = urllib.request.Request(MEDIA, data=body, method="POST", headers={
        "Authorization": _auth(k, MEDIA), "Content-Type": f"multipart/form-data; boundary={bd}"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            j = json.loads(r.read().decode())
        return (j.get("data") or {}).get("id") or j.get("media_id_string")
    except Exception as e:
        from . import health
        health.note("x images", f"X refused the image: {getattr(e, 'code', '')} {str(e)[:120]}")
        return None


def _send(text, image=None):
    k = {n: os.environ.get(n, "") for n in ("X_API_KEY", "X_API_SECRET", "X_ACCESS_TOKEN", "X_ACCESS_SECRET")}
    if os.environ.get("X_POST_LIVE") != "1" or not all(k.values()):
        img = None
        if image:  # free mode: the card is saved for the "today's posts" page (site/x/)
            PAGE.mkdir(parents=True, exist_ok=True)
            img = hashlib.sha1(text.encode()).hexdigest()[:12] + ".png"
            (PAGE / img).write_bytes(image)
        with open(DRAFTS, "a") as f:
            f.write(json.dumps({"at": datetime.now(timezone.utc).isoformat(), "text": text, "img": img}) + "\n")
        return True
    body = {"text": text}
    mid = _upload(k, image) if image else None
    if mid:
        body["media"] = {"media_ids": [str(mid)]}
    req = urllib.request.Request(URL, data=json.dumps(body).encode(), method="POST",
                                 headers={"Authorization": _auth(k, URL), "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status in (200, 201)
    except Exception as e:  # never break the update
        from . import health
        body = ""
        try:
            body = e.read().decode()[:300]  # X says why in the reply body (e.g. client-not-enrolled, credits)
        except Exception:
            pass
        health.note("x posts", f"X refused the post: {getattr(e, 'code', '')} {body or str(e)[:120]}")
        return False


def _games(day, season):
    out = []
    for f in sorted((PRED / str(season)).glob("*.json")):
        d = json.loads(f.read_text())
        p = d.get("payload") or {}
        if p.get("day") == day:
            out.append((d, p))
    return sorted(out, key=lambda x: x[1].get("tip") or "")


def _img(f):
    """Render a card lazily (only for a post that is about to go out); never let a drawing error stop the post."""
    try:
        return f() if f else None
    except Exception as e:
        print("x card skipped:", e)
        return None


def pct(w):
    return f"{round(w * 100)}%"


def _fav(p):
    w = (p.get("est") or {}).get("win_home") or 0.5
    return (p["home"]["abbr"], w) if w >= 0.5 else (p["away"]["abbr"], 1 - w)


def _proj(p):
    return {x["name"]: x for s in ("home", "away") for x in (p.get("players") or {}).get(s, []) if not x.get("out")}


def run(now=None, season=None):
    now = now or datetime.now(timezone.utc)
    et = now.astimezone(ET)
    st = json.loads(STATE.read_text()) if STATE.exists() else {}
    day = et.date().isoformat()
    season = season or (et.year + 1 if et.month >= 9 else et.year)
    S = st.setdefault(day, {"n": 0, "keys": [], "snap": {}})

    def post(key, text, cap_key=None, cap=None, img=None):
        if key in S["keys"] or S["n"] >= CAP or len(text) > 270:
            return
        if cap_key and sum(k.startswith(cap_key) for k in S["keys"]) >= cap:
            return
        if _send(text, _img(img)):
            S["keys"].append(key)
            S["n"] += 1

    once = st.setdefault("_once", [])
    if "intro" not in once and S["n"] < CAP:  # owner-approved first post, 2026-11-25
        if _send("👋 Tip-Off Numbers is live.\nEvery NBA night: our model's win chances before tip-off, player projections, "
                 "injury updates, and an honest scorecard after the buzzer ✅❌\nTonight's first board drops soon. #NBA"):
            once.append("intro"); S["n"] += 1
    if "record1" not in once and S["n"] < CAP:  # owner-approved one-off, 2026-11-28
        if _send("How honest is our NBA model? This season so far:\n🔒 70%+ favourites won 44 of 58 (76%). We said 79%.\n"
                 "📊 60-70% favourites won 28 of 41 (68%). We said 65%.\n🪙 Close calls (50-60%) won just 16 of 36. "
                 "Close games are hard.\n#NBA", _img(lambda: card("How honest is our model?", "This season: what we said vs what happened",
                 [("70%+ favourites", "won 76% · said 79%", 0.76, "mint"), ("60-70% favourites", "won 68% · said 65%", 0.68, "mint"),
                  ("Close calls, 50-60%", "won 44% · said 55%", 0.44, "gold")]))):
            once.append("record1"); S["n"] += 1
    games = _games(day, season)
    if games and et.hour >= 10:
        fav = sorted(games, key=lambda g: -_fav(g[1])[1])
        t0, w0 = _fav(fav[0][1]); tc, wc = _fav(fav[-1][1])
        head = (f"🏀 {len(games)} NBA games tonight. Our model's calls:\n"
                f"🔒 Biggest favourite: {t0} {pct(w0)}\n🪙 Closest call: {fav[-1][1]['away']['abbr']}-{fav[-1][1]['home']['abbr']}, {tc} {pct(wc)}\n")
        body = ""
        for _, p in games:
            ln = f"{p['away']['abbr']} @ {p['home']['abbr']}: {_fav(p)[0]} {pct(_fav(p)[1])}\n"
            if len(head + body + ln) > 255:
                break
            body += ln
        post("morning", head + body + "#NBA", img=lambda: card(f"{len(games)} NBA games tonight", "Our model's favourite and its chance to win",
             [(f"{p['away']['abbr']} @ {p['home']['abbr']}", f"{_fav(p)[0]} {pct(_fav(p)[1])}", _fav(p)[1],
               "gold" if _fav(p)[1] < 0.56 else "mint") for _, p in games]))
        allp = [x for _, p in games for x in _proj(p).values() if (x.get("p_play") is None or x["p_play"] >= 0.5)]
        if allp:
            sn = lambda n: " ".join(n.split()[1:]) or n
            tops = [(lab, sorted(allp, key=lambda x: -(x.get(k) or 0))[:3], k) for k, lab in
                    (("pts", "Points"), ("reb", "Rebounds"), ("ast", "Assists"), ("tpm", "Threes"))]
            txt = lambda n: "📈 Tonight's top projections, per our model:\n" + "\n".join(
                f"{lab}: " + ", ".join(f"{sn(x['name'])} {x.get(k) or 0:.1f}" for x in t[:n]) for lab, t, k in tops) + "\n#NBA"
            post("top3", txt(3) if len(txt(3)) <= 270 else txt(2),
                img=lambda: card("Tonight's top projections", "Our model's leader in each stat",
                [(lab, f"{t[0]['name']} {t[0].get(k) or 0:.1f}", None, "gold") for lab, t, k in tops]))
        if not S["snap"]:
            S["snap"] = {str(d["game_id"]): {n: x.get("pts") for n, x in _proj(p).items()} for d, p in games}
    for d, p in games:
        gid = str(d["game_id"])
        tip = datetime.fromisoformat((p.get("tip") or d["tip"]).replace("Z", "+00:00"))
        pl = list(_proj(p).values())
        if timedelta(0) < tip - now <= timedelta(minutes=90) and pl:
            t, w = _fav(p)
            e = p.get("est") or {}
            best, used = [], set()
            for s_ in ("pts", "reb", "ast"):  # three different players
                b = max((x for x in pl if x["name"] not in used), key=lambda x: x.get(s_) or 0)
                best.append(b); used.add(b["name"])
            hook = ("🪙 Coin flip" if w < 0.56 else "👀 Upset watch" if w < 0.65 else "🔒 Strong favourite" if w >= 0.75 else "📊 Edge")
            tags = " ".join("#" + "".join(ch for ch in p[s]["short"] if ch.isalnum()) for s in ("away", "home"))
            key_ = "\n".join(f"{b['name']}: {b.get(s, 0):.1f} {s}" for b, s in zip(best, ("pts", "reb", "ast")))
            post(f"pre:{gid}", f"{hook}: {p['away']['short']} @ {p['home']['short']} ({tip.astimezone(ET):%-I:%M %p} ET)\n"
                 f"Our model: {t} {pct(w)} to win, {p['away']['abbr']} {e.get('away_pts', 0):.0f}-{e.get('home_pts', 0):.0f} {p['home']['abbr']}\n"
                 f"Projections:\n{key_}\n#NBA {tags}", img=lambda: team_split(p["away"]["short"], p["home"]["short"], 1 - (e.get("win_home") or 0.5), e.get("win_home") or 0.5,
                 (p["away"].get("color"), p["home"].get("color")), f"{tip.astimezone(ET):%-I:%M %p} ET",
                 (round(e["away_pts"]), round(e["home_pts"])) if e.get("away_pts") and e.get("home_pts") else None,
                 [(b["name"], f"{b.get(s_, 0):.1f} {s_}", None, "gold") for b, s_ in zip(best, ("pts", "reb", "ast"))]))
        snap = S["snap"].get(gid) or {}
        now_p = _proj(p)
        for name, pts in snap.items():
            if (pts or 0) >= 12 and name not in now_p and tip > now:
                moved = sorted(((n, x.get("pts") or 0, snap.get(n) or 0) for n, x in now_p.items() if n in snap),
                               key=lambda r: r[2] - r[1])[:2]
                mv = "\n".join(f"📈 {n}: {a:.1f} pts (was {b:.1f})" for n, a, b in moved if a - b >= 0.5)
                post(f"news:{gid}:{name}", f"🚨 {name} is OUT tonight ({p['away']['abbr']} @ {p['home']['abbr']}).\n"
                     + (f"Who picks up the slack, per our model:\n{mv}\n" if mv else "") + "#NBA", "news:", NEWS_CAP,
                     img=lambda: card(f"{name} is out", f"{p['away']['short']} @ {p['home']['short']} · who picks up the slack",
                     [(name, "OUT", None, "coral")] + [(n, f"{a:.1f} pts (was {b:.1f})", None, "mint") for n, a, b in moved]))
    # night: the previous ET day's finals, once all are in
    y = (et.date() - timedelta(days=1)).isoformat()
    yg = _games(y, season)
    if yg and all(d.get("result") for d, _ in yg):
        rows, hits, ups = [], 0, []
        for d, p in yg:
            r = d["result"]
            t, w = _fav(p)
            won = (r["home_pts"] > r["away_pts"]) == (t == p["home"]["abbr"])
            hits += won
            if not won:
                ups.append((w, p))
            rows.append(f"{'✅' if won else '❌'} {p['away']['abbr']} {r['away_pts']}-{r['home_pts']} {p['home']['abbr']} ({t} {pct(w)})")
        head = f"Our model went {hits}/{len(rows)} last night" + (" 🔥" if hits / len(rows) >= 0.7 else ".") + "\n"
        if ups:
            w, p = max(ups, key=lambda u: u[0])
            head += f"Biggest upset: {_fav(p)[0]} lost at {pct(w)}.\n"
        chunks = [rows[i:i + 6] for i in range(0, len(rows), 6)][:NIGHT_CAP]
        for i, c in enumerate(chunks):
            post(f"night:{y}:{i}", (head if i == 0 else "") + "\n".join(c) + ("\n#NBA" if i == len(chunks) - 1 else ""), "night:", NIGHT_CAP,
                 img=lambda c=c: card(f"Our model went {hits}/{len(rows)}", "Last night's finals vs our favourite",
                 [(x[2:].split(" (")[0], x.split("(")[1].rstrip(")"), None, "mint" if x.startswith("✅") else "coral") for x in c]))
    for k in [k for k in st if k[0].isdigit() and k < (et.date() - timedelta(days=3)).isoformat()]:
        st.pop(k)
    STATE.write_text(json.dumps(st))
    _page(now)


def _page(now):
    """site/x/index.html: the last two days' posts with their cards, newest first, to copy into the X app by hand."""
    if not DRAFTS.exists():
        return
    cut = (datetime.now(timezone.utc) - timedelta(days=2)).isoformat()
    rows = [json.loads(l) for l in DRAFTS.read_text().splitlines() if l.strip()]
    rows = [r for r in rows if r["at"] >= cut][::-1]
    DRAFTS.write_text("".join(json.dumps(r) + "\n" for r in rows[::-1]))  # keep the file small
    PAGE.mkdir(parents=True, exist_ok=True)
    keep = {r.get("img") for r in rows}
    for f in PAGE.glob("*.png"):
        if f.name not in keep:
            f.unlink()
    esc = lambda t: t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
    cards = "".join(
        f'<article><p class="t">{esc(r["at"][:16].replace("T", " "))} UTC</p><pre>{esc(r["text"])}</pre>'
        + (f'<img src="{r["img"]}" alt="" width="600"><a href="{r["img"]}" download>Download image</a>' if r.get("img") else "")
        + f'<button data-t="{esc(r["text"])}">Copy text</button></article>' for r in rows)
    (PAGE / "index.html").write_text(
        '<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        '<meta name="robots" content="noindex"><title>Today\'s posts</title><style>body{background:#0a0b0e;color:#f4f5f7;'
        'font:16px system-ui;max-width:640px;margin:auto;padding:16px}article{border:1px solid #262934;border-radius:14px;'
        'padding:14px;margin:0 0 16px}pre{white-space:pre-wrap;font:inherit}img{max-width:100%;border-radius:10px;display:block;'
        'margin:8px 0}.t{color:#a9adbb;font-size:13px;margin:0}button,a{background:#3df0a5;color:#0a0b0e;border:0;'
        'border-radius:8px;padding:8px 12px;font:600 14px system-ui;margin:4px 8px 0 0;display:inline-block;text-decoration:none}'
        '</style><h1>Today\'s posts</h1><p class="t">Copy the text, download the image, post from the X app. Newest first.</p>'
        + (cards or "<p>No posts yet today.</p>")
        + '<script>document.querySelectorAll("button").forEach(b=>b.onclick=()=>navigator.clipboard.writeText(b.dataset.t)'
        '.then(()=>b.textContent="Copied"))</script>')
