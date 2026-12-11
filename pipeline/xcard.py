"""Branded 1200x675 image cards for the X posts: "Hardwood broadcast" look (owner pick, Nov 2026).

Maple floor with faint court lines, Oswald condensed type, a black TV bar, cream strips, and (pre-game) a slanted
split block in the two teams' colours. No player photos and no logos: we have no rights to republish them.
Rows are (label, value, bar 0-1 or None, colour); up to 8.
"""
import io

from PIL import Image, ImageDraw, ImageFont

from .share import ASSETS

W, H = 1200, 675
MAPLE, WOOD_LINE, LINE = (226, 182, 118), (214, 169, 104), (255, 248, 235)
BLACK, CREAM, BROWN, SUB = (20, 14, 8), (255, 250, 240), (27, 18, 9), (106, 74, 32)
RED, GOLD = (152, 0, 46), (255, 201, 60)
COL = {"mint": (11, 138, 92), "gold": (176, 112, 0), "coral": (190, 40, 50), "muted": SUB}


def _f(size, wt=b"Bold"):
    f = ImageFont.truetype(str(ASSETS / "Oswald.ttf"), size)
    try:
        f.set_variation_by_name(wt)
    except Exception:
        pass
    return f


def _rgb(c, default=(60, 60, 70)):
    try:
        c = c.lstrip("#")
        return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
    except Exception:
        return default


def _ink(bg):
    l = 0.2126 * bg[0] + 0.7152 * bg[1] + 0.0722 * bg[2]
    return BLACK if l > 150 else (255, 255, 255)


def _floor(title, foot):
    im = Image.new("RGB", (W, H), MAPLE)
    d = ImageDraw.Draw(im)
    for x in range(0, W, 64):
        d.rectangle((x + 62, 0, x + 63, H), fill=WOOD_LINE)
    d.ellipse((W - 380, 190, W + 140, 710), outline=LINE, width=6)
    d.line((0, H - 40, W, H - 40), fill=LINE, width=6)
    d.rectangle((48, 34, 48 + 24 + d.textlength("TIP-OFF", font=_f(30)), 78), fill=BLACK)
    d.text((60, 56), "TIP-OFF", font=_f(30), fill=MAPLE, anchor="lm")
    d.text((60 + d.textlength("TIP-OFF", font=_f(30)) + 28, 56), "NUMBERS", font=_f(30), fill=BROWN, anchor="lm")
    return im, d


def _out(im):
    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=True)
    return buf.getvalue()


