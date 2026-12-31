# Turns a dump (computed style texts) into the number file main.kry reads, in
# the encodings of src/style.kry.
import pathlib, re
from dump import PROPS

ROOT = pathlib.Path(__file__).resolve().parents[2]
SP = {m[1]: int(m[2]) for m in re.finditer(r"^let SP_(\w+) = (\d+)", (ROOT / "src" / "style.kry").read_text(encoding="utf8"), re.M)}

LK = dict(px=0, pct=1, auto=2, none=3, normal=4, min=5, max=6, fit=7, stretch=8, content=9, calc=10, fr=11, fitarg=12, num=13, word=14)

def split_top(s, sep=" "):
    out, depth, quote, cur = [], 0, "", ""
    i = 0
    while i < len(s):
        c = s[i]
        if quote:
            cur += c
            if c == "\\" and i + 1 < len(s): cur += s[i + 1]; i += 1
            elif c == quote: quote = ""
        elif c in "\"'": quote = c; cur += c
        elif c in "([": depth += 1; cur += c
        elif c in ")]": depth -= 1; cur += c
        elif c == sep and depth == 0:
            if cur.strip(): out.append(cur.strip())
            cur = ""
        else: cur += c
        i += 1
    if cur.strip(): out.append(cur.strip())
    return out

def func(s):
    m = re.match(r"^([-\w]+)\((.*)\)$", s, re.S)
    return (m[1], m[2]) if m else (None, None)

def unquote(s):
    if len(s) >= 2 and s[0] in "\"'": s = s[1:-1]
    return re.sub(r"\\([0-9a-fA-F]{1,6}) ?|\\(.)", lambda m: chr(int(m[1], 16)) if m[1] else m[2], s)

def codes(s): return "s" + ",".join(str(ord(c)) for c in s)
def kw(s): return "k" + s.strip().lstrip("-").replace("_", "-")
def L(kind, amount=0): return f"l{LK[kind]}:{amount}"
def px64(v): return max(-2147483000, min(2147483000, int(float(v) * 64)))

def calc_tokens(s):
    """A sum inside calc(): returns a value token list."""
    s = s.strip()
    name, args = func(s)
    if name in ("min", "max", "clamp"):
        parts = split_top(args, ",")
        out = ["c[", f"i{dict(min=2, max=3, clamp=4)[name]}", f"i{len(parts)}"]
        for p in parts: out += calc_tokens(p)
        return out + ["]"]
    if name == "calc": return calc_tokens(args)
    words = split_top(s)
    if len(words) > 1 and any(w in "+-" for w in words[1::2]):
        terms, sign = [], 1
        cur = []
        for w in words:
            if w in ("+", "-"):
                terms.append((sign, " ".join(cur))); cur = []; sign = 1 if w == "+" else -1
            else: cur.append(w)
        terms.append((sign, " ".join(cur)))
        out = ["c[", "i1", f"i{len(terms)}"]
        for sg, t in terms:
            if sg < 0: out += ["c[", "i6", "i1"] + calc_tokens(t) + ["]"]
            else: out += calc_tokens(t)
        return out + ["]"]
    if len(words) == 3 and words[1] in "*/":
        a, b = words[0], words[2]
        if re.match(r"^-?[\d.e+]+$", a) and words[1] == "*": a, b = b, a
        k = float(b) if words[1] == "*" else 1 / float(b)
        return ["c[", "i5", "i2"] + calc_tokens(a) + [L("num", int(k * 1000)), "]"]
    if s.startswith("(") and s.endswith(")"): return calc_tokens(s[1:-1])
    return length(s)

