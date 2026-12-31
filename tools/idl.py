# Reads interface descriptions (WebIDL, from the folder interfaces/ of web-platform-tests) and
# writes the facts we use to res/webidl.json, one definition per line.
#   python tools/idl.py ~/kryos-tools/suites/wpt/interfaces
import json, pathlib, re, sys
FILES = """dom html cssom cssom-view uievents pointerevents pointerlock touch-events url fetch xhr FileAPI encoding webcrypto hr-time
performance-timeline user-timing resource-timing navigation-timing intersection-observer resize-observer selection-api console geometry
SVG clipboard-apis input-events websockets requestidlecallback css-transitions css-animations streams compression css-conditional css-font-loading
screen-orientation beacon fullscreen permissions storage input-device-capabilities svg-animations wai-aria css-pseudo css-cascade css-fonts css-animations-2
css-transitions-2 web-animations referrer-policy network-information notifications scheduling-apis largest-contentful-paint layout-instability paint-timing
event-timing longtasks webidl mathml-core css-counter-styles css-nesting css-contain css-shadow css-parts CSP IndexedDB media-source media-capabilities""".split()
TOK = re.compile(r'\s+|//[^\n]*|/\*.*?\*/|("[^"]*")|(-?(?:0[xX][0-9a-fA-F]+|\d+\.\d*(?:[eE][-+]?\d+)?|\d+[eE][-+]?\d+|\d+))|([_-]?[A-Za-z][\w-]*)|(\.\.\.|.)', re.S)
def tokens(s): return [m[0] for m in TOK.finditer(s) if m.lastindex]
class P:
    def __init__(self, s): self.t = tokens(s); self.i = 0
    def pk(self, k=0): return self.t[self.i + k] if self.i + k < len(self.t) else ""
    def nx(self): self.i += 1; return self.t[self.i - 1]
    def eat(self, x):
        if self.pk() == x: self.i += 1; return True
        return False
    def want(self, x):
        if not self.eat(x): raise SystemExit(f"idl: expected {x}, found {' '.join(self.t[self.i-12:self.i+6])}")
    def ident(self): return self.nx().lstrip("_")
    def ext(self):
        x = {}
        while self.eat("["):
            while not self.eat("]"):
                n = self.ident(); v = True
                if self.eat("="):
                    if self.eat("("):
                        v = []
                        while not self.eat(")"):
                            if self.pk() != ",": v.append(self.pk().strip('"'))
                            self.nx()
                    else:
                        v = self.nx().strip('"')
                        if self.pk() == "(": self.skip()
                elif self.pk() == "(": self.skip()
                x[n] = v; self.eat(",")
        return x
    def skip(self):
        d = 0
        while True:
            c = self.nx(); d += (c == "(") - (c == ")")
            if d == 0: return
    def type(self, x=None):
        e = self.ext()
        if x is not None: x.update(e)
        if self.eat("("):
            u = [self.type(x)]
            while self.eat("or"): u.append(self.type(x))
            self.want(")"); t = "(" + " or ".join(u) + ")"
        else:
            t = self.ident()
            if t == "unsigned": t += " " + self.nx()
            if t == "unrestricted": t += " " + self.nx()
            if t.endswith("long") and self.eat("long"): t += " long"
            if self.eat("<"):
                a = [self.type()]
                while self.eat(","): a.append(self.type())
                self.want(">"); t += "<" + ", ".join(a) + ">"
        if self.eat("?"): t += "?"
        return t
    def value(self):
        v = self.nx()
        if v == "[": self.want("]"); return "[]"
        if v == "{": self.want("}"); return "{}"
        return v
    def args(self):
        self.want("("); r = []
        while not self.eat(")"):
            x = self.ext(); o = self.eat("optional"); a = {"t": self.type(x)}
            if o: a["o"] = 1
            if self.eat("..."): a["v"] = 1
            a["n"] = self.ident()
            if self.eat("="): a["d"] = self.value()
            if x: a["x"] = x
            r.append(a); self.eat(",")
        return r
    def member(self, dic):
        x = self.ext(); m = {}
        if dic:
            m["k"] = "field"
            if self.eat("required"): m["r"] = 1
            m["t"] = self.type(x); m["n"] = self.ident()
            if self.eat("="): m["d"] = self.value()
        elif self.eat("const"): m = {"k": "const", "t": self.type(), "n": self.ident()}; self.want("="); m["d"] = self.nx()
        elif self.pk() == "constructor" and self.pk(1) == "(": self.nx(); m = {"k": "new", "a": self.args()}
        elif self.pk() in ("iterable", "maplike", "setlike", "async_iterable", "async") or self.pk() == "readonly" and self.pk(1) in ("maplike", "setlike"):
            if self.eat("readonly"): m["ro"] = 1
            if self.eat("async"): m["k"] = "async_iterable"; self.nx()
            else: m["k"] = self.nx()
            self.want("<"); a = [self.type()]
            while self.eat(","): a.append(self.type())
            self.want(">"); m["t"] = a
            if self.pk() == "(": m["a"] = self.args()
        elif self.eat("stringifier"):
            if self.eat(";"): return {"k": "op", "sp": "stringifier", "n": "toString", "t": "DOMString", "a": []}
            m = self.rest(x); m["sp"] = "stringifier"
        else: m = self.rest(x)
        if x: m["x"] = x
        self.want(";"); return m
    def rest(self, x):
        m = {}
        if self.eat("static"): m["st"] = 1
        self.eat("inherit")
        if self.pk() in ("getter", "setter", "deleter"): m["sp"] = self.nx()
        if self.eat("readonly"): m["ro"] = 1
        if self.eat("attribute"): m["k"] = "attr"; m["t"] = self.type(x); m["n"] = self.ident()
        else: m["k"] = "op"; m["t"] = self.type(x); m["n"] = "" if self.pk() == "(" else self.ident(); m["a"] = self.args()
        return m
    def all(self):
        while self.pk():
            x = self.ext(); part = self.eat("partial"); d = {"x": x} if x else {}
            w = self.nx()
            if w == "callback" and self.pk() == "interface": self.nx(); w = "callback interface"
            if w == "interface" and self.pk() == "mixin": self.nx(); w = "mixin"
            if w in ("interface", "mixin", "callback interface", "dictionary", "namespace"):
                d.update(k=w, n=self.ident()); 
                if self.eat(":"): d["p"] = self.ident()
                if not self.eat("{"): self.want(";"); continue
                d["m"] = []
                while not self.eat("}"): d["m"].append(self.member(w == "dictionary"))
            elif w == "enum":
                d.update(k=w, n=self.ident(), v=[]); self.want("{")
                while not self.eat("}"):
                    if self.pk() != ",": d["v"].append(self.pk()[1:-1])
                    self.nx()
            elif w == "typedef": d.update(k=w, t=self.type(), n=self.ident())
            elif w == "callback": d.update(k=w, n=self.ident()); self.want("="); d["t"] = self.type(); d["a"] = self.args()
            else:
                assert self.nx() == "includes", w; d.update(k="includes", n=w, p=self.ident())
            self.want(";"); d["part"] = part; yield d
