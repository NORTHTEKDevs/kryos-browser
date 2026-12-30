# where.py <seconds> <program.exe> <args...>: which functions is it in after that time? For programs that
# hang. Needs program.map (MAP=...). Prints the return addresses on the stack of the busiest thread, inner ones first.
import bisect, ctypes as C, re, subprocess, sys, time
from ctypes import wintypes as W
k = C.WinDLL("kernel32", use_last_error=True)
class TE(C.Structure): _fields_ = [("size", W.DWORD), ("use", W.DWORD), ("tid", W.DWORD), ("pid", W.DWORD), ("pri", C.c_long), ("d", C.c_long), ("f", W.DWORD)]
class ME(C.Structure): _fields_ = [("size", W.DWORD), ("mid", W.DWORD), ("pid", W.DWORD), ("a", W.DWORD), ("b", W.DWORD), ("base", C.c_void_p), ("bsize", W.DWORD), ("h", W.HMODULE), ("name", C.c_wchar * 256), ("path", C.c_wchar * 260)]
k.OpenThread.restype = k.CreateToolhelp32Snapshot.restype = W.HANDLE
for f in ("SuspendThread", "ResumeThread", "CloseHandle"): getattr(k, f).argtypes = [W.HANDLE]
k.GetThreadContext.argtypes = [W.HANDLE, C.c_void_p]; k.Thread32First.argtypes = k.Thread32Next.argtypes = [W.HANDLE, C.POINTER(TE)]
k.Module32FirstW.argtypes = [W.HANDLE, C.POINTER(ME)]; k.GetThreadTimes.argtypes = [W.HANDLE] + [C.POINTER(C.c_uint64)] * 4
k.ReadProcessMemory.argtypes = [W.HANDLE, C.c_void_p, C.c_void_p, C.c_size_t, C.POINTER(C.c_size_t)]
secs = float(sys.argv[1]); exe = sys.argv[2]; text = open(exe[:-4] + ".map").read()
syms = sorted((int(m[3], 16), m[2]) for m in re.finditer(r"^ ([0-9a-f]{4}:[0-9a-f]{8})\s+(\S+)\s+([0-9a-f]{16})", text, re.M) if m[1].startswith("0001"))
pref = int(re.search(r"Preferred load address is ([0-9a-f]+)", text)[1], 16); keys = [a for a, _ in syms]
p = subprocess.Popen(sys.argv[2:], stdout=subprocess.DEVNULL); time.sleep(secs)
if p.poll() is not None: print("ended by itself with", p.returncode); sys.exit()
s = k.CreateToolhelp32Snapshot(4, 0); t = TE(size=C.sizeof(TE)); best = (-1, 0); ok = k.Thread32First(s, C.byref(t))
while ok:
    if t.pid == p.pid:
        th = k.OpenThread(0x5A, False, t.tid); v = [C.c_uint64() for _ in range(4)]; k.GetThreadTimes(th, *map(C.byref, v)); best = max(best, (v[3].value + v[2].value, th))
    ok = k.Thread32Next(s, C.byref(t))
s = k.CreateToolhelp32Snapshot(0x18, p.pid); m = ME(size=C.sizeof(ME)); k.Module32FirstW(s, C.byref(m)); base = m.base
raw = (C.c_ubyte * 1248)(); off = -C.addressof(raw) % 16; ctx = C.addressof(raw) + off
C.c_uint32.from_address(ctx + 48).value = 0x10000B; k.SuspendThread(best[1]); k.GetThreadContext(best[1], ctx)
rip = C.c_uint64.from_address(ctx + 248).value; rsp = C.c_uint64.from_address(ctx + 152).value
buf = (C.c_uint64 * 8192)(); got = C.c_size_t()
size = 65536
while size and not k.ReadProcessMemory(int(p._handle), rsp, buf, size, C.byref(got)): size //= 2
def name(a):
    a = a - base + pref; i = bisect.bisect_right(keys, a) - 1
    return f"{syms[i][1]}+{a - syms[i][0]:x}" if 0 <= i < len(syms) - 1 and base <= a - pref + base < base + m.bsize else ""
seen = [name(rip)]
for i in range(size // 8):
    n = name(buf[i])
    if n and n.split("+")[0] != seen[-1].split("+")[0] and not n.endswith("+0"): seen.append(n)
print("\n".join(seen[:60])); p.kill()
