# The SVG reference tests of web-platform-tests whose test and reference are both
# .svg files: both are drawn by sv_pict and must give the same picture.
#   python test/svg/reftests.py [folder under svg ...]     --no-build  --show
# Needs out/svg/t.exe (sh test/svg/build.sh).
import collections, pathlib, re, subprocess, sys, tempfile, shutil
import numpy as np
from PIL import Image
root = pathlib.Path(__file__).resolve().parents[2]
wpt = pathlib.Path.home()/"kryos-tools/suites/wpt"
exe = root/"out/svg/t.exe"
want = [a for a in sys.argv[1:] if not a.startswith("-")] or ["."]
if "--no-build" not in sys.argv:
    subprocess.run(["sh", "test/svg/build.sh"], cwd=root, capture_output=True)
if not exe.exists(): print("no t.exe"); sys.exit(1)
tmp = pathlib.Path(tempfile.mkdtemp(prefix="kryos-svgref-"))
pairs = []
for w in want:
    for f in sorted((wpt/"svg"/w).rglob("*.svg")):
        text = f.read_text(encoding="utf8", errors="replace")
        m = re.search(r"""<(?:\w+:)?link[^>]*?rel=["'](match|mismatch)["'][^>]*?href=["']([^"'#?]+)["']""", text) or \
            re.search(r"""<(?:\w+:)?link[^>]*?href=["']([^"'#?]+)["'][^>]*?rel=["'](match|mismatch)["']""", text)
        if not m: continue
        rel, href = (m[1], m[2]) if m[1] in ("match", "mismatch") else (m[2], m[1])
        ref = (wpt/href.lstrip("/")) if href.startswith("/") else f.parent/href
        if ref.suffix == ".svg" and ref.exists(): pairs.append((f, ref.resolve(), rel))
jobs, out = [], {}
for f, ref, _ in pairs:
    for p in (f, ref):
        if p not in out:
            out[p] = tmp/f"{len(out)}.bmp"
            jobs.append((p, out[p]))
# one process per few files, so that a file that stops it loses only those
def draw(list_):
    if not list_: return
    (tmp/"jobs").write_text("\n".join(f"{p.as_posix()} {o.as_posix()} 480 360" for p, o in list_), newline="\n")
    try: subprocess.run([str(exe), str(tmp/"jobs")], capture_output=True, timeout=10 + 3 * len(list_), creationflags=0x4000)
    except subprocess.TimeoutExpired: pass
    left = [(p, o) for p, o in list_ if not o.exists()]
    if len(list_) > 1:
        for one in left: draw([one])
    elif left: print("stops or hangs:", list_[0][0].relative_to(wpt).as_posix())
for i in range(0, len(jobs), 20): draw(jobs[i:i + 20])
good = collections.Counter(); total = collections.Counter(); bad = []
for f, ref, rel in pairs:
    name = f.relative_to(wpt/"svg").as_posix(); folder = name.split("/")[0]
    total[folder] += 1
    if not (out[f].exists() and out[ref].exists()): bad.append((name, "not drawn")); continue
    a = np.asarray(Image.open(out[f]).convert("RGB"), dtype=int); b = np.asarray(Image.open(out[ref]).convert("RGB"), dtype=int)
    share = float((np.abs(a - b).max(axis=2) > 32).mean())
    same = share <= 0.0005
    if same == (rel == "match"): good[folder] += 1
    else: bad.append((name, f"{100 * share:.2f}% differ ({rel})"))
if "--show" in sys.argv:
    for n, why in bad: print(f"FAIL {n}: {why}")
for k in sorted(total): print(f"{k}: {good[k]}/{total[k]}")
print(f"{sum(good.values())}/{sum(total.values())} reference tests right = {100 * sum(good.values()) / max(1, sum(total.values())):.1f} %")
shutil.rmtree(tmp)
