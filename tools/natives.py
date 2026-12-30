# The table of built-in functions, from the comments above them:
#   //js class Map/0 [: Parent] [noproto] [hide]   the function below makes objects; P_Map, P_MapPrototype
#   //js proto Name : Parent ["Tag"]               an object other objects inherit from; P_Name
#   //js object Math ["Tag"]                       a global object; P_Math
#   //js Map.prototype.get/1 [#k] [as Name]        a method; k is its NX_A, P_Name holds the function
#   //js get Map.prototype.size    //js set ...    getter, setter
#   //js Array.prototype[@@iterator]/0             name is a symbol
#   //js parseInt/2                                a global function
#   //js alias Set.prototype.keys = Set.prototype.values
#   //js tag Map.prototype "Map"                   what Object.prototype.toString says
#   //js hidden name/1                             only NATIVE_name, made while running with jr_native
#   //js setup                                     the function below runs at the end of the installation
#   //js frozen Symbol.prototype[@@toPrimitive]/1  a method that cannot be written to
import re
class table:
    def __init__(self, text):
        self.keys, self.protos, self.syms = set(), set(), set()
        self.ids, self.natives, self.classes, self.objs, self.fns, self.alias, self.tags, self.setups = {}, {}, {}, {}, [], [], [], []
        wait = []
        for line in text.split("\n"):
            if line.startswith("//js "):
                t = line[5:].strip()
                if m := re.fullmatch(r'proto (\w+)\s*:\s*(\w+|null)(?:\s+"([^"]*)")?', t):
                    self.objs[m[1]] = (m[2], m[3], False); self.protos.add(m[1])
                elif m := re.fullmatch(r'object (\w+)(?:\s+"([^"]*)")?', t):
                    self.objs[m[1]] = ("ObjectPrototype", m[2], True); self.protos.add(m[1]); self.keys.add(m[1])
                elif m := re.fullmatch(r"alias (\S+)\s*=\s*(\S+)", t):
                    self.alias.append((self.path(m[1]), self.path(m[2])))
                elif m := re.fullmatch(r'tag (\S+)\s+"([^"]*)"', t): self.tags.append((self.owner(m[1]), m[2]))
                else: wait.append(t)
            elif line.startswith("fn ") and wait:
                f = re.match(r"fn (\w+)", line)[1]
                for t in wait: self.one(t, f)
                wait = []
            elif wait and not line.startswith("//") and line.strip(): raise SystemExit(f"natives: no function below {wait}")
        self.keys |= {"length", "name", "prototype", "constructor"}; self.syms.add("toStringTag")
    def id(self, f): return self.ids.setdefault(f, len(self.ids))
    def owner(self, o):
        if o == "": return ""
        n = o[:-10] + "Prototype" if o.endswith(".prototype") else o
        self.protos.add(n); return n
    def path(self, p):
        if m := re.fullmatch(r"(.*)\[@@(\w+)\]", p): self.syms.add(m[2]); return self.owner(m[1]), "Y_" + m[2]
        o, _, k = p.rpartition("."); self.keys.add(k); return self.owner(o), "K_" + k
    def one(self, t, f):
        if t == "setup": self.setups.append(f); return
        if m := re.fullmatch(r"hidden (\w+)/(\d+)", t): self.natives[m[1]] = self.id(f); return
        if m := re.fullmatch(r"class (\w+)/(\d+)(?:\s*:\s*(\w+))?((?: \w+)*)", t):
            self.classes[m[1]] = (self.id(f), int(m[2]), m[3], m[4].split()); self.keys.add(m[1]); self.protos.add(m[1])
            if "noproto" not in m[4]: self.protos.add(m[1] + "Prototype")
            return
        m = re.fullmatch(r"(?:(get|set|frozen) )?(\S+?)(?:/(\d+))?(?: #(\d+))?(?: as (\w+))?", t)
        if not m: raise SystemExit("natives: cannot read " + t)
        if m[5]: self.protos.add(m[5])
        self.fns.append((m[1], self.path(m[2]), self.id(f), int(m[3] or (1 if m[1] == "set" else 0)), int(m[4] or 0), m[5]))
    def code(self, uses):
        o = ["// Made by tools/natives.py from the //js lines in the other files. Do not edit.", "use js", "use jsk", "use jval", "use jprop", "use jrun", "use jworld", "use jbase"]
        o += [f"use {u}" for u in uses if u not in ("jbase", "main")]
        o += [f"let NATIVE_{n} = {i}" for n, i in self.natives.items()]
        o += ["fn jt_call(h: [i64], w: World, id: i64, at: i64, n: i64) -> i64 {", "    match id {"]
        o += [f"        {i} => {{ return {f}(h, w, at, n) }}" for f, i in self.ids.items()]
        o += ["        _ => { return 8 }", "    }", "    return 8", "}"]
        parts = [[]]
        def e(x):
            if len(parts[-1]) >= 150: parts.append([])
            parts[-1].append("    " + x)
        given = {"ObjectPrototype", "FunctionPrototype"}; done = set(given)
        todo = {n: (p, t) for n, (p, t, g) in self.objs.items() if n not in given}
        for c, (i, l, par, opt) in self.classes.items():
            if "noproto" not in opt and c + "Prototype" not in given: todo.setdefault(c + "Prototype", ((par + "Prototype") if par else "ObjectPrototype", None))
        while todo:
            ready = [n for n, (p, t) in todo.items() if p in done or p == "null"]
            if not ready: raise SystemExit(f"natives: unknown parents {todo}")
            for n in ready:
                p, t = todo.pop(n); done.add(n)
                e(f"jt_proto(h, P_{n}, {'0' if p == 'null' else 'P_' + p})")
                if t: self.tags.append((n, t))
        left = dict(self.classes); made = set()
        while left:
            ready = [c for c, (i, l, par, opt) in left.items() if not par or par in made]
            for c in ready:
                i, l, par, opt = left.pop(c); made.add(c)
                e(f"jt_class(h, P_{c}, {i}, {l}, K_{c}, {'P_' + par if par else 'P_FunctionPrototype'}, {'0' if 'noproto' in opt else 'P_' + c + 'Prototype'}, {'false' if 'hide' in opt else 'true'})")
            if not ready: raise SystemExit(f"natives: unknown parent classes {left}")
        for n, (p, t, g) in self.objs.items():
            if g: e(f"jt_global(h, K_{n}, h[P_{n}])")
        pairs = {}
        for kind, (own, key), i, l, k, as_ in self.fns:
            own = f"h[P_{own}]" if own else "h[H_GLOBAL]"
            if kind in ("get", "set"): pairs.setdefault((own, key), {})[kind] = (i, k, as_)
            else:
                e(f"jt_fn(h, {own}, h[{key}], {i}, {l}, {k}, {4 if kind == 'frozen' else 5})")
                if as_: e(f"h[P_{as_}] = h[H_TMP]")
        for (own, key), d in pairs.items():
            g, s = d.get("get", (-1, 0, None)), d.get("set", (-1, 0, None))
            e(f"jt_pair(h, {own}, h[{key}], {g[0]}, {g[1]}, {s[0]}, {s[1]})")
            if g[2]: e(f"h[P_{g[2]}] = h[H_TMP]")
        for (o1, k1), (o2, k2) in self.alias: e(f"jt_alias(h, {'h[P_' + o1 + ']' if o1 else 'h[H_GLOBAL]'}, h[{k1}], {'h[P_' + o2 + ']' if o2 else 'h[H_GLOBAL]'}, h[{k2}])")
        for own, t in self.tags: e(f'jt_tag(h, h[P_{own}], "{t}")')
        for f in self.setups: e(f"{f}(h, w)")
        for n, p in enumerate(parts): o += [f"fn jt_install{n}(h: [i64], w: World) {{"] + p + ["}"]
        o += ["fn jt_install(h: [i64], w: World) {"] + [f"    jt_install{n}(h, w)" for n in range(len(parts))] + ["}", ""]
        return "\n".join(o)
