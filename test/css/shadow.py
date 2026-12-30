# Styles in shadow trees against Edge: scoped sheets, :host, ::slotted, ::part,
# context order, inheritance through slots, adopted sheets, and what changes.
#   python test/css/shadow.py --work DIR [--fresh] [-v] [--only PREFIX]
# The harness must have been built into DIR (check.py --group build).
import hashlib, gzip, json, pathlib, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run, dyn
from shadowcases import cases

# the walk both sides use: an element, its shadow tree, then its children
WALK = r"""
window.__each = fn => {
  const walk = (n, d) => {
    if (n.nodeType === 3) { fn(n, d); return; }
    if (n.nodeType !== 1) return;
    fn(n, d);
    if (n.shadowRoot) { fn(n.shadowRoot, d + 1); for (const c of n.shadowRoot.childNodes) walk(c, d + 2); }
    if (n.localName !== 'template') for (const c of n.childNodes) walk(c, d + 1);
  };
  walk(document.documentElement, 0);
};
window.__q = id => { let got = null; window.__each(n => { if (!got && n.nodeType === 1 && n.id === id) got = n; }); return got; };
window.__place = name => name[0] === '^' ? window.__q(name.slice(1)).shadowRoot : window.__q(name);
window.__sheets = {};
window.__styles = [];
window.__each(n => { if (n.nodeType === 1 && n.localName === 'style') window.__styles.push(n); });
window.__all = () => { const out = []; window.__each(n => {
  if (n.nodeType === 1 && !['style', 'script', 'head', 'template'].includes(n.localName)) out.push(n); }); return out; };
"""
DUMP = WALK + r"""(() => {
const code = s => 's' + Array.from(s, c => c.codePointAt(0)).join(',');
const lines = [];
window.__each((n, d) => {
  if (n.nodeType === 3) { if (n.data.length < 100000) lines.push('T ' + d + ' ' + code(n.data)); }
  else if (n.nodeType === 11) lines.push('S ' + d);
  else { let l = 'E ' + d + ' 0 ' + n.localName; for (const a of n.attributes) l += ' ' + code(a.name) + ' ' + code(a.value); lines.push(l); }
});
return lines;
})()"""


def js(step):
    op, a = step[0], [json.dumps(x) for x in step[1:]]
    q = lambda i: "__q(%s)" % a[i]
    if op == "attr": return "%s.setAttribute(%s, %s)" % (q(0), a[1], a[2])
    if op == "unattr": return "%s.removeAttribute(%s)" % (q(0), a[1])
    if op == "add": return "{ const n = document.createElement(%s); n.id = %s; n.className = %s; __place(%s).appendChild(n); }" % (a[2], a[1], a[3], a[0])
    if op == "rm": return "%s.remove()" % q(0)
    if op == "move": return "{ const n = %s; __place(%s).appendChild(n); }" % (q(0), a[1])
    if op == "attach": return "%s.attachShadow({mode: 'open'})" % q(0)
    if op == "style": return "{ const s = document.createElement('style'); s.textContent = %s; __place(%s).appendChild(s); __styles.push(s); }" % (a[1], a[0])
    if op == "mk": return "{ const s = new CSSStyleSheet(); s.replaceSync(%s); __sheets[%s] = s; }" % (a[1], a[0])
    if op == "adopt": return "%s.adoptedStyleSheets = [%s]" % ("document" if step[1] == "doc" else "__place(%s)" % a[0], ",".join("__sheets[%s]" % x for x in a[1:]))
    if op == "sins": return "__sheets[%s].insertRule(%s, %d)" % (a[0], a[2], step[2])
    if op == "sdel": return "__sheets[%s].deleteRule(%d)" % (a[0], step[2])
    if op == "srepl": return "__sheets[%s].replaceSync(%s)" % (a[0], a[1])
    if op == "ins": return "__styles[%d].sheet.insertRule(%s, %d)" % (step[1], a[2], step[2])
    if op == "delr": return "__styles[%d].sheet.deleteRule(%d)" % (step[1], step[2])
    if op == "dis": return "__styles[%d].sheet.disabled = %s" % (step[1], "true" if step[2] else "false")
    raise ValueError(op)


def line(step):
    op, a = step[0], step[1:]
    w = run.word
    if op == "attr": return "attr %s %s %s" % (a[0], a[1], w(a[2]))
    if op == "add": return "add %s %s %s %s" % (a[0], a[1], a[2], w(a[3]))
    if op == "style": return "style %s %s" % (a[0], w(a[1]))
    if op == "mk": return "mk %s %s" % (a[0], w(a[1]))
    if op == "sins": return "sins %s %d %s" % (a[0], a[1], w(a[2]))
    if op == "srepl": return "srepl %s %s" % (a[0], w(a[1]))
    if op == "ins": return "ins %d %d %s" % (a[0], a[1], w(a[2]))
    if op in ("dump",): return "dump %s %s" % (a[0], " ".join(a[1]))
    if op == "all": return "all %s" % " ".join(a[0])
    return " ".join([op] + [str(x) for x in a])


