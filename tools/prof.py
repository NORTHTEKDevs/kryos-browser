# prof.py <program.exe> <args...>: where does it spend its time? Needs program.map, made by building
# with MAP=1. Looks 1000 times a second at which function the busiest thread is in.
import bisect, collections, ctypes as C, re, subprocess, sys, time
from ctypes import wintypes as W
k = C.WinDLL("kernel32", use_last_error=True)
class TE(C.Structure): _fields_ = [("size", W.DWORD), ("use", W.DWORD), ("tid", W.DWORD), ("pid", W.DWORD), ("pri", C.c_long), ("d", C.c_long), ("f", W.DWORD)]
class ME(C.Structure): _fields_ = [("size", W.DWORD), ("mid", W.DWORD), ("pid", W.DWORD), ("a", W.DWORD), ("b", W.DWORD), ("base", C.c_void_p), ("bsize", W.DWORD), ("h", W.HMODULE), ("name", C.c_wchar * 256), ("path", C.c_wchar * 260)]
k.OpenThread.restype = k.CreateToolhelp32Snapshot.restype = W.HANDLE
for f in ("SuspendThread", "ResumeThread", "CloseHandle"): getattr(k, f).argtypes = [W.HANDLE]
k.GetThreadContext.argtypes = [W.HANDLE, C.c_void_p]; k.Thread32First.argtypes = k.Thread32Next.argtypes = [W.HANDLE, C.POINTER(TE)]
k.Module32FirstW.argtypes = k.Module32NextW.argtypes = [W.HANDLE, C.POINTER(ME)]
exe = sys.argv[1]
syms = sorted((int(m[3], 16), m[2]) for m in re.finditer(r"^ ([0-9a-f]{4}:[0-9a-f]{8})\s+(\S+)\s+([0-9a-f]{16})", open(exe[:-4] + ".map").read(), re.M) if m[1].startswith("0001"))
deep = __import__("os").environ.get("IN")   # IN=function: where inside of it, for llvm-objdump
spots = collections.Counter()
pref = int(re.search(r"Preferred load address is ([0-9a-f]+)", open(exe[:-4] + ".map").read())[1], 16)
keys = [a for a, _ in syms]
p = subprocess.Popen(sys.argv[1:], stdout=subprocess.DEVNULL); time.sleep(0.05)
s = k.CreateToolhelp32Snapshot(4, 0); t = TE(size=C.sizeof(TE)); ts = []; ok = k.Thread32First(s, C.byref(t))
while ok:
    if t.pid == p.pid: ts.append(k.OpenThread(0x5A, False, t.tid))
    ok = k.Thread32Next(s, C.byref(t))
s = k.CreateToolhelp32Snapshot(0x18, p.pid); m = ME(size=C.sizeof(ME)); mods = []; ok = k.Module32FirstW(s, C.byref(m))
while ok: mods.append((m.base, m.bsize, m.name)); ok = k.Module32NextW(s, C.byref(m))
base = mods[0][0]; raw = (C.c_ubyte * 1248)(); off = -C.addressof(raw) % 16; hit = collections.Counter(); n = 0; end = time.time() + 40
while p.poll() is None and time.time() < end:
    for h in ts[:1]:
        k.SuspendThread(h); C.c_uint32.from_buffer(raw, off + 48).value = 0x100001; k.GetThreadContext(h, C.byref(raw, off)); rip = C.c_uint64.from_buffer(raw, off + 248).value; k.ResumeThread(h)
        n += 1; mod = next((x for x in mods if x[0] <= rip < x[0] + x[1]), None)
        if mod and mod[0] == base: 
            f = syms[bisect.bisect(keys, rip - base + pref) - 1][1]; hit[f] += 1
            if f == deep: spots[rip - base + pref] += 1
        else: hit[mod[2] if mod else "?"] += 1
    time.sleep(0.001)
p.kill()
for f, c in hit.most_common(18): print(f"{100 * c / n:5.1f} %  {f}")
for a, c in sorted(spots.most_common(60)): print(f"{100 * c / n:5.1f} %  {a:x}")
