"""needs.py EXE: what the program file needs from outside to start. Fails when the C runtime is among it: the Visual C++
part of it (VCRUNTIME140.dll, MSVCP140.dll) is not a part of Windows but comes with a separate package, and a computer
without that package would not start the browser. The program has to carry its C runtime inside (KRYOS_CRT=static)."""
import struct, sys
d = open(sys.argv[1], "rb").read()
pe = struct.unpack_from("<I", d, 0x3C)[0]; nsec = struct.unpack_from("<H", d, pe + 6)[0]; opt = pe + 24
optsz = struct.unpack_from("<H", d, pe + 20)[0]; rva = struct.unpack_from("<I", d, opt + 120)[0]; secs = []
for i in range(nsec):
    o = opt + optsz + i * 40; vs, va, rs, ro = struct.unpack_from("<IIII", d, o + 8); secs.append((va, max(vs, rs), ro))
def off(r): return next(r - va + ro for va, n, ro in secs if va <= r < va + n)
names = []; o = off(rva) if rva else None
while o is not None:
    nm = struct.unpack_from("<I", d, o + 12)[0]
    if not nm: break
    a = off(nm); names.append(d[a:d.index(b"\0", a)].decode().lower()); o += 20
names = sorted(set(names)); bad = [n for n in names if n.startswith(("vcruntime", "msvcp", "msvcr", "ucrtbase", "api-ms-win-crt-", "concrt", "vcomp"))]
print("needs:", " ".join(names))
if bad: print("FAILED: the C runtime is not inside the program, it asks for:", " ".join(bad)); sys.exit(1)
