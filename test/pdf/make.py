# Small PDF files made here, one feature each, and what a reader has to find in them.
import base64, hashlib, struct, zlib

# --- AES and RC4, written again here so that the reader is judged against something else
def _xt(a): return ((a << 1) ^ 27 if a & 128 else a << 1) & 255
def _mul(a, b):
    r = 0
    while b:
        if b & 1: r ^= a
        a = _xt(a); b >>= 1
    return r
def _sbox():
    inv = [0] * 256
    for i in range(1, 256):
        for j in range(1, 256):
            if _mul(i, j) == 1: inv[i] = j; break
    out = []
    for i in range(256):
        x = inv[i]; y = x
        for s in (1, 2, 3, 4): y ^= ((x << s) | (x >> (8 - s))) & 255
        out.append(y ^ 99)
    return out
SBOX = _sbox()
def aes_expand(key):
    nk = len(key) // 4; nr = nk + 6
    w = [list(key[i * 4:i * 4 + 4]) for i in range(nk)]
    rc = 1
    for i in range(nk, 4 * (nr + 1)):
        t = list(w[i - 1])
        if i % nk == 0: t = [SBOX[b] for b in t[1:] + t[:1]]; t[0] ^= rc; rc = _xt(rc)
        elif nk > 6 and i % nk == 4: t = [SBOX[b] for b in t]
        w.append([a ^ b for a, b in zip(w[i - nk], t)])
    return [sum(w[r * 4:r * 4 + 4], []) for r in range(nr + 1)]
def aes_block(rk, block):
    s = [a ^ b for a, b in zip(block, rk[0])]
    for r in range(1, len(rk)):
        s = [SBOX[s[(i + (i % 4) * 4) % 16]] for i in range(16)]
        if r < len(rk) - 1:
            n = []
            for c in range(0, 16, 4):
                a = s[c:c + 4]
                n += [_mul(a[0], 2) ^ _mul(a[1], 3) ^ a[2] ^ a[3], a[0] ^ _mul(a[1], 2) ^ _mul(a[2], 3) ^ a[3],
                      a[0] ^ a[1] ^ _mul(a[2], 2) ^ _mul(a[3], 3), _mul(a[0], 3) ^ a[1] ^ a[2] ^ _mul(a[3], 2)]
            s = n
        s = [a ^ b for a, b in zip(s, rk[r])]
    return bytes(s)
def cbc(key, iv, data):
    rk = aes_expand(key); out = b""
    for i in range(0, len(data), 16):
        iv = aes_block(rk, bytes(a ^ b for a, b in zip(data[i:i + 16], iv))); out += iv
    return out
def rc4(key, data):
    s = list(range(256)); j = 0
    for i in range(256): j = (j + s[i] + key[i % len(key)]) & 255; s[i], s[j] = s[j], s[i]
    a = b = 0; out = bytearray()
    for c in data:
        a = (a + 1) & 255; b = (b + s[a]) & 255; s[a], s[b] = s[b], s[a]; out.append(c ^ s[(s[a] + s[b]) & 255])
    return bytes(out)

