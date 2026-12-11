"""Draw the Tip-Off Numbers mark and render every icon from it.

The mark is a 3D basketball (seams projected from a real sphere, pebbled
leather, light from the top left) circled by an orbit ring that fills like a
win-chance gauge. The tab icon drops the ring, which blurs below 32 px.

    python -m tools.make_icons      (needs Chrome for Playwright)
"""
import math
import pathlib

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE, BRAND = ROOT / "site", ROOT / "brand"
VIEW = (0.55, -0.5, -0.45)  # ball rotation about x, y, z (radians)


def _rot(p):
    x, y, z = p
    ax, ay, az = VIEW
    c, s = math.cos(ax), math.sin(ax)
    y, z = y * c - z * s, y * s + z * c
    c, s = math.cos(ay), math.sin(ay)
    x, z = x * c + z * s, -x * s + z * c
    c, s = math.cos(az), math.sin(az)
    return x * c - y * s, x * s + y * c, z


def _seams(cx, cy, r, d=0.62, n=160):
    """Two great circles and two small circles, keeping the parts facing us."""
    runs = []
    for kind in ("gy", "gx", 1, -1):
        run = []
        for i in range(n + 1):
            t = 2 * math.pi * i / n
            if kind == "gy":
                p = (math.cos(t), 0, math.sin(t))
            elif kind == "gx":
                p = (0, math.cos(t), math.sin(t))
            else:
                k = math.sqrt(1 - d * d)
                p = (kind * d, k * math.cos(t), k * math.sin(t))
            x, y, z = _rot(p)
            if z > 0:
                run.append(f"{cx + r * x:.1f} {cy - r * y:.1f}")
            elif run:
                runs.append(run)
                run = []
        if run:
            runs.append(run)
    return " ".join("M" + " L".join(rn) for rn in runs if len(rn) > 1)


def ball(cx, cy, r, u, shadow=True):
    sp, sw = _seams(cx, cy, r), r * 0.045
    out = (
        f'<defs><radialGradient id="{u}b" cx="38%" cy="32%" r="75%"><stop offset="0" stop-color="#FF9A4D"/>'
        f'<stop offset=".45" stop-color="#EE6A1F"/><stop offset=".85" stop-color="#A93E0B"/>'
        f'<stop offset="1" stop-color="#5E2004"/></radialGradient>'
        f'<radialGradient id="{u}s" cx="34%" cy="27%" r="30%"><stop offset="0" stop-color="#fff" stop-opacity=".55"/>'
        f'<stop offset=".5" stop-color="#fff" stop-opacity=".12"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
        f'<radialGradient id="{u}r"><stop offset=".78" stop-color="#000" stop-opacity="0"/>'
        f'<stop offset="1" stop-color="#000" stop-opacity=".45"/></radialGradient>'
        f'<radialGradient id="{u}o" cx="62%" cy="96%" r="45%"><stop offset="0" stop-color="#FFB27A" stop-opacity=".35"/>'
        f'<stop offset="1" stop-color="#FFB27A" stop-opacity="0"/></radialGradient>'
        f'<radialGradient id="{u}h"><stop offset="0" stop-color="#000" stop-opacity=".7"/>'
        f'<stop offset="1" stop-color="#000" stop-opacity="0"/></radialGradient>'
        f'<clipPath id="{u}c"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath>'
        f'<filter id="{u}p" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" '
        f'baseFrequency="{52 / r:.4f}" numOctaves="1" seed="4"/><feColorMatrix type="saturate" values="0"/>'
        f'<feDiffuseLighting surfaceScale="{r * 0.008:.2f}" diffuseConstant="1.1" lighting-color="#fff">'
        f'<feDistantLight azimuth="225" elevation="55"/></feDiffuseLighting></filter>'
        f'<filter id="{u}f"><feGaussianBlur stdDeviation="{r * 0.006:.2f}"/></filter></defs>'
    )
    if shadow:
        out += (f'<ellipse cx="{cx + r * 0.05:.1f}" cy="{cy + r * 1.04:.1f}" rx="{r * 0.85:.1f}" '
                f'ry="{r * 0.13:.1f}" fill="url(#{u}h)"/>')
    return out + (
        f'<g clip-path="url(#{u}c)"><circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#{u}b)"/>'
        f'<rect x="{cx - r}" y="{cy - r}" width="{2 * r}" height="{2 * r}" filter="url(#{u}p)" '
        f'style="mix-blend-mode:multiply" opacity=".45"/>'
        f'<path d="{sp}" fill="none" stroke="#FFB07A" stroke-opacity=".28" stroke-width="{sw * 0.5:.2f}" '
        f'stroke-linecap="round" transform="translate({-sw * 0.6:.2f} {-sw * 0.6:.2f})"/>'
        f'<path d="{sp}" fill="none" stroke="#1B0D06" stroke-width="{sw:.2f}" stroke-linecap="round" filter="url(#{u}f)"/>'
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#{u}o)"/><circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#{u}r)"/>'
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#{u}s)"/></g>'
    )


