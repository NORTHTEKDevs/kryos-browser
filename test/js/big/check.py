# Scripts far larger than hand-written ones: the bundles of big sites have functions with hundreds of thousands of names.
# Each part is made here, run by the engine and must print "ok". `python -X utf8 test/js/big/check.py [exe]`
import subprocess, sys, os, tempfile, time

N = 70000   # more than fits into 16 bits
def names():
    s = ["function f(o, got) {"]
    for i in range(N): s.append(f"got.push(o.p{i % 9});")
    s.append("got.push(o.last, o.first, globalOne, globalTwo, o.m().k);")
    s.append("o.p0 = 100; o.last = 200; globalOne = 300; globalThree = 400;")
    s.append("return [o.p0, o.p1, o.last, o.first, globalOne, globalTwo, globalThree].join(); }")
    s.append("var globalOne = 1, globalTwo = 2, globalThree = 3;")
    s.append("var o = { p0: 0, p1: 1, p2: 2, p3: 3, p4: 4, p5: 5, p6: 6, p7: 7, p8: 8, last: 'l', first: 'f', m() { return { k: 'k' }; } }, got = [];")
    s.append(f"var r = f(o, got), bad = 0; for (var i = 0; i < {N}; i++) if (got[i] !== i % 9) bad++;")
    s.append(f"is(bad, 0); is(got.slice({N}).join(), 'l,f,1,2,k'); is(r, '100,1,200,f,300,2,400');")
    s.append("got = []; o = { first: 'F', last: 'L', p0: 0, p1: 1, p2: 2, p3: 3, p4: 4, p5: 5, p6: 6, p7: 7, p8: 8, m: o.m }; f(o, got);")
    s.append(f"is(got.slice({N}).join(), 'L,F,300,2,k');")
    return s
def different():
    s = ["var o = {"] + [f"q{i}: {i}," for i in range(N)] + ["};", "var sum = 0;", "(function () {"]
    s += [f"sum += o.q{i};" for i in range(N)]
    s += ["})();", f"is(sum, {N * (N - 1) // 2}); is(Object.keys(o).length, {N});"]
    return s
def texts():
    s = ["function f() { var l = [];"] + [f"l.push('t{i}', {i}.5);" for i in range(N)] + ["return l; }"]
    s += [f"var l = f(), bad = 0; for (var i = 0; i < {N}; i++) if (l[2 * i] !== 't' + i || l[2 * i + 1] !== i + 0.5) bad++; is(bad, 0); is(l.length, {2 * N});"]
    return s
def inner():
    s = ["(function () { var all = {"] + [f"{i}: function (a) {{ return a + {i}; }}," for i in range(N)] + ["};"]
    s += [f"var bad = 0; for (var i = 0; i < {N}; i += 7) if (all[i](1) !== i + 1) bad++; is(bad, 0); }})();"]
    return s
def ways():
    s = ["function f(x) { switch (x) {"] + [f"case {i}: r = {i} * 2; break;" for i in range(N)] + ["default: r = -1; } return r; }", "var r, bad = 0;"]
    s += [f"for (var i = {N - 50}; i < {N}; i++) if (f(i) !== 2 * i) bad++; is(bad, 0); is(f('x'), -1);"]
    s += ["function g(x) { for (;;) { try { if (x) {"] + [f"h({i});" for i in range(N)] + ["continue; } return n; } finally { x = false; } } }", f"var n = 0; function h(i) {{ n += i; }} is(g(true), {N * (N - 1) // 2});"]
    return s
def long():
    s = ["var a = 1, t = a" + " + a" * 5000 + "; is(t, 5001);", "var c = 0; " + "".join(f"if (c === {i + 1}) c = -1; else " for i in range(1200)) + "c = 'end'; is(c, 'end');"]
    s += ["var l = [" + ",".join(str(i) for i in range(200000)) + "]; is(l.length, 200000); is(l[199999], 199999);"]
    s += ["var v = " + "(" * 400 + "7" + ")" * 400 + "; is(v, 7);", "var " + ",".join(f"v{i} = {i}" for i in range(3000)) + "; is(v2999, 2999);"]
    s += ["(function () { let " + ",".join(f"w{i} = {i}" for i in range(3000)) + "; is(w2999 + w0 + w1500, 4499); is((() => w2998 + w1)(), 2999); })();"]
    return s
head = "var fails = 0; function is(a, b) { if (a !== b) { fails++; print('is ' + a + ', not ' + b); } }\n"
exe = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "out/run.exe")
bad = 0
with tempfile.TemporaryDirectory(prefix="kb-big-") as d:
    jobs = []
    for f in (names, different, texts, inner, ways, long):
        p = os.path.join(d, f.__name__ + ".js")
        open(p, "w", encoding="utf-8", newline="\n").write(head + "\n".join(f()) + "\nif (!fails) print('ok');\n")
        t = time.time()
        try:
            r = subprocess.run([exe, p], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
            out, end = "\n".join(l for l in r.stdout.splitlines() if not l.startswith("start ")).strip(), r.returncode
        except subprocess.TimeoutExpired: out, end = "took longer than 60 s", 1
        good = out.splitlines()[-1:] == ["ok"] and end == 0
        if not good: bad += 1
        print(f"{'ok  ' if good else 'FAIL'} {f.__name__} {os.path.getsize(p) >> 10} KB, {time.time() - t:.1f} s" + ("" if good else f": exit {end}, {out[-300:]} {r.stderr[-300:]}"), flush=True)
print("ALL GOOD" if not bad else f"{bad} FAILED")
sys.exit(bad != 0)
