# Finds hidden copies: in f(h, g(h)), when f only reads h and g writes to it, the compiler hands f a copy
# of the whole list. For the script memory that costs milliseconds and f sees old values.
#   python tools/copies.py <folder of a program>       wrong if any list of numbers is copied
import pathlib, re, subprocess, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "test")); import kb   # the compiler the tests use
k = kb.kryos
t = subprocess.run([str(k), "build", sys.argv[1], "--emit-mir", "-o", "unused"], capture_output=True).stdout.decode("utf8", "replace")
if "\nfn main(" not in t: sys.exit("no intermediate code: " + t[-500:])
bad = 0
for f in re.split(r"\n(?=fn )", t):
    name = re.match(r"\s*fn (\S+?)\(", f)
    if not name or name[1].startswith("__kryos_"): continue
    for m in re.finditer(r"(_\d+) = call __kryos_[vp]copy_\w+\((_\d+)\)", f):
        user = re.search(r"call (\S+?)\((?=[^)]*" + m[1] + r"\b)", f[m.end():]); own = re.search(r"let " + m[2] + r": [^;]*;(?: // (\w+))?", f)
        print(f"{name[1]}: copies {own[1] if own and own[1] else m[2]} for {user[1] if user else '?'}"); bad += 1
print(bad, "hidden copies"); sys.exit(bool(bad))