ALL = r"""__all().map(e => { const c = getComputedStyle(e); return [e.id || '-', %s.map(p => c.getPropertyValue(p))]; })"""
ONE = r"""(() => { let n = %s, pe = null; if (n.endsWith('::before')) { n = n.slice(0, -8); pe = '::before'; }
  const c = getComputedStyle(__q(n), pe); const none = pe && (c.content === 'none' || c.content === 'normal');
  return %s.map(p => none ? 'none' : c.getPropertyValue(p)); })()"""


def ask_edge(cases):
    from edge import Edge
    e = Edge(800, 600)
    out = {}
    try:
        for name, html, steps in cases:
            e.load(html)
            lines = e.eval(DUMP)
            seen = []
            for s in steps:
                if s[0] == "dump": seen.append(e.eval(ONE % (json.dumps(s[1]), json.dumps(s[2]))))
                elif s[0] == "all": seen.append(e.eval(ALL % json.dumps(s[1])))
                else: e.eval("%s; 1" % js(s))
            out[name] = {"lines": lines, "seen": seen}
    finally:
        e.close()
    return out


def answers(cases, cache, fresh):
    keys = {name: hashlib.sha1(json.dumps([WALK, ALL, ONE, html, steps]).encode()).hexdigest()[:16] for name, html, steps in cases}
    have = json.loads(gzip.decompress(cache.read_bytes())) if cache.exists() else {}
    todo = [c for c in cases if fresh or c[0] not in have or have[c[0]]["key"] != keys[c[0]]]
    if todo:
        got = ask_edge(todo)
        for name, d in got.items():
            have[name] = dict(d, key=keys[name])
        cache.write_bytes(gzip.compress(json.dumps(have, separators=(",", ":")).encode(), 9, mtime=0))
    return have


def compare(case, lines, seen):
    name, html, steps = case
    bad, total, at, k = [], 0, 0, 0
    for n, s in enumerate(steps):
        if s[0] == "dump":
            have = lines[at].split("\t")[1:] if at < len(lines) else []
            at, k = at + 1, k + 1
            for p, a, b in zip(s[2], have + [None] * len(s[2]), seen[k - 1]):
                total += 1
                if a is None or not run.same(a, b): bad.append((n, s[1] + " " + p, a, b))
        elif s[0] == "all":
            have = lines[at].split("\t")[1:] if at < len(lines) else []
            at, k = at + 1, k + 1
            props, i = s[1], 0
            for index, (ident, values) in enumerate(seen[k - 1]):
                got = have[i:i + 1 + len(props)]
                i += 1 + len(props)
                for j, (p, b) in enumerate(zip(props, values)):
                    total += 1
                    a = got[j + 1] if j + 1 < len(got) else None
                    if a is None or got[0] != ident or not run.same(a, b): bad.append((n, "%s#%d %s" % (ident, index, p), a, b))
            total += 1
            if i != len(have): bad.append((n, "element count", len(have), i))
    return total, bad


def check(exe, work, fresh, verbose, only):
    todo = [c for c in cases() if c[0].startswith(only)]
    edge = answers(todo, HERE / "data" / "shadow.json.gz", fresh)
    got, done, tail = dyn.ours_of(exe, work, todo, edge, line, "shadow.txt")
    fails = good = answers_good = answers_all = 0
    if not done:
        print("FAIL shadow pages: harness stopped:", tail)
        fails += 1
    for case in todo:
        total, bad = compare(case, got.get(case[0], []), edge[case[0]]["seen"])
        answers_all += total
        answers_good += total - len(bad)
        good += not bad
        if bad or verbose:
            print("%s %s: %d of %d answers equal" % ("ok  " if not bad else "FAIL", case[0], total - len(bad), total))
        fails += bool(bad)
        for n, what, a, b in bad[: None if verbose else 5]:
            print("     step %d %s ours %r Edge %r" % (n, what, a, b))
    print("%s shadow trees: %d of %d pages, %d of %d answers equal" % ("ok  " if good == len(todo) else "FAIL", good, len(todo), answers_good, answers_all))
    return fails


if __name__ == "__main__":
    a = sys.argv
    work = pathlib.Path(a[a.index("--work") + 1])
    only = a[a.index("--only") + 1] if "--only" in a else ""
    n = check(work / "t.exe", work, "--fresh" in a, "-v" in a, only)
    print("ALL GOOD" if not n else "%d FAILED" % n)
    sys.exit(1 if n else 0)
