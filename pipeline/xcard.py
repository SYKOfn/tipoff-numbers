"""Branded 1200x675 image cards for the X posts (owner, Nov 2026: every post carries an image).

One template, many uses: a title, a subtitle, up to 8 rows of (label, value, bar 0-1, colour), and the site footer.
Same palette and fonts as the share previews (pipeline/share.py), so everything looks like one brand.
"""
import io

from PIL import Image, ImageDraw

from .share import CARD, CORAL, EDGE, FLOOR, GOLD, INK, MINT, MUTED, _font

W, H = 1200, 675
COL = {"mint": MINT, "gold": GOLD, "coral": CORAL, "muted": MUTED}


def card(title, subtitle, rows, foot="Tip-Off Numbers · NBA chances and projections"):
    im = Image.new("RGB", (W, H), FLOOR)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((32, 32, W - 32, H - 32), 28, fill=CARD, outline=EDGE, width=2)
    # the brand ball, top right
    cx, cy, r = W - 110, 108, 38
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=MINT, width=5)
    d.line((cx, cy - r, cx, cy + r), fill=MINT, width=4)
    d.line((cx - r, cy, cx + r, cy), fill=MINT, width=4)
    d.arc((cx - r - 26, cy - r, cx - 6, cy + r), -60, 60, fill=MINT, width=4)   # the ball's seams
    d.arc((cx + 6, cy - r, cx + r + 26, cy + r), 120, 240, fill=MINT, width=4)
    d.text((72, 70), title, font=_font("Fraunces", 52, b"SemiBold"), fill=INK)
    d.text((74, 140), subtitle, font=_font("Inter", 26, b"Medium"), fill=MUTED)
    rows = rows[:8]
    top, gap = 200, min(52, 390 // max(len(rows), 1))
    lab, val = _font("Inter", 28, b"SemiBold"), _font("Inter", 28, b"Bold")
    for i, (label, value, bar, colour) in enumerate(rows):
        y = top + i * gap
        d.text((74, y), label, font=lab, fill=INK)
        if bar is not None:
            x0, x1 = 560, 1000
            d.rounded_rectangle((x0, y + 8, x1, y + 30), 11, fill=EDGE)
            d.rounded_rectangle((x0, y + 8, x0 + max(22, (x1 - x0) * min(max(bar, 0), 1)), y + 30), 11,
                                fill=COL.get(colour, MINT))
        d.text((W - 72, y), value, font=val, fill=COL.get(colour, INK), anchor="ra")
    d.text((74, H - 82), foot, font=_font("Inter", 22, b"Medium"), fill=MUTED)
    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=True)
    return buf.getvalue()
