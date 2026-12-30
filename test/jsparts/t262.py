# test262 (kept outside the project): property sets of \p{...} and the regexp
# literals that must be refused.
import pathlib, re

ROOT = pathlib.Path.home() / "kryos-tools/suites/test262/test"

def hx(s): return s.encode("utf-16-be", "surrogatepass").hex() or "-"

def merge(pairs):
    out = []
    for a, b in sorted(pairs):
        if out and a <= out[-1][1] + 1: out[-1][1] = max(out[-1][1], b)
        else: out.append([a, b])
    return out

def numbers(text): return [int(x, 16) for x in re.findall(r"0x([0-9A-Fa-f]+)", text)]

def js_string(s):
    s = re.sub(r"\\x([0-9A-Fa-f]{2})", lambda m: chr(int(m[1], 16)), s)
    s = re.sub(r"\\u\{([0-9A-Fa-f]+)\}", lambda m: chr(int(m[1], 16)), s)
    s = re.sub(r"\\u([0-9A-Fa-f]{4})", lambda m: chr(int(m[1], 16)), s)
    s = re.sub(r"\\(.)", r"\1", s)
    return s.encode("utf-16", "surrogatepass").decode("utf-16", "surrogatepass")

# (case for the driver, what it must print or a test of it, name)
def cases():
    out = []
    gen = ROOT / "built-ins/RegExp/property-escapes/generated"
    for f in sorted(gen.glob("*.js")):
        if "-negative" in f.name: continue
        t = f.read_text("utf8")
        m = re.search(r"/\^\\p\{(\w+)(?:=(\w+))?\}\+\$/u", t)
        if not m: continue
        lone = re.search(r"loneCodePoints: \[(.*?)\]", t, re.S)
        pairs = re.search(r"ranges: \[(.*?)\]\s*\}\);", t, re.S)
        if not lone or not pairs: continue
        p = numbers(pairs[1])
        want = merge([[c, c] for c in numbers(lone[1])] + [[p[i], p[i+1]] for i in range(0, len(p), 2)])
        out.append((["prop", m[1], m[2] or "-"], " ".join(f"{a} {b}" for a, b in want), f.name))
    for f in sorted((gen / "strings").glob("*.js")):
        if "-negative" in f.name: continue
        t = f.read_text("utf8")
        m = re.search(r"\\p\{(\w+)\}", t)
        strings = re.search(r"matchStrings: \[(.*?)\n\s*\]", t, re.S)
        if not m or not strings: continue
        want = {js_string(s) for s in re.findall(r'"((?:[^"\\]|\\.)*)"', strings[1])}
        out.append((["prop", m[1], "-"], ("strings", want), f.name))
    for d in ("language/literals/regexp", "built-ins/RegExp"):
        for f in sorted((ROOT / d).rglob("*.js")):
            t = f.read_text("utf8", "replace")
            if "phase: parse" not in t or "buffer-boundaries" in str(f): continue
            m = re.search(r"\$DONOTEVALUATE\(\);\s*\n\s*/(.*)/([A-Za-z0-9_$\\]*);?", t)
            if f.name.startswith("S7.8.5_A1") or not m or "\\u" in m[2] or chr(8232) in m[1] or chr(8233) in m[1] or m[1].endswith("/"): continue  # the reader's business
            out.append((["rec", hx(m[1]), hx(m[2])], ("refused",), f.name))
    return out

def same(want, got):
    if isinstance(want, str): return got == want
    if want[0] == "refused": return got != "|" and got.endswith("|")
    # count, letters, count, letters ...
    v = [int(x) for x in got.split()]
    have, i = set(), 0
    while i < len(v):
        have.add("".join(chr(c) for c in v[i+1:i+1+v[i]]))
        i += 1 + v[i]
    have = {s.encode("utf-16", "surrogatepass").decode("utf-16", "surrogatepass") for s in have}
    return have == want[1]
