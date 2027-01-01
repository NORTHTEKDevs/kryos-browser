# Reading fonts: outlines, advances and character maps against fontTools,
# drawings against FreeType (through Pillow), WOFF and WOFF2, colour glyphs,
# face matching and damaged files.
import io, os, random, struct, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from fontlib import *
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from fontTools.ttLib import TTFont
import fontTools.varLib.models   # in this thread, before the workers ask for it: two of them loading it at once end in Python's import deadlock
from fontTools.pens.basePen import BasePen
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.t2CharStringPen import T2CharStringPen
import logging; logging.disable(logging.WARNING)

exe = build("fmain.kry")
rnd = random.Random(11)
W = pathlib.Path("C:/Windows/Fonts")
AD = pathlib.Path("C:/Program Files/Adobe/Adobe Illustrator 2022/Support Files/Required/Fonts")
CC = pathlib.Path("C:/Program Files/Adobe/Adobe Creative Cloud/ACC/resources/fonts")
OWN = root / "fonts"
skipped = []
def have(p):
    if not p.exists(): skipped.append(p.name); return False
    return True

# ---- outlines and advances ----
class Seg(BasePen):
    def __init__(s, gs): super().__init__(gs); s.c = []; s.at = None; s.start = None
    def _moveTo(s, p): s.at = s.start = p
    def add(s, op, *p):
        s.c.append((op, s.at) + p); s.at = p[-1]
    def _lineTo(s, p): s.add(2, p)
    def _qCurveToOne(s, a, p): s.add(3, a, p)
    def _curveToOne(s, a, b, p): s.add(4, a, b, p)
    def _closePath(s):
        if s.at is not None and s.at != s.start: s.add(2, s.start)
    _endPath = _closePath
class Raw:
    def __init__(s, glyf): s.glyf = glyf
    def __getitem__(s, n):
        g = s.glyf
        class One:
            def draw(self, pen): g[n].draw(pen, g, 0)
        return One()
def flat(segs):
    out = []
    for q in segs:
        pts = [c for p in q[1:] for c in p]
        if q[0] == 2 and abs(pts[0] - pts[2]) < .6 and abs(pts[1] - pts[3]) < .6: continue
        out.append((q[0], pts))
    return out
def mine(text):
    v = [int(x) / 100 for x in text.split()]; i = 0; out = []; at = None
    while i < len(v):
        op = int(round(v[i])); n = {1: 2, 2: 2, 3: 4, 4: 6}[op]; p = v[i + 1:i + 1 + n]; i += 1 + n
        if op != 1:
            pts = [at] + [(p[k], p[k + 1]) for k in range(0, n, 2)]
            out.append((op,) + tuple(pts))
        at = (p[-2], p[-1])
    return flat(out)
def same(a, b, tol):
    if len(a) != len(b): return False
    b = list(b)
    for op, p in a:
        for i, (o2, q) in enumerate(b):
            if o2 == op and all(abs(x - y) <= tol for x, y in zip(p, q)): del b[i]; break
        else: return False
    return True
