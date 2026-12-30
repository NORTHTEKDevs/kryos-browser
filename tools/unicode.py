# Writes src/juni.kry, the Unicode tables and the code that reads them.
#   python tools/unicode.py <folder with the UCD 17.0.0 files> <out juni.kry>
# Files (from https://www.unicode.org/Public/17.0.0/): ucd/UnicodeData, SpecialCasing,
# CaseFolding, DerivedCoreProperties, DerivedNormalizationProps, PropList, Scripts,
# ScriptExtensions, PropertyValueAliases, PropertyAliases, LineBreak, EastAsianWidth,
# BidiMirroring, extracted/DerivedBinaryProperties, extracted/DerivedBidiClass,
# auxiliary/GraphemeBreakProperty, emoji/emoji-data, emoji/emoji-sequences,
# emoji/emoji-zwj-sequences (all .txt).
# Unicode data: Copyright (c) 1991-2025 Unicode, Inc., Unicode License v3
# (https://www.unicode.org/license.txt).
import pathlib, sys

D = pathlib.Path(sys.argv[1])
MAX = 0x110000

def lines(name):
    for line in (D / name).read_text(encoding="utf8").split("\n"):
        line = line.split("#")[0].strip()
        if line:
            yield [f.strip() for f in line.split(";")]

def span(s):
    a, _, b = s.partition("..")
    return int(a, 16), int(b or a, 16)

def ranged(name):
    out = {}
    for f in lines(name):
        a, b = span(f[0])
        out.setdefault(f[1] if len(f) < 3 else f[1] + "=" + f[2], []).append((a, b))
    return out

def merge(r):
    out = []
    for a, b in sorted(r):
        if out and a <= out[-1][1] + 1:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out

# ---- UnicodeData ----
gc = ["Cn"] * MAX
ccc = [0] * MAX
up, low, dec, mirrored = {}, {}, {}, []
first = None
for f in (l.split(";") for l in (D / "UnicodeData.txt").read_text(encoding="utf8").split("\n") if l):
    c = int(f[0], 16)
    if f[1].endswith(", First>"):
        first = c
        continue
    a = first if f[1].endswith(", Last>") else c
    first = None
    for x in range(a, c + 1):
        gc[x] = f[2]
        ccc[x] = int(f[3])
    if f[5]:
        p = f[5].split()
        compat = p[0].startswith("<")
        if compat:
            p = p[1:]
        dec[c] = (compat, [int(x, 16) for x in p])
    if f[12]:
        up[c] = int(f[12], 16)
    if f[13]:
        low[c] = int(f[13], 16)

fold = {}
for f in lines("CaseFolding.txt"):
    if f[1] in ("C", "S"):
        fold[int(f[0], 16)] = int(f[2], 16)

special_up, special_low = {}, {}
for f in lines("SpecialCasing.txt"):
    if len(f) > 4 and f[4]:
        continue
    c = int(f[0], 16)
    lo = [int(x, 16) for x in f[1].split()]
    hi = [int(x, 16) for x in f[3].split()]
    if lo != [low.get(c, c)]:
        special_low[c] = lo
    if hi != [up.get(c, c)]:
        special_up[c] = hi

canon = {}
for c in set(up) | set(special_up):
    u = special_up.get(c, [up.get(c, c)])
    if len(u) == 1 and u[0] != c and c < 0x10000 and u[0] < 0x10000 and not (c >= 128 and u[0] < 128):
        canon[c] = u[0]

# ---- normalisation ----
excluded = set()
dnp = {}
for f in lines("DerivedNormalizationProps.txt"):
    a, b = span(f[0])
    if f[1] == "Full_Composition_Exclusion":
        excluded.update(range(a, b + 1))
    dnp.setdefault(f[1], []).append((a, b))

def full(c, compat):
    d = dec.get(c)
    if not d or (d[0] and not compat):
        return [c]
    return [y for x in d[1] for y in full(x, compat)]

canon_dec = {c: full(c, False) for c, d in dec.items() if not d[0]}
compat_dec = {c: full(c, True) for c in dec if full(c, True) != canon_dec.get(c, [c])}
composes = sorted((d[1][0], d[1][1], c) for c, d in dec.items() if not d[0] and len(d[1]) == 2 and c not in excluded)

