"""stacks.py MAP SECONDS [-pause S] [-busy K] [-under F] [-of F] [-main] [-n N] exe args ...
Where the time of a program goes, with true call stacks (read with the unwind tables of the exe).
Looks at the child process that has used most time so far (-busy 2: the second,
-main: the program itself), after S seconds.
  itself      time in a function's own code; what the runtime does counts for the Kryos function that called it
  with calls  a function and all it calls, each sample once
  -under F    what F and the functions below it cost, by function called directly from F, and itself
  -of F       who calls F
  -spots F    which instructions of F itself: distance from its start"""
import bisect, collections, ctypes as C, re, struct, subprocess, sys, time
from ctypes import wintypes as W
a = sys.argv[1:]; mapf = a.pop(0); secs = float(a.pop(0)); pause = 0.0; under = of = spots = None; main = False; top = 30; nth = 1
while a[0].startswith("-"):
    o = a.pop(0)
    if o == "-pause": pause = float(a.pop(0))
    elif o == "-under": under = a.pop(0)
    elif o == "-of": of = a.pop(0)
    elif o == "-spots": spots = a.pop(0)
    elif o == "-n": top = int(a.pop(0))
    elif o == "-busy": nth = int(a.pop(0))
    elif o == "-main": main = True
k = C.WinDLL("kernel32", use_last_error=True)
class TE(C.Structure): _fields_ = [("size", W.DWORD), ("use", W.DWORD), ("tid", W.DWORD), ("pid", W.DWORD), ("pri", C.c_long), ("d", C.c_long), ("f", W.DWORD)]
class ME(C.Structure): _fields_ = [("size", W.DWORD), ("mid", W.DWORD), ("pid", W.DWORD), ("a", W.DWORD), ("b", W.DWORD), ("base", C.c_void_p), ("bsize", W.DWORD), ("h", W.HMODULE), ("name", C.c_wchar * 256), ("path", C.c_wchar * 260)]
class PE(C.Structure): _fields_ = [("size", W.DWORD), ("u", W.DWORD), ("pid", W.DWORD), ("heap", C.c_void_p), ("mod", W.DWORD), ("thr", W.DWORD), ("ppid", W.DWORD), ("pri", C.c_long), ("fl", W.DWORD), ("name", C.c_wchar * 260)]
k.OpenThread.restype = k.CreateToolhelp32Snapshot.restype = k.OpenProcess.restype = W.HANDLE
for f in ("SuspendThread", "ResumeThread", "CloseHandle"): getattr(k, f).argtypes = [W.HANDLE]
k.GetThreadContext.argtypes = [W.HANDLE, C.c_void_p]; k.Thread32First.argtypes = k.Thread32Next.argtypes = [W.HANDLE, C.POINTER(TE)]
k.Module32FirstW.argtypes = k.Module32NextW.argtypes = [W.HANDLE, C.POINTER(ME)]; k.ReadProcessMemory.argtypes = [W.HANDLE, C.c_void_p, C.c_void_p, C.c_size_t, C.c_void_p]
k.Process32FirstW.argtypes = k.Process32NextW.argtypes = [W.HANDLE, C.POINTER(PE)]
k.GetThreadTimes.argtypes = k.GetProcessTimes.argtypes = [W.HANDLE] + [C.c_void_p] * 4
def times(f, h): v = [C.c_uint64() for _ in range(4)]; f(h, *[C.byref(x) for x in v]); return v[2].value + v[3].value
def each(flags, pid, kind, first, nxt):
    s = k.CreateToolhelp32Snapshot(flags, pid); e = kind(size=C.sizeof(kind)); ok = first(s, C.byref(e)); r = []
    while ok: r.append({n: getattr(e, n) for n, _ in kind._fields_}); ok = nxt(s, C.byref(e))
    k.CloseHandle(s); return r
