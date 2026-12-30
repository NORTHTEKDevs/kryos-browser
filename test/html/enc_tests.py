# Encoding tests: whole tables against the WHATWG index files, Python codecs on
# random bytes, the meta prescan and the encoders. Called by check.py.
import json, pathlib, random

here = pathlib.Path(__file__).resolve().parent / "enc"
index = json.loads((here / "indexes.json").read_text(encoding="utf8"))
groups = json.loads((here / "encodings.json").read_text(encoding="utf8"))
names = [e["name"] for g in groups for e in g["encodings"]]

SINGLE = [n for g in groups if g["heading"] == "Legacy single-byte encodings" for n in [e["name"] for e in g["encodings"]]]

def u16(s):
    b = s.encode("utf-16-le", "surrogatepass")
    return [b[i] | b[i + 1] << 8 for i in range(0, len(b), 2)]

def table(name):
    key = name.lower().replace("-i", "") if name == "ISO-8859-8-I" else name.lower()
    return index[key]

def first_pointers(t, skip=lambda p: False, last=()):
    r = {}
    for p, c in enumerate(t):
        if c is None or skip(p):
            continue
        if c not in r or c in last:
            r[c] = p
    return r

def tables():
    """(label, bytes, expected letters) for every entry of every index."""
    out = []
    def add(label, items):
        data, want = [], []
        for b, w in items:
            data += b + [10]
            want += w + [10]
        out.append((label, data, want))
    for name in SINGLE:
        t = table(name)
        add(name, [([0x80 + i], [c if c is not None else 0xFFFD]) for i, c in enumerate(t)])
    def bad(seq):
        return [0xFFFD] + ([seq[-1]] if seq[-1] < 128 else [])
    def pairs(label, leads, trails, pointer, t, special=lambda p: None):
        items = []
        for a in leads:
            for b in trails:
                p = pointer(a, b)
                w = None if p is None else special(p)
                if w is None:
                    c = None if p is None or p >= len(t) else t[p]
                    w = u16(chr(c)) if c is not None else bad([a, b])
                items.append(([a, b], w))
        add(label, items)
    lead, anyb = range(0x81, 0xFF), [x for x in range(0x20, 0x100) if x != 10]
    for label in ("gbk", "gb18030"):
        pairs(label, lead, [x for x in anyb if not 0x30 <= x <= 0x39],
              lambda a, b: (a - 0x81) * 190 + b - (0x40 if b < 0x7F else 0x41) if 0x40 <= b <= 0x7E or 0x80 <= b <= 0xFE else None, index["gb18030"])
    two = {1133: [0xCA, 0x304], 1135: [0xCA, 0x30C], 1164: [0xEA, 0x304], 1166: [0xEA, 0x30C]}
    pairs("big5", lead, anyb, lambda a, b: (a - 0x81) * 157 + b - (0x40 if b < 0x7F else 0x62) if 0x40 <= b <= 0x7E or 0xA1 <= b <= 0xFE else None, index["big5"], two.get)
    pairs("euc-kr", lead, anyb, lambda a, b: (a - 0x81) * 190 + b - 0x41 if 0x41 <= b <= 0xFE else None, index["euc-kr"])
    pairs("shift_jis", list(range(0x81, 0xA0)) + list(range(0xE0, 0xFD)), anyb,
          lambda a, b: (a - (0x81 if a < 0xA0 else 0xC1)) * 188 + b - (0x40 if b < 0x7F else 0x41) if 0x40 <= b <= 0x7E or 0x80 <= b <= 0xFC else None,
          index["jis0208"], lambda p: [0xE000 - 8836 + p] if 8836 <= p <= 10715 else None)
    euc = lambda a, b: (a - 0xA1) * 94 + b - 0xA1 if 0xA1 <= b <= 0xFE else None
    pairs("euc-jp", range(0xA1, 0xFF), anyb, euc, index["jis0208"])
    add("euc-jp", [([0x8F, a, b], u16(chr(index["jis0212"][euc(a, b)])) if euc(a, b) < len(index["jis0212"]) and index["jis0212"][euc(a, b)] is not None else [0xFFFD])
                   for a in range(0xA1, 0xFF) for b in range(0xA1, 0xFF)])
    # ISO-2022-JP: the whole jis0208 table in one run
    data, want = [0x1B, 0x24, 0x42], []
    for a in range(0x21, 0x7F):
        for b in range(0x21, 0x7F):
            p = (a - 0x21) * 94 + b - 0x21
            c = index["jis0208"][p] if p < len(index["jis0208"]) else None
            data += [a, b]
            want.append(c if c is not None else 0xFFFD)
    out.append(("iso-2022-jp", data + [0x1B, 0x28, 0x42], want))
    # gb18030 four bytes: points all over the ranges
    ranges = index["gb18030-ranges"]
    data, want = [], []
    for p in list(range(0, 39420, 7)) + [7457, 39419, 189000, 189001, 1237575] + list(range(189000, 1237575, 1009)) + [39420, 188999, 1237576]:
        data += [p // 12600 + 0x81, p % 12600 // 1260 + 0x30, p % 1260 // 10 + 0x81, p % 10 + 0x30]
        if 39419 < p < 189000 or p > 1237575:
            want.append(0xFFFD)
        elif p == 7457:
            want.append(0xE7C7)
        else:
            off, cp = [r for r in ranges if r[0] <= p][-1]
            want += u16(chr(cp + p - off))
    out.append(("gb18030", data, want))
    return out

def encoders():
    """(label, letters, expected bytes) for every character each encoding has."""
    out = []
    def add(label, m, extra=()):
        text, want = [], []
        for c, b in sorted(m.items()) + list(extra):
            text += u16(chr(c)) + [10]
            want += b + [10]
        out.append((label, text, want))
    for name in SINGLE:
        m = first_pointers(table(name))
        add(name, {c: [p + 0x80] for c, p in m.items()})
    def two(p, n, lead, off1, off2, split=0x3F):
        t = p % n
        return [p // n + lead, t + (off1 if t < split else off2)]
    gb = first_pointers(index["gb18030"])
    old = {0xE78D: 0xA6D9, 0xE78E: 0xA6DA, 0xE78F: 0xA6DB, 0xE790: 0xA6DC, 0xE791: 0xA6DD, 0xE792: 0xA6DE, 0xE793: 0xA6DF, 0xE794: 0xA6EC, 0xE795: 0xA6ED,
           0xE796: 0xA6F3, 0xE81E: 0xFE59, 0xE826: 0xFE61, 0xE82B: 0xFE66, 0xE82C: 0xFE67, 0xE832: 0xFE6D, 0xE843: 0xFE7E, 0xE854: 0xFE90, 0xE864: 0xFEA0}
    m = {c: two(p, 190, 0x81, 0x40, 0x41) for c, p in gb.items() if c != 0xE5E5}
    m.update({c: [v >> 8, v & 255] for c, v in old.items()})
    add("gb18030", m)
    gbk = dict(m)
    gbk[0x20AC] = [0x80]
    add("gbk", gbk)
    ranges = index["gb18030-ranges"]
    def four(c):
        if c == 0xE7C7:
            p = 7457
        else:
            off, cp = [r for r in ranges if r[1] <= c][-1]
            p = off + c - cp
        return [p // 12600 + 0x81, p % 12600 // 1260 + 0x30, p % 1260 // 10 + 0x81, p % 10 + 0x30]
    rest = [c for c in list(range(0x80, 0xD800, 41)) + [0xE7C7, 0xFFFF, 0x10000, 0x10FFFF] + list(range(0x10000, 0x110000, 997)) if c not in m]
    add("gb18030", {c: four(c) for c in rest})
    add("big5", {c: two(p, 157, 0x81, 0x40, 0x62) for c, p in first_pointers(index["big5"], lambda p: p < (0xA1 - 0x81) * 157, (0x2550, 0x255E, 0x2561, 0x256A, 0x5341, 0x5345)).items()})
    add("euc-kr", {c: two(p, 190, 0x81, 0x41, 0x41) for c, p in first_pointers(index["euc-kr"]).items()})
    jis = first_pointers(index["jis0208"])
    kana = [(c, [0x8E, c - 0xFF61 + 0xA1]) for c in range(0xFF61, 0xFFA0)]
    add("euc-jp", {c: [p // 94 + 0xA1, p % 94 + 0xA1] for c, p in jis.items() if c >= 0x80}, kana + [(0xA5, [0x5C]), (0x203E, [0x7E]), (0x2212, [p for p in [jis[0xFF0D]]][0:0] + [jis[0xFF0D] // 94 + 0xA1, jis[0xFF0D] % 94 + 0xA1])])
    sj = first_pointers(index["jis0208"], lambda p: 8272 <= p <= 8835)
    def sjis(p):
        a, t = p // 188, p % 188
        return [a + (0x81 if a < 0x1F else 0xC1), t + (0x40 if t < 0x3F else 0x41)]
    add("shift_jis", {c: sjis(p) for c, p in sj.items() if c > 0x80}, [(c, [c - 0xFF61 + 0xA1]) for c in range(0xFF61, 0xFFA0)] + [(0xA5, [0x5C]), (0x203E, [0x7E]), (0x2212, sjis(sj[0xFF0D])), (0x80, [0x80])])
    add("x-user-defined", {c: [c - 0xF700] for c in range(0xF780, 0xF800)})
    return out

# written out by hand from the standard: (label, letters, mode, bytes)
ENCODE = [
    ("windows-1252", "a\u20acb\u4e00\U0001F600", 1, b"a\x80b&#19968;&#128512;"),
    ("windows-1252", "\u4e00", 2, b"%26%2319968%3B"),
    ("utf-16le", "a\u00e9", 1, b"a\xc3\xa9"),
    ("replacement", "a\ud800b", 1, b"a\xef\xbf\xbdb"),
    ("utf-8", "a\U0001F600\udc00", 1, b"a\xf0\x9f\x98\x80\xef\xbf\xbd"),
    ("iso-2022-jp", "a\u00a5b\\", 1, b"a\x1b(J\\b\x1b(B\\"),
    ("iso-2022-jp", "\u3042x\uff71", 1, b"\x1b$B$\"\x1b(Bx\x1b$B%\"\x1b(B"),
    ("iso-2022-jp", "\u3042\u00e9\x1b", 1, b"\x1b$B$\"\x1b(B&#233;&#65533;"),
    ("iso-2022-jp", "\u00a5\u203e", 1, b"\x1b(J\\~\x1b(B"),
    ("gbk", "\U0001F600\ue5e5", 1, b"&#128512;&#58853;"),
    ("x-user-defined", "a\ue000", 1, b"a&#57344;"),
]

# (header charset, bytes, "name skip")
SNIFF = [
    ("", b"<p>x", "windows-1252 0"), ("", b"\xef\xbb\xbf<p>", "UTF-8 3"), ("koi8-r", b"\xfe\xff\x00<", "UTF-16BE 2"), ("", b"\xff\xfe<\x00", "UTF-16LE 2"),
    (" UTF8 ", b"<meta charset=koi8-r>", "UTF-8 0"), ("nonsense", b"<meta charset=koi8-r>", "KOI8-R 0"),
    ("", b"<META CHARSET='Shift-JIS'>", "Shift_JIS 0"), ("", b"<meta charset=\" latin2 \"/>", "ISO-8859-2 0"),
    ("", b"<meta http-equiv=content-type content='text/html; charset=big5'>", "Big5 0"),
    ("", b"<meta content=\"a;charset = 'euc-kr'\" HTTP-EQUIV=\"Content-Type\">", "EUC-KR 0"),
    ("", b"<meta content='text/html; charset=big5'>", "windows-1252 0"),
    ("", b"<!-- <meta charset=big5> --><meta charset=gbk>", "GBK 0"), ("", b"<!--><meta charset=gbk>", "GBK 0"),
    ("", b"<div title=\"<meta charset=big5>\"><meta charset=gbk>", "GBK 0"), ("", b"</p <meta charset=big5>><meta charset=gbk>", "GBK 0"),
    ("", b"<?php <meta charset=big5>", "windows-1252 0"), ("", b"<!x <meta charset=big5>>", "windows-1252 0"),
    ("", b"<meta charset=utf-16><p>", "UTF-8 0"), ("", b"<meta charset=x-user-defined>", "windows-1252 0"),
    ("", b"<meta charset=bogus><meta charset=gbk>", "GBK 0"), ("", b"<meta charset=gbk charset=big5>", "GBK 0"),
    ("", b"<metax charset=big5>", "windows-1252 0"), ("", b" " * 1100 + b"<meta charset=big5>", "windows-1252 0"),
    ("", b"<\x00?\x00x\x00", "UTF-16LE 0"), ("", b"\x00<\x00?\x00x", "UTF-16BE 0"),
    ("", b"<?xml version=\"1.0\" encoding=\"koi8-u\"?><p>", "KOI8-U 0"), ("", b"<?xml encoding = 'utf-16'?>", "UTF-8 0"),
    ("", b"<meta charset=", "windows-1252 0"), ("", b"<meta", "windows-1252 0"), ("", b"", "windows-1252 0"),
]

def nums(text):
    return None if text is None else text.split()

def run_all(c, exe, tmp):
    cases, want, what = [], [], []
    def add(tag, case, w):
        cases.append(case)
        want.append([str(x) for x in w] if not isinstance(w, str) else w.split())
        what.append(tag)
    for label, data, w in tables():
        add("decode table " + label, c.bcase(10, 0, 0, label, data), w)
    for label, text, w in encoders():
        add("encode table " + label, c.bcase(11, 1, 0, label, text), w)
    for label, text, mode, w in ENCODE:
        add("encode " + label, c.bcase(11, mode, 0, label, u16(text)), list(w))
    for charset, data, w in SNIFF:
        add(f"sniff {data[:50]!r}", c.bcase(12, 0, 0, charset, list(data)), w)
    for g in groups:
        for e in g["encodings"]:
            for l in e["labels"]:
                add("label " + l, c.bcase(12, 0, 0, " \t" + l.upper() + "\n", []), f"{e['name']} 0")
    # damaged and random bytes: the same result however they are cut
    rng = random.Random(5)
    pool = [0x1B, 0x24, 0x28, 0x42, 0x4A, 0x49, 0x30, 0x39, 0x81, 0x8E, 0x8F, 0xA1, 0xFE, 0xFF, 0x80, 0x0E, 0x41, 0x7E, 0xC2, 0xE0, 0xED, 0xF0, 0xF4, 0x9F, 0xA0, 0xD8, 0xDC, 0, 10]
    def rand(n):
        return [rng.choice(pool) if rng.random() < 0.7 else rng.randrange(256) for _ in range(n)]
    for label in names:
        for i in range(12):
            data = rand(rng.randrange(1, 80))
            group = len(cases)
            for chunking in (0, 1, 2):
                if label in ("UTF-8", "UTF-16LE", "UTF-16BE"):
                    codec = label.lower()
                    w = u16(bytes(data).decode(codec, "replace"))
                    add(f"damaged {label} {bytes(data).hex()} cut {chunking}", c.bcase(10, chunking, 0, label, data), w)
                else:
                    cases.append(c.bcase(10, chunking, 0, label, data))
                    want.append(None if chunking == 0 else group)
                    what.append(f"cut {label} {bytes(data).hex()} {chunking}")
    add("fatal utf-8", c.bcase(10, 0, 1, "utf-8", [97, 0xC3]), "fatal")
    add("fatal fine", c.bcase(10, 1, 1, "utf-8", [97, 0xC3, 0xA9]), [97, 233])
    add("replacement", c.bcase(10, 1, 0, "hz-gb-2312", [97, 98, 99]), [0xFFFD])
    add("iso escape twice", c.bcase(10, 0, 0, "iso-2022-jp", list(b"\x1b(B\x1b(Ja")), [0xFFFD, 97])
    add("gb18030 cut off", c.bcase(10, 1, 0, "gb18030", [0x81, 0x30, 0x81]), [0xFFFD])
    add("gb18030 bad third", c.bcase(10, 0, 0, "gb18030", [0x81, 0x30, 0x41]), [0xFFFD, 0x30, 0x41])
    out, errors = c.run_parallel(exe, tmp, cases, "enc", 16)
    wrong = []
    for i, (w, got) in enumerate(zip(want, out)):
        got = nums(got)
        if isinstance(w, int):
            w = nums(out[w])
        if got is None or w is not None and got != w:
            at = next((k for k, (a, b) in enumerate(zip(got or [], w or [])) if a != b), -1)
            wrong.append((what[i], at, (w or [])[max(0, at - 3):at + 4], (got or [])[max(0, at - 3):at + 4]))
    for e in errors[:3]:
        print("   stopped:", e)
    for x in wrong[: (60 if c.VERBOSE else 8)]:
        print("    failed", str(x)[:300])
    c.say(not errors and not wrong, f"encodings: {len(cases)} cases (every entry of every index both ways, {sum(len(e['labels']) for g in groups for e in g['encodings'])} labels, meta prescan, damaged bytes cut in pieces), {len(wrong)} wrong")
    speed = list(("the quick brown fox jumps over the lazy dog. " * 24000).encode())[:1 << 20]
    mixed = list(("\u00fcber den Stra\u00dfen \u65e5\u672c ".encode()) * 40000)[:1 << 20]
    for tag, data in (("plain", speed), ("mixed", mixed)):
        for how, way in ((0, "whole text"), (1, "streaming")):
            # the best of three: other work may be running
            ms = min(int(c.run(exe, tmp, [c.bcase(13, how, 0, "20", data)], "encspeed")[0][0].split()[1]) for _ in range(3))
            mb = 20 * len(data) / max(ms, 1) / 1000
            print(f"    UTF-8 decode, {tag}, {way}: {mb:.0f} MB/s")
            if tag == "plain" and how == 0:
                c.say(mb > 100, "UTF-8 decode of plain letters is over 100 MB/s")
