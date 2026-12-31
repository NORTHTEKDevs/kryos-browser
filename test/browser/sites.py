"""sites.py [--exe FILE] [--shots] [--proof] [name ...]: opens the real sites of spec/sites.txt, one ordinary visit each, and tries what the
list says. A site is good when its page is alive, has the wanted text and at least 40 words somebody can see, and the action works.
Pictures of all sites go to out/sites/<name>.bmp (--shots: also as PNG). Nothing about anybody is sent."""
import concurrent.futures as cf, os, pathlib, re, shutil, subprocess, sys, tempfile, time
here = pathlib.Path(__file__).resolve().parent; root = here.parents[1]; args = sys.argv[1:]; exe = root / "out/browser/Kryos Browser.exe"
if "--exe" in args: i = args.index("--exe"); exe = pathlib.Path(args[i + 1]).resolve(); del args[i:i + 2]
shots = "--shots" in args; proof = "--proof" in args; args = [a for a in args if a not in ("--shots", "--proof")]
sites = []
for l in (root / "spec/sites.txt").read_text(encoding="utf-8").splitlines():
    if l.strip() and l[0] != "#": c = [x.strip() for x in l.split(" | ")]; sites.append((*c[:3], c[3] if len(c) > 3 else ""))
for a in args:
    if a not in {s[0] for s in sites}: print(f"FAILED {a}: there is no such site"); sys.exit(1)
if args: sites = [s for s in sites if s[0] in args]
out = root / "out/sites"; out.mkdir(parents=True, exist_ok=True)
work = pathlib.Path(tempfile.mkdtemp(prefix="kb-sites-")); prog = work / "browser.exe"; shutil.copy(exe, prog)
# The text a person can see: of all nodes with a place, also in shadow trees; f: of these, what stands in the window without scrolling.
SEEN = ("eval (() => { let t = '', f = '', n = 0; const r = document.createRange(), go = p => { for (let c = p.firstChild; c; c = c.nextSibling) { "
        "if (c.nodeType == 3) { if (n < 30000 && c.data.trim()) { n++; r.selectNodeContents(c); const b = r.getBoundingClientRect(); if (b.width > 1 && b.height > 1) { t += ' ' + c.data; "
        "if (b.bottom > 0 && b.top < innerHeight && b.right > 0 && b.left < innerWidth) f += ' ' + c.data } } } "
        "else if (c.nodeType == 1 && !/^(script|style|noscript|template)$/.test(c.localName)) { if (c.shadowRoot) go(c.shadowRoot); go(c) } } }; if (document.body) go(document.body); "
        "const w = s => s.trim() ? s.trim().split(/\\s+/).length : 0; return 'SEE ' + JSON.stringify([document.title, w(f), w(t), %s, document.querySelectorAll('*').length]) })()")
# Some sites bring what counts a few seconds after the rest, or answer with a small page first that loads the real one (imdb):
# the look above is taken when the text and enough words are there, at the latest after 20 s.
SMALL = ("example", "google", "ddg-lite", "badssl", "practice-login", "practice-form", "todo-app", "todo-vue", "youtube")
LOOK = ("(() => { const w = %s; let n = %d; const has = s => s.toLowerCase().includes(w); let there = has(document.title + ' ' + location.href); const go = p => { for (let c = p.firstChild; c; c = c.nextSibling) { if (c.nodeType == 3) { if (c.data.trim()) { n -= c.data.trim().split(/\\s+/).length; there = there || has(c.data); if (there && n <= 0) return true } } "
        "else if (c.nodeType == 1 && !/^(script|style|noscript|template)$/.test(c.localName)) { if (c.shadowRoot && go(c.shadowRoot)) return true; if (go(c)) return true } } return false }; return !!document.body && (there && n <= 0 || go(document.body)) })()")
