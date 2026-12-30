# All font checks: brotli, font reading and drawing, shaping.
import pathlib, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
sys.stdout.reconfigure(encoding="utf8", errors="replace")
here = pathlib.Path(__file__).resolve().parent
def one(n): return subprocess.run([sys.executable, str(here / n)], capture_output=True, text=True, encoding="utf8", errors="replace")
with ThreadPoolExecutor(3) as ex: res = list(ex.map(one, ["check_brot.py", "check_font.py", "check_shape.py"]))
failed = 0
for r in res:
    lines = [l for l in r.stdout.splitlines() if l != "ALL GOOD" and not l.endswith(" FAILED")]
    print("\n".join(lines))
    n = sum(l.startswith("FAIL") for l in lines)
    if r.returncode and not n: n = 1; print("FAIL", r.stderr[-800:])
    failed += n
print("ALL GOOD" if not failed else f"{failed} FAILED"); sys.exit(1 if failed else 0)
