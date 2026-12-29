# Pictures: every kind of PNG, JPEG and GIF against Pillow (used only here),
# and damaged files, which must neither crash nor hang.
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1])); import kb
import io, os, pathlib, random, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image, ImageFilter
root = pathlib.Path(__file__).resolve().parents[2]; here = pathlib.Path(__file__).resolve().parent
tmp = pathlib.Path(tempfile.mkdtemp(prefix="kryos-pict-"))
shutil.copytree(root/"src", tmp/"src"); shutil.copy(here/"main.kry", tmp/"src/main.kry"); shutil.copy(root/"kryos.toml", tmp)
b = kb.build(tmp)
if not (tmp/"t.exe").exists(): print(b.stdout[-4000:], b.stderr[-4000:]); sys.exit(1)
bad = []; rnd = random.Random(5); nr = np.random.default_rng(5)
def photo(w, h):
    y, x = np.mgrid[0:h, 0:w]
    a = np.stack([128 + 100*np.sin(x/9 + y/17), 128 + 90*np.cos(y/7), (x*3 + y*2) % 256], -1) + nr.normal(0, 6, (h, w, 3))
    return Image.fromarray(a.clip(0, 255).astype("uint8")).filter(ImageFilter.GaussianBlur(0.8))
J = []  # name, bytes, allowed worst difference, allowed average difference
def add(name, data, worst=0, mean=0.0): J.append((name, data, worst, mean))
def enc(im, fmt, **k): o = io.BytesIO(); im.save(o, fmt, **k); return o.getvalue()
for f in sorted((here/"pngsuite").glob("*.png")):
    if f.name[0] != "x": add("suite-" + f.stem, f.read_bytes())
P = photo(131, 77)
for m in ("1", "L", "P", "RGB"): add("png-" + m, enc(P.convert(m), "PNG"))
al = Image.fromarray(nr.integers(0, 256, (77, 131), "uint8")); Q = P.copy(); Q.putalpha(al)
add("png-RGBA", enc(Q, "PNG"), 1, .6); add("png-LA", enc(Q.convert("LA"), "PNG"), 1, .6)
for lv in (0, 1, 9): add(f"png-level{lv}", enc(photo(300, 200), "PNG", compress_level=lv))
for size in ((131, 77), (16, 16), (1, 1), (8, 200), (17, 9)):
    for sub in (0, 1, 2):
        for prog in (False, True):
            add(f"jpg-{size[0]}x{size[1]}-{sub}-{prog}", enc(photo(*size), "JPEG", quality=rnd.choice((35, 75, 92, 100)), subsampling=sub, progressive=prog), 4, .7)
for prog in (False, True):
    add(f"jpg-grey-{prog}", enc(P.convert("L"), "JPEG", progressive=prog), 1, .1)
    add(f"jpg-cmyk-{prog}", enc(P.convert("CMYK"), "JPEG", progressive=prog), 6, 1.2)
    add(f"jpg-restart-{prog}", enc(P, "JPEG", restart_marker_blocks=3, progressive=prog, subsampling=2), 4, .7)
    add(f"jpg-rgb-{prog}", enc(P, "JPEG", keep_rgb=True, progressive=prog), 2, .2)
for lace in (0, 1): add(f"gif-{lace}", enc(photo(131, 77).convert("P", palette=Image.ADAPTIVE), "GIF", interlace=lace))
add("gif-big", enc(photo(700, 500).convert("P", palette=Image.ADAPTIVE), "GIF")); add("gif-two", enc(P.convert("1"), "GIF"))
g = P.convert("P", palette=Image.ADAPTIVE); add("gif-hole", enc(g, "GIF", transparency=7))
sizes = [("down", photo(400, 300), 131, 90), ("up", photo(60, 40), 200, 130), ("wide", photo(200, 200), 300, 50), ("dot", photo(90, 90), 1, 1)]
broken = []
src = [j for j in J if len(j[1]) < 60000]
for i in range(240):
    d = bytearray(rnd.choice(src)[1]); k = rnd.randrange(3)
    if k == 0: d = d[:rnd.randrange(len(d))]
    else:
        for _ in range(rnd.randrange(1, 12)): d[rnd.randrange(2 if k == 1 else min(20, len(d) - 1), len(d))] = rnd.randrange(256)
    broken.append(bytes(d))
