# Pages with one feature each, drawn by the reader and compared by picture.
#   python -X utf8 test/pdf/draw.py            against the numbers kept in draw.json
#   python -X utf8 test/pdf/draw.py --win      beside Windows' own PDF renderer (Windows.Data.Pdf),
#                                              pictures to out/pdf/draw/<case>.png: ours | Windows'
#   python -X utf8 test/pdf/draw.py --keep     writes draw.json from what is drawn now (look first)
import json, os, pathlib, struct, subprocess, sys, zlib
here = pathlib.Path(__file__).resolve().parent; root = here.parent.parent
sys.path.insert(0, str(here))
import build, make
work = root / "out/pdf/draw"
WINFONTS = pathlib.Path("C:/Windows/Fonts")

def S(body, more=""): return make.stream(body if isinstance(body, bytes) else body.encode("latin1"), more.encode("latin1") if isinstance(more, str) else more)
def Z(body, more=""): return S(zlib.compress(body), more + " /Filter /FlateDecode ")

class Page:
    def __init__(self, size=(200, 200)):
        self.d = make.Doc(); self.res = {}; self.size = size; self.extra = ""; self.inline = False
    def add(self, body):
        if isinstance(body, str): body = body.encode("latin1")
        return "%d 0 R" % self.d.add(body)
    def name(self, kind, key, value):
        self.res.setdefault(kind, []).append("/%s %s" % (key, value))
    def build(self, content):
        c = self.add(S(content))
        # by reference, as TeX writes them; `inline` keeps one page with everything spelled out
        ref = (lambda t: "<< %s >>" % t) if self.inline else (lambda t: self.add("<< %s >>" % t))
        res = ref(" ".join("/%s %s" % (k, ref(" ".join(v))) for k, v in self.res.items()))
        self.d.add(b"<< /Type /Catalog /Pages 2 0 R >>", 1)
        kid = self.d.n
        self.add("<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %d %d] /Resources %s /Contents %s %s >>" % (self.size[0], self.size[1], res, c, self.extra))
        self.d.add(("<< /Type /Pages /Kids [%d 0 R] /Count 1 >>" % kid).encode(), 2)
        return self.d.build()

