"""pair.py FILE.html [W H] [--exe E]: one page as we show it (left) and as Edge does (right): out/pair.png. For looking at one fault."""
import base64, pathlib, subprocess, sys, time
import PIL.Image as I
root = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(root / "test/layout")); sys.path.insert(0, str(root / "tools"))
import edge as E
a = sys.argv[1:]; exe = root / "out/browser/t.exe"
if "--exe" in a: i = a.index("--exe"); exe = pathlib.Path(a[i + 1]).resolve(); del a[i:i + 2]
url = a[0] if "://" in a[0] else pathlib.Path(a[0]).resolve().as_uri(); W, H = (int(a[1]), int(a[2])) if len(a) > 2 else (480, 360)
o = root / "out/b"; o.mkdir(exist_ok=True); l = o / "pair.list"
l.write_text(f"window {W} {H + 87}\ngo {url}\nidle\nwait 500\nshot {(o / 'pair.bmp').as_posix()}\n", encoding="utf-8")
r = subprocess.run([str(exe), "--home", str(root / "out/browser"), "--folder", "none", "--test", str(l)], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90)
print(r.stdout[-1500:].strip())
e = E.Edge(W, H); e.call("Page.navigate", url=url); time.sleep(1.5 if url.startswith("file") else 8)
(o / "pair.png").write_bytes(base64.b64decode(e.call("Page.captureScreenshot")["data"])); e.close()
s = I.new("RGB", (W * 2 + 6, H), "red"); s.paste(I.open(o / "pair.bmp").convert("RGB").crop((0, 87, W, H + 87)), (0, 0)); s.paste(I.open(o / "pair.png").convert("RGB"), (W + 6, 0))
s.save(root / "out/pair.png")
