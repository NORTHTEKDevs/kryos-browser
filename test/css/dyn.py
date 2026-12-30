# Pages that change: the same steps in Edge and in our harness, compared after
# each step. Elements are named by id, sheets by the order of the <style>s.
import gzip, hashlib, json, re, subprocess
import run

PREP = r"""(() => {
window.__ev = []; window.__seen = new Set(); window.__now = 0;
for (const [t, k] of [['transitionrun', 1], ['transitionend', 2], ['transitioncancel', 6]])
  document.addEventListener(t, e => window.__ev.push(e.target.id + ':' + k + ':' + e.propertyName), true);
window.__sync = () => {
  getComputedStyle(document.body).color;
  for (const a of document.getAnimations()) if (!window.__seen.has(a)) { window.__seen.add(a); a.pause(); a.currentTime = 0; }
};
window.__time = async ms => {
  const dt = ms - window.__now; window.__now = ms;
  window.__sync();
  await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  for (const a of document.getAnimations()) {
    const end = a.effect.getComputedTiming().endTime, at = a.currentTime + dt;
    if (at >= end) a.finish(); else a.currentTime = at;
  }
  window.__sync();
  await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
};
window.__sync();
})()"""


def word(s):
    return run.word(s)


def js(step):
    op, a = step[0], [json.dumps(x) for x in step[1:]]
    el = lambda i: "document.getElementById(%s)" % a[i]
    sheet = lambda: "document.querySelectorAll('style')[%d].sheet" % step[1]
    if op == "attr": return "%s.setAttribute(%s, %s)" % (el(0), a[1], a[2])
    if op == "unattr": return "%s.removeAttribute(%s)" % (el(0), a[1])
    if op == "txt": return "%s.appendChild(document.createTextNode(%s))" % (el(0), a[1])
    if op == "add": return "{ const n = document.createElement(%s); n.id = %s; n.className = %s; %s.appendChild(n); }" % (a[2], a[1], a[3], el(0))
    if op == "rm": return "%s.remove()" % el(0)
    if op == "ins": return "%s.insertRule(%s, %d)" % (sheet(), a[2], step[2])
    if op == "delr": return "%s.deleteRule(%d)" % (sheet(), step[2])
    if op == "repl":
        return "{ const s = %s; while (s.cssRules.length) s.deleteRule(0); const c = new CSSStyleSheet(); c.replaceSync(%s); for (const r of c.cssRules) s.insertRule(r.cssText, s.cssRules.length); }" % (sheet(), a[1])
    if op == "dis": return "%s.disabled = %s" % (sheet(), "true" if step[2] else "false")
    if op == "med": return "%s.media.mediaText = %s" % (sheet(), a[1])
    return ""


def line(step):
    op, a = step[0], tuple(step[1:])
    if op in ("attr",): return "attr %s %s %s" % (a[0], a[1], word(a[2]))
    if op == "unattr": return "unattr %s %s" % a
    if op == "txt": return "txt %s %s" % (a[0], word(a[1]))
    if op == "add": return "add %s %s %s %s" % (a[0], a[1], a[2], word(a[3]))
    if op == "rm": return "rm %s" % a[0]
    if op == "ins": return "ins %d %d %s" % (a[0], a[1], word(a[2]))
    if op == "delr": return "delr %d %d" % a
    if op == "repl": return "repl %d %s" % (a[0], word(a[1]))
    if op == "dis": return "dis %d %d" % (a[0], a[1])
    if op == "med": return "med %d %s" % (a[0], word(a[1]))
    if op == "cq": return "cq %s %d %d" % a
    if op == "time": return "time %d" % a[0]
    if op == "dump": return "dump %s %s" % (a[0], " ".join(a[1]))
    return op


