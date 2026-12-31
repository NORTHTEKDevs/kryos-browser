# Makes src/btab.kry: every interface of the web platform we have, from res/webidl.json and
# the //web lines above the functions in src/b*.kry. What nobody wrote is left out, so that
# pages asking "is it there?" get a true answer.   python tools/webgen.py --missing [Name]
#   //web Node.appendChild [#k]      a method; also a mixin's name (ParentNode.append)
#   //web get Node.firstChild        //web set Node.nodeValue        //web static URL.parse
#   //web new Event                  its constructor
#   //web factory Image              new Image()
#   //web pairs URLSearchParams      gives a list block name, value, name, value ...
#   //web show HTML*Element          there even when nothing of it is written here
#   //web field Range startOffset=20 the attribute is this word of the object (one line, no function)
#   //web enum HTMLButtonElement.type submit submit : submit reset button    missing, invalid : known values
#   //web leave HTMLElement.nonce    not made although it could be
# How the numbers are laid out: see src/bweb.kry.
import fnmatch, json, pathlib, re, sys
root = pathlib.Path(__file__).resolve().parent.parent
PRIM = {"any": 0, "undefined": 0, "DOMString": 1, "USVString": 2, "ByteString": 3, "boolean": 4, "long": 5, "unsigned long": 6, "long long": 7, "unsigned long long": 8,
        "short": 9, "unsigned short": 10, "octet": 11, "byte": 12, "double": 13, "float": 13, "unrestricted double": 14, "unrestricted float": 14, "object": 19, "BufferSource": 23, "bigint": 26,
        "ArrayBuffer": 19, "ArrayBufferView": 23, "Function": 16, "WindowProxy": 24}
