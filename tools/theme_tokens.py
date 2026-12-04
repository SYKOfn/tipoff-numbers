"""Dark mode from the light stylesheet (plan B4, 2026-12-04). python -m tools.theme_tokens [--write]

Every colour literal in site/styles.css becomes a token (--k1, --k2, ...) holding its current value, one token per
(colour, role), so the light theme renders exactly as before. Each token gets a dark value by role:
- surface (background): light surfaces turn dark, keeping their order (whiter = raised = a little lighter in dark);
  dark surfaces (the hardwood header) stay; saturated accents stay;
- text (color, fill, stroke): dark text turns light, light text stays (it already sits on dark surfaces), saturated
  dark colours are lifted so they read on a dark background;
- border: light lines become dim lines on dark.
Shadows keep their literals. The dark values apply with prefers-color-scheme (unless data-theme="light") or with
data-theme="dark" on <html>.
"""
import colorsys
import re
import sys

CSS = "site/styles.css"
COL = re.compile(r"#[0-9a-fA-F]{8}\b|#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b|rgba?\((?![^)]*var)[^)]*\)")
SKIP = ("box-shadow", "text-shadow", "filter", "--lift", "--lift-hi", "mask")
TEXT = ("color", "fill", "stroke", "caret-color", "text-decoration-color", "accent-color")


USES = {}  # custom property -> role, from how the stylesheet uses it (filled by convert)


def role(prop):
    p = prop.strip().lower()
    if p.startswith("--") and p in USES:
        return USES[p]
    if any(p.startswith(s) for s in SKIP):
        return None
    if p.startswith("--"):
        return "text" if re.search(r"ink|muted|text|fg|pos|neg|gold|ball", p) else "border" if re.search(r"line|edge|border|rule", p) else "bg"
    if p in TEXT:
        return "text"
    if p.startswith(("border", "outline", "column-rule")):
        return "border"
    if p.startswith("background") or p in ("scrollbar-color",):
        return "bg"
    return "text" if "color" in p else None


def parse(c):
    if c.startswith("#"):
        h = c[1:]
        if len(h) == 3:
            h = "".join(x * 2 for x in h)
        r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
        a = int(h[6:8], 16) / 255 if len(h) == 8 else 1.0
        return r, g, b, a
    v = [x.strip() for x in c[c.index("(") + 1:-1].replace("/", ",").split(",")]
    r, g, b = (float(x) for x in v[:3])
    a = float(v[3].rstrip("%")) / (100 if v[3].endswith("%") else 1) if len(v) > 3 else 1.0
    return r, g, b, a


def fmt(r, g, b, a):
    r, g, b = (max(0, min(255, round(x))) for x in (r, g, b))
    return f"#{r:02x}{g:02x}{b:02x}" if a >= 0.999 else f"rgba({r},{g},{b},{a:.3g})"


def dark(c, rl):
    r, g, b, a = parse(c)
    hh, ll, ss = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
    sat = ss > 0.35 and 0.15 < ll < 0.85
    if a < 1 and (r, g, b) == (255, 255, 255) and rl == "bg":
        return fmt(255, 255, 255, min(a, 0.08))  # white wash: keep it a faint lift on dark
    if a < 1 and (r, g, b) in ((0, 0, 0), (255, 255, 255)):
        return c  # black or white overlays work on both
    if rl == "text":
        if ll < 0.5:
            ll = max(1 - ll, 0.68) if sat else min(1 - ll, 0.93)
    elif rl == "border":
        if ll >= 0.5 or a < 1:
            ll = 0.2 + 0.5 * (1 - ll) if a >= 1 else 1 - ll
    else:  # surface: pale tints count as surfaces, only mid-tone colours as accents
        if a < 1:
            a = a / 2  # tinted overlays: half as strong on dark
        if ll >= 0.5 and not (sat and ll < 0.7):
            ll = 0.13 - 0.6 * (1 - ll) if ll >= 0.85 else 0.13 + 0.8 * (0.85 - ll)
            ss = min(ss, 0.35)
    r2, g2, b2 = colorsys.hls_to_rgb(hh, max(0.0, min(1.0, ll)), ss)
    return fmt(r2 * 255, g2 * 255, b2 * 255, a)


def usage(css):
    """Role of each custom property: the majority role of the declarations that use var(--name)."""
    from collections import Counter
    votes = {}
    for prop, val in re.findall(r"([-\w]+)\s*:\s*([^;{}]+)", css):
        rl = role(prop) if not prop.startswith("--") else None
        if rl:
            for v in re.findall(r"var\((--[-\w]+)", val):
                votes.setdefault(v, Counter())[rl] += 1
    return {k: c.most_common(1)[0][0] for k, c in votes.items()}


def dark_extra(pre):
    """Hand fixes for the dark theme: text that sits on the gold highlight stays dark."""
    sel = ':is(.nav a,.more summary)[aria-current="page"]'
    return (f"{pre} {sel},{pre} {sel} span{{color:#1b1209}}"
            f"{pre} .ltabs button[aria-pressed=\"true\"]{{color:#0a0b0f}}{pre} .tn-rec .rs-k{{opacity:1}}"
            f"{pre} .gh{{background-color:#2e2213}}")  # the hardwood band turns dark wood


def convert(css):
    USES.clear()
    USES.update(usage(css))
    tok, light, darkv = {}, [], []

    def token(c, rl):
        key = (c.lower().replace(" ", ""), rl)
        if key not in tok:
            name = f"--k{len(tok) + 1}"
            tok[key] = name
            light.append(f"{name}:{c}")
            darkv.append(f"{name}:{dark(c, rl)}")
        return f"var({tok[key]})"

    def decl(m):
        prop, val = m.group(1), m.group(2)
        rl = role(prop)
        if rl is None:
            return m.group(0)
        return prop + ":" + COL.sub(lambda x: token(x.group(0), rl), val)

    out = re.sub(r"([-\w]+)\s*:\s*([^;{}]+)", lambda m: decl(m) if not m.group(1).startswith("@") else m.group(0), css)
    root = ":root{" + ";".join(light) + "}\n"
    dk = ";".join(darkv) + ";color-scheme:dark"
    sys_sel, dark_sel = ':root:not([data-theme="light"])', ':root[data-theme="dark"]'
    blocks = ("@media (prefers-color-scheme:dark){" + sys_sel + "{" + dk + "}" + dark_extra(sys_sel) + "}\n"
              + dark_sel + "{" + dk + "}\n" + dark_extra(dark_sel) + "\n")
    return root + out.rstrip("\n") + "\n" + blocks, len(tok)


def main(argv):
    css = open(CSS).read()
    if "--k1:" in css:
        print("already tokenized (applied 2026-12-04): edit the tokens or the dark blocks in site/styles.css directly")
        return
    new, n = convert(css)
    print(f"{n} colour tokens; {len(css):,} -> {len(new):,} bytes")
    if "--write" in argv:
        open(CSS, "w").write(new)


if __name__ == "__main__":
    main(sys.argv[1:])
