# src/path.kry against the canvas of the installed Edge (headless, its own
# profile folder, nothing on screen): the same drawing commands on both sides.
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1])); import kb
import base64, io, json, math, os, random, re, shutil, subprocess, tempfile
import numpy as np
from PIL import Image, ImageDraw
root = pathlib.Path(__file__).resolve().parents[2]; here = pathlib.Path(__file__).resolve().parent
tmp = pathlib.Path(tempfile.mkdtemp(prefix="kryos-path-"))
shutil.copytree(root/"src", tmp/"src"); shutil.copy(here/"main.kry", tmp/"src/main.kry"); shutil.copy(root/"kryos.toml", tmp)
b = kb.build(tmp)
if not (tmp/"t.exe").exists(): print(b.stdout[-4000:], b.stderr[-4000:]); sys.exit(1)
rnd = random.Random(7); bad = []
S = []  # name, commands, allowed: mean, share of pixels off by more than 24
def scene(name, cmds, mean=0.6, share=0.004): S.append((name, [c.strip() for c in cmds.strip().split("\n")], mean, share))

red, blue, green = "200 30 40 255", "30 60 220 255", "20 160 60 255"
star = "begin\nm 60 8\nl 84 88\nl 16 36\nl 104 36\nl 36 88\nz"
blob = "begin\nm 10 50\nc 10 -10 70 0 60 50\nc 50 100 120 110 110 40\nq 100 0 60 30\nz"
scene("tri", f"color {red}\nbegin\nm 10.3 9.7\nl 110.2 30.1\nl 40.6 92.9\nz\nfill nonzero")
scene("star-nz", f"color {red}\n{star}\nfill nonzero")
scene("star-eo", f"color {blue}\n{star}\nfill evenodd")
scene("curves", f"color {green}\n{blob}\nfill nonzero")
scene("small", "color 0 0 0 255\nbegin\n" + "\n".join(f"m {8+i*13}.3 {10+j*11}.6\nl {8+i*13+1+i}.1 {10+j*11}.9\nl {8+i*13}.7 {10+j*11+1+j}.2\nz" for i in range(8) for j in range(8)) + "\nfill nonzero", 1.0, .01)
scene("thin", "color 0 0 0 255\nbegin\n" + "\n".join(f"m 5 {5+i*9}.25\nl 115 {9+i*9}.5\nl 115 {9+i*9+.1*(i+1)}\nz" for i in range(10)) + "\nfill nonzero", 1.0, .01)
scene("offcanvas", f"color {blue}\nbegin\nm -500 -300\nl 800 40\nl 60 700\nz\nfill nonzero\ncolor {red}\nbegin\nm -40 50\nq 60 -90 170 60\nl 60 200\nz\nfill nonzero")
scene("alpha-over", f"color 255 0 0 128\nbegin\nrect 10 10 70 60\nfill nonzero\ncolor 0 0 255 100\nbegin\narc 70 55 35 0 6.2831853 0\nfill nonzero")
scene("arcs", f"color {red}\nbegin\narc 35 35 28 0.3 4.9 0\nfill nonzero\ncolor {blue}\nbegin\nm 80 50\narc 80 50 35 1.0 5.5 1\nfill nonzero\ncolor {green}\nbegin\nellipse 60 75 50 18 0.4 -1 2.5 0\nfill nonzero")
scene("arcto", f"color {green}\nbegin\nm 10 90\narcTo 10 10 90 10 30\narcTo 110 10 110 90 22\narcTo 110 92 40 92 15\nl 60 60\nz\nfill nonzero")
scene("matrix", f"matrix 0.9 0.35 -0.4 1.1 30 -5\ncolor {red}\nbegin\nrect 10 10 60 40\nfill nonzero\nbegin\narc 50 60 25 0 6.3 0\nstroke 6 0 0 10 0")
for cap, cn in enumerate(("butt", "round", "square")):
    scene(f"cap-{cn}", f"color {blue}\nbegin\nm 20 20\nl 100 35\nm 25 55\nl 95 55\nm 30 80\nq 60 60 90 85\nstroke 13 {cap} 0 10 0")
for join, jn in enumerate(("miter", "round", "bevel")):
    scene(f"join-{jn}", f"color {green}\nbegin\nm 12 85\nl 35 20\nl 55 80\nl 80 15\nl 108 80\nstroke 11 0 {join} 10 0")
    scene(f"closed-{jn}", f"color {red}\n{star}\nstroke 7 0 {join} 10 0")
    scene(f"rectstroke-{jn}", f"color {red}\nbegin\nrect 20 20 80 60\nstroke 14 0 {join} 10 0")
