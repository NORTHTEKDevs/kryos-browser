"""pairsite.py NAME [SEC]: a site's picture from sites.py --shots (left) next to Edge now (right), small: out/pairsite.png"""
import base64, pathlib, re, sys, time
import PIL.Image as I
root = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(root / "test/layout"))
import edge as E
name = sys.argv[1]; a = I.open(root / f"out/sites/{name}.png").convert("RGB")
url = next(l.split("|")[1].strip() for l in (root / "spec/sites.txt").read_text(encoding="utf8").splitlines() if l.split()[:1] == [name])
e = E.Edge(a.width, a.height); e.call("Emulation.setEmulatedMedia", features=[{"name":"prefers-color-scheme","value":"light"}]); e.call("Page.navigate", url=url); time.sleep(float(sys.argv[2]) if len(sys.argv) > 2 else 8)
q = root / f"out/sites/{name}.edge.png"; q.write_bytes(base64.b64decode(e.call("Page.captureScreenshot")["data"])); e.close()
b = I.open(q).convert("RGB"); s = I.new("RGB", (a.width + b.width + 8, max(a.height, b.height)), "red"); s.paste(a, (0, 0)); s.paste(b, (a.width + 8, 0))
s.thumbnail((1020, 1020)); s.save(root / "out/pairsite.png"); print(url, a.size, s.size)