# ---- properties ----
gc_names = "Cc Cf Cn Co Cs Ll Lm Lo Lt Lu Mc Me Mn Nd Nl No Pc Pd Pe Pf Pi Po Ps Sc Sk Sm So Zl Zp Zs".split()
gc_id = {n: i for i, n in enumerate(gc_names)}
groups = {"C": "Cc Cf Cn Co Cs", "L": "Ll Lm Lo Lt Lu", "LC": "Ll Lt Lu", "M": "Mc Me Mn", "N": "Nd Nl No",
          "P": "Pc Pd Pe Pf Pi Po Ps", "S": "Sc Sk Sm So", "Z": "Zl Zp Zs"}

def runs(values):
    out = []
    last = None
    for c, v in enumerate(values):
        if v != last:
            out.append((c, v))
            last = v
    return out

value_alias = [f for f in lines("PropertyValueAliases.txt")]
sc_short = {}
sc_names = []
for f in value_alias:
    if f[0] == "sc":
        sc_short[f[1]] = f[2]
        sc_names.append(f[2])
sc_id = {n: i for i, n in enumerate(sc_names)}
script = [sc_id["Unknown"]] * MAX
for f in lines("Scripts.txt"):
    a, b = span(f[0])
    for x in range(a, b + 1):
        script[x] = sc_id[f[1]]
scx = [(s,) for s in script]
for f in lines("ScriptExtensions.txt"):
    a, b = span(f[0])
    ids = tuple(sorted(sc_id[sc_short[s]] for s in f[1].split()))
    for x in range(a, b + 1):
        scx[x] = ids
scx_sets = sorted(set(scx))
scx_id = {s: i for i, s in enumerate(scx_sets)}

binary = {}
for name in ("DerivedCoreProperties.txt", "PropList.txt", "emoji-data.txt", "DerivedBinaryProperties.txt"):
    for f in lines(name):
        if len(f) == 2:
            binary.setdefault(f[1], []).append(span(f[0]))
binary["Changes_When_NFKC_Casefolded"] = dnp["Changes_When_NFKC_Casefolded"]
binary["ASCII"] = [(0, 127)]
binary["Any"] = [(0, MAX - 1)]
binary["Assigned"] = [(c, c) for c in range(MAX) if gc[c] != "Cn"]
es_binary = """ASCII ASCII_Hex_Digit:AHex Alphabetic:Alpha Any Assigned Bidi_Control:Bidi_C Bidi_Mirrored:Bidi_M
Case_Ignorable:CI Cased Changes_When_Casefolded:CWCF Changes_When_Casemapped:CWCM Changes_When_Lowercased:CWL
Changes_When_NFKC_Casefolded:CWKCF Changes_When_Titlecased:CWT Changes_When_Uppercased:CWU Dash
Default_Ignorable_Code_Point:DI Deprecated:Dep Diacritic:Dia Emoji Emoji_Component:EComp Emoji_Modifier:EMod
Emoji_Modifier_Base:EBase Emoji_Presentation:EPres Extended_Pictographic:ExtPict Extender:Ext Grapheme_Base:Gr_Base
Grapheme_Extend:Gr_Ext Hex_Digit:Hex IDS_Binary_Operator:IDSB IDS_Trinary_Operator:IDST ID_Continue:IDC ID_Start:IDS
Ideographic:Ideo Join_Control:Join_C Logical_Order_Exception:LOE Lowercase:Lower Math Noncharacter_Code_Point:NChar
Pattern_Syntax:Pat_Syn Pattern_White_Space:Pat_WS Quotation_Mark:QMark Radical Regional_Indicator:RI
Sentence_Terminal:STerm Soft_Dotted:SD Terminal_Punctuation:Term Unified_Ideograph:UIdeo Uppercase:Upper
Variation_Selector:VS White_Space:space XID_Continue:XIDC XID_Start:XIDS""".split()

# property ids: 0..37 general category (30 single, 8 groups), 100+ script, 400+ scx,
# 700+ binary, 800+ properties of strings
gnames = {}
for i, n in enumerate(gc_names):
    gnames[n] = i
for i, n in enumerate(groups):
    gnames[n] = 30 + i
prop_names = []          # "name id"
for f in value_alias:
    if f[0] == "gc":
        for alias in f[1:]:
            prop_names.append(("g", alias, gnames[f[1]]))
    if f[0] == "sc":
        for alias in dict.fromkeys(f[1:]):
            prop_names.append(("s", alias, sc_id[f[2]]))
binary_ranges = []
for i, item in enumerate(es_binary):
    names = item.split(":")
    binary_ranges.append(merge(binary[names[0]]))
    for n in names:
        prop_names.append(("b", n, 700 + i))