PAD = bytes.fromhex("28bf4e5e4e758a4164004e56fffa01082e2e00b6d0683e802f0ca9fe6453697a")
class Crypt:
    def __init__(self, v, r, bits, pw=b"", ident=b"0123456789abcdef", owner=b"own"):
        self.v, self.r, n = v, r, bits // 8
        self.p = -44; self.ident = ident
        if r >= 5:
            self.key = hashlib.sha256(b"file key" + pw).digest()
            vs, ks = b"valsalt0", b"keysalt0"
            u = self.hash(pw, vs, b"") + vs + ks
            ue = cbc(self.hash(pw, ks, b""), bytes(16), self.key)
            o = self.hash(owner, vs, u) + vs + ks
            oe = cbc(self.hash(owner, ks, u), bytes(16), self.key)
            extra = f"/OE <{oe.hex()}> /UE <{ue.hex()}> /CF << /StdCF << /CFM /AESV3 >> >> /StmF /StdCF /StrF /StdCF".encode()
        else:
            h = hashlib.md5((owner + PAD)[:32]).digest()
            if r >= 3:
                for _ in range(50): h = hashlib.md5(h).digest()
            okey = h[:n]; o = (pw + PAD)[:32]
            for i in range(20 if r >= 3 else 1): o = rc4(bytes(b ^ i for b in okey), o)
            h = hashlib.md5((pw + PAD)[:32] + o + struct.pack("<i", self.p) + ident).digest()
            if r >= 3:
                for _ in range(50): h = hashlib.md5(h[:n]).digest()
            self.key = h[:n]
            if r == 2: u = rc4(self.key, PAD)
            else:
                u = hashlib.md5(PAD + ident).digest()
                for i in range(20): u = rc4(bytes(b ^ i for b in self.key), u)
                u += bytes(16)
            extra = b""
            if v == 4: extra = b"/CF << /StdCF << /CFM /AESV2 >> >> /StmF /StdCF /StrF /StdCF"
        self.dict = f"<< /Filter /Standard /V {v} /R {r} /Length {bits} /P {self.p} /O <{o.hex()}> /U <{u.hex()}> ".encode() + extra + b" >>"
    def hash(self, pw, salt, extra):
        k = hashlib.sha256(pw + salt + extra).digest()
        if self.r < 6: return k
        i = 0
        while True:
            e = cbc(k[:16], k[16:32], (pw + k + extra) * 64)
            k = [hashlib.sha256, hashlib.sha384, hashlib.sha512][sum(e[:16]) % 3](e).digest()
            i += 1
            if i >= 64 and e[-1] <= i - 32: return k[:32]
    def enc(self, num, data):
        if self.r >= 5: key = self.key
        else:
            x = self.key + struct.pack("<I", num)[:3] + bytes(2) + (b"sAlT" if self.v == 4 else b"")
            key = hashlib.md5(x).digest()[:min(16, len(self.key) + 5)]
        if self.v >= 4:
            pad = 16 - len(data) % 16; iv = hashlib.md5(data + str(num).encode()).digest()
            return iv + cbc(key, iv, data + bytes([pad]) * pad)
        return rc4(key, data)

# --- filters
def lzw(data):
    table = {bytes([i]): i for i in range(256)}; nxt = 258; width = 9
    bits = 0; held = 0; out = bytearray()
    def put(c):
        nonlocal bits, held
        bits = (bits << width) | c; held += width
        while held >= 8: held -= 8; out.append((bits >> held) & 255)
        bits &= (1 << held) - 1
    put(256); w = b""
    for c in data:
        k = w + bytes([c])
        if k in table: w = k; continue
        put(table[w]); table[k] = nxt; nxt += 1
        if nxt > (1 << width) - 1 and width < 12: width += 1
        if nxt >= 4094: put(256); table = {bytes([i]): i for i in range(256)}; nxt = 258; width = 9
        w = bytes([c])
    if w: put(table[w])
    put(257)
    if held: out.append((bits << (8 - held)) & 255)
    return bytes(out)
def a85(data): return base64.a85encode(data, adobe=False) + b"~>"
def rle(data):
    out = bytearray(); i = 0
    while i < len(data):
        j = i
        while j + 1 < len(data) and data[j + 1] == data[i] and j - i < 127: j += 1
        if j > i: out += bytes([257 - (j - i + 1), data[i]]); i = j + 1
        else: out += bytes([0, data[i]]); i += 1
    return bytes(out) + b"\x80"
def png_up(data, row):
    out = bytearray(); old = bytes(row)
    for y in range(0, len(data), row):
        line = data[y:y + row]; out.append(2); out += bytes((a - b) & 255 for a, b in zip(line, old)); old = line
    return bytes(out)

# --- the file
def stream(body, more=b""):
    return b"<< /Length " + str(len(body)).encode() + b" " + more + b">>\nstream\n" + body + b"\nendstream"