# --- fax coding, written here from T.4 / T.6 so that the reader is judged against something else
W = "00110101 000111 0111 1000 1011 1100 1110 1111 10011 10100 00111 01000 001000 000011 110100 110101 101010 101011 0100111 0001100 0001000 0010111 0000011 0000100 0101000 0101011 0010011 0100100 0011000 00000010 00000011 00011010 00011011 00010010 00010011 00010100 00010101 00010110 00010111 00101000 00101001 00101010 00101011 00101100 00101101 00000100 00000101 00001010 00001011 01010010 01010011 01010100 01010101 00100100 00100101 01011000 01011001 01011010 01011011 01001010 01001011 00110010 00110011 00110100".split()
B = "0000110111 010 11 10 011 0011 0010 00011 000101 000100 0000100 0000101 0000111 00000100 00000111 000011000 0000010111 0000011000 0000001000 00001100111 00001101000 00001101100 00000110111 00000101000 00000010111 00000011000 000011001010 000011001011 000011001100 000011001101 000001101000 000001101001 000001101010 000001101011 000011010010 000011010011 000011010100 000011010101 000011010110 000011010111 000001101100 000001101101 000011011010 000011011011 000001010100 000001010101 000001010110 000001010111 000001100100 000001100101 000001010010 000001010011 000000100100 000000110111 000000111000 000000100111 000000101000 000001011000 000001011001 000000101011 000000101100 000001011010 000001100110 000001100111".split()
WM = "11011 10010 010111 0110111 00110110 00110111 01100100 01100101 01101000 01100111".split()
BM = "0000001111 000011001000 000011001001 000001011011 000000110011 000000110100 000000110101 0000001101100 0000001101101 0000001001010".split()
def run(n, black):
    out = ""
    while n >= 64:
        k = min(n // 64, 10); out += (BM if black else WM)[k - 1]; n -= k * 64
    return out + (B if black else W)[n]
def changes(line):
    out = []; prev = 0
    for x, v in enumerate(line):
        if v != prev: out.append(x); prev = v
    return out
def fax(rows, k):
    """rows of 0 (white) / 1 (black); k < 0: two-dimensional (G4), 0: one-dimensional"""
    width = len(rows[0]); bits = ""; ref = [0] * width
    for line in rows:
        if k == 0:
            x = 0; color = 0
            while x < width:
                n = x
                while n < width and line[n] == color: n += 1
                bits += run(n - x, color); x = n; color ^= 1
        else:
            cur = changes(line) + [width, width, width]; old = changes(ref)
            a0 = -1; color = 0
            while a0 < width:
                a1 = next(c for c in cur if c > a0) if any(c > a0 for c in cur) else width
                a2 = next((c for c in cur if c > a1), width)
                b = [(i, c) for i, c in enumerate(old) if c > a0 and i % 2 == color]
                b1 = b[0][1] if b else width
                b2 = next((c for c in old if c > b1), width)
                if b2 < a1: bits += "0001"; a0 = b2
                elif abs(a1 - b1) <= 3:
                    bits += {0: "1", 1: "011", -1: "010", 2: "000011", -2: "000010", 3: "0000011", -3: "0000010"}[a1 - b1]
                    a0 = a1; color ^= 1
                else:
                    at = max(a0, 0)
                    bits += "001" + run(a1 - at, color) + run(a2 - a1, color ^ 1); a0 = a2
        ref = line
    bits += "0" * (-len(bits) % 8)
    return bytes(int(bits[i:i + 8], 2) for i in range(0, len(bits), 8))

# --- fonts made here
def t1_num(v):
    if -107 <= v <= 107: return bytes([v + 139])
    if 108 <= v <= 1131: v -= 108; return bytes([247 + v // 256, v % 256])
    if -1131 <= v <= -108: v = -v - 108; return bytes([251 + v // 256, v % 256])
    return b"\xff" + struct.pack(">i", v)
def t1_code(words):
    ops = {"hsbw": [13], "rmoveto": [21], "rlineto": [5], "hlineto": [6], "vlineto": [7], "rrcurveto": [8], "closepath": [9], "endchar": [14], "callsubr": [10], "return": [11], "hmoveto": [22], "vmoveto": [4]}
    out = b""
    for w in words.split():
        out += bytes(ops[w]) if w in ops else t1_num(int(w))
    return out
def crypt1(data, key):
    out = bytearray(); r = key
    for p in data:
        c = p ^ (r >> 8); out.append(c); r = ((c + r) * 52845 + 22719) & 65535
    return bytes(out)
GLYPHS = {  # a square, a triangle with a hole, a round thing
    "a": "50 600 hsbw 0 0 rmoveto 500 hlineto 500 vlineto -500 hlineto closepath endchar",
    "b": "50 600 hsbw 0 0 rmoveto 500 0 rlineto -250 700 rlineto closepath 150 100 rmoveto 100 250 rlineto 100 -250 rlineto closepath endchar",
    "c": "50 600 hsbw 250 0 rmoveto 140 0 110 110 0 140 rrcurveto 0 140 -110 110 -140 0 rrcurveto -140 0 -110 -110 0 -140 rrcurveto 0 -140 110 -110 140 0 rrcurveto closepath endchar",
}
def type1():
    head = b"%!PS-AdobeFont-1.0\n/FontMatrix [0.001 0 0 0.001 0 0] readonly def\n/Encoding StandardEncoding def\ncurrentfile eexec\n"
    priv = b"XXXXdup /Private 8 dict dup begin\n/lenIV 4 def\n/Subrs 1 array\n"
    sub = crypt1(b"0000" + t1_code("return"), 4330)
    priv += b"dup 0 %d RD " % len(sub) + sub + b" NP\nND\n2 index /CharStrings %d dict dup begin\n" % (len(GLYPHS) + 1)
    for n, words in [(".notdef", "0 500 hsbw endchar")] + list(GLYPHS.items()):
        cs = crypt1(b"0000" + t1_code(words), 4330)
        priv += b"/%s %d RD " % (n.encode(), len(cs)) + cs + b" ND\n"
    priv += b"end\nend\nreadonly put\nnoaccess put\ndup /FontName get exch definefont pop\nmark currentfile closefile\n"
    return head, crypt1(priv, 55665)

def cff():
    """a bare CFF font with the same three glyphs"""
    def index(items):
        if not items: return b"\0\0"
        off = [1]
        for i in items: off.append(off[-1] + len(i))
        return struct.pack(">HB", len(items), 2) + b"".join(struct.pack(">H", o) for o in off) + b"".join(items)
    def t2(words):
        # the Type 1 outlines in Type 2 terms: width first, no hsbw
        ops = {"rmoveto": 21, "rlineto": 5, "hlineto": 6, "vlineto": 7, "rrcurveto": 8, "endchar": 14}
        parts = words.split(); sb = int(parts[0]); out = b""; first = True; stack = []
        for w in parts[3:]:
            if w == "closepath": continue
            if w in ops:
                if ops[w] == 21 and first: stack[0] += sb; first = False
                for v in stack: out += t1_num(v) if -1131 <= v <= 1131 else b"\x1c" + struct.pack(">h", v)
                stack = []; out += bytes([ops[w]])
            else: stack.append(int(w))
        return out
    chars = [b"\x0e"] + [t2(w) for w in GLYPHS.values()]
    names = index([b"Made"]); strings = index([]); gsubr = index([])
    charset = b"\0" + struct.pack(">HHH", 66, 67, 68)  # SIDs of a, b, c
    def top(cs_at, set_at): return b"\x1d" + struct.pack(">i", set_at) + b"\x0f" + b"\x1d" + struct.pack(">i", cs_at) + b"\x11" + b"\x1d\0\0\0\0" + b"\x1d" + struct.pack(">i", cs_at) + b"\x12"
    head = b"\1\0\4\2"
    size = len(head) + len(names) + len(index([top(0, 0)])) + len(strings) + len(gsubr)
    set_at = size; cs_at = size + len(charset)
    return head + names + index([top(cs_at, set_at)]) + strings + gsubr + charset + index(chars)

def cases():
    out = {}
    def case(name, content, p): out[name] = p.build(content)

    p = Page()
    case("paths", "0.2 0.4 0.8 rg 10 150 60 40 re f 1 0 0 RG 4 w 80 150 60 40 re S "
         "0 g 20 100 m 40 160 80 60 100 110 c 110 130 l h f* "
         "120 100 m 190 100 l 155 140 l h 135 110 m 175 110 l 155 130 l h f* "
         "0.5 g 10 10 m 60 90 l 110 10 l 10 60 l 110 60 l h f "
         "0 G 8 w 1 J 1 j [16 12] 0 d 130 20 m 160 80 l 190 20 l S [] 0 d "
         "0 J 0 j 130 90 m 150 96 l 170 90 l S 2 J 2 j 0.5 w 5 5 190 190 re S", p)

    p = Page()
    case("clip", "q 100 100 m 100 160 160 190 190 100 c 160 20 100 40 100 100 c W n 0.9 0.2 0.1 rg 0 0 200 200 re f "
         "0 g 60 80 80 40 re f Q q 10 10 80 80 re W n 30 0 0 30 10 10 cm 0 0 1 rg 0 0 m 4 1 l 1 4 l f Q "
         "q 10 110 80 80 re 30 130 40 40 re W* n 0 0.6 0 rg 0 0 200 200 re f Q 0 g 100 5 20 20 re f", p)

    p = Page()
    idx = p.add(S(bytes([255, 0, 0, 0, 160, 0, 0, 0, 255, 250, 200, 0])))
    tint = p.add("<< /FunctionType 2 /Domain [0 1] /C0 [0 0 0 0] /C1 [0.1 0.7 1 0] /N 1 >>")
    calc = p.add(S("{ exch pop 1 exch sub }", "/FunctionType 4 /Domain [0 1 0 1] /Range [0 1] "))
    p.name("ColorSpace", "I", "[/Indexed /DeviceRGB 3 %s]" % idx)
    p.name("ColorSpace", "Sp", "[/Separation /Orange /DeviceCMYK %s]" % tint)
    p.name("ColorSpace", "Dn", "[/DeviceN [/A /B] /DeviceGray %s]" % calc)
    p.name("ColorSpace", "Lab", "[/Lab << /WhitePoint [0.95 1 1.09] >>]")
    p.name("ColorSpace", "Cg", "[/CalGray << /WhitePoint [0.95 1 1.09] >>]")
    body = "".join("/I cs %d sc %d 160 40 30 re f " % (i, 10 + i * 45) for i in range(4))
    body += "".join("/Sp cs %g scn %d 120 40 30 re f " % (i / 3, 10 + i * 45) for i in range(4))
    body += "".join("/Dn cs 0.3 %g scn %d 80 40 30 re f " % (i / 3, 10 + i * 45) for i in range(4))
    body += "".join("/Lab cs 60 %d %d sc %d 40 40 30 re f " % (a, b, 10 + i * 45) for i, (a, b) in enumerate([(60, 40), (-60, 40), (20, -60), (0, 0)]))
    body += "".join("%g g %d 5 40 30 re f " % (i / 3, 10 + i * 45) for i in range(4))
    case("colors", body, p)

    p = Page()
    f2 = p.add("<< /FunctionType 2 /Domain [0 1] /C0 [1 0 0] /C1 [0 0 1] /N 1 >>")
    f3a = p.add("<< /FunctionType 2 /Domain [0 1] /C0 [1 1 0] /C1 [0 1 0] /N 1 >>")
    f3 = p.add("<< /FunctionType 3 /Domain [0 1] /Functions [%s %s] /Bounds [0.4] /Encode [0 1 0 1] >>" % (f2, f3a))
    p.name("Shading", "ax", "<< /ShadingType 2 /ColorSpace /DeviceRGB /Coords [20 0 180 0] /Function %s /Extend [false true] >>" % f2)
    p.name("Shading", "rad", "<< /ShadingType 3 /ColorSpace /DeviceRGB /Coords [60 60 5 80 60 50] /Function %s /Extend [true false] >>" % f3)
    fn = p.add(S("{ 2 copy add 2 div }", "/FunctionType 4 /Domain [0 1 0 1] /Range [0 1 0 1 0 1] "))
    p.name("Shading", "fx", "<< /ShadingType 1 /ColorSpace /DeviceRGB /Matrix [60 0 0 60 130 30] /Function %s >>" % fn)
    case("shading", "q 10 140 180 50 re W n /ax sh Q q 10 10 110 110 re W n /rad sh Q /fx sh", p)

    p = Page()
    def vert(flag, x, y, rgb): return struct.pack(">BHHBBB", flag, x, y, *rgb)
    tri = vert(0, 10, 110, (255, 0, 0)) + vert(0, 90, 110, (0, 255, 0)) + vert(0, 50, 190, (0, 0, 255)) + vert(1, 90, 190, (255, 255, 0))
    p.name("Shading", "t4", p.add(S(tri, "/ShadingType 4 /ColorSpace /DeviceRGB /BitsPerFlag 8 /BitsPerCoordinate 16 /BitsPerComponent 8 /Decode [0 65535 0 65535 0 1 0 1 0 1] ")))
    def pv(x, y, rgb): return struct.pack(">HHBBB", x, y, *rgb)
    lat = b"".join(pv(110 + 40 * i, 110 + 40 * j, ((255, 0, 0), (0, 200, 0), (0, 0, 255))[(i + j) % 3]) for j in range(3) for i in range(3))
    p.name("Shading", "t5", p.add(S(lat, "/ShadingType 5 /ColorSpace /DeviceRGB /VerticesPerRow 3 /BitsPerCoordinate 16 /BitsPerComponent 8 /Decode [0 65535 0 65535 0 1 0 1 0 1] ")))
    edge = [(10, 10), (0, 40), (30, 60), (10, 90), (40, 80), (60, 100), (90, 90), (80, 60), (100, 40), (90, 10), (60, 20), (40, 0)]
    coons = b"\0" + b"".join(struct.pack(">HH", *xy) for xy in edge) + bytes([255, 0, 0, 0, 255, 0, 0, 0, 255, 255, 0, 255])
    p.name("Shading", "t6", p.add(S(coons, "/ShadingType 6 /ColorSpace /DeviceRGB /BitsPerFlag 8 /BitsPerCoordinate 16 /BitsPerComponent 8 /Decode [0 65535 0 65535 0 1 0 1 0 1] ")))
    case("mesh", "/t4 sh /t5 sh /t6 sh", p)

    p = Page()
    w, h = 16, 16
    rgb = b"".join(bytes([x * 16, y * 16, 128]) for y in range(h) for x in range(w))
    p.name("XObject", "rgb", p.add(Z(rgb, "/Subtype /Image /Width 16 /Height 16 /ColorSpace /DeviceRGB /BitsPerComponent 8")))
    bits = bytes((0xF0 if (y // 4) % 2 else 0x0F) for y in range(16) for x in range(2))
    p.name("XObject", "g1", p.add(S(bits, "/Subtype /Image /Width 16 /Height 16 /ColorSpace /DeviceGray /BitsPerComponent 1")))
    nib = bytes([0x01, 0x23] * 2 + [0x32, 0x10] * 2)
    p.name("XObject", "i4", p.add(S(nib, "/Subtype /Image /Width 4 /Height 4 /BitsPerComponent 4 /ColorSpace [/Indexed /DeviceRGB 3 <ff0000 00ff00 0000ff ffff00>]")))
    p.name("XObject", "st", p.add(S(bits, "/Subtype /Image /Width 16 /Height 16 /ImageMask true /BitsPerComponent 1")))
    soft = p.add(Z(bytes(x * 16 for y in range(h) for x in range(w)), "/Subtype /Image /Width 16 /Height 16 /ColorSpace /DeviceGray /BitsPerComponent 8"))
    p.name("XObject", "sm", p.add(Z(rgb, "/Subtype /Image /Width 16 /Height 16 /ColorSpace /DeviceRGB /BitsPerComponent 8 /SMask %s" % soft)))
    ck = bytes((10 if (x + y) % 3 == 0 else x * 16) for y in range(h) for x in range(w))
    p.name("XObject", "ck", p.add(Z(ck, "/Subtype /Image /Width 16 /Height 16 /ColorSpace /DeviceGray /BitsPerComponent 8 /Mask [10 10]")))
    jpg = (root / "test/pages/two.jpg").read_bytes()
    sof = next(i for i in range(2, len(jpg)) if jpg[i] == 255 and jpg[i + 1] in (192, 193, 194))
    jh, jw, nc = struct.unpack(">HHB", jpg[sof + 5:sof + 10])
    p.name("XObject", "jp", p.add(S(jpg, "/Subtype /Image /Width %d /Height %d /ColorSpace /%s /BitsPerComponent 8 /Filter /DCTDecode" % (jw, jh, "DeviceRGB" if nc == 3 else "DeviceGray"))))
    def put(n, x, y, s=56): return "q %d 0 0 %d %d %d cm /%s Do Q " % (s, s, x, y, n)
    case("images", "0.8 g 0 0 200 200 re f " + put("rgb", 8, 136) + put("g1", 72, 136) + put("i4", 136, 136) + "1 0 0 rg " + put("st", 8, 72) + put("sm", 72, 72) + put("ck", 136, 72) + put("jp", 8, 8)
         + "q 56 0 0 56 72 8 cm BI /W 4 /H 2 /CS /G /BPC 8 ID \x00\x55\xaa\xff\xff\xaa\x55\x00 EI Q q 56 0 0 56 136 8 cm BI /W 2 /H 2 /CS /RGB /BPC 8 /F /AHx ID ff0000 00ff00 0000ff 808080> EI Q", p)

    p = Page()
    pic = [[1 if ((x - 100) ** 2 + (y - 100) ** 2 < 80 * 80 and (x // 8 + y // 8) % 2 == 0) or 10 < x < 30 else 0 for x in range(200)] for y in range(200)]
    for name, k, x, y in (("g4", -1, 0, 100), ("g3", 0, 100, 100)):
        p.name("XObject", name, p.add(S(fax(pic, k), "/Subtype /Image /Width 200 /Height 200 /ColorSpace /DeviceGray /BitsPerComponent 1 /Filter /CCITTFaxDecode /DecodeParms << /K %d /Columns 200 /Rows 200 >>" % k)))
    case("fax", "q 100 0 0 100 0 100 cm /g4 Do Q q 100 0 0 100 100 100 cm /g3 Do Q q 100 0 0 100 0 0 cm /g4 Do Q 1 0 0 RG 0 0 200 200 re S", p)

    p = Page()
    p.name("ExtGState", "half", "<< /ca 0.5 /CA 0.5 >>")
    p.name("ExtGState", "mul", "<< /BM /Multiply >>")
    p.name("ExtGState", "scr", "<< /BM /Screen >>")
    p.name("ExtGState", "diff", "<< /BM /Difference >>")
    grad = p.add("<< /ShadingType 2 /ColorSpace /DeviceGray /Coords [100 0 190 0] /Function << /FunctionType 2 /Domain [0 1] /C0 [0] /C1 [1] /N 1 >> >>")
    mask = p.add(S("/s sh", "/Type /XObject /Subtype /Form /BBox [0 0 200 200] /Group << /S /Transparency /CS /DeviceGray >> /Resources << /Shading << /s %s >> >> " % grad))
    p.name("ExtGState", "soft", "<< /SMask << /S /Luminosity /G %s >> >>" % mask)
    grp = p.add(S("1 0 0 rg 20 20 50 50 re f 0 1 0 rg 45 45 50 50 re f", "/Type /XObject /Subtype /Form /BBox [0 0 200 200] /Group << /S /Transparency >> "))
    p.name("XObject", "grp", grp)
    case("alpha", "0 0 1 rg 10 110 80 80 re f q /half gs 1 0 0 rg 50 130 80 40 re f Q "
         "q /mul gs 1 1 0 rg 60 100 50 60 re f Q q /scr gs 0.5 0 0 rg 20 150 40 40 re f Q q /diff gs 1 g 20 115 40 20 re f Q "
         "q /half gs /grp Do Q q /soft gs 1 0 1 rg 100 20 90 90 re f Q", p)

    p = Page()
    cell = p.add(S("1 0 0 rg 0 0 10 10 re f 0 0 1 rg 10 10 m 15 18 l 18 10 l f", "/PatternType 1 /PaintType 1 /TilingType 1 /BBox [0 0 20 20] /XStep 20 /YStep 20 /Resources << >> "))
    dot = p.add(S("6 6 m 14 6 l 10 14 l f", "/PatternType 1 /PaintType 2 /TilingType 1 /BBox [0 0 20 20] /XStep 20 /YStep 20 /Resources << >> "))
    sh = p.add("<< /PatternType 2 /Shading << /ShadingType 2 /ColorSpace /DeviceRGB /Coords [0 0 0 100] /Function << /FunctionType 2 /Domain [0 1] /C0 [1 1 0] /C1 [0 0.5 1] /N 1 >> >> >>")
    p.name("Pattern", "P", cell); p.name("Pattern", "U", dot); p.name("Pattern", "G", sh)
    p.name("ColorSpace", "CU", "[/Pattern /DeviceRGB]")
    case("pattern", "/Pattern cs /P scn 10 100 90 90 re f /CU cs 0 0.6 0 /U scn 110 100 80 90 re f /Pattern cs /G scn 10 10 m 100 90 l 190 10 l f /Pattern CS /P SCN 8 w 110 60 70 30 re S", p)

    text = "BT /%s %g Tf %g %g Td (%s) Tj ET "
    p = Page()
    for i, base in enumerate(["Helvetica", "Helvetica-BoldOblique", "Times-Roman", "Times-Italic", "Courier-Bold", "Symbol", "ZapfDingbats"]):
        p.name("Font", "F%d" % i, "<< /Type /Font /Subtype /Type1 /BaseFont /%s >>" % base)
    body = "".join(text % ("F%d" % i, 18, 8, 176 - i * 26, ("abgdpS" if i == 5 else "abc123" if i == 6 else "Hamburg AVfi 123 \\(x\\)")) for i in range(7))
    p.inline = True
    case("standard", body, p)

    p = Page()
    p.name("Font", "F", "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding << /BaseEncoding /WinAnsiEncoding /Differences [65 /bullet /Euro /emdash] >> >>")
    case("textops", "BT /F 16 Tf 8 180 Td (Plain ABC \\351\\374) Tj 0 -22 Td 3 Tc (Spaced out) Tj 0 Tc 0 -22 Td 12 Tw (word space here) Tj 0 Tw "
         "0 -22 Td 60 Tz (Narrow narrow) Tj 100 Tz 0 -22 Td (base) Tj 6 Ts (up) Tj 0 Ts 0 -26 Td 1 Tr 0.4 w 24 TL (Outline) Tj 2 Tr 1 0 0 RG (Both) Tj 0 Tr "
         "T* [(Ke) -300 (rn) 200 (ed)] TJ ET q BT /F 20 Tf 0.87 0.5 -0.5 0.87 120 10 Tm (Turned) Tj ET Q "
         "BT 7 Tr /F 44 Tf 4 8 Td (CLIP) Tj ET 0 0 1 rg 0 0 100 26 re f", p)

    ttf = (WINFONTS / "times.ttf").read_bytes()
    p = Page()
    ff = p.add(Z(ttf, "/Length1 %d" % len(ttf)))
    desc = p.add("<< /Type /FontDescriptor /FontName /Embedded /Flags 32 /FontFile2 %s >>" % ff)
    p.name("Font", "T", "<< /Type /Font /Subtype /TrueType /BaseFont /Embedded /FontDescriptor %s /Encoding /WinAnsiEncoding >>" % desc)
    # the same as a CID font, by glyph number
    def gids(s):
        u16 = lambda o: struct.unpack(">H", ttf[o:o + 2])[0]
        u32 = lambda o: struct.unpack(">I", ttf[o:o + 4])[0]
        cmap = next(u32(12 + 16 * i + 8) for i in range(u16(4)) if ttf[12 + 16 * i:16 + 16 * i] == b"cmap")
        sub = next(cmap + u32(cmap + 8 + 8 * i) for i in range(u16(cmap + 2)) if u16(cmap + 4 + 8 * i) == 3 and u16(cmap + 6 + 8 * i) == 1)
        n = u16(sub + 6) // 2
        out = []
        for ch in s:
            c = ord(ch); g = 0
            for i in range(n):
                end = u16(sub + 14 + 2 * i); start = u16(sub + 16 + 2 * n + 2 * i)
                if start <= c <= end:
                    delta = u16(sub + 16 + 4 * n + 2 * i); ro = sub + 16 + 6 * n + 2 * i; r = u16(ro)
                    g = (c + delta) & 65535 if r == 0 else (u16(ro + r + 2 * (c - start)) + delta) & 65535
                    break
            out.append(g)
        return out
    word = "Identity Ωж"
    hexa = "".join("%04x" % g for g in gids(word))
    uni = "".join("<%04x> <%04x> " % (g, ord(c)) for g, c in zip(gids(word), word))
    tu = p.add(S("1 begincodespacerange <0000> <ffff> endcodespacerange %d beginbfchar %s endbfchar" % (len(word), uni)))
    kid = p.add("<< /Type /Font /Subtype /CIDFontType2 /BaseFont /Embedded /CIDSystemInfo << /Registry (Adobe) /Ordering (Identity) /Supplement 0 >> /FontDescriptor %s /DW 600 /CIDToGIDMap /Identity >>" % desc)
    p.name("Font", "C", "<< /Type /Font /Subtype /Type0 /BaseFont /Embedded /Encoding /Identity-H /DescendantFonts [%s] /ToUnicode %s >>" % (kid, tu))
    case("truetype", "BT /T 24 Tf 8 150 Td (Embedded Times \\351) Tj /C 26 Tf 0 -60 Td <%s> Tj ET" % hexa, p)

    p = Page()
    head, body1 = type1()
    ff = p.add(S(head + body1, "/Length1 %d /Length2 %d /Length3 0" % (len(head), len(body1))))
    desc = p.add("<< /Type /FontDescriptor /FontName /Made /Flags 4 /FontFile %s >>" % ff)
    p.name("Font", "A", "<< /Type /Font /Subtype /Type1 /BaseFont /Made /FirstChar 97 /Widths [600 750 600] /FontDescriptor %s >>" % desc)
    ff3 = p.add(Z(cff(), "/Subtype /Type1C"))
    desc3 = p.add("<< /Type /FontDescriptor /FontName /Made /Flags 4 /FontFile3 %s >>" % ff3)
    p.name("Font", "B", "<< /Type /Font /Subtype /Type1 /BaseFont /Made /FirstChar 97 /Widths [600 750 600] /FontDescriptor %s /Encoding /WinAnsiEncoding >>" % desc3)
    ga = p.add(S("600 0 d0 100 0 m 300 700 l 500 0 l h f"))
    gb = p.add(S("600 0 0 0 600 700 d1 1 0 0 rg 50 50 500 600 re 150 150 300 400 re f*"))
    p.name("Font", "T3", "<< /Type /Font /Subtype /Type3 /FontBBox [0 0 600 700] /FontMatrix [0.001 0 0 0.001 0 0] /CharProcs << /one %s /two %s >> /Encoding << /Differences [97 /one /two] >> /FirstChar 97 /Widths [600 600] /Resources << >> >>" % (ga, gb))
    case("programs", "BT /A 50 Tf 8 140 Td (abcab) Tj /B 50 Tf 0 -60 Td (abcab) Tj /T3 50 Tf 0 0.5 0 rg 0 -60 Td (abab) Tj ET", p)

    p = Page((200, 100))
    ap = p.add(S("0.9 g 0 0 80 20 re f BT /H 14 Tf 0 g 4 5 Td (Filled in) Tj ET", "/Type /XObject /Subtype /Form /BBox [0 0 80 20] /Resources << /Font << /H << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> >> >> "))
    on = p.add(S("0 g 2 2 16 16 re f", "/Type /XObject /Subtype /Form /BBox [0 0 20 20] "))
    a1 = p.add("<< /Type /Annot /Subtype /Widget /Rect [20 40 180 80] /AP << /N %s >> >>" % ap)
    a2 = p.add("<< /Type /Annot /Subtype /Widget /Rect [20 10 40 30] /AS /Yes /AP << /N << /Yes %s /Off %s >> >> >>" % (on, ap))
    p.extra = "/Annots [%s %s]" % (a1, a2)
    case("annots", "0 0 1 RG 1 1 198 98 re S", p)

    for turn in (90, 270):
        p = Page((200, 140)); p.extra = "/Rotate %d /CropBox [10 10 190 130]" % turn
        p.name("Font", "H", "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
        case("rotate%d" % turn, "0 0.5 0 rg 10 10 40 20 re f BT 0 g /H 30 Tf 40 60 Td (Upward) Tj ET", p)
    return out

# --- pictures
def read_bmp(path):
    b = path.read_bytes()
    at = struct.unpack("<I", b[10:14])[0]; w, h = struct.unpack("<ii", b[18:26]); bpp = struct.unpack("<H", b[28:30])[0]
    step = bpp // 8; row = (w * step + 3) & ~3
    lines = []
    for y in range(abs(h)):
        yy = y if h < 0 else abs(h) - 1 - y
        line = b[at + yy * row: at + yy * row + w * step]
        px = []
        for x in range(w):
            bb, g, r = line[x * step], line[x * step + 1], line[x * step + 2]
            if step == 4 and len(line) and path.name.endswith(".win.bmp"):
                a = line[x * step + 3]
            px.append((r, g, bb))
        lines.append(px)
    return lines
def png(path, lines):
    h = len(lines); w = len(lines[0])
    raw = b"".join(b"\0" + bytes(v for px in l for v in px) for l in lines)
    def chunk(t, d): return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))
def grid(lines, n=12):
    h = len(lines); w = len(lines[0]); out = []
    for gy in range(n):
        for gx in range(n):
            cell = [lines[y][x] for y in range(gy * h // n, (gy + 1) * h // n) for x in range(gx * w // n, (gx + 1) * w // n)]
            out += [sum(c[k] for c in cell) // len(cell) for k in range(3)]
    return out

def main():
    code, exe = build.build()
    if code: return 1
    work.mkdir(parents=True, exist_ok=True)
    for f in work.glob("*"): f.unlink()
    all_ = cases(); only = [a for a in sys.argv[1:] if not a.startswith("-")]
    if only: all_ = {k: v for k, v in all_.items() if k in only}
    for name, data in all_.items(): (work / (name + ".pdf")).write_bytes(data)
    texts = {}; drawn = {}; bad = []; scale = 1.0
    if "--win" in sys.argv:
        # Windows' renderer goes by the display's scaling: ours is then drawn as large as its pictures
        subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(here / "winrender.ps1"), str(work)], capture_output=True, timeout=300)
        ref = work / "paths.win.bmp"
        if not ref.exists(): ref = next(work.glob("*.win.bmp"))
        scale = len(read_bmp(ref)[0]) / 200
    for name in all_:
        p = work / (name + ".pdf")
        try: r = subprocess.run([str(exe), "-draw", str(scale), str(p)], capture_output=True, timeout=60, creationflags=0x4000)
        except subprocess.TimeoutExpired: bad.append(name + ": hangs"); continue
        said = r.stdout.decode("utf8", "replace").replace("\r", "").split("\n")
        texts[name] = [l.split(" ", 6)[6] for l in said if l.startswith("text ")]
        out = work / (name + ".pdf.0.bmp")
        if r.returncode or not out.exists(): bad.append(f"{name}: exit {r.returncode} {said[-4:]}"); continue
        drawn[name] = read_bmp(out)
    if "--win" in sys.argv:
        for name, ours in drawn.items():
            ref = work / (name + ".win.bmp")
            if not ref.exists(): print(f"{name}: Windows drew nothing"); continue
            win = read_bmp(ref)
            h = min(len(ours), len(win)); w = min(len(ours[0]), len(win[0]))
            diff = [max(abs(ours[y][x][k] - win[y][x][k]) for k in range(3)) for y in range(h) for x in range(w)]
            print(f"{name:10s} {len(ours[0])}x{len(ours)} / {len(win[0])}x{len(win)}  mean {sum(diff) / len(diff):5.1f}  far off {100 * sum(d > 64 for d in diff) / len(diff):4.1f} %")
            pad = lambda im, hh: im + [[(255, 255, 255)] * len(im[0])] * (hh - len(im))
            hh = max(len(ours), len(win))
            a, b = pad(ours, hh), pad(win, hh)
            png(work / (name + ".png"), [a[y] + [(255, 0, 255)] * 4 + b[y] for y in range(hh)])
    kept = here / "draw.json"
    now = {n: {"size": [len(v[0]), len(v)], "grid": grid(v), "text": texts[n]} for n, v in drawn.items()}
    if "--keep" in sys.argv:
        kept.write_text(json.dumps(now, separators=(",", ":"), ensure_ascii=False), encoding="utf8")
        print("kept", len(now))
    elif "--win" not in sys.argv:
        want = json.loads(kept.read_text(encoding="utf8"))
        for n, v in now.items():
            w = want.get(n)
            if not w: bad.append(n + ": nothing kept"); continue
            if v["size"] != w["size"]: bad.append(f"{n}: size {v['size']} not {w['size']}"); continue
            far = max(abs(a - b) for a, b in zip(v["grid"], w["grid"]))
            if far > 6: bad.append(f"{n}: a part of the picture is off by {far}")
            if v["text"] != w["text"]: bad.append(f"{n}: text {v['text'][:3]} not {w['text'][:3]}")
    for b in bad: print("FAIL", b)
    print(f"{len(drawn)} pages drawn")
    print("ALL GOOD" if not bad else f"{len(bad)} FAILED")
    return 1 if bad else 0
if __name__ == "__main__": sys.exit(main())
