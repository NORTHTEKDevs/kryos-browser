# Shared by the font checks: builds the Kryos test program and runs job lists.
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1])); import kb
import shutil, subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor
sys.stdout.reconfigure(encoding="utf8", errors="replace")
here = pathlib.Path(__file__).resolve().parent; root = here.parents[1]
tmp = pathlib.Path(tempfile.mkdtemp(prefix="kryos-font-"))
bad = []
def fail(name, *why):
    bad.append(name); print("FAIL", name, *[str(w)[:300] for w in why])
def build(main, exe="t.exe"):
    d = tmp / exe.split(".")[0]; (d / "src").mkdir(parents=True)
    for f in kb.reach(root / "src", [here / main]): shutil.copy(root / "src" / (f + ".kry"), d / "src")
    shutil.copy(here / main, d / "src/main.kry"); shutil.copy(root / "kryos.toml", d)
    r = kb.build(d, exe)
    if not (d / exe).exists(): print(r.stdout[-6000:], r.stderr[-3000:]); print("1 FAILED"); sys.exit(1)
    return d / exe
dic = (root / "res/brotli.bin").as_posix()
_n = [0]
def run(exe, jobs, limit=60):
    """jobs: lists of fields. Returns (code, {index: fields}, stderr)."""
    _n[0] += 1
    name = tmp / f"jobs{_n[0]}_{id(jobs)}.txt"
    name.write_text("\n".join("|".join(str(x) for x in j) for j in jobs), encoding="utf8", newline="\n")
    try: r = subprocess.run([str(exe), str(name), dic], capture_output=True, timeout=limit, cwd=root)
    except subprocess.TimeoutExpired: return -9, {}, "took too long"
    out = {}
    for line in r.stdout.decode("utf8", "replace").split("\n"):
        p = line.rstrip("\r").split("|")
        if len(p) > 1 and p[0].isdigit(): out[int(p[0]) - 1] = p[1:]
    return r.returncode, out, r.stderr.decode("utf8", "replace")
def parallel(exe, jobs, parts=8, limit=60):
    """Runs the jobs spread over processes; gives the answers in order (None: missing)."""
    res = [None] * len(jobs)
    def one(k):
        mine = jobs[k::parts]
        if not mine: return
        code, out, err = run(exe, mine, limit)
        if code != 0: fail("run", code, err[-400:], mine[min(len(out), len(mine) - 1)][:3])
        for i, v in out.items(): res[k + i * parts] = v
    with ThreadPoolExecutor(parts) as ex: list(ex.map(one, range(parts)))
    return res
def done():
    shutil.rmtree(tmp, ignore_errors=True)
    print("ALL GOOD" if not bad else f"{len(bad)} FAILED"); sys.exit(1 if bad else 0)