def length(s):
    """A value token list for one length."""
    s = s.strip()
    if s.endswith("px") and re.match(r"^[-+]?[\d.]+(e[-+]?\d+)?px$", s): return [L("px", px64(s[:-2]))]
    if s.endswith("%") and re.match(r"^[-+]?[\d.]+(e[-+]?\d+)?%$", s): return [L("pct", int(float(s[:-1]) * 10000))]
    words = {"auto": "auto", "none": "none", "normal": "normal", "min-content": "min", "max-content": "max", "fit-content": "fit",
             "stretch": "stretch", "-webkit-fill-available": "stretch", "content": "content", "-webkit-min-content": "min"}
    if s in words: return [L(words[s])]
    if re.match(r"^[\d.]+fr$", s): return [L("fr", int(float(s[:-2]) * 1000))]
    if s == "0": return [L("px", 0)]
    name, args = func(s)
    if name == "fit-content": return ["f["] + length(args) + ["]"]
    if name in ("calc", "min", "max", "clamp"): return calc_tokens(s)
    raise ValueError("length " + s)

def num(v): return [f"i{int(float(v) * 1000)}"]

ALIGN = {"first baseline": "baseline", "last baseline": "last_baseline"}
def align(v):
    v = v.replace("flow-", "flex-")    # Edge prints flex-end as flow-end
    if v.startswith("safe "): return ["j4096:" + v[5:]]
    if v.startswith("unsafe "): return ["j8192:" + v[7:]]
    if v.startswith("legacy"): v = v.split()[-1]
    return [kw(ALIGN.get(v, v))]

DISPLAY = {"none": ("none", "flow"), "contents": ("contents", "flow"), "block": ("block", "flow"), "inline": ("inline", "flow"),
    "inline-block": ("inline", "flow_root"), "flow-root": ("block", "flow_root"), "list-item": ("list_item", "flow"),
    "flex": ("block", "flex"), "inline-flex": ("inline", "flex"), "grid": ("block", "grid"), "inline-grid": ("inline", "grid"),
    "table": ("block", "table"), "inline-table": ("inline", "table"), "table-row-group": ("table_row_group", "flow"),
    "table-header-group": ("table_header_group", "flow"), "table-footer-group": ("table_footer_group", "flow"),
    "table-row": ("table_row", "flow"), "table-cell": ("table_cell", "flow_root"), "table-column-group": ("table_column_group", "flow"),
    "table-column": ("table_column", "flow"), "table-caption": ("table_caption", "flow_root"), "ruby": ("inline", "ruby"),
    "ruby-text": ("ruby_text", "flow"), "-webkit-box": ("block", "box"), "-webkit-inline-box": ("inline", "box"),
    "block ruby": ("block", "ruby"), "inline list-item": ("inline", "list_item")}

def font_family(v):
    out = []
    for f in split_top(v, ","):
        generic = f if f in ("serif", "sans-serif", "monospace", "cursive", "fantasy", "system-ui", "ui-serif", "ui-sans-serif", "ui-monospace", "ui-rounded", "math", "emoji") else None
        out += [kw(generic) if generic else "i0", codes(f if generic else unquote(f))]
    return ["[", f"i{len(out) // 2}"] + out + ["]"]

def content(v):
    if v in ("normal",): return ["i0"]
    if v == "none": return ["[", "i0", "]"]
    parts = split_top(v)
    out, n = [], 0
    for p in parts:
        if p == "/": break
        name, args = func(p)
        if p[0] in "\"'": out += ["i1", codes(unquote(p)), "i0", "i0"]
        elif name == "counter":
            a = split_top(args, ",")
            out += ["i3", codes(a[0]), "i0", kw(a[1]) if len(a) > 1 else "i0"]
        elif name == "counters":
            a = split_top(args, ",")
            out += ["i4", codes(a[0]), codes(unquote(a[1])), kw(a[2]) if len(a) > 2 else "i0"]
        elif p in ("open-quote", "close-quote", "no-open-quote", "no-close-quote"):
            out += [f"i{dict([('open-quote', 5), ('close-quote', 6), ('no-open-quote', 7), ('no-close-quote', 8)])[p]}", "i0", "i0", "i0"]
        else: continue
        n += 1
    return ["[", f"i{n}"] + out + ["]"]

