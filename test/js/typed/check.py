# Runs the scripts here in the engine and compares with what node printed (name.out).
#   python test/js/typed/check.py          python test/js/typed/check.py --node   writes name.out again
import concurrent.futures as cf, pathlib, subprocess, sys
here = pathlib.Path(__file__).resolve().parent; root = here.parents[2]; exe = root/"out/typed_run.exe"
scripts = sorted(here.glob("*.js"))
if "--node" in sys.argv:
    prelude = "globalThis.print=(...a)=>console.log(a.map(x=>String(x)).join(' '));globalThis.gc=()=>{};\n"
    for s in scripts:
        extra = s.with_suffix(".node")
        r = subprocess.run(["node", "--js-float16array", "-"], input=prelude + (extra.read_text(encoding="utf8") + "\n;" if extra.exists() else "") + s.read_text(encoding="utf8"), capture_output=True, text=True, encoding="utf8")
        if r.returncode: sys.exit(s.name + ": " + r.stderr[-2000:])
        s.with_suffix(".out").write_text(r.stdout, encoding="utf8", newline="\n"); print(s.name, len(r.stdout.splitlines()), "lines")
    sys.exit(0)
if "--keep" not in sys.argv:
    subprocess.run(["sh", "test/js/build.sh", "run_main.kry", "out/typed_run.exe"], cwd=root, check=True, capture_output=True)
def run(job):
    s, stress = job
    want = s.with_suffix(".out").read_text(encoding="utf8").splitlines()
    try: r = subprocess.run([str(exe)] + (["-stress"] if stress else []) + [str(s)], capture_output=True, timeout=300)
    except subprocess.TimeoutExpired: return s, stress, "timeout"
    got = r.stdout.decode("utf8", "replace").splitlines()
    end = [i for i, l in enumerate(got) if l.startswith("start ") and " live " in l]
    tail = got[end[-1] + 1:] if end else []
    if end: got = got[:end[-1]]
    if r.returncode or tail: return s, stress, f"exit {r.returncode} {tail[:1]} {r.stderr[-300:]}"
    for i in range(max(len(got), len(want))):
        a = got[i] if i < len(got) else "<nothing>"; b = want[i] if i < len(want) else "<nothing>"
        if a != b: return s, stress, f"line {i + 1}\n    got  {a[:300]}\n    node {b[:300]}"
    return s, stress, ""
failed = 0
with cf.ThreadPoolExecutor(4) as ex:
    for s, stress, why in ex.map(run, [(s, False) for s in scripts] + [(s, True) for s in scripts if s.stem in ("basic", "hostile")]):
        failed += bool(why); print("FAIL" if why else "ok", s.name + (" stress" if stress else ""), why)
print("ALL GOOD" if not failed else f"{failed} FAILED"); sys.exit(bool(failed))
