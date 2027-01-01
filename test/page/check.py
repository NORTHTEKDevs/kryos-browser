# Runs pages of web-platform-tests in the page engine without a window.
#   python test/page/check.py [folder or file ...]     default: dom; own/... are ours (test/page/own)
# env: N processes at once (3), MS time per page (8000), STRESS=words cleans and checks the memory that often (lists only BROKEN pages), SHOW=1 every failure, SAVE=1 keep the result as known
# A page counts by its tests. test/page/known.txt has the tests that fail and are known to; new ones make this fail.
# test/page/counts.json has how many tests each page reported when it last ran to its end (SAVE=1 or COUNTS=1 writes it):
# a page that breaks off before reporting counts with that many failures, not with one.
import concurrent.futures as cf, ctypes, json, os, pathlib, re, subprocess, sys, time
def together():  # pages end when this script ends, however it ends
    k = ctypes.windll.kernel32; k.CreateJobObjectW.restype = ctypes.c_void_p; k.GetCurrentProcess.restype = ctypes.c_void_p
    j = k.CreateJobObjectW(None, None); b = (ctypes.c_ubyte * 144)(); b[16:20] = (0x2000).to_bytes(4, "little")
    k.SetInformationJobObject(ctypes.c_void_p(j), 9, b, 144); k.AssignProcessToJobObject(ctypes.c_void_p(j), ctypes.c_void_p(k.GetCurrentProcess()))
here = pathlib.Path(__file__).resolve().parent; root = here.parent.parent
wpt = pathlib.Path(os.environ.get("WPT", str(pathlib.Path.home() / "kryos-tools/suites/wpt")))
exe = pathlib.Path(os.environ.get("PAGE", str(root / "out/page/page.exe"))); gen = root / "out/page/gen"
HTTPS = os.environ.get("HTTPS", "")
HOST = "https://web-platform.test:8443" if HTTPS else "http://web-platform.test:8000"; MS = int(os.environ.get("MS", 8000)); N = int(os.environ.get("N", 3)); STRESS = os.environ.get("STRESS", "")
REPORT = """add_completion_callback(function(tests, status) {
  var s = function(x) { return JSON.stringify(x === undefined || x === null ? "" : String(x)); };
  for (var i = 0; i < tests.length; i++) console.log("@T " + tests[i].status + " " + s(tests[i].name) + " " + s(tests[i].message));
  console.log("@H " + status.status + " " + s(status.message)); console.log("@done");
}); setup({output: false});
"""
def put(p, s):
    p.parent.mkdir(parents=True, exist_ok=True)
    if not p.exists() or p.read_text(encoding="utf8") != s: p.write_text(s, encoding="utf8", newline="\n")
def pages(args):
    out = []
    for a in args:
        top = here if a.split("/")[0] == "own" else wpt; p = top / a
        fs = [p] if p.is_file() else sorted(q for q in p.rglob("*") if q.is_file())
        for f in fs:
            r = f.relative_to(top).as_posix(); parts = r.split("/")
            if any(x in ("resources", "support", "tools", "crashtests", "reftest") for x in parts[:-1]) or re.search(r"-ref\.|-manual\.|\.tentative|\.serviceworker|\.sharedworker|\.worker\.|\.headers$", r): continue
            if not HTTPS and ".https" in r: continue
            if r.endswith((".any.js", ".window.js")):
                t = f.read_text(encoding="utf8", errors="replace"); meta = re.findall(r"^// META: (\w+)=(.*)$", t, re.M)
                if r.endswith(".any.js") and any(k == "global" and "window" not in v and "!" not in v for k, v in meta): continue
                h = "<!doctype html>\n<meta charset=utf-8>\n" + "".join(f"<title>{v}</title>\n" for k, v in meta if k == "title")
                h += '<script>self.GLOBAL={isWindow(){return true},isWorker(){return false},isShadowRealm(){return false}}</script>\n<script src="/resources/testharness.js"></script>\n<script src="/resources/testharnessreport.js"></script>\n'
                h += "".join(f'<script src="{v}"></script>\n' for k, v in meta if k == "script") + f'<div id=log></div>\n<script src="/{r}"></script>\n'
                g = r[:-3] + ".html"; put(gen / g, h); variants = [v for k, v in meta if k == "variant"] or [""]
            elif r.endswith((".html", ".htm")):
                t = f.read_text(encoding="utf8", errors="replace")
                if "testharness.js" not in t: continue
                g = r; variants = re.findall(r'<meta name="?variant"? content="([^"]*)"', t) or [""]
                if ".sub." in r: put(gen / r, sub(t))
            else: continue
            out += [g + v for v in variants]
    return out
