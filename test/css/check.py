# The style system against Edge.  python test/css/check.py [--fresh] [-v] [--only PREFIX]
import subprocess
import hashlib, gzip, json
import pathlib, shutil, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run, cases, large, dyn, dyncases

fails = 0


def sheets(rng, n):
    pieces = ["{", "}", "(", ")", "[", "]", ";", ":", ",", "@media", "@supports", "@layer", "@import", "@keyframes", "@font-face", "@property", "&", ">", "~", "+",
              "!important", "var(", "calc(", "url(", "\"", "'", "/*", "*/", "\\", "#", ".", "%", "px", "-", "--", ":not(", ":has(", ":is(", "::before", "\n", "\x00", "\u00e9", "\U0001f600", "1e999", "99999999999999999999", "rgb(", "color-mix(", "linear-gradient(", "repeat(", "attr(", "env(", " "]
    base = [p[1].split("<style>")[1].split("</style>")[0] for p in cases.pages() + large.pages() if "<style>" in p[1]]
    base = [b for b in base if len(b) > 40]
    base.append("; ".join("x { %s }" % d for d in ["margin: 1px 2px", "background: url(a) center / cover, linear-gradient(to right, red 10%, blue)", "font: italic bold 12px/2 a, serif",
                "grid-template: [a] 10px repeat(2, minmax(1px, 1fr)) / auto", "transform: translate(1px, 2%) rotate(3deg)", "transition: a 1s steps(3, end)", "content: counters(a, \".\") attr(b)", "width: calc((1px + 2%) * min(3, 4))", "clip-path: polygon(0 0, 1px 1px)"]))
    for i in range(n):
        s = base[rng.randrange(len(base))]
        a = rng.randrange(max(1, len(s) - 1))
        s = s[a:a + rng.randrange(20, 900)]
        for k in range(rng.randrange(1, 12)):
            p = rng.randrange(len(s) + 1)
            what = rng.randrange(4)
            if what == 0:
                s = s[:p] + rng.choice(pieces) * rng.choice([1, 1, 1, 3, 200]) + s[p:]
            elif what == 1:
                s = s[:p] + s[p + rng.randrange(1, 30):]
            elif what == 2:
                s = s[:p] + s[p:p + 40] * 3 + s[p:]
            else:
                s = s[:p]
        yield s[:6000]


def big_css(rng, size):
    out, n, i = [], 0, 0
    while n < size:
        i += 1
        r = rng.choice([".c%d { display: flex; margin: 0 auto %dpx; padding: 4px 8px; color: #%06x }" % (i % 700, i % 40, i * 977 % 16777216),
                        ".nav .c%d > a:hover, .btn-%d::after { background: linear-gradient(90deg, rgba(0,0,0,.1), transparent); border-radius: 4px; transition: all .2s ease }" % (i % 700, i),
                        "@media (min-width: %dpx) { .col-%d { width: calc(100%% / %d - var(--gap, 8px)); float: left } }" % (300 + i % 900, i, 1 + i % 12),
                        "#id%d, div.c%d[data-x=\"y\"] + p:nth-child(2n+1) { font: bold 14px/1.5 Arial, sans-serif; box-shadow: 0 1px 2px rgba(0,0,0,.2) }" % (i, i % 700)])
        out.append(r)
        n += len(r) + 1
    return "\n".join(out)


def rule_css(rng, n):
    out = [":root { --gap: 4px; --main: #336 }"]
    for i in range(n):
        c = i % 500
        out.append(rng.choice([".c%d { margin-left: %dpx }" % (c, i % 9), ".wrap .c%d { color: var(--main) }" % c, ".row > .c%d.item { padding: var(--gap) }" % c,
                               "section.c%d div span { border: 1px solid red }" % c, ".c%d:hover { background: #eee }" % c, "#s%d .item { width: 10px }" % (i % 90),
                               "li.c%d + li { top: 1px }" % c, "a.c%d::before { content: 'x' }" % c, "ul > li.c%d:first-child { height: 3px }" % c, ".c%d, .d%d p { line-height: 1.4 }" % (c, c)]))
    return "\n".join(out)


