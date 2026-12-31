# What CSSOM gives as text (cssText, getPropertyValue, selectorText, conditionText,
# computed values) against Edge. Edge's answers are kept in data/text.json.gz.
#   python test/css/text.py --work DIR [--fresh] [-v] [--only TEXT]
# The harness must have been built into DIR (check.py --group build).
import collections, gzip, hashlib, json, pathlib, re, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run, textcases

# a name asked along with one that starts like this
ALONG = ["margin", "padding", "border", "border-top", "border-color", "border-width", "border-style", "flex", "background", "inset", "overflow", "gap", "font"]

EDGE = r"""(cases) => cases.map(([kind, text, names]) => {
  const out = [];
  const put = (k, v) => out.push([k, String(v)]);
  document.head.innerHTML = ''; document.body.innerHTML = '';
  if (kind === 'R') {
    const s = document.createElement('style'); s.textContent = text; document.head.appendChild(s);
    const walk = (r, path, depth) => {
      put(path + ' css', r.cssText);
      const pre = r.selectorText !== undefined ? r.selectorText : r.conditionText !== undefined ? r.conditionText
        : r.keyText !== undefined ? r.keyText : (r instanceof CSSLayerBlockRule || r instanceof CSSKeyframesRule) ? r.name : undefined;
      if (pre !== undefined && !(r instanceof CSSPageRule)) put(path + ' pre', pre);
      if (r.style && !(r instanceof CSSPageRule)) put(path + ' style', r.style.cssText);
      if (r.cssRules && depth < 8) [...r.cssRules].forEach((c, i) => walk(c, path + '.' + i, depth + 1));
    };
    [...s.sheet.cssRules].forEach((r, i) => walk(r, 'r' + i, 0));
    return out;
  }
  const d = document.createElement('div'); document.body.appendChild(d); d.style.cssText = text;
  put('css', d.style.cssText); put('length', d.style.length); put('names', [...d.style].join(' '));
  const c = getComputedStyle(d);
  for (const n of names) {
    put('get ' + n, d.style.getPropertyValue(n)); put('prio ' + n, d.style.getPropertyPriority(n)); put('computed ' + n, c.getPropertyValue(n));
  }
  return out;
})"""


def names_of(text):
    """The property names a declaration block is asked for."""
    plain = re.sub(r"\([^()]*(\([^()]*\))*[^()]*\)|\"[^\"]*\"|'[^']*'|\{[^}]*\}", "", text)
    names = []
    for piece in plain.split(";"):
        if ":" not in piece:
            continue
        n = piece.split(":")[0].strip()
        n = n if n.startswith("--") else n.lower()
        if re.fullmatch(r"-?-?[-a-zA-Z0-9_]+", n) and n not in names:
            names.append(n)
    for n in list(names):
        for a in ALONG:
            if n.startswith(a + "-") and a not in names:
                names.append(a)
    if "var(" in text:
        # what a longhand of such a shorthand says, and the shorthands round it
        more = {"border": ["border-top-width", "border-top", "border-bottom", "border-width", "border-style"], "margin": ["margin-top", "margin-left"], "padding": ["padding-top", "padding-left"],
                "background": ["background-color", "background-image"], "font": ["font-size", "line-height"], "flex": ["flex-grow", "flex-basis"], "gap": ["row-gap", "column-gap"]}
        for n in list(names):
            names += [m for m in more.get(n.split("-")[0], []) if m not in names]
    return names[:12]


def all_cases():
    decls, sheets = textcases.cases()
    return [["D", d, names_of(d)] for d in decls] + [["R", s, []] for s in sheets]


BLANK = "document.open(); document.write('<!DOCTYPE html><html><head></head><body></body></html>'); document.close(); 1"


def start_edge():
    from edge import Edge
    e = Edge(800, 600)
    e.s.settimeout(30)
    e.eval(BLANK)
    return e


def stop_edge(e):
    if e is None:
        return
    try:
        e.s.settimeout(3)
        e.close()
    finally:
        if e.p.poll() is None:
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(e.p.pid)], capture_output=True)