string_names = ["Basic_Emoji", "Emoji_Keycap_Sequence", "RGI_Emoji_Flag_Sequence", "RGI_Emoji_Modifier_Sequence",
                "RGI_Emoji_Tag_Sequence", "RGI_Emoji_ZWJ_Sequence", "RGI_Emoji"]
for i, n in enumerate(string_names):
    prop_names.append(("q", n, 800 + i))
strings = [[] for _ in range(6)]
for name in ("emoji-sequences.txt", "emoji-zwj-sequences.txt"):
    for f in lines(name):
        k = string_names.index("RGI_Emoji_ZWJ_Sequence" if f[1] == "RGI_Emoji_ZWJ_Sequence" else f[1])
        if ".." in f[0]:
            a, b = span(f[0])
            strings[k].extend([x] for x in range(a, b + 1))
        else:
            strings[k].append([int(x, 16) for x in f[0].split()])

# ---- layout classes ----
def classes(name, names, default, missing=()):
    v = [default] * MAX
    for a, b, k in missing:
        for x in range(a, b + 1):
            v[x] = names.index(k)
    for f in lines(name):
        a, b = span(f[0])
        for x in range(a, b + 1):
            v[x] = names.index(f[1])
    return v

line_names = "XX AI AK AL AP AS B2 BA BB BK CB CJ CL CM CP CR EB EM EX GL H2 H3 HH HL HY ID IN IS JL JT JV LF NL NS NU OP PO PR QU RI SA SG SP SY VF VI WJ ZW ZWJ".split()
line = classes("LineBreak.txt", line_names, 0, [(a, b, "ID") for a, b in (
    (0x3400, 0x4DBF), (0x4E00, 0x9FFF), (0xF900, 0xFAFF), (0x1F000, 0x1FAFF), (0x1FC00, 0x1FFFD),
    (0x20000, 0x2FFFD), (0x30000, 0x3FFFD))] + [(0x20A0, 0x20CF, "PR")])
gb_names = "Other CR LF Control Extend ZWJ Regional_Indicator Prepend SpacingMark L V T LV LVT Extended_Pictographic".split()
grapheme = classes("GraphemeBreakProperty.txt", gb_names, 0)
for a, b in binary["Extended_Pictographic"]:
    for x in range(a, b + 1):
        if grapheme[x] == 0:
            grapheme[x] = 14
bidi_names = "L R AL EN ES ET AN CS NSM BN B S WS ON LRE LRO RLE RLO PDF LRI RLI FSI PDI".split()
long_bidi = {"Left_To_Right": "L", "Right_To_Left": "R", "Arabic_Letter": "AL", "European_Terminator": "ET", "Boundary_Neutral": "BN"}
bmiss = []
for l in (D / "DerivedBidiClass.txt").read_text(encoding="utf8").split("\n"):
    if l.startswith("# @missing:"):
        f = [x.strip() for x in l[11:].split(";")]
        a, b = span(f[0])
        bmiss.append((a, b, long_bidi[f[1]]))
bidi = classes("DerivedBidiClass.txt", bidi_names, 0, bmiss)
ea_names = "N A F H Na W".split()
eaw = classes("EastAsianWidth.txt", ea_names, 0, [(a, b, "W") for a, b in (
    (0x3400, 0x4DBF), (0x4E00, 0x9FFF), (0xF900, 0xFAFF), (0x20000, 0x2FFFD), (0x30000, 0x3FFFD))])
mirror = {int(f[0], 16): int(f[1], 16) for f in lines("BidiMirroring.txt")}

# ---- sections ----
def flat_runs(r):
    out = []
    prev = 0
    for c, v in r:
        out += [c - prev, v]
        prev = c
    return out

def pairs(m):
    out = []
    prev = 0
    for c in sorted(m):
        out += [c - prev, m[c] - c]
        prev = c
    return out

def ranges_list(rs):
    out = [len(rs)]
    for r in rs:
        out.append(len(r))
        prev = 0
        for a, b in r:
            out += [a - prev, b - a]
            prev = b
    return out

def seqs(m):
    out = [len(m)]
    prev = 0
    for c in sorted(m):
        out += [c - prev, len(m[c])] + m[c]
        prev = c
    return out

