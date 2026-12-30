# Packs test262 into 14 large files, once: opening 54,000 small ones takes minutes on Windows.
# pack(i): "K length path-number flags\n" + bytes, repeated. Index: list of (path, kind, neg, includes, flags, features).
import concurrent.futures as cf, pathlib, pickle, re, sys
suite = pathlib.Path.home()/"kryos-tools/suites/test262"; out = pathlib.Path.home()/"kryos-tools/suites/packed"; N = 14
skip = {"decorators","explicit-resource-management","source-phase-imports","import-defer","source-phase-imports-module-source","import-bytes"}
def read(p):
    t = p.read_bytes().decode("utf8", "surrogatepass")
    m = re.search(r"/\*---(.*?)---\*/", t, re.S); meta = m.group(1) if m else ""
    def lst(k):
        x = re.search(k + r":\s*\[(.*?)\]", meta, re.S)
        r = {y.strip() for y in x.group(1).split(",") if y.strip()} if x else set()
        x = re.search(k + r":[ ]*\n((?:\s*- .*\n?)+)", meta)
        if x: r |= {y.strip()[2:].strip() for y in x.group(1).strip().split("\n")}
        return r
    neg = re.search(r"phase:\s*(\w+)\s*\n\s*type:\s*(\w+)", meta) or re.search(r"type:\s*(\w+)\s*\n\s*phase:\s*(\w+)", meta)
    ng = None
    if neg: a, b = neg.groups(); ng = (a, b) if a in ("parse","resolution","runtime","early") else (b, a)
    inc = re.search(r"includes:\s*\[(.*?)\]", meta, re.S); inc = [y.strip() for y in inc.group(1).split(",") if y.strip()] if inc else []
    x = re.search(r"includes:[ ]*\n((?:\s*- .*\n?)+)", meta)
    if x: inc += [y.strip()[2:].strip() for y in x.group(1).strip().split("\n")]
    return p.relative_to(suite/"test").as_posix(), t, ng, inc, lst("flags"), lst("features")
def make():
    out.mkdir(exist_ok=True)
    fs = sorted(p for p in (suite/"test").rglob("*.js") if not p.name.endswith("_FIXTURE.js"))
    with cf.ThreadPoolExecutor(32) as ex: all_ = list(ex.map(read, fs))
    index = [(a, b, n, i, f, e) for a, b, n, i, f, e in all_ if not (e & skip)]
    pickle.dump(index, open(out/"index.pickle", "wb"))
    return index
def load():
    p = out/"index.pickle"
    return pickle.load(open(p, "rb")) if p.exists() else make()
if __name__ == "__main__": print(len(make()), "tests packed")