def outline_job(name, path, index=0, vary=None, count=60, tol=0.6, keep=None):
    t = keep or TTFont(path, fontNumber=index, lazy=True)
    loc = vary or {}
    gs = t.getGlyphSet(location=loc) if loc else t.getGlyphSet()
    order = t.getGlyphOrder()
    ids = sorted(rnd.sample(range(len(order)), min(count, len(order))))
    v = ",".join(f"{k}:{int(x * 1000)}" for k, x in loc.items()) or "-"
    p = pathlib.Path(path).as_posix()
    jobs = [["outline", p, index, v, " ".join(map(str, ids))], ["adv", p, index, v, " ".join(map(str, ids))]]
    code, out, err = run(exe, jobs)
    if code != 0 or 0 not in out or 1 not in out: return fail(name, code, err[-400:])
    wrong = []
    adv = [int(x) / 100 for x in out[1][0].split()]
    for k, g in enumerate(ids):
        glyph = gs[order[g]]
        if "glyf" in t and not loc:
            # parts of a composite are not shifted by their own side bearing (as FreeType)
            pen = Seg(Raw(t["glyf"])); tg = t["glyf"][order[g]]
            who = order[g]
            if tg.isComposite():
                who = next((c.glyphName for c in tg.components if c.flags & 0x200), who)
            tg.draw(pen, t["glyf"], t["hmtx"][who][1] - getattr(t["glyf"][who], "xMin", 0))
        else:
            pen = Seg(gs); glyph.draw(pen)
        if not same(mine(out[0][k] if k < len(out[0]) else ""), flat(pen.c), tol): wrong.append(("outline", g, order[g], mine(out[0][k])[:3], flat(pen.c)[:3]))
        w = glyph.width if loc else t["hmtx"][order[g]][0]
        if abs(adv[k] - w) > (1.01 if loc else 0): wrong.append(("advance", g, adv[k], w))
    if wrong: fail(name, len(wrong), "of", len(ids), wrong[:2])
    else: print("ok", name, len(ids), "glyphs")
checks = []
checks.append(("own text.ttf", OWN / "text.ttf", 0, None))
for n, f in [("arial", "arial.ttf"), ("segoe ui", "segoeui.ttf"), ("times", "times.ttf")]:
    if have(W / f): checks.append((n, W / f, 0, None))
if have(W / "Nirmala.ttc"): checks.append(("collection Nirmala.ttc #1", W / "Nirmala.ttc", 1, None))
if have(CC / "AdobeClean-Regular.otf"): checks.append(("CFF AdobeClean", CC / "AdobeClean-Regular.otf", 0, None))
if have(AD / "MinionPro-Regular.otf"): pass
if have(AD / "KozGoPr6N-Regular.otf"): checks.append(("CFF CID Kozuka", AD / "KozGoPr6N-Regular.otf", 0, None))
if have(AD / "AdobeArabic-Regular.otf"): checks.append(("CFF AdobeArabic", AD / "AdobeArabic-Regular.otf", 0, None))
if have(W / "SegUIVar.ttf"):
    for v in ({"wght": 700}, {"wght": 350, "opsz": 8}, {"wght": 620, "opsz": 30}): checks.append((f"variable SegUIVar {v}", W / "SegUIVar.ttf", 0, v))
if have(W / "bahnschrift.ttf"): checks.append(("variable bahnschrift", W / "bahnschrift.ttf", 0, {"wght": 355, "wdth": 80}))
for f, v in [("SourceSansVariable-Roman.otf", {"wght": 650}), ("SourceSerifVariable-Roman.otf", {"wght": 300}), ("MinionVariableConcept-Roman.otf", {"wght": 520, "opsz": 12}), ("AcuminVariableConcept.otf", {"wght": 800, "wdth": 70})]:
    if have(AD / f): checks.append((f"CFF2 {f}", AD / f, 0, v))
with ThreadPoolExecutor(8) as ex:
    list(ex.map(lambda c: outline_job(c[0], c[1], c[2], c[3], tol=1.3 if c[3] else 0.6), checks))
# Without its table of widths (HVAR) a font must still give the widths it has with it.
for f, v in [("bahnschrift.ttf", {"wght": 355, "wdth": 80}), ("SegUIVar.ttf", {"wght": 700})]:
    if not have(W / f): continue
    t = TTFont(W / f); del t["HVAR"]; t.save(tmp / f)
    outline_job(f"variable without HVAR {f}", tmp / f, 0, v, tol=1.3, keep=TTFont(W / f))

# ---- fonts made here: cmap kinds, variation selectors, seac, colour, bitmaps ----
def box(x0, y0, x1, y1, pen=None):
    p = pen or TTGlyphPen(None)
    p.moveTo((x0, y0)); p.lineTo((x0, y1)); p.lineTo((x1, y1)); p.lineTo((x1, y0)); p.closePath()
    return p
