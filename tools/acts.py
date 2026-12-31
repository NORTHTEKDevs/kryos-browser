"""acts.py NAME: does the steps of test/browser/acts/NAME.txt in Edge on test/browser/pages/NAME.html (server on port 8156) and writes
test/browser/cases/NAME.txt: the same steps for our browser, each with what snap() of the page said in Edge.
Steps: click SEL [times] | at SEL DX DY [times] (from its corner) | drag SEL DX DY SEL2 DX2 DY2 | key Ctrl+Shift+Left | type TEXT | wheel SEL DY | wait MS | run SCRIPT | # note; - before one: without asking the page after it"""
import pathlib, sys, time
root = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(root / "test/layout"))
import edge as E
name = sys.argv[1]; e = E.Edge(800, 600); BAR = 87
VK = {"Enter": 13, "Escape": 27, "Tab": 9, "Backspace": 8, "Delete": 46, "Left": 37, "Up": 38, "Right": 39, "Down": 40, "Home": 36, "End": 35, "PageUp": 33, "PageDown": 34, "Space": 32}
KEY = {"Left": "ArrowLeft", "Up": "ArrowUp", "Right": "ArrowRight", "Down": "ArrowDown", "Space": " "}
OEM = {".": 190, ",": 188, "-": 189, "/": 191, ";": 186, "=": 187}
def place(sel, dx=None, dy=None):
    r = e.eval(f"(() => {{ const r = document.querySelector({sel!r}).getBoundingClientRect(); return [r.x, r.y, r.width, r.height]; }})()")
    return (round(r[0] + r[2] / 2), round(r[1] + r[3] / 2)) if dx is None else (round(r[0] + float(dx)), round(r[1] + float(dy)))
def mouse(kind, x, y, n=0, held=0): e.call("Input.dispatchMouseEvent", type=kind, x=x, y=y, button="left" if n or held else "none", buttons=held, clickCount=n)
def key(vk, k, code, text, mods):
    p = dict(windowsVirtualKeyCode=vk, key=k, code=code, modifiers=mods)
    e.call("Input.dispatchKeyEvent", type="keyDown" if text else "rawKeyDown", **p, **({"text": text} if text else {})); time.sleep(0.015); e.call("Input.dispatchKeyEvent", type="keyUp", **p)
def letter(c):
    vk = ord(c.upper()) if c.isalnum() or c == " " else OEM.get(c, 0)
    key(vk, c, "Key" + c.upper() if c.isalpha() else "Digit" + c if c.isdigit() else "Space" if c == " " else "", c, 8 if c.isupper() else 0)
e.call("Page.navigate", url=f"http://localhost:8156/{name}.html"); time.sleep(2)
out = [f"# answers of Edge (tools/acts.py {name})", "window 800 687", f"go http://localhost:$P/{name}.html", "idle"]
for l in (root / f"test/browser/acts/{name}.txt").read_text(encoding="utf-8").splitlines():
    l = l.strip(); quiet = l.startswith("- "); l = l[2:] if quiet else l; c = l.split(" ")
    if not l: continue
    if l[0] == "#": out.append(l); continue
    if c[0] in ("click", "at"):
        x, y = place(c[1]) if c[0] == "click" else place(*c[1:4]); n = int((c[2:] if c[0] == "click" else c[4:]) [0]) if len(c) > (2 if c[0] == "click" else 4) else 1
        mouse("mouseMoved", x, y)
        for i in range(1, n + 1): mouse("mousePressed", x, y, i, 1); time.sleep(0.02); mouse("mouseReleased", x, y, i)
        out.append(f"click {x} {y + BAR} 0 {n}")
    elif c[0] == "drag":
        (x, y), (a, b) = place(*c[1:4]), place(*c[4:7]); mouse("mouseMoved", x, y); mouse("mousePressed", x, y, 1, 1)
        for i in range(1, 11): time.sleep(0.016); mouse("mouseMoved", x + (a - x) * i // 10, y + (b - y) * i // 10, 0, 1)
        mouse("mouseReleased", a, b, 1); out.append(f"drag {x} {y + BAR} {a} {b + BAR}")
    elif c[0] == "key":
        p = c[1].split("+"); k = p[-1]; m = sum({"Alt": 1, "Ctrl": 2, "Shift": 8}[q] for q in p[:-1])
        if k in VK: key(VK[k], KEY.get(k, k), KEY.get(k, k) if k != "Space" else "Space", "\r" if k == "Enter" and not m & 3 else " " if k == "Space" and not m & 3 else "", m)
        else: key(ord(k.upper()), k.lower() if not m & 8 else k.upper(), "Key" + k.upper(), "" if m & 3 else k, m)
        out.append(l)
    elif c[0] == "type":
        for q in l[5:]: letter(q)
        out.append(l)
    elif c[0] == "wheel": x, y = place(c[1]); e.call("Input.dispatchMouseEvent", type="mouseWheel", x=x, y=y, deltaX=0, deltaY=int(c[2])); time.sleep(0.4); out += [f"wheel {x} {y + BAR} {c[2]}", "wait 300"]
    elif c[0] == "run": e.eval(l[4:]); out += [f"eval ({l[4:]}, 0)", "= console = 0"]
    elif c[0] == "wait": time.sleep(int(c[1]) / 1000); out.append(l)
    else: sys.exit("what is " + l)
    if quiet: continue
    time.sleep(0.12); out += ["eval snap()", "= console = " + str(e.eval("snap()"))]
e.close(); (root / f"test/browser/cases/{name}.txt").write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n"); print(sum(x.startswith("=") for x in out), "answers")