def counters(v):
    if v == "none": return ["i0"]
    words = split_top(v)
    out, i, n = [], 0, 0
    while i < len(words):
        name = words[i]; value = "0"; rev = 0
        if name.startswith("reversed("): name = name[9:-1]; rev = 1
        i += 1
        if i < len(words) and re.match(r"^-?\d+$", words[i]): value = words[i]; i += 1
        out += [codes(name), f"i{value}", f"i{rev}"]; n += 1
    return ["[", f"i{n}"] + out + ["]"]

def track_list(v):
    """Tokens of the grid items of one list; names and tracks and repeat()."""
    out = []
    for p in split_top(v):
        name, args = func(p)
        if p.startswith("["):
            names = p[1:-1].split()
            if names: out.append(("names", names))
        elif name == "repeat":
            a = split_top(args, ",")
            times = {"auto-fill": -1, "auto-fit": -2}.get(a[0])
            out.append(("repeat", times if times is not None else int(a[0]), track_list(",".join(a[1:]))))
        elif name == "minmax":
            a = split_top(args, ",")
            out.append(("track", length(a[0]), length(a[1])))
        elif name == "fit-content": out.append(("track", [L("auto")], ["f["] + length(args) + ["]"]))
        elif p.endswith("fr") and not name: out.append(("track", [L("auto")], length(p)))
        else: out.append(("track", length(p), length(p)))
    return out

def items(tree):
    """-> (tokens, word count)"""
    out, words = [], 0
    for it in tree:
        if it[0] == "track": out += ["i1"] + it[1] + it[2]; words += 3
        elif it[0] == "names": out += ["i2", f"i{len(it[1])}"] + [codes(n) for n in it[1]]; words += 2 + len(it[1])
        else:
            sub, w = items(it[2])
            out += ["i3", f"i{it[1]}", f"i{w}"] + sub; words += 3 + w
    return out, words

def template(v):
    if v in ("none", "auto"): return ["i0"]
    flags = 0
    if v.startswith("subgrid"): flags = 1; v = v[7:]
    out, words = items(track_list(v))
    return ["[", f"i{flags}", f"i{words}"] + out + ["]"]

def areas(v):
    if v == "none": return ["i0"]
    rows = [unquote(r).split() for r in split_top(v)]
    cols = len(rows[0])
    found = {}
    for r, row in enumerate(rows):
        for c, n in enumerate(row):
            if n.startswith("."): continue
            a = found.setdefault(n, [r, r, c, c])
            a[0] = min(a[0], r); a[1] = max(a[1], r); a[2] = min(a[2], c); a[3] = max(a[3], c)
    out = ["[", f"i{len(rows)}", f"i{cols}", f"i{len(found)}"]
    for n, a in found.items(): out += [codes(n), f"i{a[0] + 1}", f"i{a[1] + 2}", f"i{a[2] + 1}", f"i{a[3] + 2}"]
    for row in rows:
        for n in row: out.append("i0" if n.startswith(".") else codes(n))
    return out + ["]"]

def placement(v):
    if v == "auto": return ["i0"]
    words = v.split()
    span = "span" in words
    number, name = 0, None
    for w in words:
        if w == "span": continue
        if re.match(r"^-?\d+$", w): number = int(w)
        else: name = w
    kind = 2 if span else (1 if number else 3)
    if span and not number: number = 1
    return ["[", f"i{kind}", f"i{number}", codes(name) if name else "i0", "]"]

def angle(s):
    m = re.match(r"^(-?[\d.e+-]+)(deg|rad|turn|grad)?$", s)
    return float(m[1]) * {"deg": 1, "rad": 57.29577951, "turn": 360, "grad": 0.9, None: 1}[m[2]]