src = pathlib.Path(sys.argv[1]).expanduser(); defs, inc, parts = {}, [], []
for f in FILES:
    p = src / (f + ".idl")
    if not p.exists(): print("not there:", f); continue
    for d in P(p.read_text(encoding="utf8")).all():
        part = d.pop("part")
        if d["k"] == "includes": inc.append((d["n"], d["p"]))
        elif part: parts.append(d)
        else: defs[d["n"]] = d
def window(x): e = (x or {}).get("Exposed", "Window"); return e in ("*", "Window") or isinstance(e, list) and "Window" in e
for d in parts:
    if d["n"] in defs:
        for m in d["m"]:
            if not window(d.get("x")): continue
            defs[d["n"]]["m"].append(m)
# browsers have it although no standard does
defs["HTMLDocument"] = {"k": "interface", "n": "HTMLDocument", "p": "Document", "x": {"Exposed": "Window"}, "m": []}
out = ["// Interfaces of the web platform. Made by tools/idl.py from the interface descriptions of the W3C and WHATWG standards", "// (as collected in web-platform-tests/interfaces). k kind, n name, p parent, m members, t type, a arguments, x remarks."]
for n in sorted(defs):
    d = defs[n]
    if d["k"] in ("interface", "namespace") and not window(d.get("x")): continue
    if "m" in d: d["m"] = [m for m in d["m"] if window(m.get("x"))]
    if d["k"] in ("interface", "mixin"): d["i"] = sorted({b for a, b in inc if a == n})
    out.append(json.dumps(d, separators=(",", ":")))
pathlib.Path("res/webidl.json").write_text("\n".join(out) + "\n", encoding="utf8", newline="\n")
ks = {}
for d in defs.values(): ks[d["k"]] = ks.get(d["k"], 0) + 1
print(ks, "members", sum(len(d.get("m", [])) for d in defs.values()))
