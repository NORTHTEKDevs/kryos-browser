# Opens test pages in Edge headless and writes down what layout needs as input
# (tree, computed styles, pseudo elements) and what it must give (rectangles).
import base64, json, pathlib, struct, zlib
from edge import Edge

ROOT = pathlib.Path(__file__).resolve().parents[2]

PROPS = """display position float clear box-sizing width height min-width min-height max-width
max-height aspect-ratio margin-top margin-right margin-bottom margin-left padding-top padding-right
padding-bottom padding-left border-top-width border-right-width border-bottom-width
border-left-width border-top-style border-right-style border-bottom-style border-left-style top right bottom left overflow-x overflow-y scrollbar-width
scrollbar-gutter z-index opacity transform translate rotate scale transform-origin perspective
filter backdrop-filter contain will-change isolation visibility pointer-events direction
unicode-bidi writing-mode font-size font-family font-weight font-style font-kerning line-height
letter-spacing word-spacing text-align text-align-last text-indent text-transform text-wrap-mode
text-wrap-style white-space-collapse word-break overflow-wrap line-break hyphens tab-size
text-overflow vertical-align list-style-type list-style-position list-style-image quotes
border-collapse border-spacing caption-side empty-cells table-layout flex-direction flex-wrap
flex-grow flex-shrink flex-basis order align-items align-self align-content justify-content
justify-items justify-self row-gap column-gap grid-template-columns grid-template-rows
grid-template-areas grid-auto-columns grid-auto-rows grid-auto-flow grid-row-start grid-row-end
grid-column-start grid-column-end content counter-reset counter-increment counter-set
column-count column-width column-span -webkit-line-clamp box-decoration-break break-inside break-before break-after column-fill font-variant-caps font-variant-numeric font-variant-ligatures font-variant-position font-feature-settings appearance""".split()

