"""edgeshot.py URL [SECONDS] [W H] [--js EXPR]: how Edge shows a page: out/edge.png (900 wide); with --js also what the expression gives there."""
import base64, io, pathlib, sys, time
from PIL import Image
root = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(root / "test/layout"))
import edge as E
a = sys.argv[1:]; js = ""
if "--js" in a: i = a.index("--js"); js = a[i + 1]; del a[i:i + 2]
W, H = (int(a[2]), int(a[3])) if len(a) > 3 else (1280, 713); e = E.Edge(W, H); e.call("Page.navigate", url=a[0]); time.sleep(float(a[1]) if len(a) > 1 else 8)
if js: print(e.eval(js))
i = Image.open(io.BytesIO(base64.b64decode(e.call("Page.captureScreenshot", format="png")["data"]))).convert("RGB"); e.close()
i.resize((900, i.height * 900 // i.width), Image.LANCZOS).save(root / "out/edge.png", optimize=True)