def sub(t):
    t = re.sub(r"\{\{(?:host|domains\[\])\}\}", "web-platform.test", t); t = re.sub(r"\{\{ports\[\w+\]\[\d\]\}\}", "8000", t)
    return re.sub(r"\{\{(?:hosts|domains)\[(\w*)\](?:\[(\w*)\])?\}\}", lambda m: (m[2] or m[1]) + ".web-platform.test", t)
def run(p):
    t0 = time.time()
    try: r = subprocess.run([str(exe), f"{HOST}/{p}", str(MS) + (":" + STRESS if STRESS else ""), str(gen), str(wpt), str(here)], capture_output=True, timeout=MS / 1000 + 6, creationflags=0x4000)
    except subprocess.TimeoutExpired: return p, [], "hangs", [], time.time() - t0
    s = r.stdout.decode("utf8", "replace").replace("\r", ""); tests, state, other = [], "", []
    for l in s.split("\n"):
        m = re.match(r'@T (\d) ("(?:\\.|[^"\\])*") ("(?:\\.|[^"\\])*")', l)
        if m: tests.append((int(m[1]), json.loads(m[2], strict=False), json.loads(m[3], strict=False)))
        elif l.startswith("@H "): state = "" if l[3] == "0" else "harness " + l[3:]
        elif l.startswith(("@timeout", "@missing")): state = l[1:]
        elif l and l[0] != "@": other.append(l)
    if r.returncode: state = f"stopped {r.returncode} " + " ".join(r.stderr.decode("utf8", "replace").split())[:200]
    return p, tests, state, other, time.time() - t0
def main():
    put(gen / "resources/testharnessreport.js", REPORT); put(gen / "resources/testdriver-vendor.js", (here / "driver.js").read_text(encoding="utf8"))
    together(); args = [a.rstrip("/") for a in sys.argv[1:]] or ["dom"]; todo = []
    for a in args:
        some = pages([a]); todo += some
        if not some: print(f"FAILED: {a}: no pages there, nothing was tried"); return 1      # (nothing tried is not good)
    full = os.environ.get("SHOW"); known = here / "known.txt"
    old = set(known.read_text(encoding="utf8").split("\n")) if known.exists() else set()
    cfile = here / "counts.json"; counts = json.loads(cfile.read_text(encoding="utf8")) if cfile.exists() else {}; seen = {}; short = 0
    good = total = 0; bad = []; lost = []; slow = []; t0 = time.time()
    with cf.ThreadPoolExecutor(N) as ex:
        for p, tests, state, other, sec in ex.map(run, todo):
            g = sum(t[0] == 0 for t in tests); good += g; slow.append((sec, p))
            if state and len(tests) < counts.get(p, 0): short += counts[p] - len(tests); total += counts[p]   # the tests it did not get to are failures
            else: total += len(tests) or 1
            if not state and tests: seen[p] = len(tests)
            if state: bad.append((p, "", state)); lost.append((p, state, other[:3]))
            bad += [(p, n, m) for s, n, m in tests if s != 0]
            if full and (state or g < len(tests)):
                print(f"{p}: {g}/{len(tests)} {state}"); [print("   |", o[:300]) for o in other[:4]]
                for s, n, m in tests:
                    if s: print(f"   {n[:140]!r}: {m[:220]}")
    if STRESS:
        hit = [(p, st, o) for p, st, o in lost if "BROKEN" in " ".join(o) or st.startswith("stopped")]
        for p, st, o in hit: print(p, st, " ".join(o)[:600])
        print(f"{len(todo)} pages, {len(hit)} with broken memory, {time.time() - t0:.0f} s"); return bool(hit)
    keys = {f"{p} :: {n}".replace("\n", " ")[:300] for p, n, _ in bad}
    if not full:
        for p, st, o in lost[:60]: print(f"{p}: {st}" + (f"  | {o[0][:200]}" if o else ""))
    print(f"{len(todo)} pages, {good}/{total} tests right = {100 * good / max(total, 1):.2f} %, {len(lost)} pages broken{f" ({short} tests they did not get to count as failed)" if short else ""}, {time.time() - t0:.0f} s; slowest " + ", ".join(f"{p} {s:.1f}" for s, p in sorted(slow)[-3:]))
    if os.environ.get("SAVE") or os.environ.get("COUNTS"):
        counts.update(seen); cfile.write_text(json.dumps(counts, indent=0, sort_keys=True), encoding="utf8", newline="\n")
    if os.environ.get("SAVE"): known.write_text("\n".join(sorted(keys)), encoding="utf8", newline="\n"); return 0
    new = sorted(k for k in keys if k not in old)
    if new: print(f"{len(new)} NEW FAILURES"); [print("  ", k[:200]) for k in new[:20]]
    else: print("ALL AS KNOWN")
    return bool(new)
sys.exit(main())
