"""where.py [-watch WORD] MAP exe args ...
Runs a program built by us and all the processes it starts, and prints the call stack of every stop
(out of range, overflow, division by zero, broken memory) at the moment it happens.
-watch WORD: also every write to that word of a page's script heap by a function that does not keep the books
(j_alloc_slow, jr_clean ...): finds who overwrote it. Only until the heap grows for the first time."""
import bisect, ctypes as C, re, struct, sys, time
from ctypes import wintypes as W
word = -1
if sys.argv[1] == "-watch": word = int(sys.argv[2]); del sys.argv[1:3]
mapf, cmd = sys.argv[1], sys.argv[2:]
KEEP = {"j_alloc", "j_alloc_slow", "j_alloc_large", "j_gap", "jr_clean", "gc_sweep", "j_new_heap"}
k = C.WinDLL("kernel32", use_last_error=True)
class SI(C.Structure): _fields_ = [("cb", W.DWORD), ("a", C.c_void_p * 3), ("n", W.DWORD * 8), ("w", W.WORD * 2), ("r", C.c_void_p), ("i", W.HANDLE), ("o", W.HANDLE), ("e", W.HANDLE)]
class PI(C.Structure): _fields_ = [("p", W.HANDLE), ("t", W.HANDLE), ("pid", W.DWORD), ("tid", W.DWORD)]
class EV(C.Structure): _fields_ = [("code", W.DWORD), ("pid", W.DWORD), ("tid", W.DWORD), ("pad", W.DWORD), ("u", C.c_ubyte * 160)]
k.GetStdHandle.restype = W.HANDLE
k.ReadProcessMemory.argtypes = [W.HANDLE, C.c_void_p, C.c_void_p, C.c_size_t, C.c_void_p]
k.GetThreadContext.argtypes = k.SetThreadContext.argtypes = [W.HANDLE, C.c_void_p]
k.ContinueDebugEvent.argtypes = [W.DWORD, W.DWORD, W.DWORD]; k.CloseHandle.argtypes = [W.HANDLE]
mp = open(mapf).read()
syms = sorted((int(m[3], 16), m[2]) for m in re.finditer(r"^ ([0-9a-f]{4}:[0-9a-f]{8})\s+(\S+)\s+([0-9a-f]{16})", mp, re.M) if m[1].startswith("0001"))
pref = int(re.search(r"Preferred load address is ([0-9a-f]+)", mp)[1], 16); keys = [x for x, _ in syms]
stop = next(a for a, n in syms if n == "kryos_panic") - pref
first = next(a for a, n in syms if n == "j_alloc") - pref if word >= 0 else 0
raw = (C.c_ubyte * 1248)(); off = -C.addressof(raw) % 16
def ctx(t, flags): C.c_uint32.from_buffer(raw, off + 48).value = flags; return k.GetThreadContext(t, C.byref(raw, off))
class Proc:
    def __init__(self, h, base):
        self.h, self.base, self.threads, self.info, self.hit = h, base, {}, {}, 0; self.watch = 0
        d = self.read(base, 4096); pe = struct.unpack_from("<I", d, 60)[0]; self.size = struct.unpack_from("<I", d, pe + 24 + 56)[0]
        rva, n = struct.unpack_from("<II", d, pe + 24 + 112 + 24); self.pd = self.read(base + rva, n); self.pd = self.pd[:len(self.pd) // 12 * 12]
        self.at = [x[0] for x in struct.iter_unpack("<III", self.pd)]
    def read(self, at, n):
        b = C.create_string_buffer(n); g = C.c_size_t(); k.ReadProcessMemory(self.h, at, b, n, C.byref(g)); return b.raw[:g.value]
    def q(self, at): d = self.read(at, 8); return struct.unpack("<Q", d)[0] if len(d) == 8 else 0
    def codes(self, u):
        if u in self.info: return self.info[u]
        h = self.read(self.base + u, 4); n = h[2]; c = self.read(self.base + u + 4, (n + 1) // 2 * 4 + 12); out = []; i = 0
        while i < n:
            o, x = c[i * 2], c[i * 2 + 1]; op, inf = x & 15, x >> 4; w = lambda j: struct.unpack_from("<H", c, (i + j) * 2)[0]
            if op == 0: out.append((o, 0, inf, 0)); i += 1
            elif op == 1 and inf == 0: out.append((o, 1, 0, w(1) * 8)); i += 2
            elif op == 1: out.append((o, 1, 0, w(1) | w(2) << 16)); i += 3
            elif op == 2: out.append((o, 1, 0, inf * 8 + 8)); i += 1
            elif op == 3: out.append((o, 3, h[3] & 15, (h[3] >> 4) * 16)); i += 1
            elif op == 4: out.append((o, 4, inf, w(1) * 8)); i += 2
            elif op == 5: out.append((o, 4, inf, w(1) | w(2) << 16)); i += 3
            elif op in (8, 6): i += 2
            elif op in (9, 7): i += 3
            else: out.append((o, 10, inf, 0)); i += 1
        self.info[u] = (out, struct.unpack_from("<III", c, (n + 1) // 2 * 4)[2] if (h[0] >> 3) & 4 else None); return self.info[u]
    def stack(self, t):
        ctx(t, 0x100003); r = list(struct.unpack_from("<16Q", raw, off + 120)); rip = struct.unpack_from("<Q", raw, off + 248)[0]; st = []
        for _ in range(400):
            x = rip - self.base
            if not 0 <= x < self.size:
                if st: break
                rip = self.q(r[4]); r[4] += 8; st.append("(outside)"); continue
            i = bisect.bisect(keys, x + pref - (1 if st else 0)) - 1; st.append(f"{re.sub(r'17h[0-9a-f]{16}E', '', syms[i][1])}+{x + pref - keys[i]:x}")
            j = bisect.bisect(self.at, x) - 1
            if j >= 0:
                b, e, u = struct.unpack_from("<III", self.pd, j * 12)
                if x < e:
                    (codes, chain), here, whole = self.codes(u), x - b, False
                    while True:
                        for o, op, reg, v in codes:
                            if not whole and o > here: continue
                            if op == 0: r[reg] = self.q(r[4]); r[4] += 8
                            elif op == 1: r[4] += v
                            elif op == 3: r[4] = r[reg] - v
                            elif op == 4: r[reg] = self.q(r[4] + v)
                            else: r[4] = self.q(r[4] + 24 + 8 * reg)
                        if chain is None: break
                        codes, chain = self.codes(chain); whole = True
            rip = self.q(r[4]); r[4] += 8
        return st
    def arm(self, t):
        ctx(t, 0x100010); struct.pack_into("<QQ", raw, off + 72, self.base + (first if word >= 0 and not self.watch else stop), self.watch); struct.pack_into("<Q", raw, off + 112, 0x900005 if self.watch else 1)
        C.c_uint32.from_buffer(raw, off + 48).value = 0x100010; k.SetThreadContext(t, C.byref(raw, off))
import os, subprocess
os.environ["_NO_DEBUG_HEAP"] = "1"
si = SI(cb=C.sizeof(SI)); si.w[0] = 0; pi = PI()
line = C.create_unicode_buffer(subprocess.list2cmdline(cmd))
if not k.CreateProcessW(None, line, None, None, True, 1, None, None, C.byref(si), C.byref(pi)): sys.exit(f"cannot start: {C.get_last_error()}")
ps, ev, code = {}, EV(), 0
def show(p, pid, t, what):
    print(f"== process {pid}: {what}"); st = [x for x in p.stack(t) if not re.match(r"(_ZN|_RN|std::|core::)", x)]
    if len(st) < 3:  # outside of our code from the start: whatever looks like a return address
        ctx(t, 0x100003); d = p.read(struct.unpack_from("<16Q", raw, off + 120)[4], 65536) or b""; st.append("on the stack:")
        for (v,) in struct.iter_unpack("<Q", d[:len(d) // 8 * 8]):
            if 4096 < v - p.base < p.size:
                x = v - p.base; j = bisect.bisect(p.at, x) - 1; n = syms[bisect.bisect(keys, x + pref - 1) - 1][1]
                if j >= 0 and x < struct.unpack_from("<III", p.pd, j * 12)[1] and n != st[-1]: st.append(n)
    print("\n".join("   " + x for x in st[:40])); sys.stdout.flush()
while k.WaitForDebugEvent(C.byref(ev), 0xFFFFFFFF):
    u, go = bytes(ev.u), 0x10002; P = lambda i: struct.unpack_from("<Q", u, i)[0]
    if ev.code == 3: p = ps[ev.pid] = Proc(P(8), P(24)); p.threads[ev.tid] = P(16); p.arm(P(16)); k.CloseHandle(P(0))
    elif ev.code == 2: ps[ev.pid].threads[ev.tid] = P(0); ps[ev.pid].arm(P(0))
    elif ev.code == 4: ps[ev.pid].threads.pop(ev.tid, None)
    elif ev.code == 6: k.CloseHandle(P(0))
    elif ev.code == 5:
        x = struct.unpack_from("<I", u, 0)[0]
        if ev.pid == pi.pid: code = x
        ps.pop(ev.pid, None)
    elif ev.code == 1:
        kind, p = struct.unpack_from("<I", u, 0)[0], ps[ev.pid]; t = p.threads[ev.tid]; at = P(16)
        if kind == 0x80000004 and at == p.base + stop:
            ctx(t, 0x100003); r = struct.unpack_from("<16Q", raw, off + 120); show(p, ev.pid, t, p.read(r[1], min(r[2], 300)).decode("utf-8", "replace"))
            ctx(t, 0x100010); struct.pack_into("<Q", raw, off + 112, 0); C.c_uint32.from_buffer(raw, off + 48).value = 0x100010; k.SetThreadContext(t, C.byref(raw, off))
        elif kind == 0x80000004 and word >= 0 and at == p.base + first and not p.watch:
            ctx(t, 0x100003); h = struct.unpack_from("<Q", raw, off + 128)[0]
            if p.q(h) == 1579008:
                p.watch = p.q(h + 32) + 8 * word; print(f"== process {ev.pid}: watching word {word} at {p.watch:x}")
                for x in p.threads.values(): p.arm(x)
            else:
                C.c_uint32.from_buffer(raw, off + 68).value |= 0x10000; k.SetThreadContext(t, C.byref(raw, off))
        elif kind == 0x80000004 and p.watch:
            i = bisect.bisect(keys, at - p.base + pref) - 1
            if syms[i][1] not in KEEP and p.hit < 6: p.hit += 1; show(p, ev.pid, t, f"word {word} is now {p.q(p.watch)}")
        elif kind in (0x80000003, 0x80000004): pass
        else:
            go = 0x80010001
            if kind in (0xC0000005, 0xC00000FD, 0xC000001D, 0xC0000094) and p.hit < 3: p.hit += 1; show(p, ev.pid, t, f"exception {kind:x}")
    k.ContinueDebugEvent(ev.pid, ev.tid, go)
    if ev.code == 5 and not ps: break
sys.exit(code)
