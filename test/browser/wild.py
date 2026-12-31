"""wild.py [--exe FILE]: pages nobody wrote. 1. Small pages of random boxes: every element where Edge has it, at least 95 of 100
pages. 2. Large ones that change 40 times: after every change the layout that kept old boxes must be the one made from nothing.
A number that fails always gives the same page: tools/shuffle.py shows it."""
import concurrent.futures as cf, os, pathlib, re, subprocess, sys, tempfile
here = pathlib.Path(__file__).resolve().parent; root = here.parents[1]; sys.path.insert(0, str(here))
import server
a = sys.argv[1:]; exe = root / "out/browser/Kryos Browser.exe"
if "--exe" in a: exe = pathlib.Path(a[a.index("--exe") + 1]).resolve()
port = server.start().server_address[1]; bad = 0
r = subprocess.run([sys.executable, "-X", "utf8", str(root / "tools/shuffle.py"), "1", "100", "0,1", "--port", str(port), "--exe", str(exe)], capture_output=True, text=True, encoding="utf8", errors="replace")
print(r.stdout[-3000:].strip() + r.stderr[-500:])
m = re.search(r"^(\d+) of 100 differ", r.stdout, re.M); differ = int(m[1]) if m else 0 if "ALL GOOD" in r.stdout else 100
print(f"{'ok    ' if differ <= 5 else 'FAILED'} {100 - differ} of 100 random pages as in Edge"); bad += differ > 5
with tempfile.TemporaryDirectory() as d:
    def one(n):
        f = pathlib.Path(d) / f"{n}.list"; f.write_text(f"window 900 700\ngo http://localhost:{port}/shuffle.html?{n},40\nseek 60000 !!window.done\nwait 100\n", encoding="utf8")
        o = subprocess.run([str(exe), "--home", str(root / "out/browser"), "--folder", "none", "--test", str(f), "--log", "1000000"], capture_output=True, timeout=120, creationflags=0x08000000).stdout.decode("utf8", "replace")
        # "layout WRONG", "proof WRONG" (the picture put together from parts), "styles WRONG"
        return n, o.count("layout good"), re.findall(r"\w+ WRONG.*", o), len(re.findall("panic|page ended|Uncaught|never", o))
    with cf.ThreadPoolExecutor(2) as p:
        for n, good, wrong, stopped in p.map(one, range(1, 41)):
            if wrong or stopped or good < 10: bad += 1; print(f"FAILED page {n}: {good} layouts right, stopped {stopped}, {len(wrong)} times wrong: {wrong[0][:160] if wrong else ''}")
print("ALL GOOD" if not bad else f"{bad} FAILED"); sys.exit(bool(bad))