scene("miter-limit", f"color {blue}\nbegin\nm 10 20\nl 100 30\nl 12 45\nm 10 65\nl 100 75\nl 12 90\nstroke 8 0 0 4 0")
scene("curve-wide", f"color {blue}\n{blob}\nstroke 9 1 1 10 0")
scene("tight-curve", f"color {red}\nbegin\nm 20 80\nc 140 10 -20 10 100 80\nstroke 16 0 0 10 0")
scene("hairline", "color 0 0 0 255\nbegin\n" + "\n".join(f"m 5 {6+i*9}\nc 40 {i*9-10} 80 {i*9+30} 115 {6+i*9}" for i in range(10)) + "\nstroke 0.7 0 0 10 0", 1.6, .03)
scene("dash", f"color {blue}\nbegin\nm 5 15\nl 115 15\nstroke 6 0 0 10 0 12 5\nbegin\nm 5 35\nl 115 35\nstroke 6 0 0 10 7 12 5\nbegin\narc 60 70 25 0 6.2831853 0\nstroke 5 1 0 10 -3 9 8 2")
scene("dash-closed", f"color {green}\nbegin\nrect 20 20 80 60\nstroke 8 0 0 10 4 25 9\nbegin\nrect 40 40 40 20\nstroke 4 2 1 10 0 7 9")
scene("degenerate", f"color {red}\nbegin\nm 20 20\nl 20 20\nm 40 40\nl 90 40\nl 90 40\nl 90 80\nm 30 70\nm 50 90\nl 20 90\nl 50 90\nstroke 9 1 1 10 0")
scene("scaled-stroke", f"matrix 3 0 0 1 0 0\ncolor {blue}\nbegin\narc 20 50 14 0 6.3 0\nstroke 5 0 0 10 0")
stops = "0 255 0 0 255 0.5 0 255 0 255 0.5 255 255 0 255 1 0 0 255 40"
scene("linear", f"linear 10 10 100 80 0 {stops}\nbegin\nrect 0 0 120 100\nfill nonzero", 1.2, .004)
scene("linear-matrix", f"matrix 1 0.3 0.2 1 -10 -8\nlinear 20 0 90 0 0 {stops}\nbegin\nrect 5 5 100 90\nfill nonzero", 1.2, .01)
for name, c in (("concentric", "60 50 5 60 50 48"), ("focal", "45 40 0 60 50 48"), ("cone", "20 50 8 90 50 30"), ("inverted", "60 50 45 60 50 5"), ("outside", "10 10 2 80 60 30")):
    scene(f"radial-{name}", f"radial {c} 0 {stops}\nbegin\nrect 0 0 120 100\nfill nonzero", 1.5, .02)
scene("conic", f"conic 0.7 55 45 {stops}\nbegin\nrect 0 0 120 100\nfill nonzero", 2.0, .02)
for rep in (0, 1, 2, 3):
    scene(f"pattern-{rep}", f"pattern {rep} 0 1 0 0 1 7 9\nbegin\nrect 0 0 120 100\nfill nonzero", 0.5, .002)
scene("pattern-turned", "pattern 0 1 2.4 0.9 -0.9 2.4 7 9\nbegin\narc 60 50 46 0 6.3 0\nfill nonzero", 3.0, .03)
scene("image-same", "image 0 0 16 16 10 12 16 16 0\nimage 0 0 16 16 40.0 40 16 16 1")
scene("image-scaled", "image 0 0 16 16 5 5 64 48 0\nimage 4 4 8 8 75 10 40 40 0\nimage 0 0 16 16 10 60 50 30 1", 2.0, .03)
ops = "source-over source-in source-out source-atop destination-over destination-in destination-out destination-atop lighter copy xor multiply screen overlay darken lighten color-dodge color-burn hard-light soft-light difference exclusion hue saturation color luminosity".split()
for op in ops:
    scene(f"op-{op}", f"linear 0 0 120 0 0 0 40 90 200 255 1 230 200 40 120\nbegin\nrect 8 8 80 70\nfill nonzero\nop {op}\nlinear 0 0 0 100 0 0 220 30 90 255 1 40 200 120 90\nbegin\narc 72 56 40 0 6.3 0\nfill nonzero", 1.2, .004)
