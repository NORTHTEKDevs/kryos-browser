"""mkicon.py: draws res/icon.ico, the icon of the program, in the language of spec/look.md.
A tile of polar night with one corner cleaved (as the tab, the search box and the main button have it), and on it
the K: the stem is ice, its two arms are the aurora. The K is half of the six-armed crystal that is the sign of the
main menu: the crystal, cleaved down the middle. Small sizes are drawn for themselves, with thicker strokes and
without the glow, so that 16 pixels still say K.   python -X utf8 tools/mkicon.py [preview.png]"""
import math, pathlib, sys
from PIL import Image, ImageChops, ImageDraw, ImageFilter
root = pathlib.Path(__file__).resolve().parents[1]
NIGHT = ((5, 17, 24), (11, 42, 54)); ICE = ((240, 249, 252), (203, 228, 238)); A1, A2, A3 = (77, 240, 190), (76, 196, 242), (155, 140, 247)

def mix(a, b, t): return tuple(round(a[i] + (b[i] - a[i]) * max(0.0, min(1.0, t))) for i in range(3))
def down(n, c0, c1, y0=0.0, y1=1.0):
    "a picture n x n that goes from c0 at y0 to c1 at y1"
    col = Image.new("RGB", (1, n)); col.putdata([mix(c0, c1, (y / (n - 1) - y0) / (y1 - y0)) for y in range(n)])
    return col.resize((n, n))
def aurora(n, top, bottom):
    col = Image.new("RGB", (1, n)); px = []
    for y in range(n):
        t = (y / (n - 1) - top) / (bottom - top)
        px.append(mix(A1, A2, t * 2) if t < 0.5 else mix(A2, A3, t * 2 - 1))
    col.putdata(px); return col.resize((n, n))

def draw(size):
    small = size <= 24
    n = size * 8 if size <= 64 else 1024
    def P(*pts): return [(x * n, y * n) for x, y in pts]
    # the tile: round corners, the upper right one cleaved
    r = 0.2 if small else 0.17; cut = 0.3 if small else 0.27
    tile = Image.new("L", (n, n), 0); d = ImageDraw.Draw(tile)
    d.rounded_rectangle([0, 0, n - 1, n - 1], radius=r * n, fill=255)
    d.polygon(P((1 - cut, 0), (1.01, 0), (1.01, cut)), fill=0)
    im = down(n, *NIGHT).convert("RGBA")
    if not small:
        # the sky behind: two soft lights, and the cleaved edge lit
        glow = Image.new("RGBA", (n, n), (0, 0, 0, 0)); g = ImageDraw.Draw(glow)
        g.ellipse(P((0.42, -0.25), (1.2, 0.5)), fill=A3 + (70,)); g.ellipse(P((0.25, 0.15), (1.1, 0.95)), fill=A1 + (38,))
        im = Image.alpha_composite(im, glow.filter(ImageFilter.GaussianBlur(n * 0.11)))
        edge = Image.new("L", (n, n), 0); ImageDraw.Draw(edge).line(P((1 - cut, 0), (1, cut)), fill=255, width=max(2, round(n * 0.022)))
        im.paste(aurora(n, 0.0, cut), (0, 0), edge.filter(ImageFilter.GaussianBlur(n * 0.003)))
    # the K
    w = 0.125 if small else 0.092; top, bottom = (0.2, 0.8) if small else (0.225, 0.775)
    x0 = 0.27 if small else 0.3; gap = 0.0 if size <= 16 else 0.022; reach = 0.75 if small else 0.715
    stem = Image.new("L", (n, n), 0); ImageDraw.Draw(stem).rectangle([x0 * n, top * n, (x0 + w) * n, bottom * n], fill=255)
    arms = Image.new("L", (n, n), 0); a = ImageDraw.Draw(arms)
    sx = x0 + w + gap
    for tip in (top, bottom):
        # a stroke from the middle of the stem out to the corner, wide enough that its ends can be cut level
        dx, dy = reach - sx, tip - 0.5; k = math.hypot(dx, dy); ox, oy = -dy / k * w / 2, dx / k * w / 2
        ex, ey = sx + dx * 1.3, 0.5 + dy * 1.3
        a.polygon(P((sx - dx * 0.2 + ox, 0.5 - dy * 0.2 + oy), (ex + ox, ey + oy), (ex - ox, ey - oy), (sx - dx * 0.2 - ox, 0.5 - dy * 0.2 - oy)), fill=255)
    keep = Image.new("L", (n, n), 0); ImageDraw.Draw(keep).rectangle([sx * n, top * n, n, bottom * n], fill=255)
    arms = ImageChops.multiply(arms, keep)
    im.paste(aurora(n, top, bottom), (0, 0), arms)
    im.paste(down(n, *ICE, top, bottom), (0, 0), stem)
    im.putalpha(tile)
    return im.resize((size, size), Image.LANCZOS)

sizes = [16, 20, 24, 32, 40, 48, 64, 128, 256]
pics = {s: draw(s) for s in sizes}
pics[256].save(root / "res/icon.ico", format="ICO", sizes=[(s, s) for s in sizes], append_images=[pics[s] for s in sizes if s != 256])
if len(sys.argv) > 1:
    sheet = Image.new("RGBA", (256 + 8 + 128 + 8 + 64 + 8 + 48 + 8 + 32 + 8 + 24 + 8 + 16 + 16, 272), (238, 245, 248, 255)); x = 8
    for s in (256, 128, 64, 48, 32, 24, 16): sheet.alpha_composite(pics[s], (x, 8)); sheet.alpha_composite(Image.new("RGBA", (s, s), (8, 22, 29, 255)), (x, 264 - s)) if False else None; x += s + 8
    sheet.save(sys.argv[1])
print("res/icon.ico:", (root / "res/icon.ico").stat().st_size, "bytes,", len(sizes), "sizes")
