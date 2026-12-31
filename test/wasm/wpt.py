# wasm/core and wasm/jsapi of web-platform-tests in the script engine without a page (test/wasm/build.sh).
#   python test/wasm/wpt.py [core|jsapi|name part ...]   SHOW=n failures per file, N processes, STRESS=1 cleans the memory all the time
import concurrent.futures as cf, os, pathlib, re, subprocess, sys, time
here = pathlib.Path(__file__).resolve().parent; root = here.parent.parent
wpt = pathlib.Path(os.environ.get("WPT", str(pathlib.Path.home() / "kryos-tools/suites/wpt")))
exe = pathlib.Path(os.environ.get("RUN", str(root / "out/wasm/run.exe")))
# proposals that are not wanted: garbage collection, memory64, several memories, typed function references, threads
LEFT = ("gc/", "memory64/", "multi-memory/", "relaxed-simd/", "br_on_non_null", "br_on_null", "call_ref", "ref_as_non_null",
        "return_call_ref", "type-canon", "type-equivalence", "type-rec", "local_init", "simd/", "js-string", "jspi",
        "esm-integration", "custom-descriptors")
def files(args):
    out = []
    want = args or ["core", "jsapi"]
    for suite in ("core", "jsapi"):
        base = wpt / "wasm" / suite
        fs = sorted((base / "js").rglob("*.wast.js")) if suite == "core" else sorted(base.rglob("*.any.js"))
        for f in fs:
            r = f.relative_to(wpt / "wasm").as_posix()
            if any(x in r for x in LEFT) or (suite == "jsapi" and (".tentative" in r and not re.search(r"/(tag|exception)/", r) or "idlharness" in r)): continue
            if any(a in r or a == suite for a in want): out.append((suite, f))
    return out
def run(item):
    suite, f = item
    scripts = [here / "shim.js"]
    if suite == "core": scripts += [wpt / "wasm/core/js/harness/async_index.js", f]
    else:
        t = f.read_text(encoding="utf8", errors="replace")
        for k, v in re.findall(r"^// META: (\w+)=(.*)$", t, re.M):
            if k == "script": scripts.append(wpt / v.lstrip("/") if v.startswith("/") else f.parent / v)
        scripts.append(f)
    scripts.append(here / "report.js")
    t0 = time.time()
    try: r = subprocess.run([str(exe)] + (["-stress"] if os.environ.get("STRESS") else []) + [str(s) for s in scripts], capture_output=True, timeout=60, creationflags=0x4000)
    except subprocess.TimeoutExpired: return f, 0, 1, ["hangs"], 60
    out = r.stdout.decode("utf8", "replace").replace("\r", "")
    m = re.search(r"@R (\d+) (\d+) (\d+)", out)
    other = [l for l in out.split("\n") if l.startswith(("Uncaught", "stopped", "BROKEN"))]
    if not m: return f, 0, 1, ["no report: " + " ".join(out.split("\n")[-5:])[:300] + " " + " ".join(r.stderr.decode("utf8", "replace").split())[:300] + f" (exit {r.returncode})"], time.time() - t0
    fails = [l[3:] for l in out.split("\n") if l.startswith("@F ")]
    bad = int(m[2]) + int(m[3]) + len(other)
    return f, int(m[1]), bad, other + fails, time.time() - t0
def main():
    show = int(os.environ.get("SHOW", 0)); todo = files(sys.argv[1:]); t0 = time.time()
    total = {"core": [0, 0], "jsapi": [0, 0]}; slow = []
    with cf.ThreadPoolExecutor(int(os.environ.get("N", 3))) as ex:
        for (suite, _), (f, good, bad, lines, sec) in zip(todo, ex.map(run, todo)):
            total[suite][0] += good; total[suite][1] += good + bad; slow.append((sec, f.name))
            if bad:
                print(f"{f.relative_to(wpt / 'wasm').as_posix()}: {good}/{good + bad}")
                for l in lines[:show]: print("    " + l[:330])
    for s, (g, n) in total.items():
        if n: print(f"{s}: {g}/{n} = {100 * g / n:.2f} %")
    print(f"{len(todo)} files, {time.time() - t0:.0f} s; slowest " + ", ".join(f"{n} {s:.1f}" for s, n in sorted(slow)[-3:]))
    return 0
sys.exit(main())