scene("global-alpha", f"color {red}\nbegin\nrect 10 10 70 60\nfill nonzero\nalpha 0.4\ncolor {blue}\nbegin\narc 70 55 35 0 6.3 0\nfill nonzero")
scene("clip", f"save\nbegin\narc 60 50 40 0 6.3 0\nclip nonzero\ncolor {red}\nbegin\nrect 0 0 70 100\nfill nonzero\nsave\n{star}\nclip evenodd\ncolor {blue}\nbegin\nrect 0 30 120 40\nfill nonzero\nrestore\nrestore\ncolor {green}\nbegin\nrect 90 70 30 30\nfill nonzero")
scene("cliprect", f"cliprect 20 15 70 60\ncolor {red}\n{blob}\nfill nonzero\nop copy\ncolor 0 0 255 128\nbegin\nrect 30 30 30 30\nfill nonzero")
scene("round", f"color {blue}\nbegin\nround 10 10 100 80 30 20 10 10 40 40 0 0\nfill nonzero")
scene("round-over", f"color {green}\nbegin\nround 10 10 100 80 90 90 90 90 90 90 90 90\nfill nonzero")
for i, sig in enumerate((1.5, 4, 9)):
    scene(f"blur-{i}", f"color {red}\nbegin\nrect 30 25 60 50\nfill nonzero\ncolor {blue}\nbegin\narc 45 40 18 0 6.3 0\nfill nonzero\nblur {sig}", 1.0, .004)
for kind, fn, amounts in ((0, "grayscale", (1, .4)), (1, "sepia", (1, .5)), (2, "saturate", (.3, 2.5)), (3, "hue-rotate", (1.2, 4.0)), (4, "invert", (1, .3)), (5, "brightness", (.6, 1.7)), (6, "contrast", (.4, 1.8)), (7, "opacity", (.5, .9))):
    for j, a in enumerate(amounts):
        scene(f"filter-{fn}-{j}", f"linear 0 0 120 100 0 0 250 30 60 255 0.5 40 200 90 255 1 30 60 230 90\nbegin\nrect 5 5 110 90\nfill nonzero\nfilter {kind} {a}", 1.5, .004)
for i, (lg, sw) in enumerate(((0, 0), (0, 1), (1, 0), (1, 1))):
    scene(f"svg-arc-{i}", f"color {red}\nbegin\nsvgpath 30 60 40 25 30 {lg} {sw} 80 40\nfill nonzero\ncolor {blue}\nbegin\nsvgpath 20 20 5 5 0 {lg} {sw} 90 90\nstroke 4 0 0 10 0", 0.8, .012)
for op in ("source-over", "multiply", "destination-out"):
    scene(f"layer-{op}", f"color {green}\nbegin\nrect 10 10 70 60\nfill nonzero\ncolor {red}\nbegin\narc 70 55 35 0 6.3 0\nlayer 0.6 {op}", 0.6, .006)
scene("layer-clipped", f"begin\narc 60 50 30 0 6.3 0\nclip nonzero\ncolor {blue}\nbegin\nrect 0 0 120 100\nlayer 0.5 source-over", 0.6, .006)
# borders with four colours: Edge draws the same CSS shapes as paths
def ringjs(v):
    return v
scene("ring", "ring 10 10 100 80 20 20 6 6 30 30 0 0 9 9 9 9 " + " ".join([red] * 4), 0.8, .006)
scene("ring-sides", f"ring 10 10 100 80 0 0 0 0 0 0 0 0 14 22 10 6 {red} {blue} {green} 0 0 0 255", 0.8, .006)
scene("shadow", "shadow 30 30 60 40 8 4 5 12 2 0 0 0 200 0", 1.5, .01)
scene("shadow-inset", "shadow 20 20 80 60 12 3 4 10 3 0 0 0 220 1", 1.5, .01)
scene("fillrect-frac", f"color {blue}\nfillrect 10.3 10.6 50.4 30.2\nmatrix 1 0.2 -0.2 1 20 30\nfillrect 10 10 70 40")

