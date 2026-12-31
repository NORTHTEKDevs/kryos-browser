# Layout against Edge.  python test/layout/check.py [--fresh] [--cases PREFIX] [-v]
# Edge's answers are kept in data/; --fresh asks Edge again.
import concurrent.futures as cf, gzip, hashlib, json, os, pathlib, shutil, subprocess, sys, tempfile, time

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.append(str(ROOT / "test"))
import kb, cases, convert, dump

DATA = HERE / "data" / "dumps.json.gz"
MODULES = ["style", "dom", "js", "font", "shape", "pict", "raw", "draw", "brot", "woff", "webp", "path", "ico", "jstub"]

def digest(s): return hashlib.sha1(s.encode("utf8")).hexdigest()[:12]

def load():
    if not DATA.exists(): return {}
    d = json.loads(gzip.decompress(DATA.read_bytes()))
    styles = d["styles"]
    for x in d["cases"].values():
        dm = x["dump"]
        dm["initial"] = styles[dm["initial"]]
        for n in dm["nodes"]:
            if "s" in n:
                n["s"] = styles[n["s"]]
                n["p"] = {k: styles[v] for k, v in n["p"].items()}
    return d["cases"]

def save(all_):
    styles, index = [], {}
    def sid(s):
        k = tuple(s)
        if k not in index: index[k] = len(styles); styles.append(s)
        return index[k]
    out = {}
    for name, x in all_.items():
        dm = dict(x["dump"])
        dm["initial"] = sid(dm["initial"])
        dm["nodes"] = [dict(n, s=sid(n["s"]), p={k: sid(v) for k, v in n["p"].items()}) if "s" in n else n for n in dm["nodes"]]
        out[name] = {"hash": x["hash"], "dump": dm}
    DATA.parent.mkdir(exist_ok=True)
    DATA.write_bytes(gzip.compress(json.dumps({"styles": styles, "cases": out}, separators=(",", ":")).encode(), 9, mtime=0))

def build(work, main="main.kry", release=True):
    src = work / "src"
    src.mkdir(parents=True, exist_ok=True)
    shutil.copy(ROOT / "kryos.toml", work)
    for f in ROOT.glob("src/la*.kry"):
        if f.name != "layout.kry": shutil.copy(f, src)
    for m in MODULES:
        f = ROOT / "src" / (m + ".kry")
        if f.exists(): shutil.copy(f, src)
    # the tests give finished styles, so a small stand-in takes the style system's place
    shutil.copy(HERE / "csstub.kry", src / "lacs.kry")
    shutil.copy(HERE / "selstub.kry", src / "cssel.kry")
    shutil.copy(HERE / "fieldstub.kry", src / "lafield.kry")
    shutil.copy(HERE / "foreignstub.kry", src / "laforeign.kry")
    for f in src.glob("la*.kry"):
        t = f.read_text(encoding="utf8")
        t2 = t.replace("\nuse cshost\n", "\nuse lacs\n").replace("\nuse field\n", "\nuse lafield\n")
        if t2 != t: f.write_text(t2, encoding="utf8", newline="\n")
    shutil.copy(HERE / main, src / "main.kry")
    subprocess.run([sys.executable, str(ROOT / "tools" / "names.py"), str(work)], capture_output=True, check=True)
    r = kb.build(str(work), "t.exe", release)
    if r.returncode != 0:
        print((r.stdout + r.stderr)[-4000:]); print("1 FAILED"); sys.exit(1)
    return work / "t.exe"

# --- comparing ----------------------------------------------------------------
def merged(flat):
    """Rectangles from a flat list; pieces that touch on one line are one."""
    out = []
    for i in range(0, len(flat), 4):
        r = list(flat[i:i + 4])
        # an ellipsized run: Edge lists the whole run and then what is shown
        if out and abs(out[-1][0] - r[0]) <= 64 and abs(out[-1][1] - r[1]) <= 64 and abs(out[-1][3] - r[3]) <= 64 and r[2] > 0:
            out[-1][2] = min(out[-1][2], r[2])
            continue
        if out:
            p = out[-1]
            if abs(p[1] - r[1]) <= 64 and abs(p[3] - r[3]) <= 64 and abs(p[0] + p[2] - r[0]) <= 64 and (p[2] > 0 or r[2] > 0):
                p[2] = r[0] + r[2] - p[0]
                continue
        out.append(r)
    return out

