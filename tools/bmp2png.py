"""bmp2png.py in.bmp [out.png] [x y w h]: a picture the checks saved, as PNG, whole or a part of it."""
import struct, sys, zlib
b = open(sys.argv[1], "rb").read()
off, w, h, bits = struct.unpack_from("<I", b, 10)[0], *struct.unpack_from("<ii", b, 18), struct.unpack_from("<H", b, 28)[0]
up, h, n = h > 0, abs(h), bits // 8
row = (w * n + 3) // 4 * 4
out = sys.argv[2] if len(sys.argv) > 2 else sys.argv[1][:-3] + "png"
x, y, cw, ch = (int(v) for v in sys.argv[3:7]) if len(sys.argv) > 6 else (0, 0, w, h)
lines = bytearray()
for j in range(y, min(h, y + ch)):
    s = off + (h - 1 - j if up else j) * row
    r = b[s + x * n:s + min(w, x + cw) * n]
    p = bytearray(len(r) // n * 3)
    p[0::3], p[1::3], p[2::3] = r[2::n], r[1::n], r[0::n]
    lines += b"\0" + p
cw, ch = min(w - x, cw), min(h - y, ch)
def part(k, d): return struct.pack(">I", len(d)) + k + d + struct.pack(">I", zlib.crc32(k + d))
open(out, "wb").write(b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">IIBBBBB", cw, ch, 8, 2, 0, 0, 0)) + part(b"IDAT", zlib.compress(bytes(lines), 6)) + part(b"IEND", b""))
print(out, cw, ch)
