"""cutcss.py FILE 'EXPRESSION' [EXE]: leaves out rules of the page's <style> texts as long as the expression stays true in our browser. Result: out/cut.html (server on port 8156)."""
import pathlib, re, subprocess, sys
root = pathlib.Path(__file__).resolve().parents[1]
src = pathlib.Path(sys.argv[1]).read_text(encoding="utf8"); test = sys.argv[2]; exe = root / (sys.argv[3] if len(sys.argv) > 3 else "out/browser/u.exe")
parts = re.split(r"(<style[^>]*>.*?</style>)", src, flags=re.S)
def rules(css):
    out, depth, start = [], 0, 0
    for i, c in enumerate(css):
        if c == "{": depth += 1
        elif c == "}":
            depth -= 1
            if depth <= 0: out.append(css[start:i + 1]); start = i + 1; depth = 0
    return out
items = []
for p in parts:
    if p.startswith("<style"): items += rules(re.sub(r"^<style[^>]*>|</style>$", "", p))
body = "".join(p for p in parts if not p.startswith("<style")).replace("<meta charset=utf-8>", "<meta charset=utf-8>\0", 1)
page = root / "test/browser/pages/cutcss.html"; lst = root / "out/b/cutcss.list"
lst.write_text("window 1280 800\ngo http://localhost:8156/cutcss.html\nidle\neval 'IS ' + !!(%s)\n" % test, encoding="utf8")
def text(keep): return body.replace("\0", "<style>" + "\n".join(keep) + "</style>", 1)
def holds(keep):
    page.write_text(text(keep), encoding="utf8")
    o = subprocess.run([str(exe), "--home", str(root / "out/browser"), "--folder", "none", "--test", str(lst)], capture_output=True, text=True, encoding="utf8", errors="replace", timeout=60).stdout
    return "IS true" in o
try:
    assert holds(items), "not true with everything"
    n = 2
    while len(items) > 1:
        size = max(1, len(items) // n); done = False
        for a in range(0, len(items), size):
            keep = items[:a] + items[a + size:]
            if holds(keep): items = keep; done = True; n = max(2, n - 1); break
        if not done:
            if size == 1: break
            n = min(len(items), n * 2)
    (root / "out/cut.html").write_text(text(items), encoding="utf8"); print(len(items), "rules left\n" + "\n".join(items)[:3000])
finally: page.unlink(missing_ok=True)
