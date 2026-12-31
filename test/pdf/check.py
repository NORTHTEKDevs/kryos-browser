# The PDF reader: own files, then damaged ones.  python -X utf8 test/pdf/check.py
#   MANGLED=n (1000)  SEED=n  KEEP=1 (leave the files in out/pdf/files)
import concurrent.futures as cf, os, pathlib, random, subprocess, sys, time
here = pathlib.Path(__file__).resolve().parent; root = here.parent.parent
sys.path.insert(0, str(here))
import build, make, draw
files = root / "out/pdf/files"

def run(exe, args, limit=60):
    try: r = subprocess.run([str(exe)] + args, capture_output=True, timeout=limit, creationflags=0x4000)
    except subprocess.TimeoutExpired: return ["HANGS"], -1
    return r.stdout.decode("utf8", "replace").replace("\r", "").rstrip("\n").split("\n"), r.returncode

def mangle(rng, b):
    b = bytearray(b)
    for _ in range(rng.choice((1, 1, 2, 4, 16))):
        if len(b) < 20: break
        k = rng.randrange(len(b)); how = rng.randrange(8)
        if how == 0: b[k] ^= 1 << rng.randrange(8)
        elif how == 1: b[k] = rng.choice(b"()<>[]/%0123456789 R\x00\xff")
        elif how == 2: del b[k:k + rng.choice((1, 5, 100))]
        elif how == 3: b[k:k] = b[max(0, k - 50):k] * rng.choice((2, 50))
        elif how == 4: del b[k:]
        elif how == 5: b[k:k] = rng.choice((b"999999999999", b"-1", b"<<" * 200, b"[" * 500, b" 2 0 R", b"/Kids [2 0 R]", b" endobj ", b"(" ))
        elif how == 6:
            digits = [i for i in range(k, min(len(b), k + 400)) if 48 <= b[i] < 58]
            if digits: b[digits[0]] = 48 + rng.randrange(10)
        else: b[k:k + 4] = bytes(rng.randrange(256) for _ in range(4))
    return bytes(b)

def main():
    code, exe = build.build()
    if code: return 1
    files.mkdir(parents=True, exist_ok=True)
    good = bad = 0
    def said(ok, name, more=""):
        nonlocal good, bad
        good += ok; bad += not ok
        if not ok: print("FAIL " + name + more)
    cases = make.cases()
    for name, data, want, pw in cases:
        p = files / (name + ".pdf"); p.write_bytes(data)
        got, code = run(exe, (["-pw", pw] if pw else []) + [str(p)])
        got = [l.rstrip() for l in got if not l.startswith("ms ")]
        diff = [f"\n     got  {a!r}\n     want {b!r}" for a, b in zip(got, want) if a != b]
        said(code == 0 and got == want, name, f" (exit {code}, {len(got)} lines, {len(want)} wanted)" + "".join(diff[:2]))
    print(f"{good} of {len(cases)} files read as written")
    total = int(os.environ.get("MANGLED", 1000)); rng = random.Random(int(os.environ.get("SEED", 1)))
    seeds = [c for c in cases if c[0] not in ("many", "notpdf", "empty")]
    todo = []
    for k in range(total):
        name, data, _, pw = seeds[k % len(seeds)]
        p = files / f"mangled{k}.pdf"; p.write_bytes(mangle(rng, data)); todo.append((name, p, pw, []))
    # and as many of the pages that are drawn, drawn (small)
    drawn = list(draw.cases().items())
    for k in range(total):
        name, data = drawn[k % len(drawn)]
        p = files / f"mangled_d{k}.pdf"; p.write_bytes(mangle(rng, data)); todo.append((name, p, "", ["-draw", "0.5"]))
    def one(item):
        name, p, pw, more = item
        t = time.time()
        got, code = run(exe, (["-pw", pw] if pw else []) + more + [str(p)], 30)
        for f in files.glob(p.name + ".*.bmp"): f.unlink()
        return name, p, code, got, time.time() - t
    died = []; slow = 0.0; opened = 0
    with cf.ThreadPoolExecutor(4) as ex:
        for name, p, code, got, sec in ex.map(one, todo):
            slow = max(slow, sec); opened += bool(got) and got[0].startswith("open 0")
            if code != 0 or not got or not got[-1].startswith("ms "): died.append(f"{p.name} ({name}): exit {code} {got[-3:]}")
    said(not died, f"{len(todo)} damaged files", "".join("\n     " + d for d in died[:8]))
    print(f"{len(todo)} damaged files: {len(died)} stopped or hung, {opened} still opened, slowest {slow:.1f} s")
    if not died and not os.environ.get("KEEP"):
        for f in files.glob("mangled*.pdf"): f.unlink()
    # the drawn pages against their kept pictures (draw.py has the options)
    bad += bool(draw.main())
    print("ALL GOOD" if not bad else f"{bad} FAILED")
    return 1 if bad else 0
sys.exit(main())
