# crash.py <program.exe> <args...>: runs it and tells in which functions it was when it stopped with an
# error. Needs program.map (MAP=...). SKIP=n leaves out the first n. Its own output goes to stdout first.
import bisect, ctypes as C, os, re, sys
from ctypes import wintypes as W
k = C.WinDLL("kernel32", use_last_error=True)
class SI(C.Structure): _fields_ = [("cb", W.DWORD), ("a", C.c_void_p * 3), ("n", W.DWORD * 8), ("w", W.WORD * 2), ("b", C.c_void_p), ("h", W.HANDLE * 3)]
class PI(C.Structure): _fields_ = [("p", W.HANDLE), ("t", W.HANDLE), ("pid", W.DWORD), ("tid", W.DWORD)]
class DE(C.Structure): _fields_ = [("code", W.DWORD), ("pid", W.DWORD), ("tid", W.DWORD), ("pad", W.DWORD), ("u", C.c_uint64 * 24)]
k.CreateProcessW.argtypes = [W.LPCWSTR, W.LPWSTR, C.c_void_p, C.c_void_p, W.BOOL, W.DWORD, C.c_void_p, W.LPCWSTR, C.c_void_p, C.c_void_p]
k.OpenThread.restype = W.HANDLE; k.GetThreadContext.argtypes = [W.HANDLE, C.c_void_p]
k.ReadProcessMemory.argtypes = [W.HANDLE, C.c_void_p, C.c_void_p, C.c_size_t, C.POINTER(C.c_size_t)]
def table(exe):
    text = open(exe[:-4] + ".map").read()
    syms = sorted((int(m[3], 16), m[2]) for m in re.finditer(r"^ ([0-9a-f]{4}:[0-9a-f]{8})\s+(\S+)\s+([0-9a-f]{16})", text, re.M) if m[1].startswith("0001"))
    return syms, int(re.search(r"Preferred load address is ([0-9a-f]+)", text)[1], 16)
def run(args, most=60):
    syms, pref = table(args[0]); keys = [a for a, _ in syms]; top = syms[-1][0]
    si = SI(cb=C.sizeof(SI)); pi = PI(); line = " ".join('"' + a + '"' for a in args)
    if not k.CreateProcessW(args[0], line, None, None, True, 2, None, None, C.byref(si), C.byref(pi)): raise C.WinError(C.get_last_error())
    e = DE(); base = 0; out = []; code = 0
    def chain(tid):
        th = k.OpenThread(0x5A, False, tid); raw = (C.c_ubyte * 1248)(); ctx = C.addressof(raw) + -C.addressof(raw) % 16
        C.c_uint32.from_address(ctx + 48).value = 0x10000B; k.GetThreadContext(th, ctx); rsp = C.c_uint64.from_address(ctx + 152).value
        buf = (C.c_uint64 * 16384)(); got = C.c_size_t(); size = 131072
        while size and not k.ReadProcessMemory(pi.p, rsp, buf, size, C.byref(got)): size //= 2
        seen = [""]
        for i in range(size // 8):
            a = buf[i] - base + pref
            if pref < a < top:
                j = bisect.bisect_right(keys, a) - 1; n = syms[j][1]
                if a != syms[j][0] and n != seen[-1].split("+")[0]: seen.append(f"{n}+{a - syms[j][0]:x}")
        return seen[1:]
    while k.WaitForDebugEvent(C.byref(e), 0xFFFFFFFF):
        go = 0x10002
        if e.code == 3: base = e.u[3]
        elif e.code == 1 and (e.u[0] & 0xFFFFFFFF) not in (0x80000003, 0x4000001F): go = 0x80010001; out = out or chain(e.tid); code = e.u[0] & 0xFFFFFFFF
        elif e.code == 5:
            code = e.u[0] & 0xFFFFFFFF
            if code: out = chain(e.tid) or out
        k.ContinueDebugEvent(e.pid, e.tid, go)
        if e.code == 5 and e.pid == pi.pid: break
    return code, [s for s in out if not re.match(r"_ZN|_R|__|mainCRT|panic|rust|kryos_(array|string|str|fmt|exc|panic|eprint)|atexit|exit|_", s)][int(os.environ.get("SKIP", 0)):][:most]
if __name__ == "__main__":
    code, out = run(sys.argv[1:]); sys.stdout.flush(); print("ended with", code); print("\n".join(out))
