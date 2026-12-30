# Writes src/jsk.kry: a fixed place for every name K_xxx and built-in object P_xxx
# that the script engine mentions. Run by kb.sh, changes the file only when needed.
import pathlib, re, sys
src = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".") / "src"
text = "\n".join(p.read_text(encoding="utf8") for p in sorted(src.glob("*.kry")) if p.name != "jsk.kry")
names = sorted(set(re.findall(r"\bK_([A-Za-z0-9_$]+)\b", text)))
protos = sorted(set(re.findall(r"\bP_([A-Za-z0-9_]+)\b", text)))
syms = sorted(set(re.findall(r"\bY_([A-Za-z]+)\b", text)))
at = 330; out = ["// Made by tools/names.py from the names used in the other files. Do not edit.", "use js", ""]
for n in protos: out.append(f"let P_{n} = {at}"); at += 1
for n in syms: out.append(f"let Y_{n} = {at}"); at += 1
first = at
for n in names: out.append(f"let K_{n} = {at}"); at += 1
assert at < 2048, at
odd = {"usestrict":"use_strict","newtarget":"new.target","ownfunction":"%fn","hashconstructor":"#constructor","defaultname":"*default*"}
out += ["", "fn jk_init(h: [i64]) {", f"    let mut at = {first}"]
for i in range(0, len(names), 12): out.append(f'    at = jk_some(h, at, "{" ".join(odd.get(n, n) for n in names[i:i+12])}")')
out.append("}")
out += ["fn jk_some(h: [i64], from: i64, s: str) -> i64 {", '    let w = split(s, " ")', "    let mut i = 0", '    while i < len(w) { h[from + i] = js_atomof(h, if w[i] == "use_strict" { "use strict" } else { w[i] })  i = i + 1 }', "    return from + i", "}", ""]
new = "\n".join(out); p = src / "jsk.kry"
if not p.exists() or p.read_text(encoding="utf8") != new: p.write_text(new, encoding="utf8", newline="\n")
