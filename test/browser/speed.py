"""speed.py [--exe FILE]: the times 1.0 promises (spec/1.0.md, P4), on this computer, best of three:
start until a page is there < 1.5 s, a long article < 2.5 s after its bytes, scrolling it >= 50 pictures a second."""
import os, pathlib, re, shutil, subprocess, sys, tempfile, time
here = pathlib.Path(__file__).resolve().parent; root = here.parents[1]
sys.path.insert(0, str(here)); sys.dont_write_bytecode = True
import server
args = sys.argv[1:]; exe = pathlib.Path(args[args.index("--exe") + 1] if "--exe" in args else root / "out/browser/Kryos Browser.exe").resolve()
srv = server.start(); port = srv.server_address[1]; bad = 0
for n, t in {"wiki.html": "text/html; charset=utf-8", "wiki.css": "text/css", "two.jpg": "image/jpeg", "two.png": "image/png"}.items(): srv.mem[n] = ((root / "test/pages" / n).read_bytes(), t, ())
srv.mem["start.html"] = (b"<!DOCTYPE html><title>Ready now</title><h1>Hello</h1><p>A page.", "text/html", ())
# the article itself says when it was loaded and shown, counted from the click (its bytes come from this computer)
TELL = b"<script>addEventListener('load', () => requestAnimationFrame(() => setTimeout(() => console.log('load', Math.round(performance.now())))))</script>"
srv.mem["wiki.html"] = (srv.mem["wiki.html"][0] + TELL, "text/html; charset=utf-8", ())
work = pathlib.Path(tempfile.mkdtemp(prefix="kb-speed-")); prog = work / "browser.exe"; shutil.copy(exe, prog)
def run(*lines):
    f = work / "list.txt"; f.write_text("\n".join(lines).replace("$P", str(port)), encoding="utf-8"); t = time.time()
    r = subprocess.run([str(prog), "--home", str(root / "out/browser"), "--folder", str(work / "keep"), "--test", str(f)], capture_output=True, timeout=120, creationflags=0x08000000)
    return time.time() - t, r.stdout.decode("utf-8", "replace")
def say(what, got, want, more, unit):
    global bad; ok = got >= want if more else got <= want; bad += not ok
    print(("ok   " if ok else "FAIL ") + f"{what}: {got:.2f} {unit}, wanted {'at least' if more else 'at most'} {want} {unit}", flush=True)
(work / "keep").mkdir()
say("start, with a page", min(run("window 1280 800", "go http://a.localhost:$P/mem/start.html", "until Ready now")[0] for _ in range(3)), 1.5, False, "s")
def number(out, name): m = re.search(name + r" ([0-9.]+)", out); return float(m[1]) if m else None
A = ["window 1280 800", "go http://a.localhost:$P/mem/wiki.html", "idle 30000"]
SCROLL = "eval { let n = 0, t = performance.now(); (function f() { scrollBy(0, 60); n++; if (performance.now() - t < 2000) requestAnimationFrame(f); else console.log('pictures', n / 2) })() }"
got = [run(*A, SCROLL, "wait 2600")[1] for _ in range(3)]
loads = [number(g, "load") for g in got]; pics = [number(g, "pictures") for g in got]
if None in loads or None in pics: print("FAIL no numbers:", got[-1][-400:]); bad += 1
else: say("a long article after its bytes", min(loads) / 1000, 2.5, False, "s"); say("scrolling it", max(pics), 50, True, "pictures a second")
print("ALL GOOD" if not bad else f"{bad} FAILED"); shutil.rmtree(work, ignore_errors=True); sys.stdout.flush(); os._exit(bool(bad))
