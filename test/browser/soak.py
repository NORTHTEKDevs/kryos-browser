"""soak.py --exe EXE [--minutes N] [--exe2 OTHER]: one browser kept busy for minutes.

The cases of test/browser/cases that only go to pages, wait, click, type and ask are played one after the other
in ONE browser, round after round, for N minutes (default 10), with a new tab opened and closed now and then. Every
second the memory of the browser and of all its page processes is read. It fails when the browser stops, when a
round does not end, or when the mean memory of the last round is more than a quarter above that of the second.
With --exe2 the same is done for a second program and the two are put side by side."""
import os, pathlib, re, shutil, subprocess, sys, tempfile, threading, time
here = pathlib.Path(__file__).resolve().parent; root = here.parent.parent; sys.path.insert(0, str(here)); import server
args = sys.argv[1:]
def opt(name, default=None):
    if name in args: i = args.index(name); v = args[i + 1]; del args[i:i + 2]; return v
    return default
exe, exe2, minutes = opt("--exe", str(root / "out/browser/t.exe")), opt("--exe2"), float(opt("--minutes", "10"))
EASY = {"window", "go", "idle", "wait", "until", "eval", "click", "key", "type", "seek", "ebar", "tabs", "set"}
def body(f, port, out):
    lines = []
    for l in f.read_text(encoding="utf-8").splitlines():
        l = l.replace("$P", str(port)).replace("$O", out.as_posix()).replace("$T", here.as_posix())
        if not l or l[0] in "#=~!": continue
        w = l.split()[0]
        if w not in EASY: return None
        if w not in ("window", "set", "tabs"): lines.append(l)
    return lines
def memory(name):
    """Private bytes of every process running the program file of that name, and how many there are."""
    r = subprocess.run(["powershell", "-NoProfile", "-Command", f"$p = Get-Process -Name '{name}' -ErrorAction SilentlyContinue; if ($p) {{ '{{0}} {{1}}' -f (($p | Measure-Object PrivateMemorySize64 -Sum).Sum), $p.Count }} else {{ '0 0' }}"], capture_output=True, text=True, creationflags=0x08000000)
    a = (r.stdout.split() + ["0", "0"])[:2]; return int(a[0]), int(a[1])
def soak(exe):
    srv = server.start(); port = srv.server_address[1]; srv.handle_error = lambda *a: None   # a browser that leaves a page cuts its connections
    work = pathlib.Path(tempfile.mkdtemp(prefix="kb-soak-")); name = "soak%d" % os.getpid(); prog = work / (name + ".exe"); shutil.copy(exe, prog); keep = work / "keep"; keep.mkdir()
    cases = [(f.stem, body(f, port, work)) for f in sorted((here / "cases").glob("*.txt")) if re.fullmatch(r"[a-z0-9]+", f.stem)]
    cases = [(n, b) for n, b in cases if b and any(l.startswith("go ") for l in b)]
    # about 2.5 seconds a case: as many rounds as fill the time, each round ends by saying so
    rounds = max(3, int(minutes * 60 / (len(cases) * 2.5)) + 1); lines = ["window 900 700"]
    for r in range(rounds):
        for i, (n, b) in enumerate(cases):
            if i % 7 == 3: lines += ["do newtab", "wait 100"]
            lines += b
            if i % 7 == 5: lines += ["do close", "wait 100"]
        lines += [f"eval 'round {r + 1} of {rounds}'"]
    (work / "soak.txt").write_text("\n".join(lines), encoding="utf-8")
    samples = []; stop = threading.Event()
    def watch():
        t0 = time.time()
        while not stop.wait(1.0): samples.append((time.time() - t0, *memory(name)))
    th = threading.Thread(target=watch, daemon=True); th.start(); t0 = time.time(); limit = minutes * 60 * 3 + 120
    try: r = subprocess.run([str(prog), "--home", str(root / "out/browser"), "--folder", str(keep), "--test", str(work / "soak.txt")], capture_output=True, timeout=limit, creationflags=0x08000000); out = r.stdout.decode("utf-8", "replace"); code = r.returncode
    except subprocess.TimeoutExpired as e: out = (e.stdout or b"").decode("utf-8", "replace"); code = "did not end"
    stop.set(); th.join(3); srv.shutdown(); took = time.time() - t0
    done = len(re.findall(r"round \d+ of \d+", out)); last = out.strip().splitlines()[-1:] or [""]
    # the rounds take the same time each: the mean memory of every round, the first left out (things are made once)
    live = [s for s in samples if s[1] > 0]; per = max(len(live) // rounds, 1); peak = max((s[1] for s in live), default=0) / 2**20
    means = [sum(s[1] for s in live[i * per:(i + 1) * per]) / per / 2**20 for i in range(rounds)]
    ok = code == 0 and last[0] == "done" and done == rounds and means[-1] <= means[1] * 1.25 + 16
    print(f"{pathlib.Path(exe).name}: {len(cases)} cases x {rounds} rounds in {took:.0f} s, {done} rounds ended, last line {last[0]!r}, ended with {code}")
    print(f"   memory of all its processes, mean of each round in MB: {' '.join('%.0f' % m for m in means)}; highest {peak:.0f} MB; most processes at once {max((s[2] for s in live), default=0)}")
    shutil.rmtree(work, ignore_errors=True); return ok, took, peak, means
res = [soak(exe)] + ([soak(exe2)] if exe2 else [])
print("ALL GOOD" if all(r[0] for r in res) else "FAILED"); sys.exit(0 if all(r[0] for r in res) else 1)