def made(names, cmap, glyphs, uvs=None, cff=False):
    fb = FontBuilder(1000, isTTF=not cff)
    fb.setupGlyphOrder(names); fb.setupCharacterMap(cmap, uvs=uvs)
    if cff: fb.setupCFF("Made", {}, glyphs, {})
    else: fb.setupGlyf(glyphs)
    if not cff:
        for n in names: glyphs[n].recalcBounds(None)
    fb.setupHorizontalMetrics({n: (600, 50 if cff and n != ".notdef" else getattr(glyphs[n], "xMin", 0)) for n in names})
    fb.setupHorizontalHeader(ascent=800, descent=-200)
    fb.setupNameTable({"familyName": "Made Ünï", "styleName": "Bold Italic"})
    fb.setupOS2(usWeightClass=650, usWidthClass=3, fsSelection=1); fb.setupPost()
    return fb
names = [".notdef", "a", "b", "c", "d"]
cm = {97: "a", 98: "b", 99: "c", 0x1F600: "d", 0x4E00: "a"}
def glyf(): return {n: (box(50, 0, 550, 700).glyph() if n != ".notdef" else TTGlyphPen(None).glyph()) for n in names}
fb = made(names, cm, glyf(), uvs=[(97, 0xFE0F, None), (98, 0xFE00, "c")])
fb.save(tmp / "cm.ttf")
code, out, err = run(exe, [["cmap", (tmp / "cm.ttf").as_posix(), 0, "-", "97 98 99 128512 19968 100 5"], ["uvs", (tmp / "cm.ttf").as_posix(), 0, "-", "97 65039 98 65024 99 65039"], ["desc", (tmp / "cm.ttf").as_posix(), 0]])
if out.get(0) == ["1 2 3 4 1 0 0"] and out.get(1) == ["1 3 -1"]: print("ok cmap 4, 12 and 14")
else: fail("cmap made", out, err)
d = out.get(2)
if d and d[0] == "Made Ünï" and d[2] == "Bold Italic" and d[3:6] == ["650", "3", "1"] and d[6] == "97 99 19968 19968 128512 128512": print("ok font_describe")
else: fail("describe", d)
# formats 0, 6 and symbol
from fontTools.ttLib.tables._c_m_a_p import CmapSubtable
for name, fmt, plat, enc, mp, ask, want in [("cmap 6", 6, 0, 3, {97: "a", 98: "b"}, "97 98 99", "1 2 0"), ("cmap 0", 0, 1, 0, {97: "a", 98: "b"}, "97 98 99", "1 2 0"), ("symbol (3,0)", 4, 3, 0, {0xF061: "a", 0xF062: "b"}, "97 61538 99", "1 2 0")]:
    f = TTFont(tmp / "cm.ttf"); s = CmapSubtable.newSubtable(fmt); s.platformID, s.platEncID, s.language, s.cmap = plat, enc, 0, mp
    if fmt == 0: s.cmap = {i: ".notdef" for i in range(256)}; s.cmap.update(mp)
    f["cmap"].tables = [s]; f.save(tmp / "one.ttf")
    code, out, err = run(exe, [["cmap", (tmp / "one.ttf").as_posix(), 0, "-", ask]])
    if out.get(0) == [want]: print("ok", name)
    else: fail(name, out, err)
# big character maps of real fonts
for p, idx in [(W / "arial.ttf", 0), (W / "seguiemj.ttf", 0), (W / "msyh.ttc", 0), (W / "segoeui.ttf", 0)]:
    if not have(p): continue
    t = TTFont(p, fontNumber=idx, lazy=True); best = t.getBestCmap()
    ask = sorted(set(rnd.sample(sorted(best), min(1500, len(best))) + [rnd.randrange(0x20000) for _ in range(500)]))
    code, out, err = run(exe, [["cmap", p.as_posix(), idx, "-", " ".join(map(str, ask))]])
    want = " ".join(str(t.getGlyphID(best[c]) if c in best else 0) for c in ask)
    if out.get(0) == [want]: print("ok cmap of", p.name)
    else: fail("cmap " + p.name, out.get(0, [""])[0][:100], want[:100])

