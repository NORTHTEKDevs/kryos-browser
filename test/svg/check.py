# src/svg.kry against the installed Edge (headless, its own profile folder,
# nothing on screen), plus damaged files and speed.
#   python test/svg/check.py [name ...]     --keep leaves the pictures in out/svg/pics
import base64, pathlib, re, shutil, subprocess, sys, tempfile, time
import numpy as np
from PIL import Image
here = pathlib.Path(__file__).resolve().parent; root = here.parents[1]
sys.path.insert(0, str(here)); from cases import C
exe = root/"out/svg/t.exe"
want = [a for a in sys.argv[1:] if not a.startswith("-")]
if "--no-build" not in sys.argv:
    b = subprocess.run(["sh", "test/svg/build.sh"], cwd=root, capture_output=True, text=True, errors="replace")
    if not exe.exists(): print(b.stdout[-4000:], b.stderr[-4000:]); sys.exit(1)
tmp = pathlib.Path(tempfile.mkdtemp(prefix="kryos-svg-"))
names = [n for n in C if not want or n in want]
def text(n):
    w, h, body, attrs, *_ = C[n]
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" {attrs}>{body}</svg>'
jobs = []
for n in names:
    (tmp/f"{n}.svg").write_text(text(n), encoding="utf8", newline="\n")
    jobs.append(f"{(tmp/f'{n}.svg').as_posix()} {(tmp/f'{n}.bmp').as_posix()} {C[n][0]} {C[n][1]}")
(tmp/"jobs").write_text("\n".join(jobs), newline="\n")
ours = subprocess.run([str(exe), str(tmp/"jobs")], capture_output=True, text=True, timeout=120)
# Edge: every file as its own picture, so ids and styles stay apart
CELL, COLS = 140, 8
rows = (len(names) + COLS - 1) // COLS
page = "<!doctype html><body style='margin:0;background:#fff'>"
for i, n in enumerate(names):
    uri = "data:image/svg+xml;base64," + base64.b64encode(text(n).encode()).decode()
    page += f"<img src='{uri}' style='position:absolute;left:{i%COLS*CELL}px;top:{i//COLS*CELL}px;width:{C[n][0]}px;height:{C[n][1]}px'>"
