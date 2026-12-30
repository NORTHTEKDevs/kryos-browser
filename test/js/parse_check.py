# Every file of test262: is it accepted or refused as the suite says? Also every function read a second time.
import collections, concurrent.futures as cf, os, pathlib, re, subprocess, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); import pack
exe = pathlib.Path.home()/"kryos-tools/work/js/parse.exe"
jobs = []
for path, src, neg, inc, fl, fe in pack.load():
    if len(sys.argv) > 1 and sys.argv[1] not in path: continue
    if neg and neg[0] == "resolution": continue
    if os.environ.get("NORE") and neg and "RegExp" in path or "literals/regexp" in path and os.environ.get("NORE"): continue
    kinds = "m" if "module" in fl else "t" if "onlyStrict" in fl else "s" if fl & {"noStrict","raw"} else "st"
    for k in kinds: jobs.append((k, path, bool(neg) and neg[0] == "parse", src))
n = 14; bad = []
def run(i):
    part = jobs[i::n]; done = 0; res = []; falls = 0
    with tempfile.TemporaryDirectory() as d:
        l = pathlib.Path(d)/"l"
        with open(l, "wb") as f:
            for k, p, _, s in part:
                b = s.encode("utf8", "surrogatepass"); f.write(f"{k} {len(b)}\n".encode()); f.write(b)
        while done < len(part) and falls < 12:
            try: r = subprocess.run([str(exe), str(l), str(done)], capture_output=True, timeout=60); o, e = r.stdout, r.stderr
            except subprocess.TimeoutExpired as x: o, e = x.stdout or b"", b"TOO LONG"
            out = [x for x in o.decode("utf8", "replace").split("\n") if re.match(r"\d+ (ok|error|again)", x)]
            for j, x in enumerate(out): res.append((part[done+j], x.split(" ", 1)[1]))
            done += len(out)
            if done < len(part): res.append((part[done], "CRASH " + (e.decode("utf8", "replace").strip().split("\n") or [""])[-1][:150])); done += 1; falls += 1
    return res
with cf.ThreadPoolExecutor(n) as ex:
    total = 0
    for r in ex.map(run, range(n)):
        total += len(r)
        for (k, p, neg, _), x in r:
            if not (x.startswith("error syntax") if neg else x == "ok"): bad.append((p, k, neg, x))
print(f"{len(jobs)} readings, {total} done, {len(bad)} wrong = {100-100*len(bad)/max(1,len(jobs)):.2f} % right")
c = collections.Counter("/".join(b[0].split("/")[:3]) for b in bad)
for k, v in c.most_common(12): print("  ", v, k)
seen = collections.Counter(); shown = 0
for b in sorted(bad):
    key = (b[2], re.sub(r"\d+", "#", b[3])[:60]); seen[key] += 1
    if seen[key] <= int(os.environ.get("EACH", 3)) and shown < int(os.environ.get("SHOW", 40)): shown += 1; print("  ", *b)
sys.exit(bool(bad))
