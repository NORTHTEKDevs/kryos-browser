# Runs every script here with the engine, also cleaning all the time, and compares with node.
#   python test/js/array/check.py [run.exe]      without one it is built
import pathlib, subprocess, sys
here = pathlib.Path(__file__).resolve().parent; root = here.parents[2]
exe = pathlib.Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else root/"out/run.exe"
if len(sys.argv) < 2: subprocess.run(["sh", "test/js/build.sh", "run_main.kry", "out/run.exe"], cwd=root, check=True, capture_output=True)
def out(args): return subprocess.run(args, cwd=root, capture_output=True, timeout=120).stdout.decode("utf8", "replace").replace("\r", "").rstrip("\n").split("\n")
failed = 0
for js in sorted(here.glob("*.js")):
    if js.name == "bench.js": continue
    want = out(["node", str(js)])
    for stress in ([], ["-stress"]):
        got = out([str(exe), *stress, str(js)])
        if got and got[-1].startswith("start "): got.pop()
        # promises of fromAsync may finish in another order
        ok = sorted(got) == sorted(want); failed += not ok
        print("ok  " if ok else "FAIL", js.name, *stress)
        if not ok:
            for l in [x for x in got if x not in want][:5]: print("    got ", l[:200])
            for l in [x for x in want if x not in got][:5]: print("    want", l[:200])
print("ALL GOOD" if not failed else f"{failed} FAILED"); sys.exit(bool(failed))
