"""shuffle.py FIRST LAST [CHANGES[,TOP]] [--exe FILE] [--v]: the random pages of test/browser/pages/shuffle.html in Edge and here: every element's
place at the end must be the same (2 px). Prints the outermost element that differs of each page. Needs the local server on 8156 (or --port N)."""
import json, os, pathlib, subprocess, sys, tempfile, time
root = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(root / "test/layout"))
import edge as E
a = sys.argv[1:]; exe = str(root / "out/browser/u.exe"); v = "--v" in a
if "--exe" in a: i = a.index("--exe"); exe = os.path.abspath(a[i + 1]); del a[i:i + 2]
port = 8156
if "--port" in a: i = a.index("--port"); port = int(a[i + 1]); del a[i:i + 2]
a = [x for x in a if x != "--v"]; first, last = int(a[0]), int(a[1]); n = a[2] if len(a) > 2 else "0"
JS = ("JSON.stringify([...page.querySelectorAll('*')].map(e=>{const r=e.getBoundingClientRect();let d=0,p=e;while(p!=page){d++;p=p.parentElement}"
      "return [d,e.tagName.toLowerCase()+(e.className?'.'+e.className.replace(/ /g,'.'):'')+(e.slot?'@'+e.slot:'')+(e.getAttribute('style')?'{'+e.getAttribute('style')+'}':''),r.x,r.y,r.width,r.height,[...e.childNodes].map(c=>c.nodeType==3?c.data:'*').join('')+(e.shadowRoot?' ##'+e.shadowRoot.innerHTML.slice(98):'')]}))")
url = lambda k: f"http://localhost:{port}/shuffle.html?{k},{n}"
e = E.Edge(900, 700); want = {}
for k in range(first, last + 1):
    e.call("Page.navigate", url=url(k)); t = time.time(); time.sleep(.15)
    while time.time() - t < 20 and not e.eval("document.title=='done'&&window.done==1"): time.sleep(.05)
    want[k] = json.loads(e.eval(JS))
e.close(); bad = 0
with tempfile.TemporaryDirectory() as d:
    f = pathlib.Path(d) / "l.txt"; L = ["window 900 787"]
    for k in want: L += ["go " + url(k), f"seek 20000 !!window.done && document.title=='done' && location.search=='?{k},{n}'", f"eval '@{k} '+" + JS]
    f.write_text("\n".join(L), encoding="utf8")
    o = subprocess.run([exe, "--home", str(root / "out/browser"), "--folder", "none", "--test", str(f)], capture_output=True, timeout=60 + 8 * len(want), creationflags=0x08000000).stdout.decode("utf8", "replace")
got = {}
for l in o.splitlines():
    if "= @" in l: k, _, j = l.split("= @", 1)[1].partition(" "); got[int(k)] = json.loads(j)
for k in want:
    w, g = want[k], got.get(k)
    if g is None: bad += 1; print(k, "no answer"); continue
    if len(w) != len(g): bad += 1; print(k, "other elements", len(w), len(g)); continue
    off = [i for i in range(len(w)) if any(abs(w[i][q] - g[i][q]) > 2 for q in range(2, 6))]
    if not off: continue
    bad += 1
    if v:
        r = lambda x: " ".join(f"{z:.6g}" for z in x[2:6]); print(f"--- {k}")
        for i in range(len(w)): print("  " * w[i][0] + w[i][1], w[i][6][:60], "|", r(w[i][:6]), "" if i not in off else "| ours " + r(g[i][:6]))
        continue
    # whose size is wrong although nothing inside has a wrong size: that is where it began
    size = [i for i in off if any(abs(w[i][q] - g[i][q]) > 2 for q in (4, 5))] or off
    def inside(i):
        j = i + 1
        while j < len(w) and w[j][0] > w[i][0]: yield j; j += 1
    deep = [i for i in size if not any(j in size for j in inside(i))]
    for i in deep[:6 if v else 1]:
        path = []; q = i; dd = w[i][0] + 1
        while q >= 0:
            if w[q][0] < dd: path.append(w[q][1]); dd = w[q][0]
            q -= 1
        r = lambda x: " ".join(f"{z:.5g}" for z in x[2:6]); print(f"{k}: {len(off)} off; {' < '.join(path)[:230]}: Edge {r(w[i])}, ours {r(g[i])}")
print("ALL GOOD" if not bad else f"{bad} of {len(want)} differ")
