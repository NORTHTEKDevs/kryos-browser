# Own WebAssembly programs run in our engine and in node, and damaged modules.
#   sh test/wasm/build.sh out/wasm/run.exe ; python -X utf8 test/wasm/check.py
#   RUN=exe  MANGLED=n (damaged modules, 1000)  SEED=n
import concurrent.futures as cf, json, os, pathlib, random, subprocess, sys
here = pathlib.Path(__file__).resolve().parent; root = here.parent.parent
sys.path.insert(0, str(here))
from asm import module
exe = pathlib.Path(os.environ.get("RUN", str(root / "out/wasm/run.exe")))
work = root / "out/wasm/check"
HEAD = """var out = typeof print === 'function' ? print : console.log;
function show(v) { return typeof v === 'bigint' ? v + 'n' : Object.is(v, -0) ? '-0' : Array.isArray(v) ? '[' + v.map(show).join(',') + ']' : String(v); }
function t(f) { try { out(show(f())); } catch (e) { out('threw ' + e.constructor.name); } }
function make(bytes, imports) { return new WebAssembly.Instance(new WebAssembly.Module(new Uint8Array(bytes)), imports).exports; }
"""
def loop(body): return "block loop " + body + " br 0 end end"
INTS = [
    ("fib", "i32", "i32", "", "local.get 0 i32.const 2 i32.lt_s if :i32 local.get 0 else local.get 0 i32.const 1 i32.sub call 0 local.get 0 i32.const 2 i32.sub call 0 i32.add end"),
    ("sum", "i32", "i32", "i32 i32", loop("local.get 1 local.get 0 i32.ge_s br_if 1 local.get 2 local.get 1 i32.mul local.get 1 i32.xor i32.const 7 i32.rotl local.set 2 local.get 1 i32.const 1 i32.add local.set 1") + " local.get 2"),
    ("sum64", "i32", "i64", "i32 i64", loop("local.get 1 local.get 0 i32.ge_s br_if 1 local.get 2 local.get 1 i64.extend_i32_s i64.const 0x9E3779B97F4A7C15 i64.mul i64.add i64.const 13 i64.rotl local.set 2 local.get 1 i32.const 1 i32.add local.set 1") + " local.get 2"),
    ("div", "i32 i32", "i32", "", "local.get 0 local.get 1 i32.div_s"),
    ("rem", "i32 i32", "i32", "", "local.get 0 local.get 1 i32.rem_s"),
    ("udiv64", "i64 i64", "i64", "", "local.get 0 local.get 1 i64.div_u"),
    ("srem64", "i64 i64", "i64", "", "local.get 0 local.get 1 i64.rem_s"),
    ("bits", "i32", "i32", "", "local.get 0 i32.clz local.get 0 i32.ctz i32.add local.get 0 i32.popcnt i32.add local.get 0 i32.extend8_s i32.add"),
    ("cmp", "i32 i32", "i32", "", "local.get 0 local.get 1 i32.lt_u local.get 0 local.get 1 i32.lt_s i32.const 1 i32.shl i32.or local.get 0 local.get 1 i32.ge_u i32.const 2 i32.shl i32.or"),
    ("sw", "i32", "i32", "", "block block block local.get 0 br_table 0 1 2 end i32.const 10 return end i32.const 20 return end i32.const 30"),
    ("swap", "i32 i64", "i64 i32", "", "local.get 1 local.get 0"),
    ("sel", "i32", "i32", "", "i32.const 4 i32.const 5 local.get 0 select"),
    ("deep", "i32", "i32", "", "local.get 0 call 12"),
    ("count", "i32 i32", "i32", "", "local.get 0 i32.eqz if local.get 1 return end local.get 0 i32.const 1 i32.sub local.get 1 i32.const 1 i32.add return_call 13"),
]
INT_JS = """var e = make(B);
t(()=>e.fib(20)); t(()=>e.sum(100000)); t(()=>e.sum64(100000)); t(()=>e.div(7,-2)); t(()=>e.div(1,0)); t(()=>e.div(-2147483648,-1));
t(()=>e.rem(-2147483648,-1)); t(()=>e.rem(-7,3)); t(()=>e.udiv64(-1n,7n)); t(()=>e.udiv64(1n,0n)); t(()=>e.srem64(-9223372036854775808n,-1n));
for (var x of [0,1,-1,128,65536,-2147483648]) t(()=>e.bits(x));
for (var p of [[1,2],[-1,1],[1,-1],[5,5]]) t(()=>e.cmp(p[0],p[1]));
for (var i of [0,1,2,3,-1]) t(()=>e.sw(i));
t(()=>e.swap(3,4n)); t(()=>e.sel(0)); t(()=>e.sel(9)); t(()=>e.deep(1e8)); t(()=>e.count(1000000,0));
"""
FLOATS = [
    ("ops", "f64 f64", "f64", "", "local.get 0 local.get 1 f64.min local.get 0 local.get 1 f64.max f64.add local.get 0 f64.sqrt f64.add local.get 1 f64.nearest f64.add"),
    ("f32", "f32 f32", "f32", "", "local.get 0 local.get 1 f32.mul local.get 0 f32.add local.get 1 f32.div"),
    ("sat", "f64", "i32", "", "local.get 0 i32.trunc_f64_s"),
    ("tr64", "f32", "i64", "", "local.get 0 i64.trunc_f32_u"),
    ("conv", "i64", "f32", "", "local.get 0 f32.convert_i64_u"),
    ("conv2", "i64", "f64", "", "local.get 0 f64.convert_i64_s"),
    ("bits", "f64", "i64", "", "local.get 0 f64.neg i64.reinterpret_f64"),
    ("mandel", "f64 f64", "i32", "f64 f64 f64 i32", loop("local.get 5 i32.const 1000 i32.ge_s br_if 1 local.get 2 local.get 2 f64.mul local.get 3 local.get 3 f64.mul f64.add f64.const 4 f64.gt br_if 1 local.get 2 local.get 2 f64.mul local.get 3 local.get 3 f64.mul f64.sub local.get 0 f64.add local.set 4 f64.const 2 local.get 2 f64.mul local.get 3 f64.mul local.get 1 f64.add local.set 3 local.get 4 local.set 2 local.get 5 i32.const 1 i32.add local.set 5") + " local.get 5"),
]
FLOAT_JS = """var e = make(B);
for (var p of [[1.5,-2.5],[0,-0],[-0,0],[4,2.5],[NaN,1],[1e300,-1e300]]) t(()=>e.ops(p[0],p[1]));
for (var p of [[1.1,2.2],[1e38,10],[0,0],[-1,0]]) t(()=>e.f32(p[0],p[1]));
for (var x of [1.9,-1.9,2147483647,2147483648,-2147483648.5,NaN,Infinity]) t(()=>e.sat(x));
for (var x of [0,-0.5,-1,3e9,1.8e19,1.9e19]) t(()=>e.tr64(x));
for (var x of [0n,1n,-1n,0x20000001000001n,9223372036854775807n]) { t(()=>e.conv(x)); t(()=>e.conv2(x)); }
t(()=>e.bits(1.5)); t(()=>e.mandel(-0.5,0.5)); t(()=>e.mandel(0.3,0.6));
"""
MEMS = [
    ("sieve", "i32", "i32", "i32 i32 i32", "i32.const 0 i32.const 0 local.get 0 memory.fill i32.const 2 local.set 1 " +
     loop("local.get 1 local.get 0 i32.ge_s br_if 1 local.get 1 i32.load8_u i32.eqz if local.get 3 i32.const 1 i32.add local.set 3 local.get 1 local.get 1 i32.add local.set 2 " +
          loop("local.get 2 local.get 0 i32.ge_s br_if 1 local.get 2 i32.const 1 i32.store8 local.get 2 local.get 1 i32.add local.set 2") +
          " end local.get 1 i32.const 1 i32.add local.set 1") + " local.get 3"),
    ("put", "i32 i64", "", "", "local.get 0 local.get 1 i64.store +3"),
    ("get", "i32", "i64", "", "local.get 0 i64.load +1"),
    ("s16", "i32", "i32", "", "local.get 0 i32.load16_s i32.const 100000 i32.mul local.get 0 i32.load8_s i32.add"),
    ("copy", "i32 i32 i32", "", "", "local.get 0 local.get 1 local.get 2 memory.copy"),
    ("grow", "i32", "i32", "", "local.get 0 memory.grow i32.const 1000 i32.mul memory.size i32.add"),
    ("f", "i32 f32", "f32", "", "local.get 0 local.get 1 f32.store +7 local.get 0 f32.load +7"),
]
MEM_JS = """var e = make(B); var u = () => new Uint8Array(e.mem.buffer);
t(()=>e.sieve(65536)); t(()=>e.put(100, -2n)); t(()=>e.get(102)); t(()=>e.s16(103)); t(()=>Array.from(u().slice(100,116)));
t(()=>e.copy(104, 100, 12)); t(()=>Array.from(u().slice(100,120))); t(()=>e.copy(102, 104, 12)); t(()=>Array.from(u().slice(100,120)));
t(()=>e.get(65535)); t(()=>e.get(65527)); t(()=>e.get(-1)); t(()=>e.put(65530, 1n)); t(()=>e.copy(65530, 0, 7)); t(()=>e.copy(70000, 0, 0));
var old = e.mem.buffer; t(()=>e.grow(2)); t(()=>old.byteLength); t(()=>e.mem.buffer.byteLength); t(()=>e.grow(100000)); t(()=>e.f(65536, 1.1));
t(()=>new Uint32Array(e.mem.buffer)[16385]);
"""
CALLS = [
    ("add", "i32 i32", "i32", "", "local.get 0 local.get 1 i32.add"),
    ("sub", "i32 i32", "i32", "", "local.get 0 local.get 1 i32.sub"),
    ("other", "i64", "i64", "", "local.get 0"),
    ("apply", "i32 i32 i32", "i32", "", "local.get 1 local.get 2 local.get 0 call_indirect 1"),
    ("g", "i32", "i32", "", "global.get 0 local.get 0 i32.add global.set 0 global.get 0"),
    ("back", "i32", "i32", "", "local.get 0 call 0 i32.const 1 i32.add"),
    ("rec", "i32", "i32", "", "local.get 0 call 7"),
]
CALL_JS = """var depth = 0;
var e = make(B, {m: {js: x => { if (x > 0) return e.back(x - 1); if (x < 0) throw new TypeError('no'); return 100; }}});
for (var k of [0,1,2,3,-1]) t(()=>e.apply(k, 30, 12));
t(()=>e.g(5)); t(()=>e.g(-7)); t(()=>e.back(10)); t(()=>e.back(-1)); t(()=>e.add('3', {valueOf: () => 4})); t(()=>e.add(1n, 1)); t(()=>e.other(1));
t(()=>e.rec(1)); t(()=>e.other(12345678901234567890n)); t(()=>e.add.length + ' ' + e.apply.name);
"""
# the older exception instructions; tags: 0 (i32), 1 (), 2 (i32 i64)
def thrown(k): return f"local.get 0 i32.const {k} i32.eq if "
THROWER = ("", "i32", "i32", "", thrown(1) + "i32.const 100 throw 0 end " + thrown(2) + "throw 1 end " + thrown(3) + "i32.const 7 i64.const 9 throw 2 end " + thrown(4) + "unreachable end local.get 0")
EH = [
    THROWER,
    ("one", "i32", "i32", "", "try :i32 local.get 0 call 0 catch 0 i32.const 1 i32.add catch 2 i32.wrap_i64 i32.add catch_all i32.const -1 end"),
    ("again", "i32", "i32", "", "try :i32 try :i32 local.get 0 call 0 catch 0 drop rethrow 0 catch_all rethrow 0 end catch 0 i32.const 1000 i32.add catch_all i32.const 55 end"),
    ("over", "i32", "i32", "", "try :i32 try :i32 try :i32 local.get 0 call 0 delegate 1 catch_all i32.const 111 end catch 0 i32.const 2000 i32.add catch_all i32.const 222 end"),
    ("out", "i32", "i32", "", "try :i32 try :i32 try :i32 local.get 0 call 0 delegate 2 catch_all i32.const 111 end catch_all i32.const 222 end"),
    ("under", "i32", "i32", "", "i32.const 10 try :i32 i32.const 20 local.get 0 call 0 i32.add catch 0 catch 2 i32.wrap_i64 i32.add catch_all i32.const 3 end i32.add"),
    ("leave", "i32", "i32", "", "block :i32 try local.get 0 call 0 drop catch 0 br 1 catch_all end i32.const 5 end"),
    ("carry", "i32", "i32", "", "try :i32 local.get 0 call 0 catch 0 local.get 0 br_if 0 drop i32.const 3 catch_all i32.const 4 end"),
    ("inside", "i32", "i32", "", "try :i32 try :i32 i32.const 1 throw 0 catch 0 drop try :i32 local.get 0 call 0 catch_all rethrow 1 end end catch 0 i32.const 500 i32.add catch_all i32.const 600 end"),
    ("ret", "i32", "i32", "", "try local.get 0 call 0 drop catch 0 return catch_all end i32.const 8"),
    ("none", "i32", "i32", "", "try :i32 local.get 0 call 0 end"),
    ("loops", "i32", "i32", "i32 i32", "block loop local.get 1 local.get 0 i32.ge_s br_if 1 try i32.const 1 call 0 drop catch 0 local.get 2 i32.add local.set 2 end local.get 1 i32.const 1 i32.add local.set 1 br 0 end end local.get 2"),
]
EH_JS = """var e = make(B);
for (var n of ['one','again','over','out','under','leave','carry','inside','ret','none'])
  for (var k = 0; k < 5; k++) t(()=>n + ' ' + k + ' ' + e[n](k));
t(()=>e.loops(1000));
"""
# vectors through locals, globals, calls, blocks, select and exceptions; the results are read from memory
def i4(a): return f"{a} v:17 "   # i32x4.splat
def at(k): return f"i32.const {k * 16} "
VEC = [
    ("", "v128 v128", "v128", "", "local.get 0 local.get 1 v:174"),   # i32x4.add
    ("", "i32 v128 v128", "v128", "", "local.get 0 i32.eqz if local.get 1 return end local.get 0 i32.const 1 i32.sub local.get 1 local.get 2 call 0 local.get 2 return_call 1"),
    ("", "v128", "i32", "", "local.get 0 throw 0"),
    ("run", "i32", "", "v128 v128", at(0) + "local.get 1 vm:11 " + i4("local.get 0") + "local.set 1 " + i4("i32.const 5") + "local.set 2 "
        + at(1) + "local.get 1 local.get 2 call 0 vm:11 "
        + at(2) + "i32.const 100 local.get 1 local.get 2 call 1 vm:11 "
        + at(3) + "local.get 1 local.get 2 local.get 0 i32.const 1 i32.and select vm:11 "
        + "local.get 1 global.set 0 " + at(4) + "global.get 0 vm:11 "
        + at(5) + "block :v128 local.get 2 local.get 0 br_if 0 drop local.get 1 end vm:11 "
        + at(6) + "try :v128 local.get 1 call 2 drop local.get 2 catch 0 end vm:11 "
        ),
]
VEC_JS = """var e = make(B); var u = () => new Int32Array(e.mem.buffer);
for (var k of [0,1,7,-2]) { t(()=>e.run(k)); t(()=>Array.from(u().slice(0,28))); }
"""
def programs():
    yield "ints", module(INTS), INT_JS
    yield "floats", module(FLOATS), FLOAT_JS
    yield "exceptions", module(EH, tags=("i32", "", "i32 i64")), EH_JS
    yield "vectors", module(VEC, memory=1, globals=[("v128", True, "v128.zero")], tags=("v128",)), VEC_JS
    yield "memory", module(MEMS, memory=1), MEM_JS
    yield "calls", module(CALLS, imports=[("m", "js", "i32", "i32")], table=3, globals=[("i32", True, "i32.const 2")], elems=[1, 2, 3]), CALL_JS
