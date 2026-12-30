# Reads the output of dump() and gives the instructions their names.
import re, sys, pathlib
src = (pathlib.Path(__file__).parents[2]/"src/jcode.kry").read_text(encoding="utf8")
ops = {int(b): a for a, b in re.findall(r"^let OP_(\w+) = (\d+)", src, re.M)}
two = set("LOADK CHECK CONSTERR GETENV SETENV INITENV GETGLOBAL SETGLOBAL LEXINIT GETNAME SETNAME DELNAME GETP SETP GETSUPER SETSUPER DEFP DEFE COPYPROPS EVAL CLASSPART PRIVNAME ERROR GETIMP GETTER".split())
skip = False
for l in sys.stdin:
    m = re.match(r"I (\d+) (-?\d+)(.*)", l)
    if not m: print(l, end=""); skip = False; continue
    i, v, t = int(m[1]), int(m[2]), m[3]
    if skip: print("          ", v, t.strip()); skip = False; continue
    op = ops.get(v & 255, "?"); a, b, c = (v >> 8) & 65535, (v >> 24) & 65535, v >> 40
    if op in ("JMP", "LOOP"): x = f"-> {i + 1 + (v >> 8)}"
    elif op.startswith("J") and (v & 255) < 64: x = f"r{a} -> {i + 1 + (v >> 24)}"
    elif op.startswith("J"): x = f"r{a} r{b} -> {i + 1 + c}"
    elif op == "LOADI": x = f"r{a} = {(v >> 24) & 0xffffffff}"
    else: x = f"{a} {b} {c}"
    print(f"{i:5} {op:10} {x}")
    skip = op in two or (op == "THISSET" and c == 1)