def answers(cases, fresh):
    """Edge's answers, asked in small lots; each lot is stored at once. A case Edge does not answer is named and left out."""
    store = HERE / "data" / "text.json.gz"
    have = json.loads(gzip.decompress(store.read_bytes())) if store.exists() else {}
    keys = [hashlib.sha1(json.dumps([EDGE, c]).encode()).hexdigest()[:16] for c in cases]

    def save():
        store.write_bytes(gzip.compress(json.dumps({k: have[k] for k in keys if k in have}, separators=(",", ":")).encode(), 9, mtime=0))

    todo = [(k, c) for k, c in zip(keys, cases) if fresh or k not in have]
    lots = [todo[i:i + 40] for i in range(0, len(todo), 40)]
    e, lost = None, 0
    try:
        while lots:
            part = lots.pop(0)
            try:
                e = e or start_edge()
                got = e.eval("(%s)(%s)" % (EDGE, json.dumps([c for _, c in part])))
                for (k, _), a in zip(part, got):
                    have[k] = a
                save()
            except (OSError, RuntimeError) as x:
                stop_edge(e)
                e = None
                if len(part) > 1:
                    lots = [[one] for one in part] + lots
                else:
                    lost += 1
                    have[part[0][0]] = None
                    print("     Edge gives no answer (%s): %r" % (type(x).__name__, part[0][1][1][:200]))
                    save()
                if lost > 8:
                    break
    finally:
        stop_edge(e)
    return [have.get(k) for k in keys]


def ours(exe, work, cases):
    lines = ["%s %s %s" % (k, run.word(t), " ".join(run.word(n) for n in names)) for k, t, names in cases]
    out, start, stopped = [None] * len(cases), 0, []
    while start < len(cases):
        f = work / "text.txt"
        f.write_text("\n".join(lines[start:]) + "\n", encoding="utf8", newline="\n")
        r = subprocess.run([str(exe), "text", str(f)], capture_output=True, encoding="utf8", errors="replace", timeout=300)
        at = None
        for l in r.stdout.split("\n"):
            if l.startswith("CASE "):
                at = start + int(l[5:])
                out[at] = {}
            elif "\t" in l and at is not None:
                k, v = l.split("\t", 1)
                out[at][k] = v
        if "DONE" in r.stdout or at is None:
            break
        stopped.append((at, r.stderr[-200:]))
        start = at + 1
    return out, stopped


def esc(v):
    return v.replace("\t", " ").replace("\n", "\\n").replace("\r", "")


def check(exe, work, fresh, verbose, only):
    cases = [c for c in all_cases() if only in c[1]]
    edge = answers(cases, fresh)
    got, stopped = ours(exe, work, cases)
    total, good, by, shown, whole = collections.Counter(), collections.Counter(), collections.defaultdict(list), 0, 0
    for c, e, o in zip(cases, edge, got):
        o = o or {}
        if e is None:
            continue
        fine = True
        for k, v in e:
            kind = c[0] + " " + (k.split(" ")[0] if c[0] == "D" else k.split(" ")[-1])
            total[kind] += 1
            a = o.get(k)
            if a == esc(v):
                good[kind] += 1
            else:
                fine = False
                by[kind].append((c[1], k, a, v))
        whole += fine
    for kind in sorted(total):
        print("     %-12s %5d of %5d" % (kind, good[kind], total[kind]))
        for text, k, a, v in by[kind][: None if verbose else 0]:
            print("         %r %s\n              ours %r\n              Edge %r" % (text[:200], k, a, v))
    for at, what in stopped:
        print("FAIL harness stopped at case %d %r %s" % (at, cases[at][1][:200], what))
    n, m = sum(good.values()), sum(total.values())
    floor = 0.91   # what is equal today; raise it with the serializer, never lower it
    ok = not stopped and n >= floor * m
    print("%s text as Edge writes it: %d of %d answers equal (%.3f %%), %d of %d cases" % ("ok  " if ok else "FAIL", n, m, 100 * n / max(m, 1), whole, len(cases)))
    return 0 if ok else 1


if __name__ == "__main__":
    a = sys.argv
    if "--edge" in a:
        # only ask Edge: light, needs no turn and no harness
        got = answers(all_cases(), "--fresh" in a)
        print("%d of %d cases answered" % (sum(x is not None for x in got), len(got)))
        sys.exit(0)
    work = pathlib.Path(a[a.index("--work") + 1])
    only = a[a.index("--only") + 1] if "--only" in a else ""
    n = check(work / "t.exe", work, "--fresh" in a, "-v" in a, only)
    print("ALL GOOD" if not n else "%d FAILED" % n)
    sys.exit(n)