class Doc:
    """objects by number; 1 is the catalog, 2 the root of the pages"""
    def __init__(self):
        self.objs = {}; self.n = 3
    def add(self, body, num=None):
        if num is None: num = self.n; self.n += 1
        self.objs[num] = body; return num
    def build(self, kind="table", crypt=None, junk=b"", packed=()):
        out = bytearray(junk + b"%PDF-1.7\n%\xe2\xe3\xcf\xd3\n")
        base = len(junk); where = {}; inside = {}
        objs = dict(self.objs)
        enc = None
        if crypt: enc = max(objs) + 1; objs[enc] = crypt.dict
        def sealed(num, body):
            if not crypt or num == enc: return body
            k = body.find(b">>\nstream\n")
            if k < 0: return body
            data = body[k + 10:-10]; head = body[:k]
            data = crypt.enc(num, data)
            at = head.find(b"/Length "); end = head.find(b" ", at + 8)
            head = head[:at + 8] + str(len(data)).encode() + head[end:]
            return head + b">>\nstream\n" + data + b"\nendstream"
        pack = [n for n in packed if b"stream" not in objs[n]]
        stm = max(objs) + 1 if pack else None
        if pack:
            head = b""; body = b""
            for i, n in enumerate(pack):
                head += f"{n} {len(body)} ".encode(); body += objs[n] + b" "; inside[n] = (stm, i)
            objs[stm] = stream(zlib.compress(head + body), f"/Type /ObjStm /N {len(pack)} /First {len(head)} /Filter /FlateDecode ".encode())
        for n in sorted(objs):
            if n in inside: continue
            where[n] = len(out) - base
            out += f"{n} 0 obj\n".encode() + sealed(n, objs[n]) + b"\nendobj\n"
        top = max(objs) + 1
        trailer = f"/Root 1 0 R /Size {top + 1} /ID [<{(crypt.ident if crypt else b'x' * 16).hex()}> <00>]".encode()
        if enc: trailer += f" /Encrypt {enc} 0 R".encode()
        def table(skip=()):
            t = f"xref\n0 {top}\n0000000000 65535 f \n".encode()
            for n in range(1, top):
                if n in where and n not in skip: t += f"{where[n]:010d} 00000 n \n".encode()
                else: t += b"0000000000 00000 f \n"
            return t
        def xstream(num, at, only=None):
            rows = bytearray()
            nums = only if only is not None else range(0, num + 1)
            for n in nums:
                if n == num: rows += struct.pack(">BIB", 1, at, 0)
                elif n in where: rows += struct.pack(">BIB", 1, where[n], 0)
                elif n in inside: rows += struct.pack(">BIB", 2, inside[n][0], inside[n][1])
                else: rows += struct.pack(">BIB", 0, 0, 0)
            index = f"/Index [{' '.join(f'{n} 1' for n in nums)}] " if only is not None else ""
            body = zlib.compress(png_up(bytes(rows), 6))
            more = f"/Type /XRef /W [1 4 1] {index}/Filter /FlateDecode /DecodeParms << /Predictor 12 /Columns 6 >> ".encode() + trailer
            return f"{num} 0 obj\n".encode() + stream(body, more) + b"\nendobj\n"
        start = len(out) - base
        if kind == "table": out += table() + b"trailer\n<< " + trailer + b" >>\n"
        elif kind == "stream":
            where[top] = start; out += xstream(top, start)
        elif kind == "hybrid":
            where[top] = start; out += xstream(top, start, only=list(inside) + [top])
            start = len(out) - base
            out += table(skip=(top,)) + b"trailer\n<< " + trailer + f" /XRefStm {where[top]}".encode() + b" >>\n"
        elif kind == "badoffsets":
            where = {n: v + 7 for n, v in where.items()}; out += table() + b"trailer\n<< " + trailer + b" >>\n"
        elif kind == "noxref": out += b"trailer\n<< " + trailer + b" >>\n"; start = 12345678
        elif kind == "notrailer": start = 99999999
        out += f"startxref\n{start}\n%%EOF\n".encode()
        return bytes(out)