def shut(nodes):
    """What is inside a closed <details>, its summary left aside: Edge still tells where it would be, we make no boxes for it."""
    out, at, seen = set(), None, False
    for i, n in enumerate(nodes):
        if at is not None and n["d"] <= at: at = None
        if at is None:
            if n.get("g") == "details" and "open" not in n["a"]: at, seen, inside = n["d"], False, None
            continue
        if n["d"] == at + 1:
            inside = n.get("g") == "summary" and not seen
            seen = seen or inside
        if not inside: out.add(i)
    return out

def compare(dm, got):
    """-> (good, total, first differences)"""
    good = total = 0
    bad = []
    closed = shut(dm["nodes"])
    for i, n in enumerate(dm["nodes"]):
        if i in closed: continue
        want = merged([v for r in n["r"] for v in r])
        have = merged(got.get(i, []))
        count = max(len(want), len(have))
        if count == 0: continue
        total += count
        for k in range(min(len(want), len(have))):
            if all(abs(a - b) <= 64 for a, b in zip(want[k], have[k])): good += 1
            elif len(bad) < 6: bad.append((i, n.get("g", "#text"), [v / 64 for v in want[k]], [v / 64 for v in have[k]]))
        if len(want) != len(have) and len(bad) < 6:
            bad.append((i, n.get("g", "#text"), f"{len(want)} rects", f"{len(have)} rects"))
    return good, total, bad

# --- speed --------------------------------------------------------------------
def big_page(dm, cards):
    """The cards of the kept small page, repeated with other words."""
    nodes = dm["nodes"]
    first = next(i for i, n in enumerate(nodes) if n.get("d") == 2)
    body, rest = nodes[:first], nodes[first:]
    card = rest[:next(i for i, n in enumerate(rest) if i and n.get("d") == 2)]
    out = list(body)
    for k in range(cards):
        for n in card:
            out.append(dict(n, t=cases.words(len(n["t"].split()) or 1, k * 131 + len(n["t"])) + " ") if "t" in n and n["t"].strip() else n)
    return dict(dm, nodes=out)

# --- hostile pages ------------------------------------------------------------
import random