def run(name, lines):
    (tmp/name).write_text("\n".join(lines), newline="\n")
    try: r = subprocess.run([str(tmp/"t.exe"), str(tmp/name)], cwd=root, capture_output=True, text=True, timeout=60, errors="replace")
    except subprocess.TimeoutExpired as e: return -1, (e.stdout or b"").decode(errors="replace"), "took too long"
    return r.returncode, r.stdout, r.stderr
def path(n): return (tmp/n).as_posix()
def load(f):
    d = open(f, "rb").read(); w, h = np.frombuffer(d, "<i4", 2, 18)
    a = np.frombuffer(d, "u1", offset=54, count=abs(h)*w*4).reshape(abs(h), w, 4)
    return (a[::-1] if h > 0 else a)[..., [2, 1, 0, 3]].astype(int)
def pre(im):
    if im.mode.startswith("I"): im = Image.fromarray((np.asarray(im).astype(int) >> 8).astype("uint8"))
    a = np.asarray(im.convert("RGBA")).astype(int); q = a[..., 3:]
    return np.concatenate([(a[..., :3]*q + 127)//255, q], -1)
def grey_hole(d):
    # Pillow loses the see-through shade of grey PNGs below 8 bits and at 16, so
    # apply the rule of the PNG standard ourselves: alpha 0 where value == tRNS.
    bits = d[24]; i = d.find(b"tRNS"); hole = int.from_bytes(d[i+4:i+6], "big")
    im = Image.open(io.BytesIO(d)); im.load(); v = np.asarray(im).astype(int)
    if bits == 16: show, same = v >> 8, v == hole
    else: top = (1 << bits) - 1; show, same = v, v == hole * 255 // top
    assert same.any() and not same.all()
    q = np.where(same, 0, 255); show = np.where(same, 0, show)
    return np.stack([show, show, show, q], -1)
def compare(name, want, worst, mean):
    try: got = load(tmp/(name + ".bmp"))
    except Exception as e: bad.append(name); print("FAIL", name, "no picture", e); return
    d = abs(got - want) if got.shape == want.shape else np.array([999])
    if d.max() > worst or d.mean() > mean + 1e-9: bad.append(name); print("FAIL", name, "worst", d.max(), "average", round(float(d.mean()), 3))
def good(part):
    for n, d, *_ in J[part::4]: (tmp/(n + ".in")).write_bytes(d)
    return run(f"g{part}", [f"{path(n + '.in')} {path(n + '.bmp')}" for n, *_ in J[part::4]])
def hurt(part):
    ls = []
    for i in range(part, len(broken), 4): (tmp/f"b{i}.in").write_bytes(broken[i]); ls.append(f"{path(f'b{i}.in')} -")
    return run(f"h{part}", ls)
def resize(_):
    for n, im, w, h in sizes: im.save(tmp/f"s{n}.in", "PNG")
    big = photo(2400, 1600); big.save(tmp/"big.jpg", quality=85); big.save(tmp/"bigp.jpg", quality=85, progressive=True); big.save(tmp/"big.png")
    return run("s", [f"{path(f's{n}.in')} {path(f's{n}.bmp')} {w} {h}" for n, im, w, h in sizes] + [f"{path(n)} - 800 533" for n in ("big.jpg", "bigp.jpg", "big.png")])
with ThreadPoolExecutor(4) as ex:
    A, B, C = ex.map(good, range(4)), ex.map(hurt, range(4)), ex.map(resize, [0]); A, B, C = list(A), list(B), list(C)
for what, rs in (("good", A), ("broken", B), ("resize", C)):
    for c, o, e in rs:
        if c: bad.append(what); print("FAIL", what, "stopped after", o.strip().splitlines()[-1:], e.strip()[-300:])
for n, d, worst, mean in J: compare(n, grey_hole(d) if n in ("suite-tbbn0g04", "suite-tbwn0g16") else pre(Image.open(io.BytesIO(d))), worst, mean)
for n, im, w, h in sizes: compare("s" + n, pre(im.resize((w, h), Image.BILINEAR)), 2, .5)
slow = [(int(x.split()[-2]), x.split("/")[-1]) for r in B for x in r[1].splitlines()]
print(len(J), "pictures,", len(sizes), "resized,", len(slow), "broken; slowest broken", max(slow, default=0)); print("3.8 million pixels, ms to read and to shrink:", [x.split("/")[-1] for x in C[0][1].splitlines()[-3:]])
shutil.rmtree(tmp, ignore_errors=True)
print("ALL GOOD" if not bad else f"{len(bad)} FAILED"); sys.exit(bool(bad))