# Curved edges: Edge's own smoothing is up to 90 of 255 away from the true area
# on single pixels (ours is within 30, see the exact check below), so these
# scenes allow more stray pixels against Edge.
LOOSE = {"curves": (0.6, .02), "cap-butt": (0.9, .025), "cap-round": (0.9, .025), "cap-square": (0.9, .025), "curve-wide": (1.1, .02),
    "tight-curve": (0.6, .01), "hairline": (3.0, .04), "dash": (1.2, .02), "degenerate": (1.0, .012), "scaled-stroke": (0.8, .015), "round-over": (0.6, .012)}
S = [(n, c, *LOOSE.get(n, (m, h))) for n, c, m, h in S]
script = "\n".join(f"scene {n}\n" + "\n".join(c) for n, c, *_ in S)
(tmp/"scenes.txt").write_text(script, newline="\n")
JS = r"""
const W = 120, H = 100;
function tile() {
  const t = document.createElement('canvas'); t.width = 16; t.height = 16;
  const c = t.getContext('2d', {willReadFrequently: true}), d = c.createImageData(16, 16);
  for (let y = 0; y < 16; y++) for (let x = 0; x < 16; x++) {
    const i = (y * 16 + x) * 4; d.data[i] = x * 16; d.data[i+1] = y * 16;
    d.data[i+2] = ((x >> 2) + (y >> 2)) % 2 == 0 ? 220 : 30; d.data[i+3] = (x < 8 && y >= 8) ? 128 : 255;
  }
  c.putImageData(d, 0, 0); return t;
}
const T = tile();
function canvas() { const c = document.createElement('canvas'); c.width = W; c.height = H; return c; }
function draw(cmds) {
  const cv = canvas(), x = cv.getContext('2d', {willReadFrequently: true});
  let p = new Path2D(), m = [1,0,0,1,0,0];
  const col = (v, i) => `rgba(${v[i]},${v[i+1]},${v[i+2]},${v[i+3]/255})`;
  const stops = (g, v, i) => { for (; i + 4 < v.length; i += 5) g.addColorStop(v[i], col(v, i+1)); x.fillStyle = g; x.strokeStyle = g; };
  const at = () => x.setTransform(...m);
  const whole = () => x.getImageData(0, 0, W, H);
  for (const line of cmds) {
    const a = line.split(' '), c = a[0], v = a.slice(1).map(Number);
    if (c == 'begin') p = new Path2D();
    else if (c == 'm') p.moveTo(v[0], v[1]); else if (c == 'l') p.lineTo(v[0], v[1]);
    else if (c == 'q') p.quadraticCurveTo(...v); else if (c == 'c') p.bezierCurveTo(...v);
    else if (c == 'z') p.closePath(); else if (c == 'rect') p.rect(...v);
    else if (c == 'arc') p.arc(v[0], v[1], v[2], v[3], v[4], !!v[5]);
    else if (c == 'ellipse') p.ellipse(v[0], v[1], v[2], v[3], v[4], v[5], v[6], !!v[7]);
    else if (c == 'arcTo') p.arcTo(...v);
    else if (c == 'svgpath') p = new Path2D(`M ${v[0]} ${v[1]} A ${v[2]} ${v[3]} ${v[4]} ${v[5]} ${v[6]} ${v[7]} ${v[8]}`);
    else if (c == 'layer') {
      const l = canvas(), g = l.getContext('2d', {willReadFrequently: true});
      g.fillStyle = x.fillStyle; g.setTransform(...m); g.fill(p);
      x.save(); x.setTransform(1,0,0,1,0,0); x.globalAlpha = v[0]; x.globalCompositeOperation = a[2]; x.drawImage(l, 0, 0); x.restore();
    }
    else if (c == 'round') p.roundRect(v[0], v[1], v[2], v[3], [{x:v[4],y:v[5]},{x:v[6],y:v[7]},{x:v[8],y:v[9]},{x:v[10],y:v[11]}]);
    else if (c == 'matrix') m = v;
    else if (c == 'color') { x.fillStyle = col(v, 0); x.strokeStyle = col(v, 0); }
    else if (c == 'linear') { at(); stops(x.createLinearGradient(v[0], v[1], v[2], v[3]), v, 5); }
    else if (c == 'radial') { at(); stops(x.createRadialGradient(...v.slice(0, 6)), v, 7); }
    else if (c == 'conic') { at(); stops(x.createConicGradient(v[0], v[1], v[2]), v, 3); }
    else if (c == 'pattern') {
      const pat = x.createPattern(T, ['repeat', 'repeat-x', 'repeat-y', 'no-repeat'][v[0]]);
      pat.setTransform(new DOMMatrix(v.slice(2))); x.fillStyle = pat; x.imageSmoothingEnabled = !!v[1];
    }
    else if (c == 'fill') { at(); x.fill(p, a[1]); }
    else if (c == 'stroke') {
      at(); x.lineWidth = v[0]; x.lineCap = ['butt','round','square'][v[1]]; x.lineJoin = ['miter','round','bevel'][v[2]];
      x.miterLimit = v[3]; x.lineDashOffset = v[4]; x.setLineDash(v.slice(5)); x.stroke(p);
    }
    else if (c == 'fillrect') { at(); x.fillRect(...v); }
    else if (c == 'image') { at(); x.imageSmoothingEnabled = !!v[8]; x.drawImage(T, ...v.slice(0, 8)); }
    else if (c == 'clip') { at(); x.clip(p, a[1]); }
    else if (c == 'cliprect') { const q = new Path2D(); q.rect(...v); x.setTransform(1,0,0,1,0,0); x.clip(q); }
    else if (c == 'save') x.save(); else if (c == 'restore') x.restore();
    else if (c == 'op') x.globalCompositeOperation = a[1];
    else if (c == 'alpha') x.globalAlpha = v[0];
    else if (c == 'blur' || c == 'filter') {
      const copy = canvas(); copy.getContext('2d').drawImage(cv, 0, 0);
      const names = ['grayscale','sepia','saturate','hue-rotate','invert','brightness','contrast','opacity'];
      x.save(); x.setTransform(1,0,0,1,0,0); x.clearRect(0, 0, W, H);
      x.filter = c == 'blur' ? `blur(${v[0]}px)` : `${names[v[0]]}(${v[1]}${v[0] == 3 ? 'rad' : ''})`;
      x.drawImage(copy, 0, 0); x.restore();
    }
    else if (c == 'ring') {
      const [rx, ry, w, h] = v, r = v.slice(4, 12), d = v.slice(12, 16);
      const q = new Path2D();
      q.roundRect(rx, ry, w, h, [0,1,2,3].map(i => ({x: r[i*2], y: r[i*2+1]})));
      const inner = [[r[0]-d[3], r[1]-d[0]], [r[2]-d[1], r[3]-d[0]], [r[4]-d[1], r[5]-d[2]], [r[6]-d[3], r[7]-d[2]]];
      q.roundRect(rx + d[3], ry + d[0], w - d[1] - d[3], h - d[0] - d[2], inner.map(k => ({x: Math.max(0, k[0]), y: Math.max(0, k[1])})));
      // each side: the ring cut to a four-cornered piece, added up so seams do not show
      const O = [[rx, ry], [rx+w, ry], [rx+w, ry+h], [rx, ry+h]];
      const I = [[rx+d[3], ry+d[0]], [rx+w-d[1], ry+d[0]], [rx+w-d[1], ry+h-d[2]], [rx+d[3], ry+h-d[2]]];
      const sum = canvas(), s = sum.getContext('2d', {willReadFrequently: true});
      for (let side = 0; side < 4; side++) {
        const one = canvas(), o = one.getContext('2d', {willReadFrequently: true});
        o.fillStyle = col(v, 16 + side*4); o.fill(q, 'evenodd');
        const j = (side + 1) % 4, z = new Path2D();
        const far = (i) => [O[i][0] + (O[i][0] - I[i][0]) * 3, O[i][1] + (O[i][1] - I[i][1]) * 3];
        const near = (i) => [I[i][0] + (I[i][0] - O[i][0]) * 3, I[i][1] + (I[i][1] - O[i][1]) * 3];
        const pts = [far(side), far(j), near(j), near(side)];
        z.moveTo(...pts[0]); for (const k of pts.slice(1)) z.lineTo(...k); z.closePath();
        o.globalCompositeOperation = 'destination-in'; o.fill(z);
        s.globalCompositeOperation = 'lighter'; s.drawImage(one, 0, 0);
      }
      x.drawImage(sum, 0, 0);
    }
    else if (c == 'shadow') {
      const [bx, by, w, h, r, ox, oy, blur, spread] = v, inset = !!v[13], color = col(v, 9);
      x.save();
      const box = new Path2D(); box.roundRect(bx, by, w, h, r);
      if (!inset) {
        const out = new Path2D(); out.rect(-500, -500, 1100, 1100); out.roundRect(bx, by, w, h, r); x.clip(out, 'evenodd');
        x.filter = `blur(${blur/2}px)`; x.fillStyle = color;
        const s = new Path2D(); s.roundRect(bx + ox - spread, by + oy - spread, w + 2*spread, h + 2*spread, r + spread); x.fill(s);
      } else {
        x.clip(box); x.filter = `blur(${blur/2}px)`; x.fillStyle = color;
        const s = new Path2D(); s.rect(-500, -500, 1100, 1100);
        s.roundRect(bx + ox + spread, by + oy + spread, w - 2*spread, h - 2*spread, Math.max(0, r - spread)); x.fill(s, 'evenodd');
      }
      x.restore();
    }
  }
  x.restore(); x.setTransform(1,0,0,1,0,0);
  const fin = canvas(), f = fin.getContext('2d', {willReadFrequently: true});
  f.fillStyle = '#fff'; f.fillRect(0, 0, W, H); f.drawImage(cv, 0, 0);
  return fin;
}
SCENES.forEach(([name, cmds], i) => {
  let c;
  try { c = draw(cmds); } catch (e) { c = canvas(); const g = c.getContext('2d'); g.fillStyle = '#f0f'; g.fillRect(0, 0, W, H); g.fillStyle = '#000'; g.fillText(String(e.message).slice(0, 40), 2, 20); g.fillText(String(e.message).slice(40, 80), 2, 40); }
  c.style.cssText = `position:absolute;left:${(i % 10) * W}px;top:${Math.floor(i / 10) * H}px`;
  document.body.appendChild(c);
});
"""
(tmp/"ref.html").write_text(f"<!doctype html><meta charset=utf-8><body style='margin:0;background:#fff'><script>const SCENES = {json.dumps([[n, c] for n, c, *_ in S])};{JS}</script>", encoding="utf8")
edge = r"C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"
ref = {}
if os.path.exists(edge):
    shot = tmp/"ref.png"
    size = f"{10 * 120},{(len(S) + 9) // 10 * 100}"
    subprocess.run([edge, "--headless=new", "--disable-gpu", "--force-color-profile=srgb", "--force-device-scale-factor=1", "--hide-scrollbars", "--no-first-run", "--disable-extensions", f"--user-data-dir={tmp/'edge'}", f"--window-size={size}", f"--screenshot={shot}", (tmp/"ref.html").as_uri()], capture_output=True, timeout=90)
    import time
    for _ in range(200):
        if shot.exists() and shot.stat().st_size > 0: break
        time.sleep(0.1)
    time.sleep(0.5)
    if shot.exists():
        sheet = Image.open(shot).convert("RGB")
        if os.environ.get("PATHKEEP"): pathlib.Path(os.environ["PATHKEEP"]).mkdir(exist_ok=True); sheet.save(os.environ["PATHKEEP"] + "/_ref.png")
        for i, (n, *_) in enumerate(S):
            x, y = i % 10 * 120, i // 10 * 100
            if x + 120 <= sheet.width and y + 100 <= sheet.height: ref[n] = sheet.crop((x, y, x + 120, y + 100))