def mutate(rng, kept, pool):
    """A kept page with its tree and styles damaged."""
    name = rng.choice(list(kept))
    dm = kept[name]["dump"]
    nodes = [dict(n) for n in dm["nodes"]]
    hostile = ["1000000000px", "-1000000000px", "99999999%", "0px", "-50%", "calc(100% - 99999999px)", "auto", "min-content", "max-content", "fit-content(1px)"]
    for _ in range(rng.randint(1, 12)):
        k = rng.randrange(len(nodes))
        n = nodes[k]
        what = rng.randrange(8)
        if what == 0 and len(nodes) > 3: del nodes[k]
        elif what == 1:
            for i in range(rng.randint(1, 20)): nodes.insert(k, dict(n))
        elif what == 2: n["d"] = max(1, n["d"] + rng.randint(-3, 3))
        elif what == 3 and "s" in n: n["s"] = rng.choice(pool)
        elif what == 4 and "s" in n:
            v = list(n["s"])
            for i in range(rng.randint(1, 8)):
                p = rng.choice(["width", "height", "min-width", "max-width", "margin-top", "margin-left", "padding-left", "top", "left", "text-indent", "letter-spacing", "word-spacing", "line-height", "font-size", "column-gap", "row-gap", "flex-basis", "column-width"])
                h = rng.choice(hostile)
                if p in ("letter-spacing", "word-spacing", "line-height", "font-size") and h in ("auto", "min-content", "max-content") or p in ("letter-spacing", "word-spacing", "font-size", "line-height") and h.startswith("fit"): h = "1000000px"
                v[dump.PROPS.index(p)] = h
            n["s"] = v
        elif what == 5 and "s" in n:
            v = list(n["s"])
            p, h = rng.choice([("display", "table-cell"), ("display", "table-row"), ("display", "table"), ("display", "grid"), ("display", "flex"), ("display", "inline"), ("display", "contents"), ("display", "none"), ("display", "list-item"), ("float", "left"), ("float", "right"), ("position", "absolute"), ("position", "fixed"), ("position", "sticky"), ("white-space-collapse", "preserve"), ("direction", "rtl"), ("column-count", "1000"), ("flex-grow", "1000000000"), ("flex-shrink", "0"), ("order", "-5"), ("grid-template-columns", "repeat(auto-fill, 1px)"), ("grid-template-columns", "repeat(100000, 1fr)"), ("grid-column-start", "span 100000"), ("grid-row-start", "-100000"), ("aspect-ratio", "1000000 / 1"), ("overflow-x", "scroll"), ("content-visibility", "auto")] )
            if p in dump.PROPS: v[dump.PROPS.index(p)] = h
            n["s"] = v
        elif what == 6 and "g" in n:
            n["a"] = dict(n["a"], **{rng.choice(["colspan", "rowspan", "span", "size", "rows", "cols", "start", "width", "height", "value", "viewBox"]): rng.choice(["0", "-1", "100000000", "99999999999999999999", "x", "0 0 1e9 1e9", ""])})
        elif what == 7 and "t" in n:
            n["t"] = rng.choice(["", " " * 500, "a" * 3000, "\u05d0\u202e(\u2067[x]\u2069)" * 50, "\U0001F600\u200d" * 100, "\n\t" * 200, "\u00ad" * 300, "\u3002\uff08" * 200])
    if rng.randrange(10) == 0: dm = dict(dm, mode=1 - dm["mode"])
    return dict(dm, nodes=nodes)

def deep_page(dm, rng, depth, pool):
    nodes = [dict(n) for n in dm["nodes"] if n.get("d", 9) < 2]
    div = next(n for n in dm["nodes"] if n.get("g") == "div")
    for d in range(2, depth):
        nodes.append(dict(div, d=d, s=rng.choice(pool) if d % 3 == 0 else div["s"]))
    nodes.append({"d": depth, "t": "bottom", "r": []})
    return dict(dm, nodes=nodes)

def hostile(exe, work, kept, count):
    """-> list of what went wrong"""
    rng = random.Random(12345)
    base = {n: x for n, x in kept.items() if not n.startswith(("page-", "speed"))}
    pool = []
    for n in rng.sample(list(base), min(300, len(base))):
        pool += [m["s"] for m in base[n]["dump"]["nodes"] if "s" in m]
    texts, skipped = {}, 0
    for i in range(count):
        try: texts[f"m{i}"] = convert.case(f"m{i}", mutate(rng, base, pool))
        except (ValueError, KeyError, ZeroDivisionError, OverflowError, StopIteration): skipped += 1
    plain = base[next(iter(sorted(base)))]["dump"]
    for i, depth in enumerate((400, 5000, 5000, 20000)):
        texts[f"deep{i}"] = convert.case(f"deep{i}", deep_page(plain, rng, depth, pool))
    names = list(texts)
    jobs = 2        # this computer overheats with more
    broken = {}
    with cf.ThreadPoolExecutor(jobs) as p:
        for got, b in p.map(lambda j: run_cases(exe, work, names[j::jobs * 2], texts, f"h{j}"), range(jobs * 2)):
            broken.update(b)
    return broken, len(names)

