# Runs test262 against the script engine and counts what is right.
#   python test/js/t262.py [part of the path ...]      -part leaves tests out
# SHOW=n lines of failures, EACH=n per kind, STRESS=1 cleans memory all the time, FULL=1 also what 1.0 leaves out,
# KEEP=name stores the result, OLD=name shows what got worse since then.
import collections, concurrent.futures as cf, json, os, pathlib, re, subprocess, sys, threading, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); import pack
home = pathlib.Path.home(); root = pathlib.Path(__file__).resolve().parents[2]; exe = os.environ.get("EXE") or root/"out/t262.exe"; harness = str(home/"kryos-tools/suites/test262/harness").replace("\\", "/") + "/"
tests = str(home/"kryos-tools/suites/test262/test").replace("\\", "/") + "/"; tmp = root/"out/js/results"; tmp.mkdir(parents=True, exist_ok=True)
env = os.environ.get
later = {"Temporal", "ShadowRealm", "cross-realm", "tail-call-optimization", "Atomics.waitAsync", "immutable-arraybuffer", "decorators", "IsHTMLDDA", "iterator-chunking", "iterator-includes", "Iterator.prototype.join", "import-text", "import-bytes", "source-phase-imports", "import-defer", "explicit-resource-management", "joint-iteration", "await-dictionary", "Intl.Era-monthcode"}
want = [x for x in sys.argv[1:] if x[0] != "-"]; no = [x[1:] for x in sys.argv[1:] if x[0] == "-"]
jobs = []; left = 0
for path, src, neg, inc, fl, fe in pack.load():
    if want and not any(x in path for x in want) or any(x in path for x in no): continue
    if not env("FULL") and (fe & later or "createRealm" in src or "$262.agent" in src or "CanBlockIsFalse" in fl): left += 1; continue
    inc = [x for x in inc if x not in ("assert.js", "sta.js")]
    raw = "raw" in fl
    kinds = "n" if raw or "module" in fl or "noStrict" in fl else "s" if "onlyStrict" in fl else "ns"
    for k in kinds:
        jobs.append(dict(path=path, mode=k, neg=neg, isasync="async" in fl, head=("r" if raw else "m" if "module" in fl else "n") + " " + (",".join(inc) or "-"), src='"use strict";\n' + src if k == "s" else src))
jobs.sort(key=lambda j: j["head"].split(" ")[1])
size = max(20, min(400, len(jobs)//40 + 1)); parts = [jobs[i:i+size] for i in range(0, len(jobs), size)]
limit = float(env("LIMIT") or (60 if env("STRESS") else 10))
def run(i):
    part = parts[i]; res = []; f = tmp/f"{os.getpid()}-{i}.jobs"
    with open(f, "wb") as o:
        for j in part: b = j["src"].encode("utf8", "surrogatepass"); o.write(f"{j['head']} {len(b)} {tests}{j['path']}\n".encode()); o.write(b)
    tries = 0
    try:
        while len(res) < len(part):
            p = subprocess.Popen([str(exe), harness, str(f), str(len(res))] + (["stress"] if env("STRESS") else []), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            last = [time.time()]; slow = [False]; err = []
            def watch():
                while p.poll() is None:
                    if time.time() - last[0] > limit: slow[0] = True; p.kill(); return
                    time.sleep(0.2)
            threading.Thread(target=watch, daemon=True).start(); t = threading.Thread(target=lambda: err.append(p.stderr.read()), daemon=True); t.start()
            lines = []; again = False
            for l in p.stdout:
                l = l.decode("utf8", "replace").rstrip("\r\n"); last[0] = time.time()
                if l == "@again": again = True
                elif l.startswith("@ "): res.append((l[2:], lines)); lines = []
                else: lines.append(l)
            p.wait(); t.join(5)
            if len(res) < len(part) and not again and p.returncode == 1 and not slow[0] and tries < 3:
                tries += 1; time.sleep(2); continue   # the computer had no memory left for it
            if len(res) < len(part) and not again:
                res.append(("SLOW" if slow[0] else "CRASH " + ((err[0] if err else b"").decode("utf8", "replace").strip().split("\n") or [""])[-1][:160] + f" ({p.returncode})", lines))
    finally: f.unlink(missing_ok=True)
    return res
def judge(j, r, lines):
    if any(x.startswith("HARNESS") for x in lines): return [x for x in lines if x.startswith("HARNESS")][0]
    if j["neg"]:
        if r.startswith("error " + j["neg"][1] + " ") or r == "error " + j["neg"][1]: return ""
        return "wanted " + j["neg"][1] + ", got " + r
    if r != "ok": return r
    if j["isasync"]:
        a = [x for x in lines if x.startswith("Test262:")]
        if not a: return "async: never finished"
        if a[0] != "Test262:AsyncTestComplete": return "async: " + a[0][24:]
    return ""
bad = []; good = 0; t0 = time.time(); every = {}
with cf.ThreadPoolExecutor(int(env("N") or 6)) as ex:
    for i, res in enumerate(ex.map(run, range(len(parts)))):
        for j, (r, lines) in zip(parts[i], res):
            v = judge(j, r, lines); every[j["path"] + " " + j["mode"]] = v
            if v: bad.append((j["path"], j["mode"], v))
            else: good += 1
print(f"{len(jobs)} runs, {good} right = {100*good/max(1,len(jobs)):.2f} %, {len(bad)} wrong, {left} tests left out, {time.time()-t0:.0f} s")
total = collections.Counter("/".join(j["path"].split("/")[:3]) for j in jobs)
c = collections.Counter("/".join(b[0].split("/")[:3]) for b in bad)
for k, v in c.most_common(int(env("DIRS") or 15)): print(f"  {v:5} of {total[k]:5} {k}")
kinds = collections.defaultdict(list)
for b in sorted(bad): kinds[re.sub(r"['\"].*?['\"]|\d+", "#", b[2])[:70]].append(b)
shown = 0
for k, l in sorted(kinds.items(), key=lambda x: -len(x[1])):
    if shown >= int(env("SHOW") or 40): break
    print(f"  {len(l)} x {l[0][2][:170]}"); shown += 1
    for b in l[:int(env("EACH") or 2)]: print("       ", b[0], b[1])
if env("KEEP"): json.dump(every, open(tmp/env("KEEP"), "w"))
if env("OLD"):
    old = json.load(open(tmp/env("OLD"))); worse = [k for k, v in every.items() if v and old.get(k) == ""]
    print(len(worse), "got worse"); [print("  ", k, every[k][:150]) for k in worse[:40]]
sys.exit(bool(bad))