# seac in CFF: the accented glyph is the base and the accent moved
names = [".notdef", "A", "acute", "Aacute"]
def cs(draw, width=600):
    p = T2CharStringPen(width, None); draw(p); return p.getCharString()
from fontTools.misc.psCharStrings import T2CharString
g = {".notdef": cs(lambda p: None), "A": cs(lambda p: box(50, 0, 550, 700, p)), "acute": cs(lambda p: box(100, 500, 200, 600, p))}
g["Aacute"] = T2CharString(program=[600, 150, 250, 65, 194, "endchar"])
fb = made(names, {65: "A"}, g, cff=True); fb.save(tmp / "seac.otf")
code, out, err = run(exe, [["outline", (tmp / "seac.otf").as_posix(), 0, "-", "3"]])
segs = mine(out.get(0, [""])[0])
pts = {tuple(p[0:2]) for _, p in segs}
if len(segs) == 8 and (50, 0) in pts and (250, 750) in pts: print("ok seac")
else: fail("seac", segs, err)

# ---- drawing against FreeType at 8 times the size ----
def pil_cover(path, ch, size, idx=0):
    K = 16; f = ImageFont.truetype(str(path), size * K, index=idx, layout_engine=ImageFont.Layout.BASIC)
    W_, H = size * 3, size * 3; ox, oy = size, size * 2
    im = Image.new("L", (W_ * K, H * K), 0)
    ImageDraw.Draw(im).text((ox * K, oy * K), ch, font=f, fill=255, anchor="ls")
    a = np.asarray(im, float).reshape(H, K, W_, K).mean((1, 3))
    return a, ox, oy
for p, size in [(OWN / "text.ttf", 11), (OWN / "text.ttf", 16), (W / "segoeui.ttf", 24), (W / "times.ttf", 40), (CC / "AdobeClean-Regular.otf", 18)]:
    if not have(p): continue
    t = TTFont(p, lazy=True); best = t.getBestCmap()
    chars = "ABQRagko&@8%é"
    jobs = [["raster", p.as_posix(), 0, "-", f"{t.getGlyphID(best[ord(c)])} {size * 64} 0 4"] for c in chars]
    code, out, err = run(exe, jobs)
    total = []; worst = 0
    for k, c in enumerate(chars):
        if k not in out: fail("raster", p.name, c, err[-300:]); break
        w, h, left, top = map(int, out[k][0].split())
        ref, ox, oy = pil_cover(p, c, size)
        got = np.zeros_like(ref)
        got[oy + top:oy + top + h, ox + left:ox + left + w] = np.array(out[k][1].split(), float).reshape(h, w)
        ink = (ref > 0) | (got > 0)
        d = np.abs(ref - got)[ink]; total.append(d.mean()); worst = max(worst, d.max())
    if total and np.mean(total) < 6 and worst < 70: print(f"ok drawing {p.name} {size}px: mean difference {np.mean(total):.1f}, worst {worst:.0f} of 255")
    else: fail(f"drawing {p.name} {size}", np.mean(total) if total else None, worst)