sections = {
    0: flat_runs(runs([gc_id[g] for g in gc])),
    1: flat_runs(runs(script)),
    2: flat_runs(runs([scx_id[s] for s in scx])),
    3: [x for s in [()] for x in s] + [len(scx_sets)] + [y for s in scx_sets for y in (len(s),) + s],
    4: ranges_list(binary_ranges),
    5: pairs(fold),
    6: pairs(up),
    7: pairs(low),
    8: pairs(canon),
    9: seqs(special_up),
    10: seqs(special_low),
    11: seqs(canon_dec),
    12: seqs(compat_dec),
    13: flat_runs(runs(ccc)),
    14: [x for t in composes for x in t],
    15: flat_runs(runs(line)),
    16: flat_runs(runs(grapheme)),
    17: flat_runs(runs(bidi)),
    18: flat_runs(runs(eaw)),
    19: pairs(mirror),
}
for i in range(6):
    sections[20 + i] = [len(strings[i])] + [x for s in strings[i] for x in [len(s)] + s]

# ---- the two compiled functions the reader calls ----
def compiled(fname, rs, extra_ascii):
    big, words = [], {}
    for a, b in merge(rs):
        if b < 128:
            continue
        a = max(a, 128)
        x = a
        while x <= b:
            if x % 64 == 0 and b - x >= 255:
                end = x + ((b - x + 1) // 64) * 64 - 1
                big.append((x, end))
                x = end + 1
            else:
                words[x >> 6] = words.get(x >> 6, 0) | (1 << (x & 63))
                x += 1
    out = []
    keys = sorted(words)
    parts = [keys[i:i + 400] for i in range(0, len(keys), 400)]
    for n, part in enumerate(parts):
        out.append(f"fn {fname}_w{n}(k: i64) -> i64 {{\n    return match k {{")
        for k in part:
            w = words[k]
            if w >= 1 << 63:
                w -= 1 << 64
            out.append(f"        {k} => {w if w != -(1 << 63) else '(0 - 9223372036854775807 - 1)'}")
        out.append("        _ => 0\n    }\n}")
    out.append(f"fn {fname}(c: i64) -> bool {{")
    out.append(f"    if c < 128 {{ return (c >= 97 and c <= 122) or (c >= 65 and c <= 90) or c == 36 or c == 95{extra_ascii} }}")
    for a, b in big:
        out.append(f"    if c >= {a} and c <= {b} {{ return true }}")
    out.append("    let k = c >> 6")
    out.append("    let mut w = 0")
    for n, part in enumerate(parts):
        kw = "if" if n == 0 else "elif"
        out.append(f"    {kw} k <= {part[-1]} {{ w = {fname}_w{n}(k) }}")
    out.append("    return ((w >> (c & 63)) & 1) != 0\n}")
    return "\n".join(out)

def text_fn(k, nums):
    out = []
    chunks = [nums[i:i + 4000] for i in range(0, len(nums), 4000)] or [[]]
    for i, c in enumerate(chunks):
        out.append(f'fn uni_s{k}_{i}() -> str {{ return "{" ".join(map(str, c))}" }}')
    return out, len(chunks)

body = []
counts = {}
for k in sorted(sections):
    o, counts[k] = text_fn(k, sections[k])
    body += o
body.append("fn uni_source(k: i64, part: i64) -> str {")
for k in sorted(sections):
    for i in range(counts[k]):
        body.append(f"    if k == {k} and part == {i} {{ return uni_s{k}_{i}() }}")
body.append('    return ""\n}')
body.append("fn uni_parts(k: i64) -> i64 {\n    return match k {")
for k in sorted(sections):
    body.append(f"        {k} => {counts[k]}")
body.append("        _ => 0\n    }\n}")
table = {}
for kind, name, i in prop_names:
    table.setdefault(kind, {})[name] = i
for kind, t in table.items():
    body.append(f'fn uni_names_{kind}() -> str {{ return "{" ".join(f"{n} {i}" for n, i in t.items())}" }}')

idc = binary["ID_Continue"]
HEAD = """// Made by tools/unicode.py from the Unicode 17.0.0 data files. Do not edit.
// Unicode data: Copyright (c) 1991-2025 Unicode, Inc., Unicode License v3.
use js
"""
runtime = pathlib.Path(__file__).with_name("unicode_runtime.kry").read_text(encoding="utf8")
text = "\n".join([HEAD, runtime, compiled("uni_id_start", binary["ID_Start"], ""),
                  compiled("uni_id_part", idc, " or (c >= 48 and c <= 57)"), "// ---- data ----"] + body) + "\n"
pathlib.Path(sys.argv[2]).write_text(text, encoding="utf8", newline="\n")
print(len(text), "bytes;", sum(len(v) for v in sections.values()), "numbers")