def extra(exe, work):
    global fails
    import random, subprocess, time
    rng = random.Random(7)
    f = work / "damaged.txt"
    f.write_text("\n".join(run.word(s) for s in sheets(rng, 1000)) + "\n", newline="\n")
    try:
        r = subprocess.run([str(exe), "damage", str(f)], capture_output=True, encoding="utf8", errors="replace", timeout=150)
        sent = sum(1 for line in f.read_text().split("\n") if len(line) > 1)
        ok = r.returncode == 0 and ("DONE %d " % sent) in r.stdout
        note = r.stdout[-200:] + r.stderr[-400:]
    except subprocess.TimeoutExpired:
        ok, note = False, "did not end in 150 s"
    print("%s 1000 damaged sheets: %s" % ("ok  " if ok else "FAIL", note.strip()))
    fails += not ok
    a, b = work / "big.css", work / "rules.css"
    a.write_text(big_css(rng, 1048576), newline="\n")
    b.write_text(rule_css(rng, 5000), newline="\n")
    try:
        r = subprocess.run([str(exe), "speed", str(a), str(b)], capture_output=True, encoding="utf8", errors="replace", timeout=150)
        ok = "DONE" in r.stdout
        print(r.stdout.strip())
        note = r.stderr[-400:]
    except subprocess.TimeoutExpired:
        ok, note = False, "did not end in 150 s"
    print("%s speed run %s" % ("ok  " if ok else "FAIL", note.strip()))
    fails += not ok


# The same 3,000 elements restyled 1,000 times: the style memory stops growing.
def memory_check(exe, work):
    global fails
    import random, subprocess
    f = work / "rules.css"
    if not f.exists():
        f.write_text(rule_css(random.Random(7), 5000), newline="\n")
    try:
        r = subprocess.run([str(exe), "memory", str(f), "1000"], capture_output=True, encoding="utf8", errors="replace", timeout=900)
        seen = {int(w[1]): (int(w[3]), int(w[5]), int(w[7])) for w in (l.split() for l in r.stdout.split("\n")) if w[:1] == ["memory"]}
        ok = 100 in seen and 1000 in seen and seen[1000][0] <= seen[100][0] and seen[1000][2] >= 2900 * 1000
        note = "after 100: %s, after 1000: %s (styles, document, computed)" % (seen.get(100), seen.get(1000)) + r.stderr[-400:]
    except subprocess.TimeoutExpired:
        ok, note = False, "did not end in 900 s"
    print("%s memory of 1000 restyles %s" % ("ok  " if ok else "FAIL", note))
    fails += not ok


# Animations held still part of the way through show interpolation and timing.
ANIM_PROPS = "opacity color background-color max-width margin-left transform translate scale rotate box-shadow text-shadow filter font-weight visibility letter-spacing border-top-width".split()


def anim_page():
    frames = [("opacity: 0", "opacity: 1"), ("color: red; background-color: rgba(0,0,255,0.2)", "color: blue; background-color: rgba(0,255,0,1)"),
        ("max-width: 100px; margin-left: 0px", "max-width: 300px; margin-left: 40px"), ("max-width: 10%", "max-width: 200px"),
        ("transform: none", "transform: translate(100px, 50%) rotate(90deg) scale(2)"), ("transform: translateX(10px) rotate(10deg)", "transform: translateX(30px) rotate(50deg)"),
        ("transform: rotate(45deg)", "transform: translate(10px, 20px) scale(2)"), ("translate: 0px 0px; scale: 1; rotate: 0deg", "translate: 20px 40px; scale: 3; rotate: 180deg"),
        ("box-shadow: none", "box-shadow: 10px 20px 30px 5px black"), ("text-shadow: 1px 1px red", "text-shadow: 5px 9px 4px blue, 2px 2px green"),
        ("filter: blur(0px)", "filter: blur(10px) brightness(3)"), ("font-weight: 100; visibility: hidden", "font-weight: 900; visibility: visible"),
        ("letter-spacing: 0px; border-top: 2px solid", "letter-spacing: 8px; border-top: 12px solid")]
    timing = ["linear", "ease", "ease-in", "ease-out", "ease-in-out", "cubic-bezier(.2,-0.5,.8,1.5)", "steps(4)", "steps(3, jump-start)",
        "steps(5, jump-none)", "steps(2, jump-both)", "step-start", "linear(0, 0.25 25%, 1)"]
    css, body, n = [], [], 0
    for i, (a, b) in enumerate(frames):
        css.append("@keyframes k%d { from { %s } to { %s } }" % (i, a, b))
    css.append("@keyframes m { 0% { opacity: 0 } 25%, 75% { opacity: 1 } 100% { opacity: 0.5; max-width: 50px } }")
    for i in range(len(frames)):
        for k, at in enumerate((0.1, 0.5, 0.83)):
            css.append("#a%d { animation: k%d 1s %s -%ss paused }" % (n, i, timing[(i + k * 5) % len(timing)], at))
            body.append('<div id="a%d">x</div>' % n)
            n += 1
    for extra in ["m 1s linear -0.1s", "m 1s linear -0.5s", "m 1s linear -0.9s", "m 1s linear -1.25s 2", "m 1s linear -1.25s 2 reverse", "m 1s linear -1.25s 3 alternate",
                  "m 1s linear -1.25s 3 alternate-reverse", "m 1s linear -3s", "m 1s linear -3s forwards", "m 1s linear -3s 2.5 forwards", "m 1s linear 5s", "m 1s linear 5s backwards",
                  "m 1s linear -0.3s, k0 1s linear -0.8s"]:
        css.append("#a%d { animation: %s; animation-play-state: paused }" % (n, extra))
        body.append('<div id="a%d">x</div>' % n)
        n += 1
    return "<!DOCTYPE html><style>%s</style><body>%s" % ("\n".join(css), "".join(body))


