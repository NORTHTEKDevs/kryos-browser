# A very small assembler for the test programs: functions as words of instructions -> a binary module.
import struct
OPS = {"unreachable": 0x00, "nop": 0x01, "else": 0x05, "end": 0x0B, "return": 0x0F, "drop": 0x1A, "select": 0x1B,
       "i32.eqz": 0x45, "i64.eqz": 0x50, "catch_all": 0x19, "ref.is_null": 0xD1}
def _run(first, names): 
    for k, n in enumerate(names.split()): OPS[n] = first + k
for t, a, b in (("i32", 0x46, 0x67), ("i64", 0x51, 0x79)):
    _run(a, " ".join(f"{t}.{n}" for n in "eq ne lt_s lt_u gt_s gt_u le_s le_u ge_s ge_u".split()))
    _run(b, " ".join(f"{t}.{n}" for n in "clz ctz popcnt add sub mul div_s div_u rem_s rem_u and or xor shl shr_s shr_u rotl rotr".split()))
for t, a, b in (("f32", 0x5B, 0x8B), ("f64", 0x61, 0x99)):
    _run(a, " ".join(f"{t}.{n}" for n in "eq ne lt gt le ge".split()))
    _run(b, " ".join(f"{t}.{n}" for n in "abs neg ceil floor trunc nearest sqrt add sub mul div min max copysign".split()))
_run(0xA7, "i32.wrap_i64 i32.trunc_f32_s i32.trunc_f32_u i32.trunc_f64_s i32.trunc_f64_u i64.extend_i32_s i64.extend_i32_u i64.trunc_f32_s i64.trunc_f32_u i64.trunc_f64_s i64.trunc_f64_u f32.convert_i32_s f32.convert_i32_u f32.convert_i64_s f32.convert_i64_u f32.demote_f64 f64.convert_i32_s f64.convert_i32_u f64.convert_i64_s f64.convert_i64_u f64.promote_f32 i32.reinterpret_f32 i64.reinterpret_f64 f32.reinterpret_i32 f64.reinterpret_i64 i32.extend8_s i32.extend16_s i64.extend8_s i64.extend16_s i64.extend32_s")
MEM = {}
for k, n in enumerate("i32.load i64.load f32.load f64.load i32.load8_s i32.load8_u i32.load16_s i32.load16_u i64.load8_s i64.load8_u i64.load16_s i64.load16_u i64.load32_s i64.load32_u i32.store i64.store f32.store f64.store i32.store8 i32.store16 i64.store8 i64.store16 i64.store32".split()): MEM[n] = 0x28 + k
INDEXED = {"br": 0x0C, "br_if": 0x0D, "call": 0x10, "return_call": 0x12, "local.get": 0x20, "local.set": 0x21, "local.tee": 0x22,
           "throw": 0x08, "rethrow": 0x09, "catch": 0x07, "delegate": 0x18, "global.get": 0x23, "global.set": 0x24, "table.get": 0x25, "table.set": 0x26, "ref.func": 0xD2}
T = {"v128": 0x7B, "i32": 0x7F, "i64": 0x7E, "f32": 0x7D, "f64": 0x7C, "funcref": 0x70, "externref": 0x6F}
def u(n):
    o = bytearray()
    while True:
        b = n & 127; n >>= 7
        if n: o.append(b | 128)
        else: o.append(b); return bytes(o)
def s(n):
    o = bytearray()
    while True:
        b = n & 127; n >>= 7
        if (n == 0 and not b & 64) or (n == -1 and b & 64): o.append(b); return bytes(o)
        o.append(b | 128)