# --- running ------------------------------------------------------------------
def run_cases(exe, work, names, texts, tag):
    """-> {name: {node: flat rects}}, {name: what went wrong}"""
    got, broken = {}, {}
    todo = list(names)
    while todo:
        f = work / f"cases-{tag}.txt"
        f.write_text("".join(texts[n] for n in todo), encoding="utf8", newline="\n")
        try:
            r = subprocess.run([str(exe), str(f)], cwd=ROOT, capture_output=True, text=True, errors="replace", timeout=60)
            out, err = r.stdout, f"exit {r.returncode} {r.stderr[-300:]}"
        except subprocess.TimeoutExpired as e:
            out, err = (e.stdout or b"").decode("utf8", "replace") if isinstance(e.stdout, bytes) else (e.stdout or ""), "timeout"
        cur, done = None, []
        finished = False
        for line in out.splitlines():
            if line.startswith("CASE "): cur = line[5:]; got[cur] = {}; done.append(cur)
            elif line.startswith("R ") and cur:
                p = line.split()
                got[cur][int(p[1])] = [int(v) for v in p[2:]]
            elif line == "DONE": finished = True
        if finished: break
        stopped = todo[min(len(done), len(todo) - 1)]
        broken[stopped] = err
        got.pop(stopped, None)
        todo = todo[todo.index(stopped) + 1:]
    return got, broken

