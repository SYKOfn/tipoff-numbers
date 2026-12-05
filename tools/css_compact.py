"""Safe stylesheet compaction (plan B2, 2026-12-04). python -m tools.css_compact [--write]

Only changes that cannot alter what renders:
- selectors naming a class that appears nowhere in site/js or index.html (checked: no class names are built from
  string pieces) are removed;
- a declaration is removed when a later rule with the identical selector, in the same @media context, sets the same
  property again (same specificity, later wins), unless the earlier one is !important and the later one is not;
- empty rules and comments go, whitespace is collapsed.
Then run python -m tools.site_check against the saved baseline: it must report no layout change.
"""
import glob
import re
import sys

CSS = "site/styles.css"


def parse(s):
    out, i = [], 0
    while i < len(s):
        j = s.find("{", i)
        if j < 0:
            break
        sel = s[i:j].strip()
        if sel.startswith("@") and not sel.startswith("@font-face") and not sel.startswith("@page"):
            depth, k = 1, j + 1
            while depth:
                depth += {"{": 1, "}": -1}.get(s[k], 0)
                k += 1
            inner = s[j + 1:k - 1]
            out.append(["@", sel, inner if sel.startswith("@keyframes") else parse(inner)])
            i = k
        else:
            k = s.find("}", j)
            out.append(["r", sel, s[j + 1:k]])
            i = k + 1
    return out


def decls(body):
    parts, depth, cur = [], 0, ""
    for ch in body:
        depth += ch == "("
        depth -= ch == ")"
        if ch == ";" and depth == 0:
            parts.append(cur)
            cur = ""
        else:
            cur += ch
    parts.append(cur)
    return [p.strip() for p in parts if p.strip()]


def split_sel(sel):
    """Selector list -> selectors, not splitting inside :is(...) / :not(...)."""
    out, depth, cur = [], 0, ""
    for ch in sel:
        depth += ch in "(["
        depth -= ch in ")]"
        if ch == "," and depth == 0:
            out.append(cur.strip())
            cur = ""
        else:
            cur += ch
    return out + [cur.strip()]


def compact(css, words):
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)

    def dead(sel):
        return any(c not in words for c in re.findall(r"\.([A-Za-z_][\w-]*)", re.sub(r"\([^)]*\)", "", sel)))

    def clean(rules):
        for r in rules:
            if r[0] == "@":
                if not isinstance(r[2], str):
                    clean(r[2])
                continue
            keep = [p for p in split_sel(r[1]) if not dead(p)]
            r[1] = ",".join(keep)
            r[2] = decls(r[2]) if keep else []
        # overridden declarations: walk backwards remembering (selector, property) -> important
        seen = {}
        for r in reversed(rules):
            if r[0] != "r" or not r[1] or r[1].startswith("@"):  # @font-face blocks are separate faces, not overrides
                continue
            key = re.sub(r"\s+", " ", r[1])
            kept = []
            for d in reversed(r[2]):
                prop = d.split(":", 1)[0].strip().lower()
                imp = "!important" in d
                later = seen.get((key, prop))
                if later is not None and (later or not imp):
                    continue
                kept.append(d)
                seen[(key, prop)] = seen.get((key, prop)) or imp
            r[2] = list(reversed(kept))

    def dump(rules):
        o = []
        for r in rules:
            if r[0] == "@":
                inner = r[2] if isinstance(r[2], str) else dump(r[2])
                if inner.strip():
                    o.append(re.sub(r"\s+", " ", r[1]) + "{" + re.sub(r"\s*\n\s*", "", inner) + "}")
            elif r[1] and r[2]:
                sel = ",".join(re.sub(r"\s+", " ", x) for x in split_sel(r[1]))
                o.append(sel + "{" + ";".join(re.sub(r"\s*:\s*", ":", d, count=1) for d in r[2]) + "}")
        return "\n".join(o)

    rules = parse(css)
    clean(rules)
    return dump(rules) + "\n"


def main(argv):
    src = "".join(open(f).read() for f in glob.glob("site/js/**/*.js", recursive=True) + ["site/index.html"])
    words = set(re.findall(r"[A-Za-z_][\w-]*", src))
    old = open(CSS).read()
    new = compact(old, words)
    print(f"{len(old.encode()):,} -> {len(new.encode()):,} bytes")
    if "--write" in argv:
        open(CSS, "w").write(new)


if __name__ == "__main__":
    main(sys.argv[1:])
