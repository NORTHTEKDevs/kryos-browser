# The computing parts of the script engine: Unicode, regular expressions,
# numbers, BigInt, dates, Intl, test262 and hostile input.
# Needs Node (the judge for most of it). test262 is read from kryos-tools.
import concurrent.futures as cf, json, os, pathlib, shutil, subprocess, sys, tempfile, time

here = pathlib.Path(__file__).resolve().parent
sys.path.append(str(here))
sys.path.append(str(here.parent))
import kb, big, date, hostile, intl, nums, regex, t262, uni

seed = int(os.environ.get("SEED", "1"))
tmp = pathlib.Path(tempfile.mkdtemp(prefix="jsparts-"))
exe = tmp / "t.exe"
failed = []

def say(ok, name, more=""):
    print(("ok   " if ok else "FAIL ") + name + (" " + more if more else ""), flush=True)
    if not ok: failed.append(name)

# a folder with only these parts, then the compiler
def build():
    d = tmp / "p"
    (d / "src").mkdir(parents=True)
    root = here.parent.parent
    for n in ("js", "raw", "juni", "jre", "jnum", "jbig", "jdate", "jintl", "jzone"):
        shutil.copy(root / "src" / f"{n}.kry", d / "src" / f"{n}.kry")
    shutil.copy(here / "main.kry", d / "src/main.kry")
    shutil.copy(root / "kryos.toml", d / "kryos.toml")
    names = root / "tools/names.py"
    if not names.exists(): names = pathlib.Path.home() / "kryos-browser/tools/names.py"
    subprocess.run([sys.executable, str(names), str(d)], check=True, capture_output=True)
    r = kb.build(d, str(exe))
    if r.returncode or not exe.exists():
        print(r.stdout[-3000:], r.stderr[-3000:])
        say(False, "build")
        print("1 FAILED")
        sys.exit(1)

def run(name, cases, limit=50):
    f = tmp / f"{name}.txt"
    f.write_text("".join(" ".join(c) + "\n" for c in cases), newline="\n")
    try:
        r = subprocess.run([str(exe), str(f)], capture_output=True, timeout=limit)
    except subprocess.TimeoutExpired as e:
        n = (e.stdout or b"").count(b"\n")
        say(False, name, f"too long, at case {n}: {cases[min(n, len(cases)-1)][0]}")
        return None
    got = r.stdout.decode("utf8", "replace").replace("\r", "").split("\n")[:-1]
    if r.returncode or len(got) != len(cases):
        say(False, name, f"stopped with {r.returncode} at case {len(got)}: {cases[min(len(got), len(cases)-1)][:3]} {r.stderr[-200:]}")
        return None
    return got

def node(script, data):
    r = subprocess.run(["node", "-e", script], input=json.dumps(data), capture_output=True, text=True, encoding="utf8", timeout=50)
    if r.returncode: raise RuntimeError(r.stderr[:500])
    return r.stdout.split("\n")

def judge(name, cases, got, want, same):
    if got is None: return
    bad = [(c, g, w) for c, g, w in zip(cases, got, want) if not same(c, g, w)]
    say(not bad, name, f"{len(cases) - len(bad)}/{len(cases)}")
    for c, g, w in bad[:4]:
        print("     ", ascii(c)[:200], "got", ascii(g)[:120], "want", ascii(w)[:120])

def test_unicode():
    cs = uni.cases(seed)
    words = uni.strings(seed)
    want = []
    for line in node(uni.JS, words):
        if line: want += line.split(" ")
    judge("case and normal forms", cs, run("uni", cs), want, lambda c, g, w: g == w)

def test_regex():
    cs = regex.cases(seed)
    lines = regex.lines(cs)
    want = [x for x in node(regex.JS, cs) if x]
    judge("regular expressions", cs, run("regex", lines), want, regex.same)

def test_numbers():
    cs = nums.cases(seed)
    judge("numbers and Math", cs, run("nums", cs), node(nums.JS, cs), nums.same)

def test_big():
    cs, want = big.cases(seed)
    judge("BigInt", cs, run("big", cs), want, lambda c, g, w: g == w)

def test_date():
    cs = date.cases(seed, 1000)
    judge("dates", cs, run("date", cs), node(date.JS, cs), date.same)

def test_intl():
    cs = intl.cases(seed, 900)
    got = run("intl", cs)
    want = node(intl.JS, cs)
    if got is None: return
    # the order of texts is an approximation of the root collation: a few odd pairs may differ
    exact = [i for i, c in enumerate(cs) if c[0] != "icmp"]
    judge("Intl formats", [cs[i] for i in exact], [got[i] for i in exact], [want[i] for i in exact], intl.same)
    order = [i for i, c in enumerate(cs) if c[0] == "icmp"]
    off = sum(got[i] != want[i] for i in order)
    say(off <= len(order) // 500, "collation", f"{len(order) - off}/{len(order)}")

def test_262():
    if not t262.ROOT.exists():
        say(False, "test262", "not found at " + str(t262.ROOT))
        return
    cs = t262.cases()
    got = run("t262", [c[0] for c in cs])
    if got is None: return
    bad = [c[2] for c, g in zip(cs, got) if not t262.same(c[1], g)]
    say(not bad and len(cs) > 700, "test262 property sets and refused literals", f"{len(cs) - len(bad)}/{len(cs)} {bad[:5]}")

def test_hostile():
    cs = hostile.cases(seed)
    got = run("hostile", [c[0] for c in cs])
    judge("hostile input", [c[0][:2] for c in cs], got, [c[1] for c in cs], lambda c, g, w: hostile.same(w, g))

began = time.time()
build()
if os.environ.get("TIMES"): print("      build", round(time.time() - began, 1), "s")
tests = [test_unicode, test_regex, test_numbers, test_big, test_date, test_intl, test_262, test_hostile]
def guarded(t):
    start = time.time()
    try: t()
    except Exception as e: say(False, t.__name__, repr(e)[:300])
    if os.environ.get("TIMES"): print("     ", t.__name__, round(time.time() - start, 1), "s")
with cf.ThreadPoolExecutor(len(tests)) as ex:
    list(ex.map(guarded, tests))
shutil.rmtree(tmp, ignore_errors=True)
print("ALL GOOD" if not failed else f"{len(failed)} FAILED")
sys.exit(1 if failed else 0)