def transform(v):
    if v == "none": return ["i0"]
    out, n = [], 0
    def add(f, args):
        nonlocal n
        out.extend([f"i{f}", f"i{len(args)}"]); 
        for a in args: out.extend(a)
        n += 1
    zero = [L("px", 0)]
    for p in split_top(v):
        name, args = func(p)
        a = [x.strip() for x in args.split(",")]
        micro = lambda s: [f"i{int(float(s) * 1000000)}"]
        if name == "matrix": add(6, [micro(x) for x in a])
        elif name == "matrix3d": add(7, [micro(x) for x in a])
        elif name == "translate": add(1, [length(a[0]), length(a[1]) if len(a) > 1 else zero, zero])
        elif name == "translateX": add(1, [length(a[0]), zero, zero])
        elif name == "translateY": add(1, [zero, length(a[0]), zero])
        elif name == "scale": add(2, [micro(a[0]), micro(a[-1]), micro(1)])
        elif name == "scaleX": add(2, [micro(a[0]), micro(1), micro(1)])
        elif name == "scaleY": add(2, [micro(1), micro(a[0]), micro(1)])
        elif name in ("rotate", "rotateZ"): add(3, [[f"i{int(angle(a[0]) * 1000)}"]])
        elif name == "skewX": add(5, [[f"i{int(angle(a[0]) * 1000)}"], ["i0"]])
    return ["[", f"i{n}"] + out + ["]"]

def three(v, scale=False):
    if v == "none": return ["i0"]
    w = split_top(v)
    if scale:
        f = [float(x) for x in w]
        x, y, z = f[0], f[1] if len(f) > 1 else f[0], f[2] if len(f) > 2 else 1
        return ["[", f"i{int(x * 1000000)}", f"i{int(y * 1000000)}", f"i{int(z * 1000000)}", "]"]
    return ["["] + length(w[0]) + (length(w[1]) if len(w) > 1 else [L("px", 0)]) + (length(w[2]) if len(w) > 2 else [L("px", 0)]) + ["]"]

BITS = {"contain": {"size": 1, "layout": 2, "paint": 4, "style": 8, "inline-size": 16, "strict": 7 | 8, "content": 14},
        "will-change": {"transform": 1 | 8, "opacity": 2, "filter": 4 | 8, "perspective": 1 | 8}}

