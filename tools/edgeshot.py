"""edgeshot.py NAME ...: pictures of the sites in spec/sites.txt as Edge shows them, next to ours: out/sites/NAME.edge.png and
one sheet out/sites/sheet.png with ours on the left. Only for looking; nothing is sent but what a visit sends."""
import pathlib, sys
import PIL.Image as I
root = pathlib.Path(__file__).resolve().parents[1]; out = root / "out/sites"
sys.path.insert(0, str(root / 'test/layout'))
import base64, time, edge as E
sites = {l.split("|")[0].strip(): l.split("|")[1].strip() for l in (root / "spec/sites.txt").read_text(encoding="utf-8").splitlines() if "|" in l and l[0] != "#"}
names = sys.argv[1:]; W, H = 480, 330
sheet = I.new("RGB", (W * 2, H * len(names)), "white"); e = None
for k, n in enumerate(names):
    p = out / f"{n}.edge.png"
    if not p.exists():
        if e is None: e = E.Edge(1200, 813)
        e.call("Page.navigate", url=sites[n]); time.sleep(9)
        p.write_bytes(base64.b64decode(e.call("Page.captureScreenshot")["data"]))
    for x, f in ((0, out / f"{n}.png"), (1, p)):
        if not f.exists(): print("no", f.name); continue
        i = I.open(f).convert("RGB")
        if x == 0: i = i.crop((0, 87, i.width, i.height))
        i.thumbnail((W - 6, H - 6), I.LANCZOS); sheet.paste(i, (x * W, k * H))
if e: e.close()
sheet.save(out / "sheet.png")
