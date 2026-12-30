# Runs every script here with node and with the engine and compares what they print.
#   python test/js/text/check.py          STRESS=1 cleans memory all the time
import concurrent.futures as cf, os, pathlib, subprocess, sys
here = pathlib.Path(__file__).resolve().parent; root = here.parents[2]
exe = os.environ.get("EXE") or root/"out/run.exe"
def run(cmd):
    try:
        p = subprocess.run(cmd, capture_output=True, timeout=60, cwd=here)
    except subprocess.TimeoutExpired:
        return ["TIMEOUT"]
    lines = p.stdout.decode("utf8", "replace").replace("\r", "").strip().split("\n")
    return lines + (["exit %d" % p.returncode] if p.returncode else [])
def one(f):
    name = f.name
    want = f.with_suffix(".out")
    # newer features than this node has: the expected output is kept beside the script
    a = want.read_text(encoding="utf8").strip().split("\n") if want.exists() else run(["node", str(f)])
    b = run([str(exe), f.name] + (["-stress"] if os.environ.get("STRESS") else []))
    if b and b[-1].startswith("start "): b = b[:-1]
    if a == b: return "ok " + name, True
    i = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
    return f"FAIL {name} line {i+1}: wanted {a[i:i+1]}, got {b[i:i+1]}", False
with cf.ThreadPoolExecutor(4) as ex:
    res = list(ex.map(one, sorted(here.glob("*.js"))))
for text, _ in res: print(text)
bad = sum(not ok for _, ok in res)
print("ALL GOOD" if not bad else f"{bad} FAILED"); sys.exit(bool(bad))
