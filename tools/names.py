# Writes src/jsk.kry: a fixed place for every name K_xxx and built-in object P_xxx
# that the script engine mentions. Run by kb.sh, changes the file only when needed.
import pathlib, re, sys
src = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".") / "src"
files = [p for p in sorted(src.glob("*.kry")) if p.name not in ("jsk.kry", "jtab.kry")]
text = "\n".join(p.read_text(encoding="utf8") for p in files)
from natives import table
nat = table(text)
names = sorted(set(re.findall(r"\bK_([A-Za-z0-9_$]+)\b", text)) | nat.keys)
protos = sorted(set(re.findall(r"\bP_([A-Za-z0-9_]+)\b", text)) | nat.protos)
tags = sorted(set(re.findall(r"\bTAG_([A-Za-z0-9_]+)\b", text)))
vals = sorted(set(re.findall(r"\bV_([a-z0-9][A-Za-z0-9_]*)\b", text)))
syms = sorted(set(re.findall(r"\bY_([A-Za-z]+)\b", text)) | nat.syms)
at = 400; out = ["// Made by tools/names.py from the names used in the other files. Do not edit.", "use js", ""]
for n in protos: out.append(f"let P_{n} = {at}"); at += 1
out.append(f"let PROTOS = {len(protos)}")
for n in syms: out.append(f"let Y_{n} = {at}"); at += 1
first = at
words = {w: 300 + i for i, w in enumerate("break case catch class const continue debugger default delete do else export extends finally for function if import in instanceof new return super switch this throw try typeof var void while with null true false enum".split())}
words.update({w: 400 + i for i, w in enumerate("yield let static implements interface package private protected public await eval arguments async of get set".split())})
for i, n in enumerate(tags): out.append(f"let TAG_{n} = {1000 + i}")
for n in names: out.append(f"let K_{n} = {at}"); at += 1
if vals:
    # words that are values in styles: V_inline_block is a number, h[V_TEXT + number] its text
    out.append(f"let V_TEXT = {at - 1}")
    for i, n in enumerate(vals): out.append(f"let V_{n} = {i + 1}"); at += 1
    out.append(f"let V_COUNT = {len(vals)}")
assert at < 6144, at
odd = {"usestrict":"use_strict","newtarget":"new.target","ownfunction":"%fn","hashconstructor":"#constructor","defaultname":"*default*","star":"*"}
# K_http_equiv is "http-equiv"; __proto__ and CAPITALS keep their lines
conv = lambda n: odd[n] if n in odd else n if n.startswith("__") or n.upper() == n else n.replace("_", "-")
out += ["", "fn jk_init(h: [i64]) {", f"    let mut at = {first}"]
for i in range(0, len(names), 12): out.append(f'    at = jk_some(h, at, "{" ".join(conv(n) for n in names[i:i+12])}")')
for i in range(0, len(vals), 12): out.append(f'    at = jk_some(h, at, "{" ".join(n.replace("_", "-") for n in vals[i:i+12])}")')
out.append("}")
dash = lambda n: n.replace("_", "-")
if "fn dm_document" in text:
    # tag names that are also words of the script language already have a number
    out += ["fn dm_oddtag(w: i64) -> i64 {", "    match w {"] + [f"        {words[n]} => {1000 + i}," for i, n in enumerate(tags) if n in words] + ["        _ => 0,", "    }", "}"]
    out += ["// Must run right after js_words, before any other text is made.", "fn dm_words(h: [i64]) {"]
    for i, n in enumerate(tags):
        if n not in words: out.append(f'    js_wordlist(h, {1000 + i}, "{dash(n)}")')
    out.append("}")
out += ["fn jk_some(h: [i64], from: i64, s: str) -> i64 {", '    let w = split(s, " ")', "    let mut i = 0", '    while i < len(w) { h[from + i] = js_atomof(h, if w[i] == "use_strict" { "use strict" } else { w[i] })  i = i + 1 }', "    return from + i", "}", ""]
def put(name, new):
    p = src / name
    if not p.exists() or p.read_text(encoding="utf8") != new: p.write_text(new, encoding="utf8", newline="\n")
put("jsk.kry", "\n".join(out))
if (src / "bweb.kry").exists():
    # the interfaces for scripts
    import webgen
    webgen.make(src)
if nat.ids: put("jtab.kry", nat.code([p.stem for p in files if re.search(r"^//js ", p.read_text(encoding="utf8"), re.M)]))