# ---- WOFF and WOFF2 ----
def woff_check(name, src, flavor, fonttools_keep_transform=True):
    f = TTFont(src); f.flavor = flavor
    packed = tmp / f"{name}.{flavor}"; f.save(packed)
    back = tmp / f"{name}.{flavor}.sfnt"
    code, out, err = run(exe, [["woff", packed.as_posix(), back.as_posix()]])
    if not back.exists() or back.stat().st_size == 0: return fail(f"{flavor} {name}", code, out, err[-300:])
    a = TTFont(src); b = TTFont(back)
    wrong = []
    for tag in a.reader.keys():
        if tag in ("GlyphOrder", "DSIG", "loca"): continue
        if tag == "glyf":
            for g in a.getGlyphOrder():
                x, y = a["glyf"][g], b["glyf"][g]
                if x.numberOfContours != y.numberOfContours: wrong.append(("glyf", g))
                elif x.numberOfContours and (x.getCoordinates(a["glyf"])[:2] != y.getCoordinates(b["glyf"])[:2] or (x.xMin, x.yMax) != (y.xMin, y.yMax)): wrong.append(("glyf", g))
        elif tag == "hmtx":
            if a["hmtx"].metrics != b["hmtx"].metrics: wrong.append("hmtx")
        elif tag == "head": continue
        elif a.reader[tag] != b.reader[tag]: wrong.append(tag)
    if wrong: fail(f"{flavor} {name}", wrong[:4])
    else: print("ok", flavor, name, f"{packed.stat().st_size} -> {back.stat().st_size} bytes")
jobs_w = [("text", OWN / "text.ttf", "woff"), ("text", OWN / "text.ttf", "woff2"), ("arial", W / "arial.ttf", "woff2"), ("segoe", W / "segoeui.ttf", "woff2"), ("cff", CC / "AdobeClean-Regular.otf", "woff2"), ("cffw", CC / "AdobeClean-Regular.otf", "woff")]
# hmtx transform: needs lsb equal to xMin
f = TTFont(OWN / "text.ttf")
for g in f.getGlyphOrder():
    gl = f["glyf"][g]
    f["hmtx"][g] = (f["hmtx"][g][0], getattr(gl, "xMin", 0) if gl.numberOfContours else 0)
f.save(tmp / "lsb.ttf")
from fontTools.ttLib import woff2 as W2
f = TTFont(tmp / "lsb.ttf"); f.flavor = "woff2"; f.flavorData = W2.WOFF2FlavorData(transformedTables={"glyf", "loca", "hmtx"}); f.save(tmp / "lsb.woff2")
code, out, err = run(exe, [["woff", (tmp / "lsb.woff2").as_posix(), (tmp / "lsb.back").as_posix()]])
try:
    b = TTFont(tmp / "lsb.back"); assert b["hmtx"].metrics == TTFont(tmp / "lsb.ttf")["hmtx"].metrics; print("ok woff2 with transformed hmtx")
except Exception as e: fail("hmtx transform", repr(e), err)
with ThreadPoolExecutor(6) as ex: list(ex.map(lambda j: woff_check(*j), [j for j in jobs_w if have(j[1])]))

# ---- colour ----
def rgba(o):
    w, h, left, top = map(int, o[0].split())
    px = np.array(o[2].split(), np.int64).reshape(h, w)
    return (w, h, left, top), np.stack([(px >> 16) & 255, (px >> 8) & 255, px & 255, (px >> 24) & 255], -1)