def real():
    b = (here / "real/llhttp.wasm").read_bytes()
    return "llhttp", b, "var BYTES = new Uint8Array(B);\n" + (here / "real/llhttp.js").read_text(encoding="utf8")
def run(cmd, path):
    try: r = subprocess.run(cmd + [str(path)], capture_output=True, timeout=120, creationflags=0x4000)
    except subprocess.TimeoutExpired: return ["HANGS"], -1
    out = r.stdout.decode("utf8", "replace").replace("\r", "").strip("\n").split("\n")
    return [l for l in out if not l.startswith("start ")], r.returncode
def write(n, text):
    work.mkdir(parents=True, exist_ok=True)
    p = work / n; p.write_text(text, encoding="utf8", newline="\n"); return p
def mangle(rng, b):
    b = bytearray(b)
    for _ in range(rng.choice((1, 1, 1, 2, 4))):
        k = rng.randrange(8, len(b)); how = rng.randrange(6)
        if how == 0: b[k] ^= 1 << rng.randrange(8)
        elif how == 1: b[k] = rng.choice((0, 1, 0x0B, 0x7F, 0x7E, 0x80, 0xFF, 0x40))
        elif how == 2: b[k] = rng.randrange(256)
        elif how == 3: del b[k:k + rng.choice((1, 2, 8))]
        elif how == 4: b[k:k] = bytes([rng.randrange(256)]) * rng.choice((1, 2, 5))
        else: b[k:k] = b"\xff\xff\xff\xff\x0f"
        if len(b) <= 9: break
    return bytes(b)
