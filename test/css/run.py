# Building the harness and comparing its answers with Edge's.
import json, gzip, pathlib, re, shutil, subprocess, sys, os

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "test"))
if not (ROOT / "test" / "kb.py").exists():
    sys.path.insert(0, str(pathlib.Path.home() / "kryos-browser" / "test"))
import kb

MODULES = "style js dom raw jsk".split()


def srcdir(name):
    f = ROOT / "src" / (name + ".kry")
    if not f.exists():
        f = pathlib.Path.home() / "kryos-browser" / "src" / (name + ".kry")
    return f


def build(work, release=True):
    src = work / "src"
    src.mkdir(parents=True, exist_ok=True)
    toml = ROOT / "kryos.toml"
    if not toml.exists():
        toml = pathlib.Path.home() / "kryos-browser" / "kryos.toml"
    shutil.copy(toml, work)
    for m in MODULES:
        if m != "jsk":
            shutil.copy(srcdir(m), src)
    for f in (ROOT / "src").glob("cs*.kry"):
        if f.name != "css.kry":
            shutil.copy(f, src)
    shutil.copy(HERE / "main.kry", src / "main.kry")
    names = ROOT / "tools" / "names.py"
    if not names.exists():
        names = pathlib.Path.home() / "kryos-browser" / "tools" / "names.py"
    subprocess.run([sys.executable, str(names), str(work)], capture_output=True, check=True)
    r = kb.build(str(work), "t.exe", release)
    if r.returncode != 0:
        print((r.stdout + r.stderr)[-4000:])
        print("1 FAILED")
        sys.exit(1)
    return work / "t.exe"


def word(s):
    return "s" + ",".join(str(ord(c)) for c in s)


DUMP = r"""(() => {
const P = %s;
const els = [], lines = [];
const code = s => 's' + Array.from(s, c => c.codePointAt(0)).join(',');
const walk = (n, d) => {
  if (n.nodeType === 3) { if (n.data.length < 100000) lines.push('T ' + d + ' ' + code(n.data)); return; }
  if (n.nodeType !== 1) return;
  const ns = n.namespaceURI.endsWith('svg') ? 1 : n.namespaceURI.endsWith('MathML') ? 2 : 0;
  let l = 'E ' + d + ' ' + ns + ' ' + n.localName;
  for (const a of n.attributes) l += ' ' + code(a.name) + ' ' + code(a.value);
  lines.push(l); els.push(n);
  for (const c of (n.localName === 'template' ? [] : n.childNodes)) walk(c, d + 1);
};
walk(document.documentElement, 0);
const quirks = document.compatMode === 'CSS1Compat' ? 0 : 1;
const rootDisplay = getComputedStyle(document.documentElement).display;
const bodyDisplay = document.body ? null : null;
const of = c => P.map(p => c.getPropertyValue(p));
document.documentElement.style.setProperty('display', 'none', 'important');
const values = [];
els.forEach((e, i) => {
  values.push([i, 0, of(getComputedStyle(e))]);
  for (const [w, pe] of [[1, '::before'], [2, '::after']]) {
    const c = getComputedStyle(e, pe);
    if (c.content !== 'none' && c.content !== 'normal' && c.display !== 'none') values.push([i, w, of(c)]);
  }
});
if (values.length) values[0][2][P.indexOf('display')] = rootDisplay;
return {quirks, lines, values};
})()"""


def ask_edge(pages, props, width=1280, height=720):
    from edge import Edge
    e = Edge(width, height)
    out = {}
    try:
        for name, html in pages:
            e.load(html)
            out[name] = e.eval(DUMP % json.dumps(props))
    finally:
        e.close()
    return out


def answers(pages, props, cache, fresh):
    import hashlib
    have = {}
    if cache.exists():
        have = json.loads(gzip.decompress(cache.read_bytes()))
    key = lambda html: hashlib.sha1((html + " ".join(props)).encode("utf8")).hexdigest()[:16]
    todo = [(n, h) for n, h in pages if fresh or n not in have or have[n]["key"] != key(h)]
    if todo:
        got = ask_edge(todo, props)
        for n, h in todo:
            have[n] = dict(got[n], key=key(h))
        have = {n: have[n] for n, _ in pages}
        cache.parent.mkdir(exist_ok=True)
        cache.write_bytes(gzip.compress(json.dumps(have, separators=(",", ":")).encode(), 9, mtime=0))
    return have


NUM = re.compile(r"-?\d+(?:\.\d+)?(?:e-?\d+)?")


def same(a, b):
    if a == b:
        return True
    if NUM.sub("#", a) != NUM.sub("#", b):
        return False
    x, y = NUM.findall(a), NUM.findall(b)
    return all(abs(float(p) - float(q)) <= max(0.02, abs(float(q)) * 0.0001) for p, q in zip(x, y))


def names(exe):
    r = subprocess.run([str(exe), "names"], capture_output=True, text=True, encoding="utf8", errors="replace")
    return r.stdout.split()


def ours(exe, work, dumps, props):
    lines = [" ".join(props)]
    for name, d in dumps.items():
        lines.append("CASE %s %d" % (name, d["quirks"]))
        lines += d["lines"]
        lines.append("END")
    f = work / ("cases%d.txt" % os.getpid())
    f.write_text("\n".join(lines) + "\n", encoding="utf8", newline="\n")
    r = subprocess.run([str(exe), "cases", str(f)], capture_output=True, encoding="utf8", errors="replace", timeout=120)
    got, case = {}, None
    for l in r.stdout.split("\n"):
        if l.startswith("CASE "):
            case = l[5:]
            got[case] = {}
        elif l.startswith("R\t"):
            p = l.split("\t")
            got[case][(int(p[1]), int(p[2]))] = p[3:]
    done = "DONE" in r.stdout
    if done:
        f.unlink()
    return got, done, "in case %s: %s" % (case, r.stderr[-600:])


def compare(dumps, got, props, show=0):
    good = total = 0
    bad = {}
    for name, d in dumps.items():
        g = got.get(name, {})
        tags = [l.split(" ")[3] for l in d["lines"] if l[0] == "E"]
        for i, w, want in d["values"]:
            have = g.get((i, w))
            for k, p in enumerate(props):
                if want[k] == "":
                    continue
                total += 1
                if have is not None and same(have[k], want[k]):
                    good += 1
                else:
                    bad.setdefault(p, []).append((name, tags[i], w, None if have is None else have[k], want[k]))
    return good, total, bad
