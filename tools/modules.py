"""modules.py: writes docs/MODULES.md from the first comment of every source file. With --check: wrong if it is out of date."""
import pathlib, re, sys
root = pathlib.Path(__file__).resolve().parents[1]
GROUPS = [("Program and windows", "main|host|htest|hui|hpages|hres|hstore|hframe|bar|box|own|setup|winfonts|pgproc|prc|bwait|stash|wnd|agent|raw|uigen"),
    ("Network and encryption", "aes|cert|cipher|consts|hash|mlkem|wccore|tls|url|net|hnet|http|cook|far|sock|brot|agent|csp|pack|xpcore|xread|hwrite"),
    ("HTML, styles, layout", "hread|dom|hblock|cs.*|style|la.*|font|shape|fo.*|woff|field"),
    ("Pictures and painting", "paint|pt.*|path|pict|png.*|jpg.*|jbig|webp|gif.*|img.*|imgenc|svg.*|ico|pf.*"),
    ("Script engine", "js|j[a-z]+|juni"), ("Web interfaces", "b[a-z]+")]
rows = {}
for f in sorted((root / "src").glob("*.kry")):
    first = []
    for line in f.read_text(encoding="utf8").splitlines():
        if line.startswith("//") and not line.startswith("//web") and not line.startswith("//js"): first.append(line[2:].strip())
        elif first or not line.startswith("@"): break
    t = " ".join(first); m = re.match(r"(.{20,240}?[.:])(\s|$)", t + " "); rows[f.stem] = (m[1] if m else t[:200]).rstrip(":")
out = ["# Modules", "", "Made by `python tools/modules.py` from the first comment of each file in `src/`.", ""]; left = dict(rows)
for title, pat in GROUPS:
    mine = [n for n in left if re.fullmatch(pat, n)]
    out += [f"## {title}", ""] + [f"- `{n}`: {left.pop(n)}" for n in mine] + [""]
if left: out += ["## Other", ""] + [f"- `{n}`: {t}" for n, t in left.items()] + [""]
text = "\n".join(out); p = root / "docs/MODULES.md"
if "--check" in sys.argv: sys.exit(0 if p.exists() and p.read_text(encoding="utf8") == text else "docs/MODULES.md is out of date: python tools/modules.py")
p.write_text(text, encoding="utf8", newline="\n"); print(len(rows), "modules,", sum(not t for t in rows.values()), "without a first comment:", " ".join(n for n, t in rows.items() if not t))