if len(ref) != len(S): bad.append("edge"); print("FAIL Edge gave no reference pictures", len(ref))

def run(*a, t=60):
    try: return subprocess.run([str(tmp/"t.exe"), *a], cwd=root, capture_output=True, text=True, timeout=t, errors="replace")
    except subprocess.TimeoutExpired: return subprocess.CompletedProcess(a, -1, "", "took too long")
out = tmp/"out"; out.mkdir()
r = run((tmp/"scenes.txt").as_posix(), out.as_posix())
if r.returncode: bad.append("scenes"); print("FAIL drawing stopped after", r.stdout.strip().splitlines()[-1:], r.stderr[-400:])
def load(f):
    d = open(f, "rb").read(); w, h = np.frombuffer(d, "<i4", 2, 18)
    a = np.frombuffer(d, "u1", offset=54, count=abs(h)*w*4).reshape(abs(h), w, 4)
    return (a[::-1] if h > 0 else a)[..., [2, 1, 0]].astype(int)
keep = os.environ.get("PATHKEEP")
worst = []
for name, cmds, mean, share in S:
    if name not in ref: continue
    want = np.asarray(ref[name]).astype(int)
    try: got = load(out/(name + ".bmp"))
    except Exception as e: bad.append(name); print("FAIL", name, "no picture", e); continue
    d = np.abs(got - want).max(axis=2); m = float(d.mean()); s = float((d > 24).mean())
    worst.append((round(m, 2), name))
    if m > mean or s > share:
        bad.append(name); print("FAIL", name, "average", round(m, 2), "share off", round(s, 4), "worst", d.max())
    else: pass
    if keep:
        pathlib.Path(keep).mkdir(exist_ok=True)
        Image.fromarray(np.concatenate([got, want, np.stack([np.minimum(d*4, 255)]*3, -1)], 1).astype("uint8")).resize((1080, 300), Image.NEAREST).save(f"{keep}/{name}.png")