STR = re.compile(r"\((?:Trusted\w+ or )?(DOMString|USVString)(?: or Trusted\w+)?\)")
UNDEF, NULL, TRUE, FALSE = 8, 16, 24, 32
def jint(n): return -562949953421312 | (n & 4294967295)
def jdbl(f): import struct; return struct.unpack("<q", struct.pack("<d", f))[0] + 562949953421312
KIND = {k: i for i, k in enumerate("native fieldget fieldset refget refset onget onset event illegal enumget htmlctor replace forward tokens".split())}
class Web:
    def __init__(self, src):
        self.D = {}
        for l in open(root / "res/webidl.json", encoding="utf8"):
            if l[0] == "{": d = json.loads(l); self.D[d["n"]] = d
        # what a set of things has, as the interface standard lists it
        for d in self.D.values():
            for m in [m for m in d.get("m", []) if m["k"] == "setlike"]:
                op = lambda n, t, *a: {"k": "op", "t": t, "n": n, "a": list(a)}
                have = {q.get("n") for q in d["m"]}; value = {"t": m["t"][0], "n": "value"}
                add = [{"ro": 1, "k": "attr", "t": "unsigned long", "n": "size"}, op("has", "boolean", value), op("values", "object"), op("keys", "object"), op("entries", "object"),
                       op("forEach", "undefined", {"t": "Function", "n": "callback"}, {"t": "any", "n": "thisArg", "o": 1}), {"k": "same", "n": "values"}]
                d["m"] = [q for q in d["m"] if q is not m] + [q for q in add if q["n"] not in have or q["k"] == "same"]
        # and the HTML standard that this one is never 0 and usually 20
        for m in self.D["HTMLInputElement"]["m"]:
            if m.get("n") == "size": m["x"] = {"CEReactions": True, "ReflectPositive": True, "ReflectDefault": "20"}
        # the DOM standard says in words that these mirror their attribute
        for m in self.D["Element"]["m"]:
            if m.get("n") in ("id", "className", "classList", "slot"): m.setdefault("x", {})["Reflect"] = {"className": "class", "classList": "class"}.get(m["n"], True)
        self.ids, self.impl, self.k, self.show, self.fields, self.enums, self.leave, self.uses = {}, {}, {}, [], {}, {}, set(), []
        for p in sorted(src.glob("b*.kry")):
            if p.name in ("btab.kry", "browser.kry"): continue
            wait, any_ = [], False
            for line in p.read_text(encoding="utf8").split("\n"):
                if line.startswith("//web "):
                    any_ = True; t = line[6:].strip(); w = t.split()
                    if w[0] == "show": self.show += w[1:]
                    elif w[0] == "field": self.fields.update({f"{w[1]}.{a.split('=')[0]}": int(a.split("=")[1]) for a in w[2:]})
                    elif w[0] == "leave": self.leave |= set(w[1:])
                    elif w[0] == "enum":
                        a, b = t.split(":", 1); a = a.split(); self.enums[a[1]] = (a[2], a[3], b.split())
                    else: wait.append(t)
                elif line.startswith("fn ") and wait:
                    f = re.match(r"fn (\w+)", line)[1]
                    for t in wait:
                        m = re.fullmatch(r"(?:(get|set|new|static|factory|pairs) )?([\w.]+)(?: #(\d+))?", t)
                        if not m: raise SystemExit("webgen: cannot read " + t)
                        key = (m[1] or "op", m[2]); assert key not in self.impl, f"webgen: twice {key}"
                        self.impl[key] = self.ids.setdefault(f, len(self.ids)); self.k[key] = int(m[3] or 0)
                    wait = []
                elif wait and line.strip() and not line.startswith(("//", "@")): raise SystemExit(f"webgen: no function below {wait}")
            if any_: self.uses.append(p.stem)
        self.used = set(); self.names, self.nameno = [], {}
        self.ops, self.missing = [], []
        self.choose(); self.build()
    def name(self, s):
        if s not in self.nameno: self.nameno[s] = len(self.names); self.names.append(s)
        return self.nameno[s] * 8 + 7
    def typ(self, t, x=None):
        x = x or {}; fl, ex = 0, 0; seen = 0
        while t.rstrip("?") in self.D and self.D[t.rstrip("?")]["k"] == "typedef" and seen < 9:
            if t.endswith("?"): fl |= 64
            t = self.D[t.rstrip("?")]["t"]; seen += 1
        if t.endswith("?"): fl |= 64; t = t[:-1]
        if m := STR.fullmatch(t): t = m[1]
        if x.get("LegacyNullToEmptyString"): fl |= 512
        if x.get("Clamp"): fl |= 1024
        if x.get("EnforceRange"): fl |= 2048
        if t == "EventHandlerNonNull" or t.endswith("EventHandlerNonNull"): return 22, 0
        if t in PRIM: return PRIM[t] | fl, 0
        if t == "(Node or DOMString)": return 21, 0
        if t.startswith(("sequence<", "FrozenArray<", "ObservableArray<")):
            a, b = self.typ(t[t.index("<") + 1:-1]); return 20 | fl, a + 65536 * (0 if a & 63 == 18 else b)
        d = self.D.get(t)
        if d is None or t.startswith("("): return 24 | fl, 0
        if d["k"] == "interface": return ((15 | fl, self.no[t] + 65536 * self.last[t]) if t in self.no else (24 | fl, 0))
        if d["k"] == "callback": return 16 | fl, 0
        if d["k"] == "callback interface": return 17 | fl, 0
        if d["k"] == "dictionary": return 18 | fl, self.name(t)
        if d["k"] == "enum": return 25 | fl, self.enum(d["v"], t)
        return 24 | fl, 0
    def enum(self, vals, t):
        if t not in self.enumat: self.enumat[t] = len(self.enumlist); self.enumlist += [len(vals) * 8, self.name(t)] + [self.name(v) for v in vals]
        return self.enumat[t]
    def default(self, d):
        if d is None: return UNDEF
        if d in ("true", "false", "null", "undefined"): return {"true": TRUE, "false": FALSE, "null": NULL, "undefined": UNDEF}[d]
        if d[0] == '"': return self.name(d[1:-1])
        if d in ("{}", "[]"): return UNDEF
        try: return jint(int(d, 0)) if -2 ** 31 <= int(d, 0) < 2 ** 31 else jdbl(float(int(d, 0)))
        except ValueError:
            try: f = float(d); return jint(int(f)) if f == int(f) else jdbl(f)
            except ValueError: return UNDEF
    def op(self, kind, param, iface, flags, req, name, args, check=None):
        at = len(self.ops); lo, hi = (0, 0) if check is None else (self.no[check], self.last[check])
        self.ops += [KIND[kind] * 8, param if param < 0 or (param & 7 == 7 and kind not in ("native", "fieldget", "fieldset", "event", "htmlctor", "replace", "illegal")) else param * 8, lo * 8, hi * 8, flags * 8, req * 8, len(args) * 8, self.name(name), self.name(iface)]
        for a in args: self.ops += [a[0] * 8, a[1] if len(a) > 4 else a[1] * 8, a[2], a[3]]
        return at
    def members(self, n):
        d = self.D[n]
        for m in d.get("m", []): yield n, m
        for b in d.get("i", []):
            if b in self.D: yield from ((b, m) for _, m in self.members(b))
    def written(self, owner, n, m):
        if m["k"] == "new": return ("new", n) in self.impl
        q = [f"{n}.{m.get('n')}", f"{owner}.{m.get('n')}"]
        return any((k, x) in self.impl for k in ("op", "get", "set", "static") for x in q) or any(x in self.fields or x in self.enums for x in q)
    def choose(self):
        inter = {n for n, d in self.D.items() if d["k"] == "interface" or (d["k"] == "callback interface" and any(m["k"] == "const" for m in d["m"]))}
        want = {n for n in inter if any(fnmatch.fnmatchcase(n, p) for p in self.show) or any(self.written(o, n, m) for o, m in self.members(n) if o == n)}
        for n in list(want):
            p = self.D[n].get("p")
            while p: want.add(p); p = self.D[p].get("p")
        kids = {}
        for n in sorted(want): kids.setdefault(self.D[n].get("p"), []).append(n)
        self.order, self.no, self.last = [], {}, {}
        def walk(n):
            self.no[n] = len(self.order) + 1; self.order.append(n)
            for k in kids.get(n, []): walk(k)
            self.last[n] = len(self.order)
        for n in kids.get(None, []): walk(n)
        self.spaces = [n for n, d in self.D.items() if d["k"] == "namespace" and any(k[1].startswith(n + ".") for k in self.impl)]
    def dict(self, n):
        d = self.D.get(n)
        if not d: return []
        return self.dict(d.get("p")) + sorted(d["m"], key=lambda m: m["n"])
    def build(self):
        self.enumlist, self.enumat = [], {}; self.ifaces = []; self.size, self.word = {}, {}
        for n in self.order: self.iface(n)
        for n in self.spaces: self.iface(n)
        for key in self.impl:
            if key not in self.used and key[0] != "factory": raise SystemExit(f"webgen: {key} is in no interface")
    def isevent(self, n):
        while n: 
            if n == "Event": return True
            n = self.D[n].get("p")
        return False
    def fieldsof(self, n):
        # own words of the attributes of an event
        p = self.D[n].get("p"); at = 17 if n == "Event" else self.size.get(p, 0)
        have = {**self.word.get(p, {})}
        if n == "Event": have.update(type=6, target=7, currentTarget=8, timeStamp=11, bubbles=13, cancelable=14, composed=15)
        init = next((self.D[a["t"]]["n"] for m in self.D[n]["m"] if m["k"] == "new" for a in m["a"] if a["t"] in self.D and self.D[a["t"]]["k"] == "dictionary"), None)
        for m in self.dict(init) if init else []:
            if m["n"] not in have: have[m["n"]] = 16 if m["n"] == "relatedTarget" else at; at += m["n"] != "relatedTarget"
        self.word[n], self.size[n] = have, at
        return init
    def iface(self, n):
        d = self.D[n]; ev = d["k"] == "interface" and self.isevent(n); init = self.fieldsof(n) if ev else None
        mem, over = [], {}; glob = n == "Window"
        ms = list(self.members(n))
        for o, m in ms:
            if m["k"] == "op": over[m["n"], m.get("st", 0)] = over.get((m["n"], m.get("st", 0)), []) + [m]
        ctor, clen, unscop, done = -1, 0, [], set()
        def find(kind, o, name):
            for q in (f"{n}.{name}", f"{o}.{name}"):
                if (kind, q) in self.impl: self.used.add((kind, q)); return self.impl[kind, q], self.k[kind, q]
            return None
        def args(a, raw=False):
            r = []
            for x in a:
                t, e = (24, 0) if raw else self.typ(x["t"], x.get("x"))
                if x.get("o"): t |= 128
                if x.get("v"): t |= 256
                r.append((t, e, self.default(x.get("d")), self.name(x["n"])) + ((1,) if e & 7 == 7 and t & 63 == 18 else ()))
            return r
        def req(a): return sum(1 for x in a if not x.get("o") and not x.get("v"))
        lenient = 8 if n in ("Window", "EventTarget") else 0
        here = None if d["k"] == "namespace" else n
        for o, m in ms:
            x = m.get("x", {}); k = m["k"]; nm = m.get("n", ""); ce = 2 if "CEReactions" in x else 0; un = "LegacyUnforgeable" in x
            if f"{n}.{nm}" in self.leave or f"{o}.{nm}" in self.leave: continue
            if k == "new":
                news = [q["a"] for _, q in ms if q["k"] == "new"]; clen = min(req(a) for a in news)
                if ("new", n) in self.impl:
                    if ctor < 0: self.used.add(("new", n)); ctor = self.op("native", self.impl["new", n] + 65536 * self.k["new", n], n, 32, clen, n, args(news[0], len(news) > 1))
                elif ev:
                    fs = [(self.typ(f["t"], f.get("x")), f) for f in self.dict(init)] if init else []
                    a = [(1, 0, UNDEF, self.name("type"))]
                    for (t, e), f in fs: a.append((t | (self.word[n][f["n"]] << 16) | (32768 if f.get("r") else 0), e, UNDEF if "d" not in f else self.default(f["d"]), self.name(f["n"])) + ((1,) if t & 63 == 18 else ()))
                    ctor = self.op("event", self.no[n], n, 32, clen, n, a)
                elif "HTMLConstructor" in x: ctor = self.op("htmlctor", self.no[n], n, 32, 0, n, [])
            elif k == "const": mem.append((2, self.name(nm), self.default(m["d"]), 0, 2))
            elif k == "op" and nm:
                st = m.get("st", 0)
                if (nm, st) in done: continue
                done.add((nm, st)); f = find("static" if st else "op", o, nm)
                if not f:
                    if nm != "toString" or not any(q.get("sp") == "stringifier" and q["k"] == "attr" for _, q in ms): self.missing.append(f"{n}.{nm}()")
                    continue
                al = over[nm, st]; raw = len(al) > 1; r = min(req(q["a"]) for q in al); long = max(al, key=lambda q: len(q["a"]))["a"]
                at = self.op("native", f[0] + 65536 * f[1], n, ce | (1 if m["t"].startswith("Promise<") else 0) | lenient | (16 if raw else 0), r, nm, args(long, raw), None if st else here)
                mem.append((3 if st else 0, self.name(nm), at * 8, r * 8, 2 if un else 7))
                if "Unscopable" in x: unscop.append(nm)
            elif k == "attr":
                st = m.get("st", 0); t, e = self.typ(m["t"], x); g = s = -1; ro = m.get("ro"); q = next((z for z in (f"{n}.{nm}", f"{o}.{nm}") if z in self.fields), None)
                fg, fs = find("get", o, nm), find("set", o, nm); en = next((z for z in (f"{n}.{nm}", f"{o}.{nm}") if z in self.enums), None)
                ref = next((a for a in x if a.startswith("Reflect")), None)
                attr = x.get("Reflect") if isinstance(x.get("Reflect"), str) else x.get("ReflectSetter") if isinstance(x.get("ReflectSetter"), str) else {"className": "class", "htmlFor": "for", "httpEquiv": "http-equiv", "acceptCharset": "accept-charset"}.get(nm, nm.lower())
                chk = None if st else here
                if fg: g = self.op("native", fg[0] + 65536 * fg[1], n, lenient | (1 if m["t"].startswith("Promise<") else 0), 0, nm, [], chk)
                elif q: g = self.op("fieldget", self.fields[q], n, lenient, 0, nm, [], chk)
                elif ev and nm in self.word[n]: g = self.op("fieldget", self.word[n][nm], n, 0, 0, nm, [], chk)
                elif t == 22: g = self.op("onget", self.name(nm[2:]), n, lenient, 0, nm, [], chk)
                elif en:
                    a, b, v = self.enums[en]; f = lambda z: {"none": self.name(""), "null": NULL}.get(z) or self.name(z)
                    g = self.op("enumget", self.name(attr), n, 0, 0, nm, [(1, self.enum(v, "~" + en), f(a), f(b))], chk)
                elif ref and ref != "ReflectSetter":
                    how = {"Reflect": 0, "ReflectURL": 1, "ReflectNonNegative": 2, "ReflectPositive": 3, "ReflectPositiveWithFallback": 4, "ReflectRange": 5, "ReflectDefault": 0}
                    h_ = max(how.get(z, 0) for z in x); rg = x.get("ReflectRange") or [0, 0]
                    if t & 63 == 15 and self.D[m["t"].rstrip("?")]["n"] == "DOMTokenList": g = self.op("tokens", self.name(attr), n, 0, 0, nm, [], chk)
                    else: g = self.op("refget", self.name(attr), n, 0, 0, nm, [(t | h_ << 16, e, self.default(x["ReflectDefault"]) if "ReflectDefault" in x and x["ReflectDefault"] is not True else UNDEF, int(rg[0]) * 8), (0, 0, UNDEF, int(rg[-1]) * 8)], chk)
                if g < 0: self.missing.append(f"{n}.{nm}"); continue
                a = [(t, e, UNDEF, self.name(nm)) + ((1,) if t & 63 == 18 else ())]
                if fs: s = self.op("native", fs[0] + 65536 * fs[1], n, ce | lenient | 64, 1, nm, a, chk)
                elif x.get("PutForwards"): s = self.op("forward", self.name(x["PutForwards"]), n, lenient | 64, 1, nm, [(0, 0, UNDEF, self.name(nm))], chk)
                elif x.get("Replaceable"): s = self.op("replace", 0, n, lenient | 64, 1, nm, [(0, 0, UNDEF, self.name(nm))], chk)
                elif ro: pass
                elif q: s = self.op("fieldset", self.fields[q], n, lenient | 64, 1, nm, a, chk)
                elif t == 22: s = self.op("onset", self.name(nm[2:]), n, lenient | 64, 1, nm, a, chk)
                elif ref or en: s = self.op("refset", self.name(attr), n, ce | 64, 1, nm, [(a[0][0], e, UNDEF, a[0][3])], chk)
                elif "LegacyLenientSetter" not in x: self.missing.append(f"{n}.{nm}=")
                mem.append((5 if st else 1, self.name(nm), g * 8, s * 8, 2 if un else 6))
                if "Unscopable" in x: unscop.append(nm)
                if m.get("sp") == "stringifier": mem.append((0, self.name("toString"), g * 8, 0, 7))
            elif k == "async_iterable":
                f = find("op", o, "values")
                if f: mem.append((9, self.name("values"), self.op("native", f[0] + 65536 * f[1], n, 0, 0, "values", args(m.get("a", [])), here) * 8, 0, 7))
                else: self.missing.append(f"{n}[async_iterable]")
            elif k == "same":
                if any(q[1] == self.name("values") for q in mem): mem.append((10, self.name("values"), 0, 0, 7))
            elif k == "iterable" and len(m["t"]) == 1: mem.append((4, self.name("values"), 1 * 8, 0, 7))
            elif k == "iterable":
                f = find("pairs", o, "") or (self.used.add(("pairs", n)) or (self.impl["pairs", n], 0) if ("pairs", n) in self.impl else None)
                if f: mem.append((6, self.name(n), self.op("native", f[0], n, 0, 0, n, [], here) * 8, 0, 7))
                else: self.missing.append(f"{n}[iterable]")
            elif k == "op" and m.get("sp") == "getter" and m["a"][0]["t"] == "unsigned long": pass
            if k == "op" and m.get("sp") == "getter" and m["a"][0]["t"] == "unsigned long" and not any(q["k"] == "iterable" for _, q in ms): mem.append((4, self.name("values"), 0, 0, 7))
        if unscop: mem.append((7, self.name(" ".join(unscop)), 0, 0, 0))
        if ctor < 0 and d["k"] in ("interface", "callback interface"): ctor = self.op("illegal", 0, n, 32, 0, n, [])
        for f in d.get("x", {}).get("LegacyFactoryFunction", []) if isinstance(d.get("x", {}).get("LegacyFactoryFunction"), list) else []: pass
        fl = (1 if d["k"] != "namespace" else 0) | (2 if ev else 0) | (4 if glob else 0)
        al = d.get("x", {}).get("LegacyWindowAlias"); al = al if isinstance(al, list) else [al] if al else []
        self.ifaces += [self.name(n), self.no.get(d.get("p"), 0) * 8, self.size.get(n, 0) * 8, fl * 8, ctor * 8, clen * 8, (len(mem) + len(al)) * 8]
        for a in al: self.ifaces += [8 * 8, self.name(a), 0, 0, 0]
        for q in mem: self.ifaces += [q[0] * 8, *q[1:4], q[4] * 8]
    # names of the global object that a worker does not have
    def windowonly(self, fac):
        l = list(fac)
        for n in self.order:
            x = self.D[n].get("x", {}); e = x.get("Exposed", "Window"); e = e if isinstance(e, list) else [e]
            if not {"*", "Worker", "DedicatedWorker"} & set(e): a = x.get("LegacyWindowAlias", []); l += [n] + (a if isinstance(a, list) else [a])
        keep = {"self", "name", "location", "navigator", "onmessage", "onmessageerror", "onerror", "onlanguagechange", "onoffline", "ononline", "onrejectionhandled", "onunhandledrejection"}
        for n in ["Window"] + [i for i in self.D["Window"]["i"] if i not in ("WindowOrWorkerGlobalScope", "AnimationFrameProvider")]:
            l += [m["n"] for m in self.D[n]["m"] if m["k"] in ("attr", "op") and m.get("n") and m["n"] not in keep]
        return list(dict.fromkeys(l))
    def code(self):
        fac = {n: i for (k, n), i in self.impl.items() if k == "factory"}
        o = ["// Made by tools/webgen.py from res/webidl.json and the //web lines. Do not edit.", "use js", "use jsk", "use jworld"] + [f"use {u}" for u in self.uses]
        for n in self.order: o += [f"let IF_{n} = {self.no[n]}", f"let IT_{n} = {self.last[n]}"]
        o += [f"let IF_COUNT = {len(self.order)}", f"let IF_SPACES = {len(self.spaces)}"]
        o += [f"let ES_{n} = {self.size[n]}" for n in self.order if n in self.size]
        o += [f"let EF_{n}_{a} = {w}" for n in self.order if n in self.word for a, w in self.word[n].items() if a not in self.word.get(self.D[n].get("p"), {})]
        o += ["fn bt_call(h: [i64], w: World, id: i64, at: i64, n: i64) -> i64 {", "    match id {"] + [f"        {i} => {{ return {f}(h, w, at, n) }}" for f, i in self.ids.items()] + ["        _ => { return 8 }", "    }", "    return 8", "}"]
        def text(f, l, sep=" "):
            parts, cur, size = [], [], 0
            for z in l:
                z = str(z); cur.append(z); size += len(z) + 1
                if size > 6000: parts.append(cur); cur, size = [], 0
            if cur: parts.append(cur)
            o.extend([f"fn {f}() -> [str] {{", "    return ["] + [f'        "{sep.join(p)}",' for p in parts] + ["    ]", "}"])
        text("bt_names", [n.replace(" ", "~") or "~~" for n in self.names]); text("bt_ops", self.ops); text("bt_ifaces", self.ifaces); text("bt_enums", self.enumlist)
        text("bt_factories", [f"{n} {i}" for n, i in fac.items()] or ["~ 0"])
        text("bt_windowonly", self.windowonly(fac))
        return "\n".join(o) + "\n"
def make(src):
    w = Web(src); p = src / "btab.kry"; new = w.code()
    if not p.exists() or p.read_text(encoding="utf8") != new: p.write_text(new, encoding="utf8", newline="\n")
    return w
if __name__ == "__main__":
    w = make(root / "src") if "--missing" not in sys.argv else Web(root / "src")
    if "--missing" in sys.argv: print("\n".join(m for m in w.missing if len(sys.argv) < 3 or m.startswith(sys.argv[2])))
    print(f"{len(w.order)} interfaces, {len(w.ids)} functions written, {len(w.ops)} op words, {len(w.names)} names, {len(w.missing)} members missing")
