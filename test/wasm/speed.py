# How fast WebAssembly runs: our interpreter, our script engine doing the same work, node.
#   sh test/wasm/build.sh out/wasm/run.exe ; python -X utf8 test/wasm/speed.py
# A "step" is one instruction of the module as written (not of our inner code).
import os, pathlib, subprocess, sys
here = pathlib.Path(__file__).resolve().parent; root = here.parent.parent
sys.path.insert(0, str(here))
from asm import module
exe = pathlib.Path(os.environ.get("RUN", str(root / "out/wasm/run.exe")))
work = root / "out/wasm/speed"
def count(text):
    w = text.split(); return sum(1 for x in w if x[0].isalpha() and x not in ("end",))
def loop(body): return "block loop local.get 1 local.get 0 i32.ge_s br_if 1 " + body + " local.get 1 i32.const 1 i32.add local.set 1 br 0 end end"
INT = "local.get 2 i32.const 31 i32.mul local.get 1 i32.add local.get 2 i32.const 7 i32.shr_u i32.xor local.set 2"
FLT = "local.get 2 f64.const 0.999999 f64.mul local.get 1 f64.convert_i32_s f64.const 0.5 f64.mul f64.add local.set 2"
MEM = "local.get 1 i32.const 1023 i32.and i32.const 2 i32.shl local.tee 3 local.get 3 i32.load local.get 1 i32.add i32.store local.get 3 i32.load local.get 2 i32.add local.set 2"
CALL = "local.get 2 local.get 1 call 1 local.set 2"
LOOPS = {   # name: (module, turns, steps of one turn, the same in script)
    "int":   (module([("run", "i32", "i32", "i32 i32", loop(INT) + " local.get 2")]), 30_000_000, count(loop(INT)) - 2,
              "function run(n){var h=0;for(var i=0;i<n;i++)h=(Math.imul(h,31)+i^(h>>>7))|0;return h}"),
    "float": (module([("run", "i32", "f64", "i32 f64", loop(FLT) + " local.get 2")]), 20_000_000, count(loop(FLT)) - 2,
              "function run(n){var h=0;for(var i=0;i<n;i++)h=h*0.999999+i*0.5;return h}"),
    "memory": (module([("run", "i32", "i32", "i32 i32 i32", loop(MEM) + " local.get 2")], memory=1), 20_000_000, count(loop(MEM)) - 2,
              "function run(n){var m=new Int32Array(16384),h=0;for(var i=0;i<n;i++){var a=i&1023;m[a]=m[a]+i|0;h=h+m[a]|0}return h}"),
    "call":  (module([("run", "i32", "i32", "i32 i32", loop(CALL) + " local.get 2"),
                      ("", "i32 i32", "i32", "", "local.get 0 local.get 1 i32.add")]), 10_000_000, count(loop(CALL)) - 2 + 3,
              "function add(a,b){return a+b|0}function run(n){var h=0;for(var i=0;i<n;i++)h=add(h,i);return h}"),
}
def measure(cmd, name, text):
    work.mkdir(parents=True, exist_ok=True)
    p = work / (name + ".js"); p.write_text(text, encoding="utf8", newline="\n")
    r = subprocess.run(cmd + [str(p)], capture_output=True, timeout=600, creationflags=0x4000)
    out = r.stdout.decode("utf8", "replace").split("\n")[0].split()
    if len(out) != 2: raise SystemExit(f"{name}: {r.stdout[:500]} {r.stderr[:500]}")
    return float(out[0]), out[1]
def main():
    bad = 0
    print(f"{'loop':8}{'steps':>9}{'ours':>9}{'M steps/s':>11}{'our script':>12}{'times':>7}{'node':>8}")
    say = "var out = typeof print === 'function' ? print : console.log;\n"
    for name, (mod, turns, steps, script) in LOOPS.items():
        timed = "var t = Date.now(), v = run(%d); out((Date.now() - t) + ' ' + v);" % turns
        wasm = say + f"var run = new WebAssembly.Instance(new WebAssembly.Module(new Uint8Array({list(mod)}))).exports.run;\n" + timed
        ours, a = measure([str(exe)], name + "-w", wasm)
        js, b = measure([str(exe)], name + "-s", say + script + "\n" + timed)
        node, c = measure(["node"], name + "-n", wasm)
        total = turns * steps
        rate = total / ours / 1000
        print(f"{name:8}{total // 1000000:>8}M{ours:>7.0f}ms{rate:>11.0f}{js:>10.0f}ms{js / ours:>7.1f}{node:>6.0f}ms")
        if a != c or a != b: print(f"FAIL {name}: results {a} / script {b} / node {c}"); bad += 1
    # the real program: llhttp parses the same request again and again
    data = list((here / "real/llhttp.wasm").read_bytes())
    text = (here / "real/llhttp.js").read_text(encoding="utf8")
    program = say + f"var BYTES = new Uint8Array({data});\n" + text.split("out(parse(")[0] + (
        "var req = 'GET /index.html HTTP/1.1\\r\\nHost: example.org\\r\\nAccept: */*\\r\\nUser-Agent: test\\r\\n\\r\\n';\n"
        "var t = Date.now(), v = ''; for (var j = 0; j < 20000; j++) v = parse(req, 1, 1000); out((Date.now() - t) + ' ' + v.split(' ').join(''));")
    ours, a = measure([str(exe)], "llhttp-w", program)
    node, c = measure(["node"], "llhttp-n", program)
    print(f"llhttp.wasm, 20000 requests with its script around it: ours {ours:.0f} ms, node {node:.0f} ms")
    if a != c: print(f"FAIL llhttp: {a} / node {c}"); bad += 1
    print("ALL GOOD" if not bad else f"{bad} FAILED")
    return 1 if bad else 0
sys.exit(main())