# The exact area of a few curved shapes, worked out here on a fine grid: the
# second judge, independent of Edge.
from math import comb
FINE = 16
gy, gx = np.mgrid[0:100*FINE, 0:120*FINE]; gx = (gx + .5) / FINE; gy = (gy + .5) / FINE
def bez(pts, n):
    t = np.linspace(0, 1, n)[:, None]; k = len(pts) - 1
    return sum(comb(k, i) * (1-t)**(k-i) * t**i * np.array(pts[i], float) for i in range(k+1))
def stroked(inside, line, half):
    for p, q in zip(line[:-1], line[1:]):
        x0 = int(max(0, min(p[0], q[0]) - half - 1) * FINE); x1 = int(max(0, min(120, max(p[0], q[0]) + half + 1)) * FINE)
        y0 = int(max(0, min(p[1], q[1]) - half - 1) * FINE); y1 = int(max(0, min(100, max(p[1], q[1]) + half + 1)) * FINE)
        dx, dy = q - p; X = gx[y0:y1, x0:x1]; Y = gy[y0:y1, x0:x1]
        t = np.clip(((X - p[0]) * dx + (Y - p[1]) * dy) / max(dx*dx + dy*dy, 1e-12), 0, 1)
        inside[y0:y1, x0:x1] |= (X - p[0] - t*dx)**2 + (Y - p[1] - t*dy)**2 <= half**2