from fontTools.colorLib.builder import buildCOLR, buildCPAL
from fontTools.ttLib.tables import otTables as ot
names = [".notdef", "a", "sq", "half", "grad", "comp", "turn"]
def sq(a, b, c, d): return box(a, b, c, d).glyph()
gl = {".notdef": TTGlyphPen(None).glyph(), "a": sq(0, 0, 800, 800), "sq": sq(0, 0, 800, 800), "half": sq(0, 0, 400, 800), "grad": sq(0, 0, 800, 800), "comp": sq(0, 0, 800, 800), "turn": sq(0, 0, 800, 800)}
pal = [[(1, 0, 0, 1), (0, 0, 1, 1), (0, 1, 0, 0.5)]]
def solid(i, a=1.0): return {"Format": ot.PaintFormat.PaintSolid, "PaletteIndex": i, "Alpha": a}
def glyph(g, p): return {"Format": ot.PaintFormat.PaintGlyph, "Glyph": g, "Paint": p}
def layers(*l): return {"Format": ot.PaintFormat.PaintColrLayers, "Layers": list(l)}
paints = {
 "a": layers(glyph("sq", solid(0)), glyph("half", solid(1))),
 "grad": glyph("sq", {"Format": ot.PaintFormat.PaintLinearGradient, "ColorLine": {"Extend": "pad", "ColorStop": [(0, 0), (1, 1)]}, "x0": 0, "y0": 0, "x1": 800, "y1": 0, "x2": 0, "y2": 800}),
 "comp": {"Format": ot.PaintFormat.PaintComposite, "CompositeMode": "src_out", "SourcePaint": glyph("sq", solid(0)), "BackdropPaint": glyph("half", solid(1))},
 "turn": {"Format": ot.PaintFormat.PaintTranslate, "dx": 400, "dy": 0, "Paint": glyph("half", solid(2))},
}
fb = made(names, {97: "a"}, gl)
fb.font["COLR"] = buildCOLR(paints, version=1, glyphMap=fb.font.getReverseGlyphMap()); fb.font["CPAL"] = buildCPAL(pal)
fb.save(tmp / "c1.ttf")
fb = made(names, {97: "a"}, gl)
fb.font["COLR"] = buildCOLR({"a": [("sq", 0), ("half", 1)]}, version=0, glyphMap=fb.font.getReverseGlyphMap()); fb.font["CPAL"] = buildCPAL(pal)
fb.save(tmp / "c0.ttf")
c1 = (tmp / "c1.ttf").as_posix()
code, out, err = run(exe, [["colour", c1, 0, "-", f"{names.index(n)} {100 * 64}"] for n in ("a", "grad", "comp", "turn")] + [["colour", (tmp / "c0.ttf").as_posix(), 0, "-", f"1 {100 * 64}"]])
def at(o, x, y):
    (w, h, left, top), a = rgba(o)
    i, j = x - left, -y - top
    return tuple(int(v) for v in a[j, i]) if 0 <= i < w and 0 <= j < h else (0, 0, 0, 0)
def near(a, b): return all(abs(x - y) <= 4 for x, y in zip(a, b))
try:
    ok = near(at(out[0], 20, 40), (0, 0, 255, 255)) and near(at(out[0], 60, 40), (255, 0, 0, 255))
    ok = ok and near(at(out[4], 20, 40), (0, 0, 255, 255)) and near(at(out[4], 60, 40), (255, 0, 0, 255))
    g0, g1, g2 = at(out[1], 1, 40), at(out[1], 40, 40), at(out[1], 78, 40)
    ok = ok and g0[0] > 245 and g2[2] > 245 and abs(g1[0] - 127) < 6 and abs(g1[2] - 127) < 6
    ok = ok and near(at(out[2], 20, 40), (0, 0, 0, 0)) and near(at(out[2], 60, 40), (255, 0, 0, 255))
    ok = ok and near(at(out[3], 20, 40), (0, 0, 0, 0)) and near(at(out[3], 60, 40), (0, 128, 0, 128))
    if ok: print("ok COLR 0 and 1: layers, gradient, composite, transform")
    else: fail("colr", [at(out[4],20,40), at(out[4],60,40), g0, g2, at(out[2],20,40), at(out[3],20,40)], at(out[0], 20, 40), at(out[1], 40, 40), at(out[2], 60, 40), at(out[3], 60, 40))
except Exception as e: fail("colr", repr(e), err[-300:])
# sbix picture
from fontTools.ttLib import newTable
from fontTools.ttLib.tables.sbixStrike import Strike
from fontTools.ttLib.tables.sbixGlyph import Glyph as SG
png = io.BytesIO(); Image.new("RGBA", (64, 64), (10, 200, 30, 255)).save(png, "PNG")
fb = made(names, {97: "a"}, gl); s = newTable("sbix"); st = Strike(ppem=64); st.glyphs["a"] = SG(glyphName="a", graphicType="png ", imageData=png.getvalue(), originOffsetX=0, originOffsetY=0); s.strikes = {64: st}; fb.font["sbix"] = s; fb.save(tmp / "sb.ttf")
code, out, err = run(exe, [["colour", (tmp / "sb.ttf").as_posix(), 0, "-", f"1 {32 * 64}"]])
try:
    dim, a = rgba(out[0])
    if dim == (32, 32, 0, -32) and near(tuple(a[16, 16]), (10, 200, 30, 255)): print("ok sbix picture")
    else: fail("sbix", dim, a[16, 16])