JS = r"""(() => {
const P = %s, CSS = %s;
const of = (e, pe) => { const c = getComputedStyle(e, pe); return P.map(p => c.getPropertyValue(p)); };
const rects = l => Array.from(l, r => [r.x + scrollX, r.y + scrollY, r.width, r.height].map(v => Math.round(v * 64)));
const nodes = [];
const walk = (n, depth) => {
  if (n.nodeType === 3) {
    const r = document.createRange(); r.selectNodeContents(n);
    nodes.push({d: depth, t: n.data, r: rects(r.getClientRects())}); return;
  }
  if (n.nodeType !== 1) return;
  const tag = n.localName;
  if (tag === 'head' || tag === 'script' || tag === 'style') return;
  const a = {};
  for (const k of ['type','value','placeholder','size','rows','cols','span','colspan','rowspan','start','reversed','multiple','selected','open','width','height','viewBox','dir','slot','name','label','popover'])
    if (n.hasAttribute(k)) a[k] = n.getAttribute(k);
  const o = {d: depth, g: tag, ns: n.namespaceURI.endsWith('svg') ? 1 : 0, a: a, r: rects(n.getClientRects()), e: n};
  if (tag === 'img') o.nat = [n.naturalWidth, n.naturalHeight];
  nodes.push(o);
  o.live = ["min-width", "min-height", "transform", "transform-origin"].map(p => [p, getComputedStyle(n).getPropertyValue(p)]);
  // computed min sizes say 0px for a block where the style says auto
  if (n.computedStyleMap) for (const i of [0, 1]) if (String(n.computedStyleMap().get(o.live[i][0])) === "auto") o.live[i][1] = "auto";
  if (tag === 'svg') return;
  for (const c of n.childNodes) walk(c, depth + 1);
};
walk(document.documentElement, 0);
const rootDisplay = getComputedStyle(document.documentElement).display;
const hide = document.documentElement.style.display;
document.documentElement.style.setProperty('display', 'none', 'important');
for (const o of nodes) {
  const e = o.e; if (!e) continue;
  o.s = of(e);
  for (const [p, v] of o.live) o.s[P.indexOf(p)] = v; delete o.live;
  const pseudo = {};
  for (const [i, pe] of [[0,'::before'],[1,'::after']]) {
    const c = getComputedStyle(e, pe).content;
    if (c !== 'none' && c !== 'normal') pseudo[i] = of(e, pe);
  }
  if (o.s[0] === 'list-item' && CSS.includes('::marker')) pseudo[2] = of(e, '::marker');
  if (CSS.includes('::placeholder') && e.hasAttribute('placeholder')) pseudo[3] = of(e, '::placeholder');
  // only elements a rule names: the style system gives 0 for the others
  if ([...CSS.matchAll(/([^{}]+)::first-line/g)].some(m => e.matches(m[1].trim()))) pseudo[4] = of(e, '::first-line');
  // (Edge answers for every element, also where no rule names it: then it is the element's own style without its box)
  if ([...CSS.matchAll(/([^{}]+)::first-letter/g)].some(m => e.matches(m[1].trim()))) {
    const f = of(e, '::first-letter');
    if (f.join('|') !== o.s.join('|')) pseudo[5] = f;
  }
  if ([...CSS.matchAll(/([^{}]*)::-webkit-scrollbar\s*\{/g)].some(m => e.matches(m[1].trim() || '*'))) pseudo[6] = of(e, '::-webkit-scrollbar');
  o.p = pseudo;
}
// what positioned boxes would have been without their position (Edge only tells what became of them)
const plain = document.createElement('style');
plain.textContent = '*,*::before,*::after{position:static!important;float:none!important}';
document.documentElement.appendChild(plain);
const line = d => /^(inline|ruby)/.test(d);
for (const o of nodes) {
  const e = o.e; if (!e) continue; delete o.e;
  const out = s => s[1] === 'absolute' || s[1] === 'fixed';
  if (out(o.s)) o.s.push(line(getComputedStyle(e).display) ? 'was:inline' : 'was:block');
  for (const [i, pe] of [[0,'::before'],[1,'::after']]) if (o.p[i] && out(o.p[i])) o.p[i].push(line(getComputedStyle(e, pe).display) ? 'was:inline' : 'was:block');
}
plain.remove();
nodes[0].s[0] = rootDisplay;
const probe = document.createElement('div');
const holder = document.createElement('div');
holder.style.setProperty('display', 'none', 'important');
probe.style.setProperty('all', 'initial');
document.documentElement.appendChild(holder); holder.appendChild(probe);
const initial = of(probe);
holder.remove();
document.documentElement.style.display = hide;
return JSON.stringify({mode: document.compatMode === 'BackCompat' ? 1 : 0, initial: initial, nodes: nodes});
})()"""

def png(w, h):
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    raw = (b"\x00" + b"\x88" * w) * h
    data = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 0, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")
    return "data:image/png;base64," + base64.b64encode(data).decode()

def page_text(html):
    """{png:40x30} becomes a data picture of that size; the t face gets its rule."""
    import re
    html = re.sub(r"\{png:(\d+)x(\d+)\}", lambda m: png(int(m[1]), int(m[2])), html)
    if "font-family:t" in html.replace(" ", "") or "px t" in html:
        font = (ROOT / "fonts" / "text.ttf").as_uri()
        rule = "<style>@font-face{font-family:t;src:url(%s)}</style>" % font
        at = html.lower().find(">") + 1 if html.lower().startswith("<!doctype") else 0
        html = html[:at] + rule + html[at:]
    return html

def dump_all(cases, note=lambda s: None):
    """cases: {name: html}. Returns {name: dump}."""
    e = Edge(800, 600)
    out = {}
    try:
        for i, (name, html) in enumerate(cases.items()):
            text = page_text(html)
            e.load(text)
            # fonts and pictures first
            e.eval("Promise.all([document.fonts.ready, ...Array.from(document.images, i => i.decode().catch(()=>0))]).then(()=>1)")
            e.eval("document.body && document.body.offsetHeight")
            e.eval("document.fonts.ready.then(()=>1)")
            out[name] = json.loads(e.eval(JS % (json.dumps(PROPS), json.dumps(text))))
            if i % 100 == 99: note(f"dumped {i + 1}")
    finally:
        e.close()
    return out
