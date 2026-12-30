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
# --- the other formats, moving pictures, colour profiles, turning -------------
import struct, zlib
from PIL import ImageCms, ImageDraw, ImageOps
def rgba(im):
    a = np.asarray(im.convert("RGBA")).astype(int); q = a[..., 3:]
    return np.concatenate([(a[..., :3]*q + 127)//255, q], -1)
def noisy(w, h, mode="RGB"):
    im = photo(w, h)
    if mode == "RGBA":
        al = photo(w, h).convert("L"); im.putalpha(al)
    return im
X = []   # name, bytes, job words after the output, expected array, worst, average
def case(name, data, want=None, worst=0, mean=0.0, extra=""):
    if want is None: want = rgba(Image.open(io.BytesIO(data)))
    X.append((name, data, extra, want, worst, mean))
for f in sorted((here/"webp").glob("*.webp")):
    d = f.read_bytes()
    want = rgba(Image.open(io.BytesIO(d)))
    # one vector indexes past its palette; libwebp's RGB view hides the see-through
    if f.stem == "bad_palette_index": continue
    case("vec-" + f.stem, d, want)
for size in ((1, 1), (2, 2), (17, 9), (16, 16), (33, 64), (131, 77), (320, 201)):
    for q in (3, 50, 92):
        case(f"wl-{size[0]}x{size[1]}-{q}", enc(noisy(*size), "WEBP", quality=q, method=rnd.choice((0, 4, 6))))
    case(f"wll-{size[0]}x{size[1]}", enc(noisy(*size), "WEBP", lossless=True, quality=rnd.choice((0, 60, 100))))
    case(f"wa-{size[0]}x{size[1]}", enc(noisy(*size, "RGBA"), "WEBP", quality=70, alpha_quality=rnd.choice((50, 100))))
    case(f"wlla-{size[0]}x{size[1]}", enc(noisy(*size, "RGBA"), "WEBP", lossless=True))
for n in (2, 4, 16, 200):
    case(f"wll-pal{n}", enc(noisy(97, 61).quantize(n).convert("RGB"), "WEBP", lossless=True, method=6))
# bitmaps
for m in ("1", "L", "P", "RGB"): case("bmp-" + m, enc(P.convert(m), "BMP"))
def bmp(w, h, bits, rows, pal=b"", comp=0, masks=b"", down=False):
    head = struct.pack("<IiiHHIIiiII", 40, w, -h if down else h, 1, bits, comp, len(rows), 0, 0, len(pal)//4, 0)
    off = 14 + 40 + len(masks) + len(pal)
    return b"BM" + struct.pack("<IHHI", off + len(rows), 0, 0, off) + head + masks + pal + rows
def padded(line): return line + b"\0" * (-len(line) % 4)
pal16 = bytes(v for i in range(16) for v in (i*17, 255 - i*13, i*7, 0))
ix = [[(x + y*3) % 16 if (x//5) % 2 else 3 for x in range(37)] for y in range(21)]
def rgbof(rows): return rgba(Image.fromarray(np.array([[(pal16[4*i+2], pal16[4*i+1], pal16[4*i]) for i in r] for r in rows], "uint8")))
four = b"".join(padded(bytes((r[x] << 4) | (r[x+1] if x+1 < len(r) else 0) for x in range(0, len(r), 2))) for r in ix[::-1])
case("bmp-4", bmp(37, 21, 4, four, pal16), rgbof(ix))
case("bmp-8-down", bmp(37, 21, 8, b"".join(padded(bytes(r)) for r in ix), pal16, down=True), rgbof(ix))
def rle(rows, half):
    out = bytearray()
    for r in rows[::-1]:
        x = 0
        while x < len(r):
            n = 1
            while x + n < len(r) and r[x+n] == r[x] and n < 200: n += 1
            if n >= 3 or len(r) - x < 3: out += bytes((n, r[x] * 17 if half else r[x])); x += n; continue
            n = min(len(r) - x, 7)
            part = r[x:x+n]
            body = bytes((part[i] << 4) | (part[i+1] if i+1 < n else 0) for i in range(0, n, 2)) if half else bytes(part)
            out += bytes((0, n)) + body + b"\0" * (len(body) & 1); x += n
        out += b"\0\0"
    return bytes(out + b"\0\1")
case("bmp-rle8", bmp(37, 21, 8, rle(ix, False), pal16, comp=1), rgbof(ix))
case("bmp-rle4", bmp(37, 21, 4, rle(ix, True), pal16, comp=2), rgbof(ix))
big = np.asarray(P).astype(int)
def pack16(a, r, g, b): return b"".join(padded(struct.pack(f"<{a.shape[1]}H", *[((int(p[0]) >> (8-r)) << (g+b)) | ((int(p[1]) >> (8-g)) << b) | (int(p[2]) >> (8-b)) for p in row])) for row in a[::-1])
for name, bits, masks in (("555", (5, 5, 5), b""), ("565", (5, 6, 5), struct.pack("<III", 0xF800, 0x7E0, 0x1F))):
    d = bmp(131, 77, 16, pack16(big, *bits), comp=3 if masks else 0, masks=masks)
    case("bmp-" + name, d, worst=1, mean=.6)
d32 = b"".join(padded(bytes(v for p in row for v in (p[2], p[1], p[0], 0))) for row in big[::-1])
case("bmp-32", bmp(131, 77, 32, d32), rgba(P))
# icons
A = noisy(64, 64, "RGBA")
def icon_of(sizes, **k): return enc(A, "ICO", sizes=sizes, **k)
def largest(d):
    im = Image.open(io.BytesIO(d)); return rgba(im)
for fmt in ("png", "bmp"):
    d = icon_of([(16, 16), (32, 32), (48, 48)], bitmap_format=fmt)
    case("ico-" + fmt, d, largest(d))
    im = Image.open(io.BytesIO(d)); im.size = (16, 16); im.load()
    case("ico-small-" + fmt, d, rgba(im), extra="icon 16")
    case("cur-" + fmt, d[:2] + b"\2\0" + d[4:], largest(d))
for m in ("P", "RGB", "L", "1"):
    d = enc(P.resize((32, 32)).convert(m), "ICO", sizes=[(32, 32)], bitmap_format="bmp")
    case("ico-" + m, d, largest(d))
# 8 bit icon with a mask that cuts a square out
androws = b"".join(padded(bytes([0xF0 if y < 8 else 0] + [0]*3)) for y in range(16))
dib = struct.pack("<IiiHHIIiiII", 40, 16, 32, 1, 8, 0, 0, 0, 0, 16, 0) + pal16 + b"".join(bytes(r[:16]) for r in ix[:16]) + androws
ico = struct.pack("<HHHBBBBHHII", 0, 1, 1, 16, 16, 16, 0, 1, 8, len(dib), 22) + dib
case("ico-mask", ico, rgba(Image.open(io.BytesIO(ico))))
# colour profiles: built here, converted by LittleCMS for comparison
def s15(v): return struct.pack(">i", int(round(v * 65536)))
def profile(cols, curve):
    tags = [(b"desc", b"desc" + b"\0"*4 + struct.pack(">I", 2) + b"x\0" + b"\0"*78), (b"wtpt", b"XYZ \0\0\0\0" + s15(.9642) + s15(1) + s15(.8249))]
    for n, c in zip((b"rXYZ", b"gXYZ", b"bXYZ"), cols): tags.append((n, b"XYZ \0\0\0\0" + b"".join(map(s15, c))))
    for n in (b"rTRC", b"gTRC", b"bTRC"): tags.append((n, curve))
    off = 132 + 12*len(tags); table = struct.pack(">I", len(tags)); body = b""
    for n, d in tags:
        table += n + struct.pack(">II", off + len(body), len(d)); body += d + b"\0" * (-len(d) % 4)
    total = off + len(body)
    head = struct.pack(">I4sI4s4s4s", total, b"none", 0x02400000, b"mntr", b"RGB ", b"XYZ ") + b"\0"*12 + b"acsp" + b"\0"*28 + s15(.9642) + s15(1) + s15(.8249)
    return head + b"\0" * (128 - len(head)) + table + body
P3 = profile([(.5151, .2412, -.0011), (.2920, .6922, .0419), (.1571, .0666, .7841)], b"para\0\0\0\0\0\3\0\0" + b"".join(map(s15, (2.4, 1/1.055, .055/1.055, 1/12.92, .04045))))
ADOBE = profile([(.6097, .3111, .0195), (.2053, .6257, .0609), (.1492, .0632, .7446)], b"curv\0\0\0\0" + struct.pack(">IH", 1, 563))
ramp = photo(131, 77)
for name, prof in (("p3", P3), ("adobe", ADOBE)):
    want = ImageCms.profileToProfile(ramp, ImageCms.ImageCmsProfile(io.BytesIO(prof)), ImageCms.createProfile("sRGB"), renderingIntent=1, outputMode="RGB")
    assert np.abs(rgba(want) - rgba(ramp)).max() > 8
    for fmt, worst in (("PNG", 3), ("WEBP", 3)):
        case(f"icc-{name}-{fmt}", enc(ramp, fmt, icc_profile=prof, lossless=True), rgba(want), worst, .8)
    j = enc(ramp, "JPEG", quality=95, subsampling=0, icc_profile=prof)
    base = Image.open(io.BytesIO(j)); base.load()
    case(f"icc-{name}-jpg", j, rgba(ImageCms.profileToProfile(base, ImageCms.ImageCmsProfile(io.BytesIO(prof)), ImageCms.createProfile("sRGB"), renderingIntent=1, outputMode="RGB")), 5, 1.0)
srgb = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
case("icc-srgb", enc(ramp, "PNG", icc_profile=srgb), rgba(ramp))
# the camera was held sideways
for o in range(1, 9):
    ex = Image.Exif(); ex[274] = o
    j = enc(photo(40, 24), "JPEG", quality=92, subsampling=0, exif=ex.tobytes())
    case(f"exif-{o}", j, rgba(ImageOps.exif_transpose(Image.open(io.BytesIO(j)))), 2, .3, extra="turn")
# printing colours with the Adobe mark saying YCCK
for sub in (0, 2):
    j = bytearray(enc(P.convert("CMYK"), "JPEG", subsampling=sub, quality=92))
    k = j.find(b"Adobe"); j[k + 11] = 2
    case(f"jpg-ycck-{sub}", bytes(j), worst=8, mean=1.5)
# large progressive with restarts and odd sampling
case("jpg-big-prog", enc(photo(523, 391), "JPEG", quality=80, progressive=True, subsampling=2, restart_marker_blocks=7), worst=4, mean=.7)
# moving pictures
def frames(n, w, h, mode="RGBA"):
    out = []
    for i in range(n):
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rectangle([i*7 % w, i*5 % h, i*7 % w + 20, i*5 % h + 14], fill=(250 - i*30, 40 + i*25, 90, 255))
        d.ellipse([10, 4, 30 + i*3, 30], fill=(20, 60 + i*20, 220, 255 if mode != "half" else 120))
        out.append(im)
    return out
M = []  # name, bytes, loops, delays, worst
def movie(name, data, loops, delays, worst=0): M.append((name, data, loops, delays, worst))
F = frames(6, 60, 40)
for disp in (1, 2, 3):
    movie(f"gif-d{disp}", enc(F[0], "GIF", save_all=True, append_images=F[1:], disposal=disp, duration=[0, 10, 20, 250, 100, 40], loop=0, optimize=False), 0, [100, 100, 20, 250, 100, 40])
movie("gif-once", enc(F[0], "GIF", save_all=True, append_images=F[1:], disposal=2, duration=50), 1, [50]*6)
movie("gif-3", enc(F[0], "GIF", save_all=True, append_images=F[1:], disposal=2, duration=50, loop=3), 4, [50]*6)
H = frames(5, 60, 40, "half")
for disp in (0, 1, 2):
    for blend in (0, 1):
        movie(f"apng-{disp}{blend}", enc(H[0], "PNG", save_all=True, append_images=H[1:], disposal=disp, blend=blend, duration=70, loop=2), 2, [70]*5, 1 if blend else 0)
movie("webp-anim", enc(F[0], "WEBP", save_all=True, append_images=F[1:], duration=[40, 50, 60, 5, 90, 100], loop=7, lossless=True), 7, [40, 50, 60, 100, 90, 100])
movie("webp-anim-half", enc(H[0], "WEBP", save_all=True, append_images=H[1:], duration=33, loop=0, lossless=True, minimize_size=True), 0, [33]*5, 2)
movie("webp-anim-lossy", enc(F[0], "WEBP", save_all=True, append_images=F[1:], duration=33, loop=1, quality=80, allow_mixed=True), 1, [33]*6, 2)
def apng_frames(d):
    i, head, ctl, out = 8, None, [], []
    def chunk(t, b): return struct.pack(">I", len(b)) + t + b + struct.pack(">I", zlib.crc32(t + b))
    while i < len(d):
        n = struct.unpack(">I", d[i:i+4])[0]; t = d[i+4:i+8]; b = d[i+8:i+8+n]; i += 12 + n
        if t == b"IHDR": head = b
        elif t == b"fcTL": ctl.append((struct.unpack(">IIIIIHHBB", b), []))
        elif t == b"IDAT" and ctl: ctl[-1][1].append(b)
        elif t == b"fdAT": ctl[-1][1].append(b[4:])
    W_, H_ = struct.unpack(">II", head[:8]); canvas = np.zeros((H_, W_, 4), int)
    for (seq, w, h, x, y, num, den, disp, blend), data in ctl:
        png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">II", w, h) + head[8:]) + chunk(b"IDAT", b"".join(data)) + chunk(b"IEND", b"")
        f = rgba(Image.open(io.BytesIO(png))); before = canvas[y:y+h, x:x+w].copy()
        canvas[y:y+h, x:x+w] = f if blend == 0 else f + (before * (255 - f[..., 3:]) + 127) // 255
        out.append(canvas.copy())
        if disp == 1 or (disp == 2 and len(out) == 1): canvas[y:y+h, x:x+w] = 0
        elif disp == 2: canvas[y:y+h, x:x+w] = before
    return out
for name, d, extra, want, worst, mean in X: (tmp/(name + ".in")).write_bytes(d)
for name, d, *_ in M: (tmp/(name + ".in")).write_bytes(d)
def xrun(part):
    ls = [f"{path(n + '.in')} {path(n + '.bmp')} {e}".strip() for n, d, e, *_ in X[part::4]]
    ls += [f"{path(n + '.in')} {path(n)} anim" for n, *_ in M[part::4]]
    return run(f"x{part}", ls)
# damaged files of the new formats: several hundred of each kind
def damage(d):
    d = bytearray(d); k = rnd.randrange(4)
    if k == 0: return bytes(d[:rnd.randrange(len(d))])
    if k == 3:  # a huge or odd number somewhere
        i = rnd.randrange(max(1, len(d) - 4)); d[i:i+4] = rnd.choice((b"\xff\xff\xff\xff", b"\0\0\0\0", b"\x7f\xff\xff\xff", b"\0\0\0\x80"))
    else:
        for _ in range(rnd.randrange(1, 12)): d[rnd.randrange(min(len(d) - 1, 2 if k == 1 else 8), min(len(d), 200) if k == 2 else len(d))] = rnd.randrange(256)
    return bytes(d)
kinds = {}
for name, d, *_ in [(n, d) for n, d, *r in X] + [(n, d) for n, d, *r in M]:
    if len(d) < 30000: kinds.setdefault(name.split("-")[0], []).append(d)
dam = []
for k, ds in sorted(kinds.items()):
    n = {"vec": 300, "wl": 300, "wll": 300, "wa": 200, "wlla": 100, "webp": 300, "apng": 300, "gif": 300, "bmp": 300, "ico": 300, "cur": 100, "icc": 200, "exif": 200, "jpg": 100}.get(k, 50)
    for i in range(n): dam.append((k, damage(rnd.choice(ds))))
def xhurt(part):
    ls = []
    for i in range(part, len(dam), 8):
        (tmp/f"d{i}.in").write_bytes(dam[i][1])
        mode = "anim" if i % 3 == 0 else ("turn" if i % 3 == 1 else "")
        ls.append(f"{path(f'd{i}.in')} - {mode}".strip())
    return run(f"d{part}", ls)
with ThreadPoolExecutor(8) as ex:
    XR = list(ex.map(xrun, range(4))); DR = list(ex.map(xhurt, range(8)))
for part, (c, o, e) in enumerate(XR):
    if c: bad.append("formats"); print("FAIL formats stopped", o.strip().splitlines()[-1:], e.strip()[-600:])
for part, (c, o, e) in enumerate(DR):
    if c: bad.append("damaged"); print("FAIL damaged stopped after", o.strip().splitlines()[-1:], e.strip()[-600:])
for name, d, extra, want, worst, mean in X:
    compare(name, want, worst, mean)
said = {l.split()[0]: l for l in []}
for part, (c, o, e) in enumerate(XR):
    lines = [l for l in o.splitlines() if l.startswith("anim ")]
    for (name, d, loops, delays, worst), line in zip(M[part::4], lines):
        im = Image.open(io.BytesIO(d))
        w = line.split()
        got = [int(v) for v in w[3:5]] + [int(v) for v in w[5:-1]]
        if got != [im.n_frames, loops] + delays[:im.n_frames] or w[-1] != "same=true":
            bad.append(name); print("FAIL", name, line, "want", im.n_frames, loops, delays)
        if name.startswith("apng"):
            # Pillow mixes see-through over see-through wrongly, so apply the APNG rules here
            for i, a in enumerate(apng_frames(d)): compare(f"{name}.{i}", a, 1, .2)
        else:
            for i in range(im.n_frames):
                im.seek(i); compare(f"{name}.{i}", rgba(im), worst, worst and .2)
    if len(lines) != len(M[part::4]): bad.append("anim lines"); print("FAIL anim lines missing")
slowest = [(int(x.split()[-2]), x.split("/")[-1]) for r in DR for x in r[1].splitlines() if not x.startswith("anim")]
print(len(X), "more pictures,", len(M), "moving,", len(dam), "damaged; slowest damaged ms", max(slowest, default=0)[0])
# speed on one core, nothing else running
big = photo(2400, 1700); mega = photo(1200, 850)
for n, d in (("sj.jpg", enc(big, "JPEG", quality=85)), ("sp.jpg", enc(big, "JPEG", quality=85, progressive=True)), ("sn.png", enc(big, "PNG")), ("sw.webp", enc(mega, "WEBP", quality=80)), ("sl.webp", enc(mega, "WEBP", lossless=True))):
    (tmp/n).write_bytes(d)
c, o, e = run("speed", [f"{path(n)} -" for n in ("sj.jpg", "sp.jpg", "sn.png", "sw.webp", "sl.webp")] + [f"{path('sj.jpg')} - 800 566"])
for l in o.splitlines():
    w = l.split(); print("speed", w[0].split("/")[-1], f"{w[1]}x{w[2]}", w[-2], "ms", "" if w[-1] == "0" else f"+ resize {w[-1]} ms")
slow = [(int(x.split()[-2]), x.split("/")[-1]) for r in B for x in r[1].splitlines()]
print(len(J), "pictures,", len(sizes), "resized,", len(slow), "broken; slowest broken", max(slow, default=0)); print("3.8 million pixels, ms to read and to shrink:", [x.split("/")[-1] for x in C[0][1].splitlines()[-3:]])
shutil.rmtree(tmp, ignore_errors=True)
print("ALL GOOD" if not bad else f"{len(bad)} FAILED"); sys.exit(bool(bad))