def ask_edge(cases):
    from edge import Edge
    e = Edge(800, 600)
    out = {}
    try:
        for name, html, steps in cases:
            e.load(html)
            page = e.eval(run.DUMP % json.dumps(["display"]))
            # the dump above hid the page; load it again for the steps
            e.load(html)
            e.eval(PREP)
            seen = []
            for s in steps:
                if s[0] == "dump":
                    seen.append(e.eval("(() => { const c = getComputedStyle(document.getElementById(%s)); return %s.map(p => c.getPropertyValue(p)); })()" % (json.dumps(s[1]), json.dumps(s[2]))))
                elif s[0] == "events":
                    seen.append(sorted(e.eval("new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r(window.__ev.splice(0)))))")))
                elif s[0] == "faces":
                    seen.append(e.eval("""[...document.styleSheets].flatMap(function all(s) { return [...s.cssRules].flatMap(r => r.cssRules ? (r.media && !matchMedia(r.media.mediaText).matches ? [] : all(r)) : [r]); }).filter(r => r.constructor.name === 'CSSFontFaceRule')
                        .map(r => 'font-family src font-weight font-style font-stretch unicode-range font-display'.split(' ').map(p => r.style.getPropertyValue(p)))"""))
                elif s[0] == "time":
                    e.eval("window.__time(%d)" % s[1])
                elif s[0] != "cq":
                    e.eval("%s; window.__sync()" % js(s))
            out[name] = {"lines": page["lines"], "seen": seen}
    finally:
        e.close()
    return out


def answers(cases, cache, fresh):
    key = hashlib.sha1(json.dumps([PREP, cases]).encode()).hexdigest()
    have = json.loads(gzip.decompress(cache.read_bytes())) if cache.exists() else {}
    if fresh or have.get("key") != key:
        have = {"key": key, "cases": ask_edge(cases)}
        cache.write_bytes(gzip.compress(json.dumps(have, separators=(",", ":")).encode(), 9, mtime=0))
    return have["cases"]


def norm(s):
    s = s.replace('"', "").replace("'", "").replace(", ", ",").strip()
    # unicode ranges: the numbers, however they are written
    if re.match(r"(?i)u\+", s):
        s = re.sub(r"(?i)(?<=[+\-])0+(?=[0-9a-f])", "", s).upper()
    return s


def ours(exe, work, cases, edge):
    return ours_of(exe, work, cases, edge, line, "dyn.txt")


def ours_of(exe, work, cases, edge, line, file):
    lines = []
    for name, html, steps in cases:
        lines.append("CASE %s" % name)
        lines += edge[name]["lines"]
        lines.append("END")
        lines += [line(s) for s in steps]
        lines.append(".")
    f = work / file
    f.write_text("\n".join(lines) + "\n", encoding="utf8", newline="\n")
    r = subprocess.run([str(exe), "dyn", str(f)], capture_output=True, encoding="utf8", errors="replace", timeout=120)
    got, case = {}, None
    for l in r.stdout.split("\n"):
        if l.startswith("CASE "):
            case = got.setdefault(l[5:], [])
        elif l.startswith("V ") and case is not None:
            case.append(l)
    return got, "DONE" in r.stdout, (r.stdout[-300:] + r.stderr[-600:])


def compare(case, lines, seen):
    """The differences of one case: (step, what, ours, Edge)."""
    name, html, steps = case
    bad, total, at, k = [], 0, 0, 0
    mine, theirs = [], []
    for n, s in enumerate(steps):
        if s[0] == "dump":
            have = lines[at].split("\t")[1:] if at < len(lines) else []
            at += 1
            for p, a, b in zip(s[2], have + [None] * len(s[2]), seen[k]):
                total += 1
                if a is None or not run.same(a, b):
                    bad.append((n, s[1] + " " + p, a, b))
            k += 1
        elif s[0] == "events":
            mine += lines[at].split()[2:] if at < len(lines) else []
            at += 1
            theirs += seen[k]
            k += 1
        elif s[0] == "faces":
            have = []
            while at < len(lines) and lines[at].startswith("V face"):
                have.append([norm(x) for x in lines[at].split("\t")[1:]])
                at += 1
            want = [[norm(x) for x in face] for face in seen[k]]
            total += 1
            if have != want:
                bad.append((n, "faces", have, want))
            k += 1
    if theirs or mine:
        total += 1
        if sorted(mine) != sorted(theirs):
            bad.append((len(steps), "events", sorted(mine), sorted(theirs)))
    return total, bad


def check(exe, work, cases, cache, fresh, verbose):
    edge = answers(cases, cache, fresh)
    got, done, tail = ours(exe, work, cases, edge)
    fails = 0
    if not done:
        print("FAIL changing pages: harness stopped:", tail)
        fails += 1
    for case in cases:
        total, bad = compare(case, got.get(case[0], []), edge[case[0]]["seen"])
        print("%s %s: %d of %d answers equal" % ("ok  " if not bad else "FAIL", case[0], total - len(bad), total))
        fails += bool(bad)
        for n, what, a, b in bad[: None if verbose else 6]:
            print("     step %d %s ours %r Edge %r" % (n, what, a, b))
    return fails