def style(values):
    before = values[-1] if values[-1].startswith("was:") else ""
    v = dict(zip(PROPS, values[:-1] if before else values))     # (older dumps lack the last properties)
    out = {}
    def put(name, tokens): out[SP[name]] = tokens
    d = DISPLAY[v["display"]]
    # Edge reports flow-root for a -webkit-box that clamps lines
    if v["display"] == "flow-root" and v["-webkit-line-clamp"] != "none": d = ("block", "box")
    put("display", [kw(d[0])]); put("display_inside", [kw(d[1])])
    for p in ("position", "float", "clear", "box-sizing", "overflow-x", "overflow-y", "scrollbar-width", "visibility",
              "pointer-events", "direction", "unicode-bidi", "writing-mode", "font-style", "font-kerning", "text-align",
              "text-align-last", "text-transform", "text-wrap-style", "white-space-collapse", "word-break", "overflow-wrap",
              "line-break", "hyphens", "list-style-position", "border-collapse", "caption-side", "empty-cells", "table-layout",
              "flex-direction", "flex-wrap", "column-span", "border-top-style", "border-right-style", "border-bottom-style", "border-left-style", "isolation", "scrollbar-gutter"):
        name = p.replace("-", "_")
        if name in SP and v[p]: put(name, [kw(v[p].split()[0] if p == "scrollbar-gutter" else v[p])])
    put("text_wrap", [kw(v["text-wrap-mode"] or "wrap")])
    for p in ("width", "height", "min-width", "min-height", "max-width", "max-height", "margin-top", "margin-right",
              "margin-bottom", "margin-left", "padding-top", "padding-right", "padding-bottom", "padding-left", "top",
              "right", "bottom", "left", "flex-basis", "row-gap", "column-gap", "text-indent", "font-size", "column-width"):
        put(p.replace("-", "_"), length(v[p].replace("hanging", "").replace("each-line", "")))
    for p in ("border-top-width", "border-right-width", "border-bottom-width", "border-left-width"):
        put(p.replace("-", "_"), length(v[p]))
    for p in ("letter-spacing", "word-spacing"):
        put(p.replace("-", "_"), [L("px", 0)] if v[p] == "normal" else length(v[p]))
    lh = v["line-height"]
    put("line_height", [L("num", int(float(lh) * 1000))] if re.match(r"^[\d.]+$", lh) else length(lh))
    ts = v["tab-size"]
    put("tab_size", [L("num", int(float(ts) * 1000))] if re.match(r"^[\d.]+$", ts) else length(ts))
    va = v["vertical-align"]
    words = ("baseline", "sub", "super", "text-top", "text-bottom", "middle", "top", "bottom")
    put("vertical_align", ["w" + va] if va in words else length(va) if va[-1] in "x%)" else ["wbaseline"])
    for p in ("z-index", "column-count"):
        put(p.replace("-", "_"), [L("auto")] if v[p] == "auto" else [L("num", int(v[p]) * 1000)])
    for p in ("opacity", "flex-grow", "flex-shrink", "order", "font-weight"):
        put(p.replace("-", "_"), num(v[p]))
    lc = v["-webkit-line-clamp"]
    put("line_clamp", num(0 if lc == "none" else lc))
    names = "small-caps all-small-caps petite-caps all-petite-caps unicase titling-caps lining-nums oldstyle-nums proportional-nums tabular-nums diagonal-fractions stacked-fractions ordinal slashed-zero no-common-ligatures common-ligatures discretionary-ligatures no-discretionary-ligatures historical-ligatures no-historical-ligatures contextual no-contextual sub super".split()
    bits = 0
    for p in ("caps", "numeric", "ligatures", "position"):
        for w in v.get("font-variant-" + p, "").split():
            if w in names: bits |= 1 << names.index(w)
            elif w == "none" and p == "ligatures": bits |= 1 << 14 | 1 << 17 | 1 << 19 | 1 << 21
    if bits: put("font_variant", [f"i{bits}"])
    ff = v.get("font-feature-settings", "normal")
    if ff != "normal":
        parts = [w.split() for w in ff.split(",")]
        put("font_features", ["[", f"i{len(parts)}"] + [t for w in parts for t in (f"i{int.from_bytes(w[0][1:5].encode(), 'big')}", f"i{w[1] if len(w) > 1 else 1}")] + ["]"])
    for p in ("break-inside", "break-before", "break-after", "column-fill"):
        if v.get(p): put(p.replace("-", "_"), [kw(v[p])])
    if v.get("appearance"): put("appearance", [kw(v["appearance"])])
    if v.get("box-decoration-break"): put("box_decoration_break", [kw(v["box-decoration-break"])])
    put("font_family", font_family(v["font-family"]))
    for p in ("align-items", "align-self", "align-content", "justify-content", "justify-items", "justify-self"):
        put(p.replace("-", "_"), align(v[p]))
    flow = v["grid-auto-flow"].split()
    put("grid_auto_flow", [kw("column" if "column" in flow else "row")])
    put("grid_auto_dense", ["i1" if "dense" in flow else "i0"])
    for p in ("grid-template-columns", "grid-template-rows", "grid-auto-columns", "grid-auto-rows"):
        put(p.replace("-", "_"), template(v[p]))
    put("grid_template_areas", areas(v["grid-template-areas"]))
    for p in ("grid-row-start", "grid-row-end", "grid-column-start", "grid-column-end"):
        put(p.replace("-", "_"), placement(v[p]))
    ar = v["aspect-ratio"]
    if ar == "auto": put("aspect_ratio", ["i0"])
    else:
        a = ar.replace("auto", "").split("/")
        put("aspect_ratio", ["[", "i1" if "auto" in ar else "i0"] + num(a[0]) + num(a[1] if len(a) > 1 else 1) + ["]"])
    put("transform", transform(v["transform"]))
    put("translate", three(v["translate"]))
    put("scale", three(v["scale"], True))
    put("rotate", ["i0"] if v["rotate"] == "none" else ["[", "i0", "i0", "i1000000", f"i{int(angle(v['rotate'].split()[-1]) * 1000)}", "]"])
    origin = split_top(v["transform-origin"])
    put("transform_origin_x", length(origin[0])); put("transform_origin_y", length(origin[1]))
    put("perspective", length(v["perspective"]))
    for p in ("filter", "backdrop-filter"):
        put(p.replace("-", "_"), ["i0"] if v[p] == "none" else ["[", "i0", "]"])
    for p in ("contain", "will-change"):
        bits = 0
        for w in v[p].replace(",", " ").split(): bits |= BITS[p].get(w, 0)
        put(p.replace("-", "_"), [f"i{bits}"])
    bs = v["border-spacing"].split()
    put("border_spacing_x", length(bs[0])); put("border_spacing_y", length(bs[-1]))
    to = v["text-overflow"]
    put("text_overflow", [kw(to)] if to in ("clip", "ellipsis") else [codes(unquote(to))])
    lt = v["list-style-type"]
    put("list_style_type", ["i0"] if lt == "none" else [codes(unquote(lt))] if lt[0] in "\"'" else [kw(lt)])
    put("list_style_image", ["i0"] if v["list-style-image"] == "none" else ["[", "i0", "]"])
    q = v["quotes"]
    if q in ("auto", ""): put("quotes", ["i0"])
    else:
        parts = [] if q == "none" else split_top(q)
        put("quotes", ["[", f"i{len(parts)}"] + [codes(unquote(p)) for p in parts] + ["]"])
    put("content", content(v["content"]))
    for p in ("counter-reset", "counter-increment", "counter-set"):
        put(p.replace("-", "_"), counters(v[p]))
    if before == "was:inline": put("flags", ["i8"])
    tokens = [str(len(out))]
    for k, t in out.items(): tokens += [str(k)] + t
    return " ".join(tokens)