(tmp/"p.html").write_text(page)
edge = next(p for p in (r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", r"C:\Program Files\Microsoft\Edge\Application\msedge.exe") if pathlib.Path(p).exists())
shot = tmp/"shot.png"
subprocess.run([edge, "--headless", "--disable-gpu", "--no-first-run", f"--user-data-dir={tmp/'profile'}", "--force-device-scale-factor=1",
    "--hide-scrollbars", "--disable-lcd-antialiasing", "--font-render-hinting=none", f"--window-size={COLS*CELL},{max(rows*CELL, 300)}", "--virtual-time-budget=3000", f"--screenshot={shot}", (tmp/"p.html").as_uri()], capture_output=True, timeout=120)
for _ in range(300):
    if shot.exists() and shot.stat().st_size > 0: break
    time.sleep(0.1)
time.sleep(0.5)
ref = np.asarray(Image.open(shot).convert("RGB")).astype(np.int32)
bad = 0
keep = root/"out/svg/pics"
if "--keep" in sys.argv: keep.mkdir(parents=True, exist_ok=True)
for i, n in enumerate(names):
    w, h, _, _, mean, share = C[n]
    x, y = i % COLS * CELL, i // COLS * CELL
    r = ref[y:y+h, x:x+w]
    f = tmp/f"{n}.bmp"
    if not f.exists(): print("FAIL", n, "no picture"); bad += 1; continue
    a = np.asarray(Image.open(f).convert("RGB")).astype(np.int32)
    d = np.abs(a - r)
    m, s = d.mean(), (d.max(axis=2) > 32).mean()
    ok = m <= mean and s <= share
    bad += not ok
    print("ok  " if ok else "FAIL", f"{n:16} mean {m:5.2f} off {s*100:5.2f}%")
    if "--keep" in sys.argv:
        both = Image.new("RGB", (w*2+4, h), (255, 0, 255))
        both.paste(Image.fromarray(a.astype(np.uint8)), (0, 0)); both.paste(Image.fromarray(r.astype(np.uint8)), (w+4, 0))
        both.save(keep/f"{n}.png")
if ours.returncode != 0: print("FAIL harness stopped", ours.returncode, ours.stdout[-600:], ours.stderr[-600:]); bad += 1
if not want:
    # hostile files: each must end, and quickly
    H = {
        "use-loop": '<g id="a"><use href="#a"/><use href="#a"/></g><use href="#a"/>',
        "use-bomb": "".join(f'<g id="g{i}">' + f'<use href="#g{i-1}"/>' * 8 + '</g>' for i in range(1, 14)) + '<g id="g0"><rect width="50" height="50"/></g><use href="#g13"/>',
        "deep": "<g>" * 3000 + '<rect width="9" height="9"/>' + "</g>" * 3000,
        "huge": '<path d="M-1e300 -1e300L1e300 1e300L0 9Z" stroke="red" stroke-width="1e30" stroke-dasharray="1e-9"/><rect x="1e400" width="1e99" height="1e99"/><circle r="4e8" fill="red" opacity=".5"/>',
        "dashes": '<path d="M0 0' + "L1e6 1L0 2" * 200 + '" stroke="red" stroke-dasharray="0.0001" fill="none"/>',
        "filter-bomb": '<filter id="f" x="-1e9" width="2e9">' + '<feGaussianBlur stdDeviation="1e9"/><feMorphology radius="1e9"/><feTurbulence numOctaves="1000000000"/>' * 60 + '</filter>' + '<rect width="64" height="48" filter="url(#f)"/>' * 30,
        "pattern-loop": '<pattern id="p" width="1e-9" height="1e-9" patternUnits="userSpaceOnUse"><rect width="9" height="9" fill="url(#p)"/></pattern><rect width="64" height="48" fill="url(#p)"/>',
        "mask-loop": '<mask id="m"><rect width="64" height="48" fill="white" mask="url(#m)"/></mask><clipPath id="c" clip-path="url(#c)"><use href="#c"/></clipPath><rect width="64" height="48" mask="url(#m)" clip-path="url(#c)"/>',
        "marker-loop": '<marker id="m"><path d="M0 0L9 9" marker-start="url(#m)" stroke="red"/></marker><path d="' + "M0 0L5 5" * 3000 + '" marker-mid="url(#m)" marker-end="url(#m)"/>',
        "grad-loop": '<linearGradient id="a" href="#b"/><linearGradient id="b" href="#a"/><rect width="64" height="48" fill="url(#a)"/>',
        "image-self": '<image width="64" height="48" href="data:image/svg+xml;base64,AAAA"/><image width="1e9" height="1e9" href="data:image/png;base64,iVBORw0KGgo="/>',
        "text-long": '<text x="0" y="20">' + "a" * 300000 + '</text>',
    }
    jobs = []
    for n, body in H.items():
        (tmp/f"h-{n}.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="64" height="48">{body}</svg>', newline="\n")
        jobs.append((n, f"{(tmp/f'h-{n}.svg').as_posix()} {(tmp/f'h-{n}.bmp').as_posix()} 64 48"))
    for n, job in jobs:
        (tmp/"job").write_text(job)
        try:
            t = time.time(); r = subprocess.run([str(exe), str(tmp/"job")], capture_output=True, text=True, timeout=20)
            ok = r.returncode == 0 and time.time() - t < 8
            print("ok  " if ok else "FAIL", f"hostile {n:14} {time.time()-t:.2f} s", "" if ok else r.stderr[-300:]); bad += not ok
        except subprocess.TimeoutExpired: print("FAIL", "hostile", n, "did not end"); bad += 1
    # damaged copies of real files
    for n in ("logo", "icon-gear", "symbol", "textpath", "shadow-chain", "pattern", "mask"):
        (tmp/f"d.svg").write_text(text(n), encoding="utf8", newline="\n")
        try:
            r = subprocess.run([str(exe), "damage", str(tmp/"d.svg"), "300"], capture_output=True, text=True, timeout=90)
            ok = r.returncode == 0 and "damaged 300 ok" in r.stdout
            print("ok  " if ok else "FAIL", f"damaged {n}", "" if ok else (r.stdout[-200:] + r.stderr[-300:])); bad += not ok
        except subprocess.TimeoutExpired: print("FAIL", "damaged", n, "did not end"); bad += 1
    # speed: a 24 px icon, and a map of 100 KB at 800 x 600
    import random
    rnd = random.Random(3)
    m = '<svg xmlns="http://www.w3.org/2000/svg" width="800" height="600" viewBox="0 0 800 600"><g stroke="#555" stroke-width=".5">'
    while len(m) < 100000:
        x, y = rnd.uniform(0, 760), rnd.uniform(0, 560)
        d = f"M{x:.1f} {y:.1f}" + "".join(f"l{rnd.uniform(-9,9):.1f} {rnd.uniform(-9,9):.1f}" for _ in range(30)) + "z"
        m += f'<path fill="#{rnd.randrange(4096):03x}" d="{d}"/>'
    (tmp/"map.svg").write_text(m + "</g></svg>", newline="\n")
    (tmp/"icon.svg").write_text(text("icon-24"), newline="\n")
    for n, w, h, rounds, most in (("icon", 24, 24, 2000, 300), ("map", 800, 600, 20, 150000)):
        r = subprocess.run([str(exe), "bench", str(tmp/f"{n}.svg"), str(w), str(h), str(rounds)], capture_output=True, text=True, timeout=90)
        got = dict((a, int(b)) for a, b in re.findall(r"speed (\w+) (\d+) us", r.stdout))
        ok = got.get("draw", 10**9) <= most
        print("ok  " if ok else "FAIL", f"speed {n}: draw {got.get('draw')} us (at most {most}), from the file {got.get('file')} us, first time {got.get('cold')} us"); bad += not ok
shutil.rmtree(tmp, ignore_errors=True)
print("ALL GOOD" if not bad else f"{bad} FAILED", f"({len(names)} pictures)")
sys.exit(1 if bad else 0)