def anim_check(exe, work, fresh, verbose):
    global fails
    keep, hide = run.DUMP, "document.documentElement.style.setProperty('display', 'none', 'important');"
    assert hide in keep
    run.DUMP = keep.replace(hide, "").replace("if (values.length) values[0][2][P.indexOf('display')] = rootDisplay;", "")
    dumps = run.answers([("anim", anim_page())], ANIM_PROPS, HERE / "data" / "anim.json.gz", fresh)
    run.DUMP = keep
    got, done, tail = run.ours(exe, work, dumps, ANIM_PROPS)
    good, total, bad = run.compare(dumps, got, ANIM_PROPS)
    share = 100.0 * good / max(1, total)
    ok = done and share >= 98
    print("%s animated values equal: %d of %d (%.3f %%)" % ("ok  " if ok else "FAIL", good, total, share))
    fails += not ok
    for p, l in sorted(bad.items(), key=lambda x: -len(x[1]))[: None if verbose else 12]:
        print("     %-18s %4d  e.g. ours %r Edge %r" % (p, len(l), l[0][3], l[0][4]))


# The matching sets of many selectors against Edge's querySelectorAll. The attribute
# flag "s" is left out: we take it, Edge calls the selector invalid.
QUERY_PAGE = """<!DOCTYPE html><html lang="en-GB"><head><title>q</title></head><body class="page" data-x="Ab-cd ef">
<div id="main" class="a b"><h1>t</h1><p class="a">one</p><p>two <span>s</span><em></em></p><p class="c" lang="fr">three</p>
<ul><li class="on">1</li><li>2</li><li class="on">3</li><li>4</li><li class="on">5</li></ul></div>
<form><input type="text" required value="v"><input type="checkbox" checked><input type="radio" name="r"><input disabled><input readonly placeholder="p">
<select><option selected>a</option><option>b</option></select><textarea></textarea><button>go</button><fieldset disabled><input></fieldset></form>
<section dir="rtl"><article><h2>h</h2><a href="#x">l</a><a>nl</a></article><aside></aside></section><table><tr><td>1</td><td>2</td></tr></table></body></html>"""
SELECTORS = """* p div p .a p.a #main #main>p div p div>p div~form h1+p h1~p ul>li li+li li~li.on [data-x] [data-x="Ab-cd_ef"] [data-x^=Ab] [data-x$=ef] [data-x*=b-c]
[data-x~=ef] [lang|=en] [data-x="ab-cd_ef"i] [type=CHECKBOX] li:first-child li:last-child li:nth-child(2n+1) li:nth-child(even) li:nth-last-child(2)
li:nth-child(-n+3) li:nth-child(2_of_.on) li:nth-last-child(1_of_.on) p:first-of-type p:last-of-type p:nth-of-type(2) span:only-child em:empty aside:empty :root body>:not(div)
:not(p,div,li) :is(h1,h2) :where(ul,ol)>li div:has(>ul) p:has(span) :has(+form) section:has(a[href]) li:not(.on) .a.b .a,.c input:checked input:disabled input:enabled
:required :optional input:read-only input:read-write :placeholder-shown option:checked :default :indeterminate :link :any-link :visited a:not([href]) p:lang(fr) :lang(en)
:dir(rtl) :dir(ltr) :defined fieldset:disabled :valid :invalid P DIV.a tr>td:first-child table>tbody>tr div>>p p:: :foo p:hover .1 [x div> >p a::before ::selection :not() :is() li:nth-child() svg|a *|p |p"""


