# Adds the missing `use` lines of the files given: names they use that another file defines.
#   python tools/uses.py src/bload.kry ...
import collections, pathlib, re, sys
src = pathlib.Path(__file__).resolve().parent.parent / "src"
old = {"page", "layout", "css", "html", "web", "main", "box", "big"}
where = collections.defaultdict(list); text = {}
for p in src.glob("*.kry"):
    if p.stem in old: continue
    text[p.stem] = t = p.read_text(encoding="utf8")
    for m in re.finditer(r"^(?:fn|let|struct|enum|type) (?:mut )?(\w+)", t, re.M): where[m[1]].append(p.stem)
for f in sys.argv[1:]:
    p = pathlib.Path(f); t = text[p.stem]
    code = "\n".join(re.sub(r'"(?:\\.|[^"\\])*"', lambda s: " ".join(re.findall(r"(?<!\\)\{([^{}]*)\}", s[0])), re.sub(r"^\s*//.*", "", l)) for l in t.split("\n"))
    code = re.sub(r"//.*", "", code); names = set(re.findall(r"\b[A-Za-z_]\w*\b", code))
    own = set(re.findall(r"^(?:fn|let|struct|enum|type) (?:mut )?(\w+)", t, re.M)) | set(re.findall(r"\blet (?:mut )?(\w+)", t)) | set(re.findall(r"[(,]\s*(\w+): ", t))
    have = set(re.findall(r"^use (\w+)", t, re.M))
    need = {}
    for n in names - own:
        w = where.get(n)
        if w and not set(w) & (have | {p.stem}): need.setdefault(w[0], n)
    if need:
        at = [m.end() for m in re.finditer(r"^use .*$", t, re.M)][-1]
        t = t[:at] + "".join(f"\nuse {m}" for m in sorted(need)) + t[at:]
        p.write_text(t, encoding="utf8", newline="\n"); print(p.name, need)
