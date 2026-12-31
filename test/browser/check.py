"""check.py [name ...] [--exe FILE]: runs the browser without a window through the lists in cases/ and compares.

A list is what src/htest.kry understands. A line `= text` says what the program has to print there,
`~ pattern` the same as a regular expression, `! text` what must appear nowhere. $P is the port of the
local server, $O a folder for what the case writes, $T this folder. name.1.txt, name.2.txt run one after
the other with one folder for what the browser keeps. A first line `# proof`: every picture put together from
parts is compared with one painted at once, and every layout that kept something with one made from nothing."""
import concurrent.futures as cf, os, pathlib, re, shutil, subprocess, sys, tempfile, time
here = pathlib.Path(__file__).resolve().parent; root = here.parents[1]
sys.path.insert(0, str(here)); sys.dont_write_bytecode = True
import server
args = sys.argv[1:]
exe = root / "out/browser/Kryos Browser.exe"
if "--exe" in args: i = args.index("--exe"); exe = pathlib.Path(args[i + 1]).resolve(); del args[i:i + 2]
srv = server.start(); port = srv.server_address[1]
work = pathlib.Path(tempfile.mkdtemp(prefix="kb-case-"))
# the program that runs is a copy: a new build may come meanwhile
prog = work / "browser.exe"; shutil.copy(exe, prog)


def one(name, parts):
    out = work / name; out.mkdir(); keep = out / "keep"; keep.mkdir(); bad = []; t = time.time()
    for f in parts:
        want, lines, never = [], [], []; proof = f.read_text(encoding="utf-8").startswith("# proof")
        for l in f.read_text(encoding="utf-8").splitlines():
            l = l.replace("$P", str(port)).replace("$O", out.as_posix()).replace("$T", here.as_posix())
            if l[:2] in ("= ", "~ ") or l in ("=", "~"): want.append((l[0], l[2:]))
            elif l[:2] == "! ": never.append(l[2:])
            else: lines.append(l)
        (out / f.name).write_text("\n".join(lines), encoding="utf-8")
        try: r = subprocess.run([str(prog), "--home", str(root / "out/browser"), "--folder", str(keep), *(["--log", "1000000"] if proof else []), "--test", str(out / f.name)], capture_output=True, timeout=120, creationflags=0x08000000, cwd=out)
        except subprocess.TimeoutExpired as e: bad.append(f"{f.name}: did not end; so far: " + (e.stdout or b"").decode("utf-8", "replace")[-600:]); break
        got = [l.rstrip() for l in r.stdout.decode("utf-8", "replace").splitlines()]
        tail = got.pop() if got else ""
        if tail != "done" or r.returncode: bad.append(f"{f.name}: ended with {r.returncode}, last line {tail!r} {r.stderr.decode('utf-8', 'replace')[-300:]}")
        got = [l for l in got if not l.startswith("time ")]
        if proof:
            bad += [f"{f.name}: {l}"[:400] for l in got if "proof WRONG" in l or "layout WRONG" in l][:6]
            if sum("proof good" in l for l in got) < 5: bad.append(f"{f.name}: hardly any picture was compared")
            got = [l for l in got if "proof " not in l and not re.search(r"layout (good|WRONG)|^net (h2|http/1\.1) [0-9]", l)]
        for i in range(max(len(want), len(got))):
            w, g = want[i] if i < len(want) else ("", None), got[i] if i < len(got) else None
            ok = g is not None and w[1] is not None and (g == w[1].rstrip() if w[0] == "=" else re.search(w[1], g) is not None)
            if not ok: bad.append(f"{f.name}, answer {i + 1}: wanted {w[1]!r}\n      got    {g!r}"); break
        for n in never:
            if any(n in g for g in got): bad.append(f"{f.name}: {n!r} must not appear")
    return name, bad, time.time() - t


cases = {}
for f in sorted((here / "cases").glob("*.txt")): cases.setdefault(f.name.split(".")[0], []).append(f)
for a in args:
    if a not in cases: print(f"FAILED {a}: there is no such case"); sys.stdout.flush(); os._exit(1)
if args: cases = {k: v for k, v in cases.items() if k in args}
wrong = 0
with cf.ThreadPoolExecutor(int(os.environ.get("JOBS", 3))) as ex:
    for name, bad, t in ex.map(lambda c: one(*c), cases.items()):
        wrong += bool(bad); print(("FAILED " if bad else "ok     ") + name + f"  {t:.1f} s")
        for b in bad: print("   " + b)
print("ALL GOOD" if not wrong else f"{wrong} of {len(cases)} FAILED")
if not wrong: shutil.rmtree(work, ignore_errors=True)
else: print("files in", work)
sys.stdout.flush(); os._exit(1 if wrong else 0)