def query_check(exe, work, fresh):
    global fails
    import subprocess
    sels = [s.replace("_", " ") for s in SELECTORS.split()] + ["div p", "#main > p", "div > p ~ ul li"]
    cache = HERE / "data" / "query.json.gz"
    key = hashlib.sha1((QUERY_PAGE + "\n".join(sels)).encode()).hexdigest()
    have = json.loads(gzip.decompress(cache.read_bytes())) if cache.exists() else {}
    if fresh or have.get("key") != key:
        from edge import Edge
        e = Edge(800, 600)
        try:
            e.load(QUERY_PAGE)
            have = e.eval(run.DUMP % json.dumps(["display"]))
            e.load(QUERY_PAGE)
            have["found"] = e.eval("""(() => { const all = [document.documentElement, ...document.documentElement.querySelectorAll('*')];
                return %s.map(s => { try { return Array.from(document.querySelectorAll(s), n => all.indexOf(n)); } catch (x) { return null; } }); })()""" % json.dumps(sels))
        finally:
            e.close()
        have = {"key": key, "lines": have["lines"], "found": have["found"]}
        cache.write_bytes(gzip.compress(json.dumps(have, separators=(",", ":")).encode(), 9, mtime=0))
    f = work / "query.txt"
    f.write_text("\n".join(have["lines"] + ["END"] + [run.word(s) for s in sels]) + "\n", newline="\n")
    r = subprocess.run([str(exe), "query", str(f)], capture_output=True, encoding="utf8", errors="replace", timeout=60)
    got = [l for l in r.stdout.split("\n") if l.startswith("Q")]
    want = ["Q invalid" if w is None else " ".join(["Q"] + [str(i) for i in w]) for w in have["found"]]
    wrong = [(s, g, w) for s, g, w in zip(sels, got, want) if g != w]
    ok = "DONE" in r.stdout and len(got) == len(want) and len(wrong) <= len(sels) * 0.02
    print("%s selectors equal to querySelectorAll: %d of %d" % ("ok  " if ok else "FAIL", len(want) - len(wrong), len(want)))
    fails += not ok
    for s, g, w in wrong:
        print("     %-28s ours %s Edge %s" % (s, g[:60], w[:60]))


def values_check(exe, work, fresh, verbose, only):
    global fails
    props = run.names(exe)
    pages = [p for p in cases.pages() + large.pages() if p[0].startswith(only)]
    cache = HERE / "data" / "edge.json.gz" if not only else work / "part.json.gz"
    dumps = run.answers(pages, props, cache, fresh)
    got, done, tail = run.ours(exe, work, dumps, props)
    if not done:
        print("FAIL harness stopped:", tail)
        fails += 1
    good, total, bad = run.compare(dumps, got, props)
    share = 100.0 * good / max(1, total)
    print("%s values equal: %d of %d (%.3f %%)" % ("ok  " if share >= 98 else "FAIL", good, total, share))
    fails += share < 98
    for p, l in sorted(bad.items(), key=lambda x: -len(x[1]))[: None if verbose else 25]:
        name, tag, w, have, want = l[0]
        print("     %-28s %5d  e.g. %s <%s>%s ours %r Edge %r" % (p, len(l), name, tag, ["", "::before", "::after"][w], have, want))


# one turn at a time can run one group: --group build,values
GROUPS = "build values anim query extra dyn shadow inc text memory".split()


def main():
    global fails
    fresh = "--fresh" in sys.argv
    verbose = "-v" in sys.argv
    only = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else ""
    keep = "--work" in sys.argv
    work = pathlib.Path(sys.argv[sys.argv.index("--work") + 1]) if keep else pathlib.Path(tempfile.mkdtemp(prefix="kb-css-"))
    groups = sys.argv[sys.argv.index("--group") + 1].split(",") if "--group" in sys.argv else GROUPS
    exe = work / "t.exe"
    if "build" in groups or not exe.exists():
        exe = run.build(work)
    if "values" in groups:
        values_check(exe, work, fresh, verbose, only)
    if "anim" in groups:
        anim_check(exe, work, fresh, verbose)
    if "query" in groups:
        query_check(exe, work, fresh)
    if "extra" in groups:
        extra(exe, work)
    if "dyn" in groups:
        fails += dyn.check(exe, work, dyncases.cases(), HERE / "data" / "dyn.json.gz", fresh, verbose)
    # shadow trees: against Edge, and partial restyle against full restyle
    for name, args in (("shadow", ["shadow.py"]), ("inc", ["inc.py", "--runs", "600"]), ("text", ["text.py"])):
        if name not in groups:
            continue
        r = subprocess.run([sys.executable, str(HERE / args[0]), "--work", str(work)] + args[1:] + (["--fresh"] if fresh and name == "shadow" else []), capture_output=True, encoding="utf8", errors="replace", timeout=900)
        print("\n".join(l for l in r.stdout.split("\n") if l and l not in ("ALL GOOD",) and not l.endswith(" FAILED")))
        fails += r.returncode != 0
    if "memory" in groups:
        memory_check(exe, work)
    if not keep:
        shutil.rmtree(work, ignore_errors=True)
    print("ALL GOOD" if not fails else "%d FAILED" % fails)
    sys.exit(1 if fails else 0)


main()
