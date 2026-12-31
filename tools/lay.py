"""One layout page at a time, quickly.
lay.py build             builds the layout test program into out/lay
lay.py fails PREFIX      the pages of a group that differ from Edge
lay.py show NAME ...     a page's HTML and every rectangle, Edge's and ours
lay.py try FILE          every line of the file is a page: asks Edge and shows both"""
import pathlib, sys, tempfile
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "test/layout"))
import cases, check, convert, dump
work = ROOT / "out/lay"
what, names = sys.argv[1], sys.argv[2:]
if what == "build": check.build(work); print("built"); sys.exit()
kept = check.load()
if what == "try":
    lines = [l.rstrip("\n") for l in open(names[0], encoding="utf8") if l.strip()]
    for i, l in enumerate(lines): cases.CASES[f"try-{i + 1}"] = "<!DOCTYPE html><style>body{font:16px Arial}.f{float:left;width:20px;height:9px;margin:2px}p{margin:0}</style><body>" + l
    names = [f"try-{i + 1}" for i in range(len(lines))]
    for n, d in dump.dump_all({n: cases.CASES[n] for n in names}, lambda *a: None).items(): kept[n] = {"hash": "", "dump": d}
if what == "fails": names = [n for n in cases.CASES if n.startswith(names[0]) and n in kept]
texts = {n: convert.case(n, kept[n]["dump"]) for n in names}
got, broken = check.run_cases(work / "t.exe", work, names, texts, "one")
for n in names:
    dm = kept[n]["dump"]
    good, total, bad = check.compare(dm, got.get(n, {}))
    if what == "fails":
        if good != total or n in broken: print(n, f"{total - good} off", broken.get(n, ""), bad[0] if bad else "")
        continue
    print("==", n, f"{total - good} off of {total}", broken.get(n, "")); print(cases.CASES[n])
    for i, node in enumerate(dm["nodes"]):
        a = [v / 64 for r in node["r"] for v in r]; b = [v / 64 for v in got.get(n, {}).get(i, [])]
        if a or b: print(f"{'  ' if len(a) == len(b) and all(abs(x - y) <= 1 for x, y in zip(a, b)) else '* '}{i:3} {' ' * node.get('d', 0)}{node.get('g', '#text')}  {a}" + (f"  ours {b}" if a != b else ""))
