"""profpage.py <program.exe> <list of test commands> [seconds]: where do the page processes of a test run spend
their time? Starts the browser with --test, waits until it prints PROF-START, then looks 1000 times a second at
which function the first thread of every process it has started is in, until PROF-END or the seconds are over.
Needs <program>.map beside the program (a build with MAP=). Prints the busiest functions of each process, and for
the functions of the runtime that everything uses (copying and clearing memory, lists) who called them: the first
addresses on the stack that stand behind a call instruction of the program (a guess, right most of the time)."""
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
    if t.pid in procs and procs[t.pid] is None: procs[t.pid] = [k.OpenThread(0x5A, False, t.tid), None, collections.Counter(), collections.Counter()]
    ok = k.Thread32Next(s, C.byref(t))
for pid, v in list(procs.items()):
    if v is None or not v[0]: del procs[pid]; continue
    s = k.CreateToolhelp32Snapshot(0x18, pid); m = ME(size=C.sizeof(ME))
    if k.Module32FirstW(s, C.byref(m)): v[1] = (m.base, m.bsize)
    else: del procs[pid]; continue
    # the program's own bytes, to tell an address behind a call from any other number on the stack
    hp = k.OpenProcess(0x0410, False, pid); img = (C.c_ubyte * m.bsize)(); got = C.c_size_t(0)
    k.ReadProcessMemory(hp, C.c_void_p(m.base), img, m.bsize, C.byref(got)); v.append(hp); v.append(bytes(img))
LOW = re.compile(r"^(memcpy|memset|memmove|memcmp|kryos_array_|kryos_string_|kryos_map_|kryos_alloc|kryos_free|kryos_arc_|kryos_rc_|rt_|__chkstk)")
ASKED = set(filter(None, __import__("os").environ.get("PROF_WHO", "").split(",")))     # PROF_WHO=fn,fn: who calls these, too
def name(a): return syms[bisect.bisect(keys, a) - 1][1]
def behind_call(img, o): return o > 8 and (img[o - 5] == 0xE8 or (img[o - 2] == 0xFF and img[o - 1] & 0x38 == 0x10) or (img[o - 3] == 0xFF and img[o - 2] & 0x38 == 0x10) or (img[o - 6] == 0xFF and img[o - 5] & 0x38 == 0x10) or (img[o - 7] == 0xFF and img[o - 6] & 0x38 == 0x10))
stack = (C.c_uint64 * 2048)(); got = C.c_size_t(0); last = {}
# what each process was started as (the words behind the program's name), to tell page, network and film processes apart
kind = {}
def kinds():
  try:
    o = subprocess.run(["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process | Where-Object { $_.Name -eq '" + exe.name + "' } | ForEach-Object { \"$($_.ProcessId)|$($_.CommandLine)\" }"], capture_output=True, timeout=30, creationflags=0x08000000).stdout.decode("utf-8", "replace")
    for l in o.splitlines():
        a, _, c = l.partition("|")
        if a.strip().isdigit(): kind[int(a)] = re.sub(r'^"[^"]*"\s*|^\S+\s*', "", c.strip())[:90]
  except Exception: pass
asked = threading.Thread(target=kinds, daemon=True); asked.start()     # (it takes seconds: the watching does not wait for it)
k.GetExitCodeProcess.argtypes = [W.HANDLE, C.POINTER(W.DWORD)]; k.OpenProcess.restype = W.HANDLE; k.ReadProcessMemory.argtypes = [W.HANDLE, C.c_void_p, C.c_void_p, C.c_size_t, C.POINTER(C.c_size_t)]
raw = (C.c_ubyte * 1248)(); off = -C.addressof(raw) % 16; end = time.time() + limit; n = 0
while p.poll() is None and not seen["end"] and time.time() < end:
    for pid, (h, (base, size), hit, who, hp, img) in procs.items():
        k.SuspendThread(h); C.c_uint32.from_buffer(raw, off + 48).value = 0x100003; ok = k.GetThreadContext(h, C.byref(raw, off)); rip = C.c_uint64.from_buffer(raw, off + 248).value
        rsp = C.c_uint64.from_buffer(raw, off + 152).value; low = ok and base <= rip < base + size and LOW.match(name(rip - base + pref))
        if ok:
            for size_ in (16384, 4096, 1024):     # (a read over the end of the stack gives nothing: try less)
                got.value = 0
                if k.ReadProcessMemory(hp, C.c_void_p(rsp), stack, size_, C.byref(got)) and got.value: break
        k.ResumeThread(h)
        if not ok: continue
        f = name(rip - base + pref) if base <= rip < base + size else "(outside the program: waiting, or in Windows)"; hit[f] += 1
        up = []
        for a in stack[:got.value // 8]:
            if base <= a < base + size and behind_call(img, a - base):
                g = name(a - base + pref)
                if g not in up: up.append(g)
                if len(up) == 24: break
        if up and (pid not in last or last[pid][-1] != (f, up)): last.setdefault(pid, collections.deque(maxlen=5)).append((f, up))
        if low:
            near = [g for g in up if not LOW.match(g)][:2]
            who[" <- ".join(near) if near else "(nobody found)"] += 1
        elif f in ASKED: who[f + " <- " + " <- ".join([g for g in up if g != f][:3])] += 1
    n += 1; time.sleep(0.001)
asked.join(20)
# a process that ended while it was watched (a panic ends it): where it was last seen, nearest function first
code = W.DWORD(0)
for pid, v in procs.items():
    if pid != p.pid and k.GetExitCodeProcess(v[4], C.byref(code)) and code.value != 259 and pid in last:
        print(f"process {pid} ({kind.get(pid, '?')}) ENDED with {code.value} while watched; where it was seen last (the latest at the bottom, nearest function first):")
        for f, up in last[pid]: print(f"    in {f}, on its stack: " + " <- ".join(up))
try: p.wait(60)
except subprocess.TimeoutExpired: p.kill()
for l in lines:
    if "pictures" in l or "PROF" in l: print(l.strip()[:120])
print(f"{n} looks")
for pid, (h, b, hit, who, hp, img) in sorted(procs.items(), key=lambda x: -sum(c for f, c in x[1][2].items() if not f.startswith("("))):
    busy = sum(c for f, c in hit.items() if not f.startswith("("))
    if busy * 50 < n: continue
    print(f"--- process {pid}{' (the browser itself)' if pid == p.pid else ''} ({kind.get(pid, '?')}): in the program {100 * busy / max(1, n):.0f} % of the time")
    for f, c in hit.most_common(22): print(f"{100 * c / max(1, n):5.1f} %  {f}")
    if who:
        print(f"    memory and lists of the runtime took {100 * sum(who.values()) / max(1, n):.1f} %; called from (nearest first):")
        for f, c in who.most_common(16): print(f"{100 * c / max(1, n):5.1f} %  {f}")