def code(text):
    w = text.split(); o = bytearray(); i = 0
    def nxt():
        nonlocal i
        i += 1; return w[i - 1]
    while i < len(w):
        n = nxt()
        if n in OPS: o.append(OPS[n])
        elif n == "v128.zero": o += bytes([0xFD, 12]) + bytes(16)
        elif n.startswith("v:"): o.append(0xFD); o += u(int(n[2:]))   # a vector instruction by number
        elif n.startswith("vm:"): o.append(0xFD); o += u(int(n[3:])) + u(0) + u(0)   # one that reaches memory
        elif n in INDEXED: o.append(INDEXED[n]); o += u(int(nxt()))
        elif n in ("block", "loop", "if", "try"):
            o.append({"block": 2, "loop": 3, "if": 4, "try": 6}[n]); t = w[i] if i < len(w) else ""
            if t.startswith(":"): i += 1; o.append(T[t[1:]])
            else: o.append(0x40)
        elif n in MEM: o.append(MEM[n]); o += u(0); o += u(int(w[i][1:]) if i < len(w) and w[i].startswith("+") else 0); i += 1 if i < len(w) and w[i].startswith("+") else 0
        elif n == "br_table":
            ls = []
            while i < len(w) and w[i].isdigit(): ls.append(int(nxt()))
            o.append(0x0E); o += u(len(ls) - 1) + b"".join(u(x) for x in ls)
        elif n in ("call_indirect", "return_call_indirect"): o.append(0x11 if n == "call_indirect" else 0x13); o += u(int(nxt())) + u(0)
        elif n == "i32.const": o.append(0x41); o += s((int(nxt(), 0) + 2**31) % 2**32 - 2**31)
        elif n == "i64.const": o.append(0x42); o += s((int(nxt(), 0) + 2**63) % 2**64 - 2**63)
        elif n == "f32.const": o.append(0x43); o += struct.pack("<f", float(nxt()))
        elif n == "f64.const": o.append(0x44); o += struct.pack("<d", float(nxt()))
        elif n == "memory.size": o += bytes([0x3F, 0])
        elif n == "memory.grow": o += bytes([0x40, 0])
        elif n == "memory.copy": o += bytes([0xFC, 10, 0, 0])
        elif n == "memory.fill": o += bytes([0xFC, 11, 0])
        else: raise ValueError("unknown instruction " + n)
    return bytes(o)
def vec(items): return u(len(items)) + b"".join(items)
def name(t): b = t.encode(); return u(len(b)) + b
def module(funcs, imports=(), memory=0, table=0, globals=(), elems=(), data=(), tags=()):
    """funcs: (export name or "", params, results, locals, text); imports: (mod, name, params, results);
    globals: (type, mutable, constant text); elems: function numbers from 0; data: (offset, bytes)."""
    types = []
    def ty(p, r):
        k = bytes([0x60]) + vec([bytes([T[x]]) for x in p.split()]) + vec([bytes([T[x]]) for x in r.split()])
        if k not in types: types.append(k)
        return types.index(k)
    imps = [name(m) + name(n) + b"\x00" + u(ty(p, r)) for m, n, p, r in imports]
    fts = [u(ty(f[1], f[2])) for f in funcs]
    tagged = [b"\x00" + u(ty(p, "")) for p in tags]
    exports = [name(f[0]) + b"\x00" + u(len(imports) + k) for k, f in enumerate(funcs) if f[0]]
    if memory: exports.append(name("mem") + b"\x02\x00")
    bodies = []
    for _, p, r, loc, text in funcs:
        b = vec([u(1) + bytes([T[x]]) for x in loc.split()]) + code(text) + b"\x0B"
        bodies.append(u(len(b)) + b)
    out = bytearray(b"\0asm\x01\0\0\0")
    def sec(i, b): out.extend(bytes([i]) + u(len(b)) + b)
    sec(1, vec(types))
    if imps: sec(2, vec(imps))
    sec(3, vec(fts))
    if table: sec(4, vec([b"\x70\x00" + u(table)]))
    if memory: sec(5, vec([b"\x00" + u(memory)]))
    if tags: sec(13, vec(tagged))
    if globals: sec(6, vec([bytes([T[t], int(m)]) + code(c) + b"\x0B" for t, m, c in globals]))
    sec(7, vec(exports))
    if elems: sec(9, vec([b"\x00" + code("i32.const 0") + b"\x0B" + vec([u(x) for x in elems])]))
    sec(10, vec(bodies))
    if data: sec(11, vec([b"\x00" + code(f"i32.const {a}") + b"\x0B" + u(len(d)) + d for a, d in data]))
    return bytes(out)
