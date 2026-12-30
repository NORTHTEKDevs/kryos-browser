# python tools/encodings.py <folder with indexes.json and encodings.json> [root]
# Writes res/encodings.bin (the WHATWG indexes) and the generated part of
# src/encode.kry (names and labels).
# The two files come from https://encoding.spec.whatwg.org/
import json, pathlib, struct, sys

src = pathlib.Path(sys.argv[1])
root = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else pathlib.Path(__file__).resolve().parents[1]
index = json.loads((src / "indexes.json").read_text(encoding="utf8"))
groups = json.loads((src / "encodings.json").read_text(encoding="utf8"))

single = ["ibm866", "iso-8859-2", "iso-8859-3", "iso-8859-4", "iso-8859-5", "iso-8859-6", "iso-8859-7", "iso-8859-8",
          "iso-8859-10", "iso-8859-13", "iso-8859-14", "iso-8859-15", "iso-8859-16", "koi8-r", "koi8-u", "macintosh",
          "windows-874"] + [f"windows-125{i}" for i in range(9)] + ["x-mac-cyrillic"]
multi = ["big5", "euc-kr", "gb18030", "jis0208", "jis0212", "gb18030-ranges", "iso-2022-jp-katakana"]

sections = []
for name in single + multi:
    t = index[name]
    if name == "gb18030-ranges":
        t = [x for pair in t for x in pair]
    sections.append([0 if x is None else x for x in t])

out = bytearray(b"KENC" + struct.pack("<I", len(sections)))
for s in sections:
    out += struct.pack("<I", len(s))
    for x in s:
        out += x.to_bytes(3, "little")
(root / "res").mkdir(exist_ok=True)
(root / "res" / "encodings.bin").write_bytes(out)

names, labels = [], []
for g in groups:
    for e in g["encodings"]:
        names.append(e["name"])
        for l in e["labels"]:
            labels.append((l, len(names)))
assert len(names) == 40 and names[0] == "UTF-8" and names[29] == "GBK" and names[39] == "x-user-defined", names

def key(s):
    h = 0
    for c in s:
        h = (h * 131 + ord(c)) & ((1 << 54) - 1)
    return h
assert len({key(l) for l, i in labels}) == len(labels)

mark = "// --- made by tools/encodings.py ---\n"
gen = [mark + "fn en_name(id: i64) -> str {", "    match id {"]
gen += [f'        {i + 1} => {{ return "{n}" }}' for i, n in enumerate(names)]
gen += ['        _ => { return "" }', "    }", "}", "// Encoding of a label hashed by en_key; 0: unknown.", "fn en_bykey(k: i64) -> i64 {", "    match k {"]
gen += [f"        {k} => {{ return {i} }}" for k, i in sorted((key(l), i) for l, i in labels)]
gen += ["        _ => { return 0 }", "    }", "}"]
p = root / "src" / "encode.kry"
text = p.read_text(encoding="utf8")
text = text[:text.index(mark)] if mark in text else text
p.write_text(text + "\n".join(gen) + "\n", encoding="utf8", newline="\n")
print(len(out), "bytes,", len(labels), "labels")