def simple(texts, filt=None, box=(0, 0, 200, 100), extra=None):
    """pages whose content streams are the given texts; MediaBox inherited from the root"""
    d = Doc(); kids = []
    for t in texts:
        data = t.encode(); more = b""
        if filt:
            names = []
            for f in reversed(filt):
                data = {"FlateDecode": zlib.compress, "LZWDecode": lzw, "ASCII85Decode": a85, "ASCIIHexDecode": lambda x: x.hex().encode() + b">", "RunLengthDecode": rle}[f](data)
                names.insert(0, "/" + f)
            more = f"/Filter [{' '.join(names)}] ".encode()
        c = d.add(stream(data, more))
        e = (extra or {}).get(len(kids), "")
        kids.append(d.add(f"<< /Type /Page /Parent 2 0 R /Contents {c} 0 R {e}>>".encode()))
    d.add(b"<< /Type /Catalog /Pages 2 0 R >>", 1)
    refs = " ".join(f"{k} 0 R" for k in kids)
    d.add(f"<< /Type /Pages /Kids [{refs}] /Count {len(kids)} /MediaBox [{' '.join(map(str, box))}] >>".encode(), 2)
    return d

TEXT = "BT /F1 12 Tf 10 20 Td (hello page) Tj ET " * 30 + "q 1 0 0 1 5 5 cm 0 0 m 10 10 l S Q"
def show(t): return "".join(c if 32 <= ord(c) < 127 else "." for c in t)[:120]
def want(texts, boxes=None, size=None, filtered=False):
    out = [f"open 0 pages {len(texts)}"]
    for i, t in enumerate(texts[:20]):
        b = boxes[i] if boxes else "0 0 200 100 0"
        out.append(f"page {i} {b} {len(t) + 0} {show(t)}".rstrip())
    return out

def cases():
    """name, bytes, expected lines, password"""
    one = ["0 0 m 100 50 l S", TEXT]
    out = []
    out.append(("table", simple(one).build(), want(one), ""))
    d = simple(one, extra={0: "/Rotate 90 /CropBox [10 10 150 90] ", 1: "/MediaBox [0 0 300 300] /Rotate -90 "})
    out.append(("inherit", d.build(), want(one, ["10 10 150 90 90", "0 0 300 300 270"]), ""))
    d = simple(one); out.append(("xrefstream", d.build("stream", packed=(1, 2, 4, 6)), want(one), ""))
    d = simple(one); out.append(("hybrid", d.build("hybrid", packed=(1, 2, 4)), want(one), ""))
    for k in ("badoffsets", "noxref", "notrailer"):
        out.append((k, simple(one).build(k), want(one), ""))
    out.append(("packed_broken", simple(one).build("noxref", packed=(1, 2, 4, 6)), want(one), ""))
    out.append(("junk", simple(one).build(junk=b"GIF89a junk\r\n" * 3), want(one), ""))
    big = [TEXT * 20]
    for f in (["FlateDecode"], ["LZWDecode"], ["ASCII85Decode"], ["ASCIIHexDecode"], ["RunLengthDecode"], ["ASCII85Decode", "FlateDecode"]):
        out.append(("filter_" + "_".join(x[:-6] for x in f), simple(big, f).build(), want(big), ""))
    for name, v, r, bits in (("rc4_40", 1, 2, 40), ("rc4_128", 2, 3, 128), ("aes_128", 4, 4, 128), ("aes_256_r5", 5, 5, 256), ("aes_256", 5, 6, 256)):
        out.append((name, simple(one, ["FlateDecode"]).build(crypt=Crypt(v, r, bits)), want(one), ""))
        d = simple(one).build("stream", crypt=Crypt(v, r, bits, pw=b"sesame"), packed=(1, 2, 4))
        out.append((name + "_locked", d, ["open 2 pages 0"], ""))
        out.append((name + "_password", d, want(one), "sesame"))
        out.append((name + "_owner", d, want(one), "own"))
    many = [f"% {i}" for i in range(500)]
    out.append(("many", simple(many).build("stream"), want(many), ""))
    out.append(("notpdf", b"hello, this is nothing\n" * 10, ["open 1 pages 0"], ""))
    out.append(("empty", b"", ["open 1 pages 0"], ""))
    return out
