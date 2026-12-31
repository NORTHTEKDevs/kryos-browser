"""both.py FILE.html|URL [W H] [--js EXPR] [--exe E]: what an expression gives in Edge and here (default: the text of #o); lines that differ are marked."""
import pathlib, subprocess, sys, time
root = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(root / "test/layout"))
import edge as E
a = sys.argv[1:]; exe = root / "out/browser/t.exe"; js = "document.getElementById('o').textContent"
if "--exe" in a: i = a.index("--exe"); exe = pathlib.Path(a[i + 1]).resolve(); del a[i:i + 2]
if "--js" in a: i = a.index("--js"); js = a[i + 1]; del a[i:i + 2]
web = "://" in a[0]; url = a[0] if web else pathlib.Path(a[0]).resolve().as_uri(); W, H = (int(a[1]), int(a[2])) if len(a) > 2 else (800, 600)
l = root / "out/b/both.list"; near = "://localhost" in url; l.write_text(f"window {W} {H + 87}\ngo {url}\nidle\nwait {3000 if web else 300}\neval {js}\n", encoding="utf-8")
p = subprocess.Popen([str(exe), "--home", str(root / "out/browser"), "--folder", "none", "--test", str(l)], stdout=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
e = E.Edge(W, H); e.call("Page.navigate", url=url); time.sleep(3.5 if near else 8 if web else 1.5); want = str(e.eval(js)).split("\n"); e.close()
out = p.communicate(timeout=60)[0].replace("\r", ""); k = out.rfind("console = ")
got = out[k + 10:].split("\ndone")[0].split("\n") if k >= 0 else [out[-600:]]
bad = 0
for i in range(max(len(want), len(got))):
    x, y = want[i] if i < len(want) else "(none)", got[i] if i < len(got) else "(none)"
    if x == y: print("  same", x)
    else: bad += 1; print("  Edge", x, "\n  here", y)
print("ALL GOOD" if not bad else f"{bad} DIFFER"); sys.exit(bad != 0)