MANGLED_JS = """var n = 0;
for (var B of ALL) {
  var u = new Uint8Array(B), ok = WebAssembly.validate(u), how = '';
  if (ok) {
    try {
      var imports = {m: {js: x => x}};
      var e = new WebAssembly.Instance(new WebAssembly.Module(u), imports).exports;
      for (var k in e) if (typeof e[k] === 'function' && !/fib|sum|deep|count|mandel|sieve|back|rec|grow/.test(k)) {
        try { e[k](1, 2, 3); } catch (x) {} try { e[k](1n, 2n); } catch (x) {}
      }
      how = 'made';
    } catch (x) { how = x.constructor.name; }
  }
  out(n++ + ' ' + ok + ' ' + how);
}
out('done');
"""
def main():
    good = bad = 0
    def said(ok, name, more=""):
        nonlocal good, bad
        good += ok; bad += not ok
        print(("ok   " if ok else "FAIL ") + name + more)
    mods = []
    for name, b, js in [*programs(), real()]:
        if name != "llhttp": mods.append(b)
        p = write(name + ".js", HEAD + f"var B = {list(b)};\n" + js)
        ours, code = run([str(exe)], p); theirs, _ = run(["node"], p)
        diff = [f"line {k}: ours {a!r} node {c!r}" for k, (a, c) in enumerate(zip(ours, theirs)) if a != c]
        if len(ours) != len(theirs): diff.append(f"{len(ours)} lines, node {len(theirs)}: {ours[-3:]}")
        said(not diff and code == 0, f"{name}: {len(theirs)} results", "".join("\n     " + d for d in diff[:8]))
    total = int(os.environ.get("MANGLED", 1000)); rng = random.Random(int(os.environ.get("SEED", 1)))
    todo = [mangle(rng, mods[k % len(mods)]) for k in range(total)]
    batches = [todo[k:k + 50] for k in range(0, total, 50)]
    def one(k):
        p = write(f"mangled{k}.js", HEAD + f"var ALL = {json.dumps([list(b) for b in batches[k]])};\n" + MANGLED_JS)
        return run([str(exe)], p), run(["node"], p)
    died = []; stricter = []; looser = []; thrown = []; valid = 0
    with cf.ThreadPoolExecutor(3) as ex:
        for k, ((ours, code), (theirs, _)) in enumerate(ex.map(one, range(len(batches)))):
            if code != 0 or "done" not in ours: died.append(f"batch {k}: exit {code} after {len(ours)} lines {ours[-2:]}"); continue
            for a, c in zip(ours, theirs):
                if a == "done": break
                x, y = a.split(" "), c.split(" ")
                valid += x[1] == "true"
                if x[1] != y[1]: (looser if x[1] == "true" else stricter).append(f"{k * 50 + int(x[0])}")
                elif x[2:] != y[2:]: thrown.append(f"{k * 50 + int(x[0])}: ours {x[2]} node {y[2]}")
    said(not died, f"{total} damaged modules, none stops or hangs the engine ({valid} stayed valid)", "".join("\n     " + d for d in died[:6]))
    said(not looser, f"none accepted that node refuses", f" {looser[:12]}" if looser else "")
    said(not stricter, f"none refused that node accepts", f" {stricter[:12]}" if stricter else "")
    said(not thrown, f"instantiating ends the same way", "".join("\n     " + d for d in thrown[:6]))
    print("ALL GOOD" if not bad else f"{bad} FAILED")
    return 1 if bad else 0
sys.exit(main())