def main():
    t0 = time.time()
    args = sys.argv[1:]
    fresh, verbose = "--fresh" in args, "-v" in args
    only = args[args.index("--cases") + 1] if "--cases" in args else ""
    wanted = {n: h for n, h in cases.CASES.items() if n.startswith(only)}
    kept = load()
    ask = {n: h for n, h in wanted.items() if fresh or n not in kept or kept[n]["hash"] != digest(h)}
    if ask:
        print(f"asking Edge about {len(ask)} pages")
        for n, d in dump.dump_all(ask, print).items(): kept[n] = {"hash": digest(ask[n]), "dump": d}
        save({n: x for n, x in kept.items() if n in cases.CASES})
    failed = 0
    work = pathlib.Path(tempfile.mkdtemp(prefix="kb-layout-"))
    try:
        exe = build(work)
        texts = {}
        for n in wanted:
            try: texts[n] = convert.case(n, kept[n]["dump"])
            except Exception as e: print(f"FAIL {n}: convert: {type(e).__name__} {e}"); failed += 1
        names = list(texts)
        jobs = 2
        chunks = [names[i::jobs * 2] for i in range(jobs * 2)]
        got, broken = {}, {}
        with cf.ThreadPoolExecutor(jobs) as pool:
            for g, b in pool.map(lambda p: run_cases(exe, work, p[1], texts, p[0]), enumerate(c for c in chunks if c)):
                got.update(g); broken.update(b)
        groups, worst = {}, []
        for n in names:
            good, total, bad = compare(kept[n]["dump"], got.get(n, {}))
            g = groups.setdefault(n.rsplit("-", 1)[0] if not n.startswith("page-") else n, [0, 0, 0, 0])
            g[0] += good; g[1] += total; g[2] += 1; g[3] += good == total and n not in broken
            if good != total or n in broken: worst.append((total - good, n, bad, broken.get(n)))
        for name, why in broken.items(): print(f"FAIL {name}: the program stopped: {why.strip()[:300]}"); failed += 1
        allg = allt = 0
        for name, (good, total, count, clean) in sorted(groups.items()):
            allg += good; allt += total
            p = 100 * good / max(1, total)
            ok = p >= (90 if name.startswith("page-") else 98 if name == "site" else 97)
            if not ok: failed += 1
            print(f"{'ok  ' if ok else 'FAIL'} {name}: {good}/{total} rectangles ({p:.1f} %), {clean}/{count} pages exact")
        frames = [n for n in names if n.startswith("inside-")]
        if frames:
            f = work / "inside.txt"
            f.write_text("".join(texts[n] for n in frames), encoding="utf8", newline="\n")
            r = subprocess.run([str(exe), str(f)], cwd=ROOT, capture_output=True, text=True, timeout=30)
            said, name = [], ""
            for l in r.stdout.splitlines():
                if l.startswith("CASE "): name = l[5:]
                elif l.startswith("I "): said.append((name, [int(v) for v in l.split()[1:]]))
            right = 0
            for name, (i, *box) in said:
                x, y, w, h = kept[name]["dump"]["nodes"][i]["r"][0]
                right += all(abs(a - b) <= 64 for a, b in zip(box, (x + 960, y + 960, w - 1920, h - 1920)))
            ok = right == len(frames)
            if not ok: failed += 1
            print(f"{'ok  ' if ok else 'FAIL'} frame insides: {right} of {len(frames)} content boxes as Edge's frames leave them")
        if not only:
            dm = big_page(kept["speed-001"]["dump"], 460)
            f = work / "speed.txt"
            f.write_text(convert.case("speed", dm), encoding="utf8", newline="\n")
            # the best of three runs, as for the changes and for the canvas: one run alone measures what else the computer does
            firsts = []
            for turn in range(3):
                r = subprocess.run([str(exe), str(f), "time"], cwd=ROOT, capture_output=True, text=True, timeout=60)
                times = [l for l in r.stdout.splitlines() if l.startswith("TIME")]
                if len(times) < 2: break
                firsts.append(int(times[0].split()[2]))
            elements = sum("g" in n for n in dm["nodes"])
            chars = sum(len(n.get("t", "")) for n in dm["nodes"])
            if len(times) < 2: print(f"FAIL speed: {r.stderr[-300:]}"); failed += 1
            else:
                first = min(firsts)
                again = min(int(t.split()[2]) for t in times[1:]) / 1000
                ok = first < 250 and again < 10   # (250: see spec/1.0.md under Changed, 2026-12-31)
                if not ok: failed += 1
                print(f"{'ok  ' if ok else 'FAIL'} speed: {elements} elements, {chars // 1024} KB text: from nothing {first} ms, after one text change {again:.1f} ms")
        if not only:
            # changes to tree and styles: what is made again must equal a layout from nothing
            some = [n for i, n in enumerate(names) if i % 50 == 0][:22]
            f = work / "stress.txt"
            f.write_text("".join(texts[n] for n in some), encoding="utf8", newline="\n")
            r = subprocess.run([str(exe), str(f), "stress"], cwd=ROOT, capture_output=True, text=True, errors="replace", timeout=90)
            rows = [l.split() for l in r.stdout.splitlines() if l.startswith("STRESS")]
            done, off = sum(int(x[2]) for x in rows), sum(int(x[3]) for x in rows)
            ok = r.returncode == 0 and done >= 500 and off == 0
            if not ok: failed += 1
            print(f"{'ok  ' if ok else 'FAIL'} changes: {done} tree/style/text changes laid out again, {off} differ from a fresh layout {r.stderr[-200:] if r.returncode else ''}")
            for x in rows:
                if x[3] != "0" and verbose: print(f"     {x[1]}: {x[3]} of {x[2]}")
        if not only:
            bad, ran = hostile(exe, work, kept, 600)
            for n, why in list(bad.items())[:8]: print(f"FAIL hostile {n}: {why.strip()[:300]}")
            if bad: failed += 1
            print(f"{'ok  ' if not bad else 'FAIL'} hostile: {ran} damaged and very deep pages, {len(bad)} stopped or too slow")
        p = 100 * allg / max(1, allt)
        if p < 97: failed += 1
        print(f"{'ok  ' if p >= 97 else 'FAIL'} all: {allg}/{allt} rectangles within 1 px ({p:.2f} %), {len(names)} pages")
        if verbose:
            for miss, n, bad, why in sorted(worst, key=lambda w: (w[1] if only else "", -w[0]))[:int(os.environ.get("SHOW", "40"))]:
                print(f"-- {n}: {miss} off")
                for b in bad[:int(os.environ.get("BADS", "3"))]: print("     node %d %s want %s got %s" % b)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    print(f"{time.time() - t0:.0f} s")
    print("ALL GOOD" if failed == 0 else f"{failed} FAILED")
    sys.exit(1 if failed else 0)

if __name__ == "__main__": main()