# A site that asks whether we are a robot has not shown itself: it says nothing about the browser. Never got around, and at most two may do so.
ROBOT = re.compile(r"^(let.s confirm you are human|just a moment\.*|access to this page has been denied\.?|robot or human\?|are you a robot\?|human verification)$", re.I)
def one(s):
    name, url, text, act = s; steps, _, want = act.partition("=>"); want = want.strip()
    has = lambda t: "(document.title + ' ' + t + ' ' + location.href).toLowerCase().includes(" + repr(t.lower()) + ")"
    L = ["window 1280 800", "go " + url, "idle 25000", "time idle", "wait 1500", "seek 20000 " + LOOK % (repr(text.lower()), 0 if name in SMALL else 40), SEEN % has(text).replace("+ t +", "+ t +"), "wait 200", f"shot {out.as_posix()}/{name}.bmp"]
    if steps.strip(): L += [x.strip() for x in steps.split(";")] + ["wait 1500", f"idle {45000 if proof else 15000}", "eval (() => { const t = document.body.innerText; return 'ACT ' + " + has(want) + " })()", "wait 200", f"shot {out.as_posix()}/{name}-2.bmp"]
    f = work / (name + ".txt"); f.write_text("\n".join(L), encoding="utf-8"); t = time.time()
    try: r = subprocess.run([str(prog), "--home", str(root / "out/browser"), "--folder", "none", "--test", str(f), *(["--log", "1000000"] if proof else [])], capture_output=True, timeout=120, creationflags=0x08000000); o = r.stdout.decode("utf-8", "replace"); end = r.returncode
    except subprocess.TimeoutExpired as e: o = (e.stdout or b"").decode("utf-8", "replace"); end = "never"
    (out / (name + ".txt")).write_text(o, encoding="utf-8"); why = []
    m = re.search(r"SEE (\[.*\])", o); idle = re.search(r"time (\d+) idle", o)
    if end != 0: why.append(f"ended with {end}")
    if not m: why.append("the page did not answer")
    else:
        import json
        try: title, front, words, there, nodes = json.loads(m[1])
        except ValueError: title, front, words, there, nodes = "?", 0, 0, False, 0
        if not there and ROBOT.match(title.strip()): return name, ["robot check"], 0, False, 0
        if not there: why.append("its text is not there")
        if words < 40 and name not in SMALL: why.append(f"only {words} words")
        elif front < 3 and name not in ("ddg-lite", "badssl"): why.append(f"only {front} words can be seen without scrolling")
        why = why and [*why, f"title {title!r}, {words} words, {front} in sight, {nodes} nodes"]
    # --proof: the page process compares every layout and picture that kept something with one from nothing
    wrong = [l for l in o.splitlines() if "WRONG" in l]
    if proof and wrong: why.append(f"{len(wrong)} times wrong: {wrong[0][:300]}")
    if steps.strip() and "ACT true" not in o: why.append("the action did not work")
    errors = len(re.findall(r"Uncaught", o))
    return name, why, int(idle[1]) / 1000 if idle else 0, "still busy" in o, errors
bad = 0; asked = []
with cf.ThreadPoolExecutor(int(os.environ.get("JOBS", 2))) as ex:
    for name, why, idle, busy, errors in ex.map(one, sites):
        if why == ["robot check"]:
            asked.append(name); print(f"none {name:16} asks whether we are a robot: not judged", flush=True); continue
        bad += bool(why); print(("FAIL " if why else "ok   ") + f"{name:16} {idle:5.1f} s{' busy' if busy else ''}{f', {errors} script errors' if errors else ''}" + ("  " + "; ".join(why) if why else ""), flush=True)
if shots:
    for f in [f for f in out.glob("*.bmp") if f.stem in {s[0] for s in sites} or f.stem[:-2] in {s[0] for s in sites}]: subprocess.run([sys.executable, str(root / "tools/bmp2png.py"), str(f)], stdout=subprocess.DEVNULL)
if len(asked) > 2: bad += len(asked)
print(("ALL GOOD" if not bad else f"{bad} of {len(sites)} FAILED") + (f", not judged: {' '.join(asked)}" if asked else "")); shutil.rmtree(work, ignore_errors=True); sys.stdout.flush(); os._exit(bool(bad))
