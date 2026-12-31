# The painter against Edge: our pictures of the pages in pages/ and Edge's
# screenshots of the same pages (headless, own profile, nothing on screen).
#   python test/paint/check.py [-v] [name ...]     NOBUILD=1: use the built exe
import base64, io, os, pathlib, subprocess, sys, time
from PIL import Image, ImageChops
here = pathlib.Path(__file__).resolve().parent; root = here.parent.parent
sys.path.insert(0, str(root / "test" / "css"))
import edge
out = root / "out" / "paint"; exe = out / "paint.exe"
W, H = 800, 600

def build():
    r = subprocess.run(["sh", str(here / "build.sh")], capture_output=True, text=True, errors="replace")
    if not exe.exists(): print((r.stdout + r.stderr)[-3000:]); print("1 FAILED: build"); sys.exit(1)

def ours(jobs, extra=""):
    log = ""
    for page, o, w, h, sc in jobs:
        address = "http://paint.test/" + page.name
        try:
            r = subprocess.run([str(exe), address, f"{str(o).replace(chr(92), chr(47))}|{w}|{h}|{sc}|0{extra}", str(page.parent)], cwd=str(root), capture_output=True, text=True, errors="replace", timeout=60, creationflags=0x4000)
            log += f"{page.stem}: {r.stdout.strip()}\n" + (r.stderr[-600:] if r.returncode else "")
        except subprocess.TimeoutExpired:
            log += f"{page.stem}: timeout\n"
    return log

def theirs(e, page, w, h, scale):
    e.call("Emulation.setDeviceMetricsOverride", width=w, height=h, deviceScaleFactor=scale, mobile=False)
    e.call("Page.navigate", url=page.as_uri())
    for i in range(300):
        if e.eval("location.href.endsWith(%r) && document.readyState" % page.name) == "complete": break
        time.sleep(0.01)
    e.eval("new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r(1))))")
    d = e.call("Page.captureScreenshot", format="png")["data"]
    return Image.open(io.BytesIO(base64.b64decode(d))).convert("RGB")

def compare(a, b):
    """share of 6x6 blocks whose average colour differs, share of pixels far off"""
    if a.size != b.size: a = a.crop((0, 0) + b.size)
    def worst(d):
        r, g, bb = d.split()
        return ImageChops.lighter(ImageChops.lighter(r, g), bb)
    small = (a.width // 6, a.height // 6)
    blocks = worst(ImageChops.difference(a.resize(small, Image.BOX), b.resize(small, Image.BOX))).histogram()
    pixels = worst(ImageChops.difference(a, b)).histogram()
    return sum(blocks[20:]) / (small[0] * small[1]), sum(pixels[48:]) / (a.width * a.height)

LIMIT = {"controls": 0.012, "dark": 0.012, "owncontrols": 0.012, "dots": 0.01, "bleed": 0.004, "tables": 0.02, "article": 0.03, "text": 0.04, "order": 0.02, "boxes": 0.02, "grad": 0.02}

def main():
    names = [a for a in sys.argv[1:] if a != "-v"]
    pages = sorted((here / "pages").glob("*.html"))
    if names: pages = [p for p in pages if p.stem in names]
    out.mkdir(parents=True, exist_ok=True)
    if not os.environ.get("NOBUILD"): build()
    jobs = [(p, out / f"{p.stem}.bmp", W, H, 100) for p in pages]
    for p, o, *_ in jobs:
        if o.exists(): o.unlink()
    log = ours(jobs, "|speed" if os.environ.get("SPEED") else "")
    if "-v" in sys.argv: print(log)
    fails = 0
    e = edge.Edge(W, H)
    bars = None
    try:
        for p, o, w, h, s in jobs:
            if not o.exists(): print(f"FAIL {p.stem}: no picture"); fails += 1; continue
            if p.stem == "scrollbars": bars = bars or edge.Edge(W, H, bars=True)
            a = Image.open(o).convert("RGB"); b = theirs(bars if p.stem == "scrollbars" else e, p, w, h, s / 100)
            blocks, pixels = compare(a, b)
            b.save(out / f"{p.stem}.edge.png"); a.save(out / f"{p.stem}.ours.png")
            both = Image.new("RGB", (a.width * 2 + 8, a.height), (255, 0, 255)); both.paste(a, (0, 0)); both.paste(b, (a.width + 8, 0)); both.save(out / f"{p.stem}.both.png")
            ok = blocks <= LIMIT.get(p.stem, 0.02)
            fails += not ok
            print(f"{'ok  ' if ok else 'FAIL'} {p.stem}: blocks off {100 * blocks:.2f} %, pixels off {100 * pixels:.2f} %")
    finally:
        e.close()
        if bars: bars.close()
    print("ALL GOOD" if not fails else f"{fails} FAILED")
    return 1 if fails else 0
sys.exit(main())