BLOCKS = set("address article aside blockquote details dialog div dl dd dt fieldset figure footer form h1 h2 h3 h4 h5 h6 header hr li main menu nav ol p pre section table ul".split())
def was(values, tag):
    # older dumps do not say what a positioned box was before: guess from its name
    if values[-1].startswith("was:") or values[1] not in ("absolute", "fixed") or tag in BLOCKS: return values
    return values + ["was:inline"]

def case(name, dump):
    styles, index = [], {}
    def sid(values):
        key = tuple(values)
        if key not in index:
            styles.append(style(values))
            index[key] = len(styles)
        return index[key]
    lines = []
    for n in dump["nodes"]:
        if "t" in n:
            lines.append(f"T {n['d']} {codes(n['t'])}")
            continue
        attrs = " ".join(f"{k} {codes(v)}" for k, v in n["a"].items())
        p = n["p"]
        ps = " ".join(str(sid(was(p[str(i)], ""))) if str(i) in p else "0" for i in (0, 1, 2, 3, 4, 5, 6))
        nat = n.get("nat")
        nat = f"{nat[0] * 64} {nat[1] * 64}" if nat else "-1 -1"
        lines.append(f"E {n['d']} {n['g']} {n['ns']} {len(n['a'])} {attrs} {sid(was(n['s'], n['g']))} {ps} {nat}".replace("  ", " "))
    head = f"CASE {name}\n{dump['mode']} {len(styles)}\n{style(dump['initial'])}\n" + "\n".join(styles)
    return head + "\n" + "\n".join(lines) + "\n"
