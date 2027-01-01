"""profpage.py <program.exe> <list of test commands> [seconds]: where do the page processes of a test run spend
their time? Starts the browser with --test, waits until it prints PROF-START, then looks 1000 times a second at
which function the first thread of every process it has started is in, until PROF-END or the seconds are over.
Needs <program>.map beside the program (a build with MAP=). Prints the busiest functions of each process."""
import bisect, collections, ctypes as C, pathlib, re, subprocess, sys, threading, time
from ctypes import wintypes as W
k = C.WinDLL("kernel32", use_last_error=True)
class TE(C.Structure): _fields_ = [("size", W.DWORD), ("use", W.DWORD), ("tid", W.DWORD), ("pid", W.DWORD), ("pri", C.c_long), ("d", C.c_long), ("f", W.DWORD)]
class ME(C.Structure): _fields_ = [("size", W.DWORD), ("mid", W.DWORD), ("pid", W.DWORD), ("a", W.DWORD), ("b", W.DWORD), ("base", C.c_void_p), ("bsize", W.DWORD), ("h", W.HMODULE), ("name", C.c_wchar * 256), ("path", C.c_wchar * 260)]
class PE(C.Structure): _fields_ = [("size", W.DWORD), ("use", W.DWORD), ("pid", W.DWORD), ("heap", C.c_void_p), ("mod", W.DWORD), ("threads", W.DWORD), ("parent", W.DWORD), ("pri", C.c_long), ("flags", W.DWORD), ("exe", C.c_wchar * 260)]
k.OpenThread.restype = k.CreateToolhelp32Snapshot.restype = W.HANDLE
for f in ("SuspendThread", "ResumeThread", "CloseHandle"): getattr(k, f).argtypes = [W.HANDLE]
k.GetThreadContext.argtypes = [W.HANDLE, C.c_void_p]; k.Thread32First.argtypes = k.Thread32Next.argtypes = [W.HANDLE, C.POINTER(TE)]
k.Module32FirstW.argtypes = k.Module32NextW.argtypes = [W.HANDLE, C.POINTER(ME)]; k.Process32FirstW.argtypes = k.Process32NextW.argtypes = [W.HANDLE, C.POINTER(PE)]
exe = pathlib.Path(sys.argv[1]).resolve(); steps = pathlib.Path(sys.argv[2]).resolve(); limit = float(sys.argv[3]) if len(sys.argv) > 3 else 20
text = exe.with_suffix(".map").read_text(errors="replace")
syms = sorted((int(m[3], 16), m[2]) for m in re.finditer(r"^ ([0-9a-f]{4}:[0-9a-f]{8})\s+(\S+)\s+([0-9a-f]{16})", text, re.M) if m[1].startswith("0001"))
pref = int(re.search(r"Preferred load address is ([0-9a-f]+)", text)[1], 16); keys = [a for a, _ in syms]
p = subprocess.Popen([str(exe), "--folder", "none", "--test", str(steps)], stdout=subprocess.PIPE, creationflags=0x08000000)
seen = {"start": False, "end": False}; lines = []
def read():
    for l in p.stdout:
        l = l.decode("utf-8", "replace"); lines.append(l)
        if "PROF-START" in l: seen["start"] = True
        if "PROF-END" in l: seen["end"] = True
threading.Thread(target=read, daemon=True).start()
while not seen["start"] and p.poll() is None: time.sleep(0.01)
# every process the browser has started, with its first thread and where the program sits in it
procs = {}; s = k.CreateToolhelp32Snapshot(2, 0); e = PE(size=C.sizeof(PE)); ok = k.Process32FirstW(s, C.byref(e))
while ok:
    if e.parent == p.pid or e.pid == p.pid: procs[e.pid] = None
    ok = k.Process32NextW(s, C.byref(e))
s = k.CreateToolhelp32Snapshot(4, 0); t = TE(size=C.sizeof(TE)); ok = k.Thread32First(s, C.byref(t))
while ok:
    if t.pid in procs and procs[t.pid] is None: procs[t.pid] = [k.OpenThread(0x5A, False, t.tid), None, collections.Counter(), 0]
    ok = k.Thread32Next(s, C.byref(t))
for pid, v in list(procs.items()):
    if v is None or not v[0]: del procs[pid]; continue
    s = k.CreateToolhelp32Snapshot(0x18, pid); m = ME(size=C.sizeof(ME))
    if k.Module32FirstW(s, C.byref(m)): v[1] = (m.base, m.bsize)
    else: del procs[pid]
raw = (C.c_ubyte * 1248)(); off = -C.addressof(raw) % 16; end = time.time() + limit; n = 0
while p.poll() is None and not seen["end"] and time.time() < end:
    for pid, (h, (base, size), hit, _) in procs.items():
        k.SuspendThread(h); C.c_uint32.from_buffer(raw, off + 48).value = 0x100001; got = k.GetThreadContext(h, C.byref(raw, off)); rip = C.c_uint64.from_buffer(raw, off + 248).value; k.ResumeThread(h)
        if not got: continue
        hit[syms[bisect.bisect(keys, rip - base + pref) - 1][1] if base <= rip < base + size else "(outside the program: waiting, or in Windows)"] += 1
    n += 1; time.sleep(0.001)
try: p.wait(60)
except subprocess.TimeoutExpired: p.kill()
for l in lines:
    if "pictures" in l or "PROF" in l: print(l.strip()[:120])
print(f"{n} looks")
for pid, (h, b, hit, _) in sorted(procs.items(), key=lambda x: -sum(c for f, c in x[1][2].items() if not f.startswith("("))):
    busy = sum(c for f, c in hit.items() if not f.startswith("("))
    if busy * 50 < n: continue
    print(f"--- process {pid}{' (the browser itself)' if pid == p.pid else ''}: in the program {100 * busy / max(1, n):.0f} % of the time")
    for f, c in hit.most_common(22): print(f"{100 * c / max(1, n):5.1f} %  {f}")