mp = open(mapf).read()
syms = sorted((int(m[3], 16), m[2]) for m in re.finditer(r"^ ([0-9a-f]{4}:[0-9a-f]{8})\s+(\S+)\s+([0-9a-f]{16})", mp, re.M) if m[1].startswith("0001"))
pref = int(re.search(r"Preferred load address is ([0-9a-f]+)", mp)[1], 16); keys = [x for x, _ in syms]
prog = subprocess.Popen(a); time.sleep(pause); pid = prog.pid
if not main:
    kids = [e["pid"] for e in each(2, 0, PE, k.Process32FirstW, k.Process32NextW) if e["ppid"] == prog.pid]
    if kids: pid = sorted(kids, key=lambda q: -times(k.GetProcessTimes, k.OpenProcess(0x1000, False, q)))[min(nth, len(kids)) - 1]
ph = k.OpenProcess(0x1FFFFF, False, pid)
ts = [k.OpenThread(0x5A, False, t["tid"]) for t in each(4, 0, TE, k.Thread32First, k.Thread32Next) if t["pid"] == pid]
th = max(ts, key=lambda h: times(k.GetThreadTimes, h))
def read(at, n):
    b = C.create_string_buffer(n); g = C.c_size_t(); k.ReadProcessMemory(ph, at, b, n, C.byref(g)); return b.raw[:g.value]
