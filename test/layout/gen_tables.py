# Writes src/latab.kry: bidi classes and wide characters, from Python's copy of the Unicode data.
import pathlib, sys, unicodedata
root = pathlib.Path(__file__).resolve().parent.parent.parent
kinds = ["L","R","AL","EN","ES","ET","AN","CS","NSM","BN","B","S","WS","ON","LRE","LRO","RLE","RLO","PDF","LRI","RLI","FSI","PDI"]
def bidi(c):
    k = unicodedata.bidirectional(chr(c))
    if k: return kinds.index(k)
    if 0x590 <= c <= 0x5FF or 0x7C0 <= c <= 0x85F or 0xFB1D <= c <= 0xFB4F or 0x10800 <= c <= 0x10FFF: return 1
    if 0x600 <= c <= 0x7BF or 0x860 <= c <= 0x8FF or 0xFB50 <= c <= 0xFDCF or 0xFDF0 <= c <= 0xFDFF or 0xFE70 <= c <= 0xFEFF: return 2
    if 0x2060 <= c <= 0x206F or 0xFFF0 <= c <= 0xFFF8 or 0xE0000 <= c <= 0xE0FFF: return 9
    if 0x20A0 <= c <= 0x20CF: return 5
    return 0
def ranges(f, top):
    out, last = [], None
    for c in range(top):
        v = f(c)
        if v != last: out += [c, v]; last = v
    return out
def fn(name, vals):
    s = f"fn {name}() -> [i64] {{\n    let a: [i64] = []\n"
    for i in range(0, len(vals), 400):
        s += f'    la_nums(a, "{" ".join(map(str, vals[i:i+400]))}")\n'
    return s + "    return a\n}\n"
pairs = []
for c in range(0x20000):
    ch = chr(c)
    if unicodedata.category(ch) == "Ps" and unicodedata.mirrored(ch):
        for d in range(c + 1, c + 4):
            if unicodedata.category(chr(d)) == "Pe" and unicodedata.mirrored(chr(d)): pairs += [c, d]; break
text = "// Made by test/layout/gen_tables.py. Do not edit.\n// Pairs of (first code point, value); the value holds until the next pair.\n"
text += fn("la_bidi_ranges", ranges(bidi, 0x30000)) + fn("la_bracket_pairs", pairs)
text += '''fn la_nums(a: [i64], s: str) {
    let w = split(s, " ")
    let mut i = 0
    while i < len(w) { push(a, parse_int(w[i]))  i = i + 1 }
}
'''
(root / "src/latab.kry").write_text(text, encoding="utf8", newline="\n")