def _ring(cx, cy, r, u, front, fill=0.72, tilt=-14, n=90):
    """Half of the orbit ring: the back half goes behind the ball, the front over it."""
    rx, ry, a = r * 1.38, r * 0.42, math.radians(tilt)

    def pt(t):
        x, y = rx * math.cos(t), ry * math.sin(t) + r * 0.12
        return f"{cx + x * math.cos(a) - y * math.sin(a):.1f} {cy + x * math.sin(a) + y * math.cos(a):.1f}"

    lo, hi = (0, math.pi) if front else (math.pi, 2 * math.pi)
    d = "M" + " L".join(pt(lo + (hi - lo) * i / n) for i in range(n + 1))
    out = (f'<path d="{d}" fill="none" stroke="#000" stroke-opacity=".45" stroke-width="{r * 0.09:.1f}" '
           f'clip-path="url(#{u}c)" transform="translate(0 {r * 0.05:.1f})" filter="url(#{u}g)"/>' if front else "")
    out += f'<path d="{d}" fill="none" stroke="#fff" stroke-opacity=".22" stroke-width="{r * 0.03:.1f}" stroke-linecap="round"/>'
    end = math.pi + 2 * math.pi * fill  # the gauge fills from the left, over the back, then round the front
    f0, f1 = (lo, min(hi, end - 2 * math.pi)) if front else (lo, min(hi, end))
    if f1 > f0:
        d2 = "M" + " L".join(pt(f0 + (f1 - f0) * i / n) for i in range(n + 1))
        out += (f'<path d="{d2}" fill="none" stroke="url(#{u}q)" stroke-width="{r * 0.05:.1f}" '
                f'stroke-linecap="round" filter="url(#{u}g)"/>')
        if front:
            x, y = pt(f1).split()
            out += f'<circle cx="{x}" cy="{y}" r="{r * 0.06:.1f}" fill="#FFE2C4" filter="url(#{u}g)"/>'
    return out


def mark(cx, cy, r, u, shadow=True):
    """Ball plus orbit ring."""
    defs = (f'<defs><linearGradient id="{u}q" x1="0" x2="1"><stop offset="0" stop-color="#FF6A2B"/>'
            f'<stop offset="1" stop-color="#FFD0A0"/></linearGradient><filter id="{u}g" x="-20%" y="-50%" '
            f'width="140%" height="200%"><feGaussianBlur stdDeviation="{r * 0.02:.1f}" result="b"/><feMerge>'
            f'<feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>')
    return defs + _ring(cx, cy, r, u, False) + ball(cx, cy, r, u, shadow) + _ring(cx, cy, r, u, True)


def _svg(body, view="0 0 512 512"):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{view}">{body}</svg>'


def tile(rounded=True, ring=True, scale=1.0):
    """App badge on a dark tile; scale < 1 keeps maskable icons inside the 80% safe circle."""
    rx = ' rx="112"' if rounded else ""
    bg = ('<defs><radialGradient id="t" cx="45%" cy="35%" r="80%"><stop offset="0" stop-color="#262A33"/>'
          f'<stop offset="1" stop-color="#0B0C10"/></radialGradient></defs><rect width="512" height="512"{rx} fill="url(#t)"/>')
    body = mark(256, 250, 150, "a") if ring else ball(256, 250, 190, "a", shadow=False)
    if scale != 1:
        body = f'<g transform="translate({256 * (1 - scale):.1f} {256 * (1 - scale):.1f}) scale({scale})">{body}</g>'
    return _svg(bg + body)


OG = """<html><head><style>
@font-face{{font-family:O;src:url({fonts}/oswald-latin.woff2)}}@font-face{{font-family:I;src:url({fonts}/inter-latin.woff2)}}
body{{margin:0;width:1200px;height:630px;display:flex;align-items:center;gap:40px;padding:0 80px;box-sizing:border-box;
background:radial-gradient(circle at 24% 45%,#262A33,#0B0C10 70%)}}
svg{{width:420px;height:370px;flex:none}}h1{{font:600 96px/1 O;color:#EEEFF1;margin:0;letter-spacing:-.01em}}h1 b{{color:#FF6A2B;font-weight:600}}
p{{font:400 32px/1.4 I;color:#A9AEB6;margin:24px 0 0;max-width:600px}}
</style></head><body>{mark}<div><h1>Tip-Off <b>Numbers</b></h1>
<p>NBA win chances and player projections, scored after every game.</p></div></body></html>"""


def main():
    (SITE / "favicon.svg").write_text(tile(ring=False))
    (SITE / "icons/mark.svg").write_text(_svg(mark(256, 250, 150, "m", shadow=False), "40 60 432 380"))
    (BRAND / "mark.svg").write_text(tile())
    (BRAND / "avatar.svg").write_text(tile(rounded=False))
    jobs = [  # (file, svg, px)
        (SITE / "icons/icon-192.png", tile(), 192),
        (SITE / "icons/icon-512.png", tile(), 512),
        (SITE / "icons/apple-touch-icon.png", tile(rounded=False), 180),
        (SITE / "icons/maskable-512.png", tile(rounded=False, scale=0.82), 512),
        (BRAND / "avatar.png", tile(rounded=False), 400),
    ]
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome")
        for out, svg, px in jobs:
            pg = b.new_page(viewport={"width": px, "height": px})
            pg.set_content('<body style="margin:0">' + svg.replace("<svg ", f'<svg width="{px}" height="{px}" ', 1) + "</body>")
            pg.screenshot(path=str(out), omit_background=True)
            pg.close()
        pg = b.new_page(viewport={"width": 1200, "height": 630})
        tmp = SITE / "icons/_og.html"
        tmp.write_text(OG.format(fonts=(SITE / "fonts").as_uri(),
                                 mark=_svg(mark(256, 250, 150, "o"), "40 60 432 380")))
        pg.goto(tmp.as_uri())
        pg.wait_for_timeout(400)
        pg.screenshot(path=str(SITE / "icons/og.png"))
        tmp.unlink()
        b.close()


if __name__ == "__main__":
    main()