def _bar(d, y, left, right=None, h=62):
    d.rectangle((48, y, W - 48, y + h), fill=BLACK)
    d.text((72, y + h // 2), left, font=_f(28, b"Medium"), fill=(255, 255, 255), anchor="lm")
    if right:
        d.text((W - 72, y + h // 2), right[0], font=_f(32), fill=GOLD, anchor="rm")
        d.text((W - 72 - d.textlength(right[0], font=_f(32)) - 14, y + h // 2), right[1], font=_f(24, b"Medium"),
               fill=(207, 210, 218), anchor="rm")


def _strips(d, rows, top, avail):
    rows = rows[:8]
    gap = min(66, avail // max(len(rows), 1))
    h = gap - 8
    lab, val = _f(30 if h >= 50 else 26, b"Medium"), _f(38 if h >= 50 else 30)
    for i, (label, value, bar, colour) in enumerate(rows):
        y = top + i * gap
        d.rectangle((48, y, W - 48, y + h), fill=CREAM)
        d.rectangle((48, y, 60, y + h), fill=BLACK)
        d.text((84, y + h // 2), label.upper(), font=lab, fill=BROWN, anchor="lm")
        c = COL.get(colour, BROWN)
        if bar is not None:
            x0, x1 = 480, 840
            d.rectangle((x0, y + h // 2 - 9, x1, y + h // 2 + 9), fill=(232, 222, 200))
            d.rectangle((x0, y + h // 2 - 9, x0 + max(14, (x1 - x0) * min(max(bar, 0), 1)), y + h // 2 + 9), fill=c)
        d.text((W - 72, y + h // 2), value, font=val, fill=c, anchor="rm")


def card(title, subtitle, rows, foot="tipoffnumbers · NBA chances and projections"):
    im, d = _floor(title, foot)
    d.text((48, 150), title.upper(), font=_f(64), fill=BROWN, anchor="ls")
    _bar(d, 168, subtitle)
    _strips(d, rows, 250, H - 250 - 50)
    d.text((W - 48, 56), foot, font=_f(22, b"Medium"), fill=BROWN, anchor="rm")
    return _out(im)


def team_split(away, home, aw_pct, hm_pct, colours, when="", proj=None, rows=(), foot="tipoffnumbers · NBA chances and projections"):
    """Pre-game card: slanted split block in the team colours with the big win chances, black bar, cream strips.
    colours = (away_colour, home_colour) hex; proj = (away_pts, home_pts) or None."""
    im, d = _floor("", foot)
    ca, ch = _rgb(colours[0]), _rgb(colours[1])
    if sum(abs(a - b) for a, b in zip(ca, ch)) < 120:
        ch = (0, 107, 182)
    top, hgt, s = 100, 250, 50
    tot = max(aw_pct + hm_pct, 1e-6)
    cut = int(48 + (W - 96) * aw_pct / tot)
    a = Image.new("RGB", (W, H), ca)
    m = Image.new("L", (W, H), 0); md = ImageDraw.Draw(m)
    md.polygon([(48, top), (cut + s // 2, top), (cut - s // 2, top + hgt), (48, top + hgt)], fill=255)
    d.rectangle((48, top, W - 48, top + hgt), fill=ch)
    im.paste(a, mask=m)
    d = ImageDraw.Draw(im)
    d.text((76, top + 22), away.upper(), font=_f(40, b"Medium"), fill=_ink(ca), anchor="la")
    d.text((W - 76, top + 22), home.upper(), font=_f(40, b"Medium"), fill=_ink(ch), anchor="ra")
    d.text((76, top + hgt - 18), f"{round(aw_pct * 100)}%", font=_f(130), fill=_ink(ca), anchor="ls")
    d.text((W - 76, top + hgt - 18), f"{round(hm_pct * 100)}%", font=_f(130), fill=_ink(ch), anchor="rs")
    d.text((W // 2, top + hgt - 22), "WIN CHANCE", font=_f(22, b"Medium"), fill=(255, 255, 255), anchor="ms")
    _bar(d, top + hgt, f"{away.upper()} @ {home.upper()}" + (f" · {when}" if when else ""),
         ("%d – %d" % proj, "PROJECTED") if proj else None)
    _strips(d, list(rows), top + hgt + 78, H - (top + hgt + 78) - 50)
    d.text((W - 48, 56), foot, font=_f(22, b"Medium"), fill=BROWN, anchor="rm")
    return _out(im)


def _fi(size, wt=b"Bold"):
    f = ImageFont.truetype(str(ASSETS / "Inter.ttf"), size)
    try:
        f.set_variation_by_name(wt)
    except Exception:
        pass
    return f


def _wrap(d, text, font, width, lines):
    out, cur = [], ""
    for w in text.split():
        t = f"{cur} {w}".strip()
        if d.textlength(t, font=font) <= width or not cur:
            cur = t
        else:
            out.append(cur)
            cur = w
    out.append(cur)
    if len(out) > lines:
        out = out[:lines]
        out[-1] = out[-1].rstrip(".,;:") + "…"
    return out


def news_card(kicker, title, colour, stat=None, stat_label=""):
    """1200x630 link preview for a news story, in the site's v2 look: team colour (darkened so white text reads),
    Inter type, the story's big number on the right. No player photos (no rights to put them in our own images)."""
    W_, H_ = 1200, 630
    r, g, b = _rgb(colour or "#333333")
    k = 1.0
    while k > 0.2 and (0.2126 * r * k + 0.7152 * g * k + 0.0722 * b * k) > 70:
        k -= 0.05
    bg = (int(r * k), int(g * k), int(b * k))
    im = Image.new("RGB", (W_, H_), bg)
    d = ImageDraw.Draw(im)
    white, dim = (255, 255, 255), (205, 208, 214)
    d.rectangle((0, 0, 14, H_), fill=(255, 106, 43))
    d.text((64, 58), "TIP-OFF NUMBERS", font=_fi(26), fill=white)
    d.text((64, 104), kicker.upper(), font=_fi(24, b"Medium"), fill=dim)
    tw = 700 if stat else 1070
    f = _fi(66)
    lines = _wrap(d, title, f, tw, 5)
    if len(lines) > 4:
        f = _fi(54)
        lines = _wrap(d, title, f, tw, 5)
    y = 170
    for ln in lines:
        d.text((64, y), ln, font=f, fill=white)
        y += int(f.size * 1.12)
    if stat:
        sf = _fi(200 if len(stat) <= 3 else 150)
        d.text((1140, 380), stat, font=sf, fill=white, anchor="rs")
        if stat_label:
            for i, ln in enumerate(_wrap(d, stat_label, _fi(26, b"Medium"), 420, 2)):
                d.text((1140, 420 + i * 34), ln, font=_fi(26, b"Medium"), fill=dim, anchor="ra")
    d.text((64, H_ - 56), "Predictions, not betting advice · AI-assisted", font=_fi(22, b"Medium"), fill=dim)
    return _out(im)