class Mod:
    def __init__(self, m):
        self.base, self.size, self.name = m["base"], m["bsize"], m["name"]
        h = read(self.base, 4096); pe = struct.unpack_from("<I", h, 60)[0]; rva, n = struct.unpack_from("<II", h, pe + 24 + 112 + 3 * 8)
        self.pd = read(self.base + rva, n); self.pd = self.pd[:len(self.pd) // 12 * 12]; self.at = [x[0] for x in struct.iter_unpack("<III", self.pd)]; self.info = {}
    def unwind(self, rva):
        i = bisect.bisect(self.at, rva) - 1
        if i < 0: return None
        b, e, u = struct.unpack_from("<III", self.pd, i * 12)
        if rva >= e: return None
        return b, self.codes(u)
    def codes(self, u):
        if u in self.info: return self.info[u]
        h = read(self.base + u, 4); n = h[2]; c = read(self.base + u + 4, (n + 1) // 2 * 4 + 12); out = []; i = 0
        while i < n:
            off, x = c[i * 2], c[i * 2 + 1]; op, inf = x & 15, x >> 4; w = lambda j: struct.unpack_from("<H", c, (i + j) * 2)[0]
            if op == 0: out.append((off, 0, inf, 0)); i += 1
            elif op == 1 and inf == 0: out.append((off, 1, 0, w(1) * 8)); i += 2
            elif op == 1: out.append((off, 1, 0, w(1) | w(2) << 16)); i += 3
            elif op == 2: out.append((off, 1, 0, inf * 8 + 8)); i += 1
            elif op == 3: out.append((off, 3, h[3] & 15, (h[3] >> 4) * 16)); i += 1
            elif op == 4: out.append((off, 4, inf, w(1) * 8)); i += 2
            elif op == 5: out.append((off, 4, inf, w(1) | w(2) << 16)); i += 3
            elif op in (8, 6): i += 2
            elif op in (9, 7): i += 3
            else: out.append((off, 10, inf, 0)); i += 1
        chain = None
        if (h[0] >> 3) & 4: chain = struct.unpack_from("<III", c, (n + 1) // 2 * 4)[2]
        self.info[u] = (out, chain); return self.info[u]
mods = sorted((Mod(m) for m in each(0x18, pid, ME, k.Module32FirstW, k.Module32NextW)), key=lambda m: m.base); bases = [m.base for m in mods]
exe = next(m for m in mods if m.name.lower().endswith(".exe"))
def mod(x):
    i = bisect.bisect(bases, x) - 1
    return mods[i] if i >= 0 and x < bases[i] + mods[i].size else None
def name(x, m): return re.sub(r"17h[0-9a-f]{16}E", "", syms[bisect.bisect(keys, x - m.base + pref) - 1][1]) if m is exe else "[" + m.name.lower().replace(".dll", "") + "]"
raw = (C.c_ubyte * 1248)(); off = -C.addressof(raw) % 16; SZ = 1 << 20; buf = C.create_string_buffer(SZ); got = C.c_size_t()
def sample():
    k.SuspendThread(th); C.c_uint32.from_buffer(raw, off + 48).value = 0x100003; k.GetThreadContext(th, C.byref(raw, off))
    r = list(struct.unpack_from("<16Q", raw, off + 120)); rip = struct.unpack_from("<Q", raw, off + 248)[0]; lo = r[4]; n = SZ
    while n > 256 and not k.ReadProcessMemory(ph, lo, buf, n, C.byref(got)): n //= 2
    if n < SZ:
        step = n // 2      # as much of the stack as there is
        while step >= 4096:
            if k.ReadProcessMemory(ph, lo, buf, n + step, C.byref(got)): n += step
            step //= 2
        k.ReadProcessMemory(ph, lo, buf, n, C.byref(got))
    k.ResumeThread(th)
    def q(x): return struct.unpack_from("<Q", buf, x - lo)[0] if lo <= x <= lo + n - 8 else 0
    global leaf; leaf = rip; st = []; first = True
    while rip and len(st) < 600:
        m = mod(rip)
        if not m: break
        st.append(name(rip if first else rip - 1, m)); u = m.unwind(rip - m.base)
        if u:
            b, (codes, chain) = u; here = rip - m.base - b; whole = False
            while True:
                for o, op, reg, v in codes:
                    if not whole and o > here: continue
                    if op == 0: r[reg] = q(r[4]); r[4] += 8
                    elif op == 1: r[4] += v
                    elif op == 3: r[4] = r[reg] - v
                    elif op == 4: r[reg] = q(r[4] + v)
                    elif op == 10: r[4] = q(r[4] + 24 + 8 * reg)
                if chain is None: break
                codes, chain = m.codes(chain); whole = True
        rip = q(r[4]); r[4] += 8; first = False
    return st
rt = re.compile(r"^(\[|_ZN|_RN|kryos_|__|mem|\?|str|_?free|malloc|_?exp|_?log|_?pow|sin|cos|sqrt|floor|ceil|NtdllDefault|anon)")
own, incl, sub, who, n, idle, end = collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter(), 0, 0, time.time() + secs
rts = collections.Counter(); at = collections.Counter(); leaf = 0
while prog.poll() is None and time.time() < end:
    try: s = sample()
    except (struct.error, IndexError): continue
    if not s: continue
    if any(x.startswith("wr_wait") for x in s[:12]) or len(s) > 2 and "pg_loop" in s[:4] and s[1] == "kryos_ffi_dlcall2": idle += 1; time.sleep(0.008); continue
    n += 1; i = 0
    if spots == s[0]: at[leaf - exe.base + pref - keys[bisect.bisect(keys, leaf - exe.base + pref) - 1]] += 1
    while i < len(s) and rt.match(s[i]): i += 1
    own[s[i] if i < len(s) else s[0]] += 1
    if i: rts[(s[i - 1], s[i] if i < len(s) else "?")] += 1
    for f in set(s): incl[f] += 1
    if under and under in s: j = s.index(under); sub[s[j - 1] if j else "(itself)"] += 1
    if of and of in s: j = s.index(of); who[s[j + 1] if j + 1 < len(s) else "?"] += 1
    time.sleep(0.008)
if prog.poll() is None: prog.kill()
n = max(n, 1); print(f"samples {n}, resting {idle}")
def show(t, c, m): print("-- " + t); print("\n".join(f"{100 * v / n:5.1f} %  {f[-80:] if isinstance(f, str) else f[1][-40:] + ' > ' + f[0][-60:]}" for f, v in c.most_common(m)))
if under: show("directly below " + under, sub, top)
if of: show("callers of " + of, who, top)
if spots: show("inside " + spots, collections.Counter({f"+{f:x}": v for f, v in at.items()}), top)
if not under and not of and not spots: show("itself, with the runtime", own, top); show("runtime work, by caller", rts, top); show("with calls", collections.Counter({f: v for f, v in incl.items() if not rt.match(f)}), top * 2)
