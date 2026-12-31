# Network layer tests.  python test/net/check.py [live]
import json, os, pathlib, re, shutil, subprocess, sys, tempfile, time, concurrent.futures as cf

here = pathlib.Path(__file__).resolve().parent
root = here.parent.parent
sys.path[:0] = [str(here), str(here.parent)]
import kb

tmp = pathlib.Path(tempfile.mkdtemp(prefix="kbnet"))
failed = 0


def check(name, ok, detail=""):
    global failed
    if ok:
        print("ok   " + name)
    else:
        failed += 1
        print("FAIL " + name + "  " + ascii(detail)[:600])


def build(name, main, files=None):
    d = tmp / name
    (d / "src").mkdir(parents=True)
    shutil.copy(root / "kryos.toml", d / "kryos.toml")
    for f in (root / "src").glob("*.kry"):
        if f.name not in ("main.kry", "web.kry") and (files is None or f.name in files):
            shutil.copy(f, d / "src" / f.name)
    shutil.copy(here / main, d / "src" / "main.kry")
    if files is None:
        subprocess.run([sys.executable, str(here / "threadfix.py"), str(d / "src")], check=True)
        (d / "res").mkdir()
        for f in ("suffix.txt", "brotli.bin"):
            shutil.copy(root / "res" / f, d / "res" / f)
    r = kb.build(d, "t.exe")
    if not (d / "t.exe").exists() or r.returncode:
        print(r.stdout[-4000:], r.stderr[-4000:])
        print("1 FAILED")
        sys.exit(1)
    return d


class R:
    def __init__(self, f):
        self.id, self.status = int(f[1]), int(f[2])
        self.url, self.error, self.flags = f[3], f[4], f[5]
        self.size, self.sum = int(f[6]), int(f[7])
        self.body = bytes.fromhex(f[8])
        self.headers = dict(x.split("=", 1) for x in f[9].split("\x01") if "=" in x)
        self.file = f[10]
        self.proto = f[13] if len(f) > 13 else ""

    def __repr__(self):
        return "<%d %d %s %r %s size=%d %r>" % (self.id, self.status, self.url, self.error, self.flags, self.size, self.body[:120])


def total(b):
    s = 0
    for c in b:
        s = (s * 31 + c) % 1000003
    return s


def ask(url, method="GET", kind=0, top="", frm="", redirect=0, cache=0, creds=1, file="", headers="", body=""):
    return "\t".join(["ask", method, url, str(kind), top, frm, str(redirect), str(cache), str(creds), file, headers, body])


def run(d, lines, timeout=60):
    f = tempfile.NamedTemporaryFile("w", delete=False, dir=tmp, suffix=".txt", newline="\n", encoding="utf8")
    f.write("\n".join(lines) + "\n")
    f.close()
    t = time.time()
    p = subprocess.run([str(d / "t.exe"), f.name], cwd=d, capture_output=True, timeout=timeout)
    out = p.stdout.decode("utf8", "replace").split("\n")
    res = {"R": {}, "C": [], "L": [], "P": [], "raw": out, "code": p.returncode, "err": p.stderr.decode("utf8", "replace")[-800:], "time": time.time() - t}
    for l in out:
        f = l.rstrip("\r").split("\t")
        if f[0] == "R" and len(f) >= 11:
            r = R(f)
            res["R"][r.id] = r
        elif f[0] == "C":
            res["C"].append(f[1] if len(f) > 1 else "")
        elif f[0] == "L":
            res["L"].append(f[1].split("\x01") if len(f) > 1 and f[1] else [])
        elif f[0] == "P":
            res["P"].append((int(f[1]), int(f[2])))
    return res


if __name__ == "__main__":
    t0 = time.time()
    if sys.argv[1:] == ["live"]:
        import live
        live.main(build("t", "main.kry"))
        sys.exit(0)
    import cases
    with cf.ThreadPoolExecutor(3) as ex:
        a = ex.submit(build, "t", "main.kry")
        b = ex.submit(build, "u", "urlmain.kry", ("url.kry", "raw.kry"))
        d, u = a.result(), b.result()
    with cf.ThreadPoolExecutor(8) as ex:
        jobs = {ex.submit(g, d if g is not cases.urls else u): g.__name__ for g in cases.ALL}
        for j in cf.as_completed(jobs):
            try:
                for name, ok, detail in j.result():
                    check(jobs[j] + ": " + name, ok, detail)
            except Exception as e:
                import traceback
                check(jobs[j], False, traceback.format_exc()[-500:])
    shutil.rmtree(tmp, ignore_errors=True)
    print("%.1f s" % (time.time() - t0))
    print("ALL GOOD" if not failed else "%d FAILED" % failed)
    sys.exit(1 if failed else 0)