except Exception as e: fail("sbix", repr(e), err[-300:])
# the system emoji font
if have(W / "seguiemj.ttf"):
    t = TTFont(W / "seguiemj.ttf", lazy=True); best = t.getBestCmap()
    emo = [0x1F600, 0x1F680, 0x1F308, 0x2764, 0x1F355, 0x1F436, 0x1F4A1, 0x1F389]
    jobs = [["colour", (W / "seguiemj.ttf").as_posix(), 0, "-", f"{t.getGlyphID(best[c])} {64 * 64}"] for c in emo]
    code, out, err = run(exe, jobs)
    sheet = Image.new("RGB", (90 * len(emo), 100), "white"); good = 0
    for k, c in enumerate(emo):
        if k not in out or out[k][0].startswith("0 0"): continue
        (w, h, left, top), a = rgba(out[k])
        al = a[..., 3:4] / 255
        rgb = (a[..., :3] + 255 * (1 - al)).clip(0, 255).astype("uint8")
        sheet.paste(Image.fromarray(rgb), (90 * k + 5 + left, 75 + top))
        colours = len({tuple(v) for v in (a[..., :3][a[..., 3] > 200] // 32)})
        good += colours >= 2 and (a[..., 3] > 200).sum() > 500
    if os.environ.get("EMOJI_SHEET"): sheet.save(os.environ["EMOJI_SHEET"])
    if good == len(emo): print("ok", good, "system emoji drawn in colour")
    else: fail("system emoji", good, "of", len(emo), err[-300:])

# ---- choosing a face (CSS Fonts 4 matching) ----
def facefile(n, fam, w, italic=0, width=5):
    names = [".notdef", "a"]
    fb = FontBuilder(1000, isTTF=True); fb.setupGlyphOrder(names); fb.setupCharacterMap({97: "a"})
    fb.setupGlyf({".notdef": TTGlyphPen(None).glyph(), "a": box(0, 0, 500, 500).glyph()})
    fb.setupHorizontalMetrics({x: (600, 0) for x in names}); fb.setupHorizontalHeader()
    fb.setupNameTable({"familyName": fam, "styleName": "s"}); fb.setupOS2(usWeightClass=w, usWidthClass=width, fsSelection=1 if italic else 64); fb.setupPost()
    fb.save(tmp / n); return (tmp / n).as_posix()
files = [facefile("m0.ttf", "Ab", 300), facefile("m1.ttf", "Ab", 400), facefile("m2.ttf", "Ab", 700), facefile("m3.ttf", "Ab", 400, 1), facefile("m4.ttf", "Ab", 400, 0, 3), facefile("m5.ttf", "Cd", 900)]
asks = [("Ab", 400, 0, 5, 1), ("Ab", 500, 0, 5, 1), ("Ab", 600, 0, 5, 2), ("Ab", 100, 0, 5, 0), ("Ab", 350, 0, 5, 0), ("Ab", 900, 0, 5, 2),
        ("Ab", 700, 1, 5, 3), ("Ab", 400, 2, 5, 3), ("Ab", 400, 0, 2, 4), ("Ab", 400, 0, 9, 1), ("cd", 100, 0, 5, 5), ("nothing", 400, 0, 5, 5)]
q = ";".join(f"{a},Cd,{w},{s},{wd}" for a, w, s, wd, _ in asks)
code, out, err = run(exe, [["match", ",".join(files), q], ["store", (OWN / "text.ttf").as_posix(), 0, "-", "0"]])
want = " ".join(str(a[4]) for a in asks)
if out.get(0) == [want]: print("ok font_match, 12 cases")
else: fail("match", out.get(0), want, err[-300:])
st = out.get(1, ["9 9 9"])[0].split()
if st[0] == "0" and int(st[1]) < 8000 and int(st[2]) < 600: print(f"ok glyph store stays small ({st[2]} held after 600 asks)")
else: fail("store", st, err[-300:])

# ---- speed ----
w2 = TTFont(W / "arial.ttf" if (W / "arial.ttf").exists() else OWN / "text.ttf")
keep = list(range(0x20, 0x250)) + list(range(0x370, 0x530))
from fontTools import subset
o = subset.Options(); o.layout_features = ["*"]; sb = subset.Subsetter(o); sb.populate(unicodes=keep + list(range(0x530, 0x2200))); sb.subset(w2); w2.flavor = "woff2"; w2.save(tmp / "big.woff2")
code, out, err = run(exe, [["woff", (tmp / "big.woff2").as_posix(), (tmp / "big.sfnt").as_posix()]])
print(f"speed: opening a {(tmp / 'big.woff2').stat().st_size // 1024} KB WOFF2 ({(tmp / 'big.sfnt').stat().st_size // 1024} KB inside) {out[0][1]} ms")
code, out, err = run(exe, [["bench", (OWN / "text.ttf").as_posix(), 0, "-", "14"]])
print(f"speed: 1000 glyphs at 14-16 px in {out[0][0]} ms")

# ---- damaged files ----
pool = [OWN / "text.ttf", tmp / "c1.ttf", tmp / "cm.ttf", tmp / "sb.ttf", tmp / "seac.otf", tmp / "text.woff", tmp / "text.woff2"]
for p in [CC / "AdobeClean-Regular.otf", AD / "SourceSansVariable-Roman.otf", AD / "MyriadVariableConcept-Roman.otf"]:
    if p.exists(): pool.append(p)
for p in [W / "bahnschrift.ttf"]:
    if p.exists(): pool.append(p)
data = [p.read_bytes() for p in pool if p.exists()]
jobs = []
for i in range(560):
    d = bytearray(data[i % len(data)]); k = rnd.randrange(4)
    if k == 0: d = d[:rnd.randrange(len(d))]
    elif k == 1:
        for _ in range(rnd.randrange(1, 60)): d[rnd.randrange(len(d))] = rnd.randrange(256)
    elif k == 2:
        # the directory and the start of tables: offsets and counts
        n = d[4] * 256 + d[5] if d[:4] in (b"\0\1\0\0", b"OTTO") else 0
        for _ in range(rnd.randrange(1, 12)):
            if n:
                r = 12 + rnd.randrange(min(n, 40)) * 16
                off = int.from_bytes(d[r + 8:r + 12], "big"); size = int.from_bytes(d[r + 12:r + 16], "big")
                if size and off + 1 < len(d):
                    a = off + rnd.randrange(min(size, 40)); d[a:a + 2] = rnd.choice((b"\xff\xff", b"\0\0", b"\x7f\xff", rnd.randbytes(2)))
            else: d[rnd.randrange(min(60, len(d)))] = 255
    else:
        for _ in range(rnd.randrange(1, 6)):
            a = rnd.randrange(len(d)); d[a:a + 8] = b"\xff" * 8
    (tmp / f"h{i}.bin").write_bytes(bytes(d))
    jobs.append(["hurt", (tmp / f"h{i}.bin").as_posix(), 0, "wght:700000" if i % 3 == 0 else "-", " ".join(str(rnd.choice([1, 2, 3, 4, 65, 97, 98, 129, 500])) for _ in range(4))])
before = len(bad)
res = parallel(exe, jobs, 10, 40)
missing = [i for i, r in enumerate(res) if r is None]
if missing: fail("damaged", len(missing), "without an answer, first", jobs[missing[0]][1])
if len(bad) == before: print("ok", len(jobs), "damaged fonts")
if skipped: print("not on this machine, skipped:", ", ".join(sorted(set(skipped))))
done()
