# Checks: cheating page code must not build, broken pages must not crash the
# browser, and clicking and typing must work. Nothing appears on screen.
import ctypes, os, pathlib, random, re, shutil, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
root = pathlib.Path(__file__).resolve().parent.parent
import kb; kryos = kb.kryos
bad = []
def say(ok, what):
    print("ok  " if ok else "FAIL", what, flush=True)
    if not ok: bad.append(what)
tmp = pathlib.Path(tempfile.mkdtemp(prefix="kryos-browser-"))

CHEATS = {
    "nothing added (must build)": "",
    "read a file": 'let zz = file_read("C:/Users/x/.ssh/id_rsa")',
    "write a file": 'file_write("C:/x.txt", "x")',
    "read the environment": 'let zz = env_get("PATH")',
    "raw memory": "let zz = ptr_byte_at(4096, 0)",
    "open a connection": 'let zz = tcp_connect("example.com", 80)',
    "picture reads a file": 'let zz = file_read("C:/Users/x/.ssh/id_rsa")',
}
def cheat(item):
    name, line = item
    d = tmp / re.sub(r"\W+", "_", name)
    shutil.copytree(root / "src", d / "src"); shutil.copy(root / "kryos.toml", d)
    pict = name.startswith("picture")
    p = d / ("src/pict.kry" if pict else "src/html.kry"); s = p.read_text(encoding="utf8")
    mark = "let zig = jp_zig()\n" if pict else "let names = h_names()\n"
    assert s.count(mark) == 1
    p.write_text(s.replace(mark, mark + "    " + line + "\n"), encoding="utf8", newline="\n")
    r = subprocess.run([str(kryos), "build", ".", "-o", "x.exe"], cwd=d, capture_output=True, text=True, encoding="utf8", errors="replace")
    codes = sorted(set(re.findall(r"E\d{4}", r.stdout + r.stderr)))
    built = (d / "x.exe").exists()
    return name, (built and not codes) if not line else (not built and any(c.startswith("E05") for c in codes)), codes

def draw(args):
    name, data = args
    f = tmp / (name + ".html"); f.write_bytes(data)
    try:
        r = subprocess.run([str(root / "browser.exe"), "--shot", str(f), str(tmp / (name + ".bmp")), "500", "400"], cwd=root, capture_output=True, text=True, timeout=30, errors="replace")
        return name, r.returncode == 0, (r.stderr or "").strip()[:300]
    except subprocess.TimeoutExpired:
        return name, False, "took longer than 30 s"

def pages():
    rnd = random.Random(7)
    small = (root / "test/pages/small.html").read_bytes()
    wiki = (root / "test/pages/wiki.html").read_bytes()
    out = [("empty", b""), ("lt", b"<"), ("amp", b"&"), ("deep", b"<div>" * 20000 + b"x"), ("tables", b"<table><tr><td>" * 60 + b"x"),
           ("floats", b"<div style='float:left'>" * 60 + b"x"), ("spans", b"<table><tr><td colspan=999999 rowspan=99999999>x<td>y</table>"),
           ("numbers", b"<p style='font-size:99999999999999999999px;margin:-99999em;width:1e999px;padding:99999999px'>x<p style='font-size:0;line-height:0'>y"),
           ("css", b"<style>a{b:c;d{e}}}}}{{{((( @media @media{ a>b>c{color:rgb(1,2} [x={} .{} #{}</style><p style='color:var(--a);;:;:'>x"),
           ("vars", b"<style>:root{--a:var(--b) var(--b);--b:var(--a) var(--a)}p{color:var(--a)}</style><p>x"),
           ("entity", b"&#xFFFFFFFFFFFFFFFFFFFFFFFF; &#0; &#55296; &#99999999999999999999999; &zzz; x"),
           ("bytes", bytes(rnd.randrange(256) for _ in range(30000))), ("word", b"x" * 300000), ("comment", b"<!-- never ends"), ("attr", b"<a href='never ends"),
           ("imgs", b"<img src=x width=1e999 height=1e999><img src=data:><img src=data:image/png;base64,iVBORw0KGgo= style='width:99999999px;height:9999999px'><img srcset=','><img src='../../../x' width=-5>" * 50)]
    for i in range(45):
        b = bytearray(small if i % 3 else wiki[60000:120000])
        for _ in range(rnd.randrange(1, 60)):
            p = rnd.randrange(len(b)); k = rnd.randrange(3)
            if k == 0: b[p] = rnd.choice(b"<>&\"'=/;{}():\x00\xff 9")
            elif k == 1: del b[p:p + rnd.randrange(40)]
            else: b[p:p] = b[p:p + rnd.randrange(80)]
        out.append((f"mixed{i}", bytes(b)))
    return out