def exact(name, inside, colour):
    a = inside.reshape(100, FINE, 120, FINE).mean((1, 3))
    want = 255 - a[..., None] * (255 - np.array(colour))
    e = np.abs(load(out/(name + ".bmp")) - want).max(axis=2)
    m = float(e.mean()); s = float((e > 24).mean())
    if m > 1.2 or s > 0.004: bad.append("exact " + name); print("FAIL exact", name, "average", round(m, 2), "share off", round(s, 4), "worst", round(float(e.max())))
if not r.returncode:
    blob = np.concatenate([bez([(10,50),(10,-10),(70,0),(60,50)], 200), bez([(60,50),(50,100),(120,110),(110,40)], 200), bez([(110,40),(100,0),(60,30)], 200)])
    im = Image.new("L", (120*FINE, 100*FINE), 0)
    ImageDraw.Draw(im).polygon([(x*FINE - .5, y*FINE - .5) for x, y in blob], fill=255)
    exact("curves", np.asarray(im) > 127, (20, 160, 60))
    inside = np.zeros(gx.shape, bool)
    stroked(inside, np.array([(20,20),(100,35)], float), 6.5); stroked(inside, np.array([(25,55),(95,55)], float), 6.5)
    stroked(inside, bez([(30,80),(60,60),(90,85)], 50), 6.5)
    exact("cap-round", inside, (30, 60, 220))
    inside = np.zeros(gx.shape, bool)
    for i in range(10): stroked(inside, bez([(5,6+i*9),(40,i*9-10),(80,i*9+30),(115,6+i*9)], 60), 0.35)
    exact("hairline", inside, (0, 0, 0))
print(f"ok {len(worst) - len([n for _, n in worst if n in bad])} of {len(S)} scenes; largest average differences", sorted(worst)[-6:])
# absurd numbers
r = run("damage", "1500")
print(r.stdout.strip() if r.returncode == 0 else "")
if r.returncode: bad.append("damage"); print("FAIL damaged input:", r.stdout[-200:], r.stderr[-600:])
r = run("bench", t=120)
print(r.stdout.strip())
if r.returncode: bad.append("bench"); print("FAIL bench", r.stderr[-400:])
shutil.rmtree(tmp, ignore_errors=True)
print("ALL GOOD" if not bad else f"{len(bad)} FAILED"); sys.exit(bool(bad))
