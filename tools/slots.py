# Looks for places of a block that two parts of the program use for different things.
# A name on purpose for the same place says "same place" in its comment; one that takes more says "// and 90".
import glob, re, sys
FAMILIES = "PG QM PM HM BT LD H WN HX PS WV EX LV".split()
bad = 0
for fam in FAMILIES:
    seen = {}
    for f in glob.glob("src/*.kry"):
        for l in open(f, encoding="utf8"):
            m = re.match(r"let (%s_?[A-Z0-9_]*) = (\d+)\b(.*)" % (fam.rstrip("_") + "_"), l)
            if m and "same place" not in m[3]:
                more = re.match(r"\s*// and ((?:\d+(?:, | and )?)+)", m[3])
                for n in [m[2]] + (re.findall(r"\d+", more[1]) if more else []): seen.setdefault(int(n), []).append(m[1])
    for n, names in sorted(seen.items()):
        if len(set(names)) > 1:
            print("place", n, "used twice:", " ".join(sorted(set(names)))); bad += 1
print("ALL GOOD" if not bad else "%d FAILED" % bad)
sys.exit(bad != 0)