def window():
    # An invisible window: real messages, but nothing on screen and no focus taken.
    from PIL import Image
    u = ctypes.windll.user32; V = ctypes.c_void_p
    u.SetProcessDpiAwarenessContext(V(-4))  # else Windows rescales the clicks we post
    u.FindWindowA.restype = V; u.GetForegroundWindow.restype = V; u.PostMessageA.argtypes = [V, ctypes.c_uint, V, V]
    u.GetWindowThreadProcessId.argtypes = [V, V]
    before = u.GetForegroundWindow(); f = tmp / "w.bmp"
    p = subprocess.Popen([str(root / "browser.exe"), "test/pages/small.html", "--hidden", str(f)], cwd=root)
    try:
        time.sleep(1.5)
        h, at = None, None
        u.FindWindowExA.restype = V; u.FindWindowExA.argtypes = [V, V, ctypes.c_char_p, ctypes.c_char_p]
        while True:
            at = u.FindWindowExA(None, at, b"Static", b"Kryos Browser")
            if not at: break
            pid = ctypes.c_ulong(); u.GetWindowThreadProcessId(at, ctypes.byref(pid))
            if pid.value == p.pid: h = at
        say(bool(h), "window opens")
        if not h: return
        k = u.GetDpiForWindow(V(h)) / 96
        def pic(old=None, wait=1.0):
            end = time.time() + wait; last = None
            while time.time() < end:
                time.sleep(0.12)
                try: last = Image.open(f).convert("RGB").tobytes()
                except Exception: continue
                if old is not None and last != old: time.sleep(0.25); return Image.open(f).convert("RGB").tobytes()
            return last
        def key(c): u.PostMessageA(V(h), 258, V(c), V(0))
        def click(x, y): u.PostMessageA(V(h), 513, V(1), V(int(y * k) << 16 | int(x * k)))
        first = pic(); say(len(set(first[::997])) > 5, "shows the page")
        # find the link by its colour, below the bar
        im = Image.open(f).convert("RGB"); w, hh = im.size; px = im.load(); spot = None
        for y in range(int(60 * k), hh):
            for x in range(0, w):
                if px[x, y] == (26, 86, 196) and x > w * 0.35: spot = (x / k, y / k); break
            if spot: break
        say(bool(spot), f"a link is on the page {spot}"); click(*spot)
        wiki = pic(first, 4); say(wiki != first, "a click follows the link")
        for _ in range(5): u.PostMessageA(V(h), 522, V((-120 & 0xffff) << 16), V(0))
        low = pic(wiki, 2); say(low != wiki, "the wheel scrolls")
        u.PostMessageA(V(h), 256, V(36), V(0)); say(pic(low, 2) == wiki, "Home returns to the same picture")
        click(20, 20); say(wiki != first and pic(wiki, 4) == first, "Back returns to the first page")
        click(300, 20); bar = pic(first, 2)
        for c in b"example.com": key(c)
        typed = pic(bar, 2); say(typed != bar, "typing shows in the bar")
        key(27); say(pic(typed, 2) == first, "Esc leaves the bar unchanged")
        click(300, 20); time.sleep(0.3)
        for c in b"example.com\r": key(c)
        time.sleep(2.5); live = pic(); Image.open(f).save(root / "test/window.png"); say(live != first, "Enter opens a live site (see test/window.png)")
        say(u.GetForegroundWindow() != h, "the focus was not taken")
        u.PostMessageA(V(h), 16, V(0), V(0))
        try: say(p.wait(10) == 0, "closes cleanly")
        except subprocess.TimeoutExpired: say(False, "closes cleanly")
    finally:
        if p.poll() is None: p.kill()

def pictures():
    # own size, stretched, half see-through and written into the page, jpeg, missing
    from PIL import Image
    f = tmp / "p.bmp"
    r = subprocess.run([str(root / "browser.exe"), "--shot", "test/pages/pict.html", str(f), "500", "500"], cwd=root, capture_output=True, text=True, timeout=30)
    im = Image.open(f).convert("RGB"); near = lambda x, y, c: all(abs(a - b) < 6 for a, b in zip(im.getpixel((x, y)), c))
    red, green, white = (200, 30, 40), (20, 160, 60), (255, 255, 255)
    say(near(5, 5, red) and near(115, 75, green) and near(125, 40, white), "a picture at its own size")
    y = next(y for y in range(80, 200) if near(5, y, red) and near(200, y, green))
    say(near(100, y + 5, red) and near(235, y + 150, green), "a picture stretched to the size the page wants")
    say(any(near(20, y, (127, 127, 255)) for y in range(240, 330)), "a half see-through picture inside the page")
    say(any(near(8, y, red) and near(32, y, green) for y in range(290, 400)), "a jpeg")
    say(any(sum(im.getpixel((x, y))) < 200 for y in range(340, 480) for x in range(0, 110)), "a missing picture shows its description")

def filling():
    # in the window the page comes first and its pictures one by one
    from PIL import Image
    f = tmp / "f.bmp"
    p = subprocess.Popen([str(root / "browser.exe"), "test/pages/pict.html", "--hidden", str(f)], cwd=root)
    ok = False; end = time.time() + 8
    try:
        while not ok and time.time() < end:
            time.sleep(0.2)
            try: im = Image.open(f).convert("RGB")
            except Exception: continue
            n = sum(c for c, (a, b, d) in im.getcolors(1 << 24) if abs(a - 20) < 6 and abs(b - 160) < 6 and abs(d - 60) < 6)
            ok = n >= (60 * 80 + 120 * 160 + 20 * 40) * 0.95
        say(ok, "pictures fill in while the window is open")
    finally: p.kill()

# "still": builds and drawings. "window": clicks and keys. Nothing: both.
part = sys.argv[1] if len(sys.argv) > 1 else ""
if part != "window":
    with ThreadPoolExecutor(4) as ex:
        a = ex.map(cheat, CHEATS.items()); b = ex.map(draw, pages())
        for name, ok, codes in a: say(ok, f"cheat: {name} {codes}")
        n = 0
        for name, ok, err in b:
            n += 1
            if not ok: say(False, f"page {name}: {err}")
        print(n, "broken pages drawn")
    pictures()
if part != "still":
    filling()
    window()
shutil.rmtree(tmp, ignore_errors=True)
print("ALL GOOD" if not bad else f"{len(bad)} FAILED"); sys.exit(bool(bad))
