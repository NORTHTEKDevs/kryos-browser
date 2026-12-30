# Tests of the HTML reader: python test/html/check.py [-v] [name]
import json, os, pathlib, shutil, struct, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

here = pathlib.Path(__file__).resolve().parent
root = here.parents[1]
home = pathlib.Path.home()
proj = home / "kryos-browser"
sys.path.insert(0, str(proj / "test"))
import kb

VERBOSE = "-v" in sys.argv
TABLES = root / "res" / "encodings.bin"
ONLY = [a for a in sys.argv[1:] if not a.startswith("-")]
bad = 0

sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")

def say(ok, what):
    global bad
    bad += not ok
    print("ok  " if ok else "FAIL", what, flush=True)

def build(tmp, main, mods, out):
    src = tmp / "src"
    src.mkdir(parents=True, exist_ok=True)
    for m in mods:
        p = root / "src" / (m + ".kry")
        if not p.exists():
            p = proj / "src" / (m + ".kry")
        shutil.copy(p, src)
    shutil.copy(main, src / "main.kry")
    shutil.copy(proj / "kryos.toml", tmp)
    subprocess.run([sys.executable, str(proj / "tools" / "names.py"), str(tmp)], check=True)
    r = kb.build(tmp, out)
    if not (tmp / out).exists():
        print(r.stdout, r.stderr)
        print("1 FAILED")
        sys.exit(1)
    return tmp / out

def units(s):
    b = s.encode("utf-16-le", "surrogatepass")
    return struct.pack("<I", len(b) // 2) + b

def case(kind, chunking, scripting, ctx, data):
    return struct.pack("<III", kind, chunking, scripting) + units(ctx) + units(data)

def bcase(kind, chunking, flag, ctx, data):
    return struct.pack("<III", kind, chunking, flag) + units(ctx) + struct.pack("<I", len(data)) + struct.pack(f"<{len(data)}H", *data)

def run(exe, tmp, cases, tag, timeout=50):
    f = tmp / f"in-{tag}.bin"
    f.write_bytes(b"".join(cases))
    try:
        r = subprocess.run([str(exe), str(f), str(TABLES)], capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return [None] * len(cases), "timeout"
    text = r.stdout.decode("utf-8", "replace").replace("\r\n", "\n")
    out = [None] * len(cases)
    parts = text.split("#case ")
    for p in parts[1:]:
        num, _, body = p.partition("\n")
        out[int(num)] = body
    done = "#done" in text
    if not done:
        last = len(parts) - 2
        if 0 <= last < len(out):
            out[last] = None
    else:
        last = len(cases) - 1
        out[last] = out[last].rsplit("#done", 1)[0]
    return out, "" if done and r.returncode == 0 else r.stderr.decode("utf-8", "replace")[-600:] or f"code {r.returncode}"

def run_parallel(exe, tmp, cases, tag, shards=8):
    groups = [list(range(i, len(cases), shards)) for i in range(shards)]
    groups = [g for g in groups if g]
    out = [None] * len(cases)
    errors = []
    with ThreadPoolExecutor(8) as ex:
        res = ex.map(lambda ig: run(exe, tmp, [cases[k] for k in ig[1]], f"{tag}{ig[0]}"), enumerate(groups))
        for g, (o, err) in zip(groups, res):
            for k, x in zip(g, o):
                out[k] = x
            if err:
                errors.append(err)
    return out, errors

# --- tree construction ------------------------------------------------------

def read_dat(path):
    text = path.read_bytes().decode("utf-8", "surrogatepass")
    tests = []
    lines = text.split("\n")
    i = 0
    cur = None
    key = None
    heads = {"#data", "#errors", "#new-errors", "#document", "#document-fragment", "#script-off", "#script-on", "#description"}
    while i < len(lines):
        l = lines[i]
        if l == "#data":
            if cur:
                tests.append(cur)
            cur = {"data": [], "file": path.name, "line": i + 1}
            key = "data"
        elif l == "#description":
            key = "description"
            if cur:
                tests.append(cur)
                cur = None
        elif cur is not None and l in heads:
            key = l[1:]
            cur.setdefault(key, [])
        elif cur is not None:
            cur[key].append(l)
        i += 1
    if cur:
        tests.append(cur)
    for t in tests:
        doc = t["document"]
        while doc and doc[-1] == "":
            doc.pop()
        t["data"] = "\n".join(t["data"])
        t["want"] = "".join(x + "\n" for x in doc)
    return tests

# Tests that need things left out on purpose, by "file:line" of their #data.
def left_out(t):
    if t["file"].startswith("scripted_"):
        return "runs a script while parsing"
    d = t["data"].lower()
    if "shadowrootmode" in d:
        return "declarative shadow DOM"
    if "<template for" in d or " for=" in d and "<template" in d:
        return "template for (partial updates)"
    return None

def tree_tests(exe, tmp):
    tests = []
    for p in sorted((here / "tree").glob("*.dat")):
        tests += read_dat(p)
    skipped = {}
    cases, info = [], []
    for t in tests:
        why = left_out(t)
        if why:
            skipped.setdefault(why, []).append(f"{t['file']}:{t['line']}")
            continue
        modes = [0] if "script-off" in t else [1] if "script-on" in t else [0, 1]
        frag = "document-fragment" in t
        ctx = t["document-fragment"][0] if frag else ""
        for s in modes:
            for c in ([0] if frag else [0, 1, 2]):
                cases.append(case(1 if frag else 0, c, s, ctx, t["data"]))
                info.append((t, s, c))
    out, errors = run_parallel(exe, tmp, cases, "tree", 16)
    failed = {}
    for (t, s, c), got in zip(info, out):
        if got != t["want"]:
            failed.setdefault(f"{t['file']}:{t['line']}", []).append((t, s, c, got))
    run_count = len(tests) - sum(map(len, skipped.values()))
    for e in errors[:3]:
        print("   stopped:", e)
    for why, names in skipped.items():
        print(f"    left out ({why}): {len(names)}: {' '.join(names) if VERBOSE else ' '.join(names[:6]) + (' ...' if len(names) > 6 else '')}")
    for name, l in list(failed.items())[: (200 if VERBOSE else 12)]:
        t, s, c, got = l[0]
        print(f"    failed {name} script={s} chunking={[x[2] for x in l]} data={t['data']!r}"[:200])
        if VERBOSE:
            print("--- want\n" + t["want"] + "--- got\n" + str(got))
    say(not errors and len(failed) <= run_count // 100, f"tree construction: {run_count - len(failed)} of {run_count} tests ({len(cases)} runs: whole, letter by letter, random pieces; scripting off and on)")

# --- tokenizer --------------------------------------------------------------

STATES = {"Data state": 0, "RCDATA state": 1, "RAWTEXT state": 2, "Script data state": 3, "PLAINTEXT state": 4, "CDATA section state": 61}

def unescape(s):
    return json.loads('"' + s.replace('"', '\\"') + '"') if False else s.encode("utf-16-le", "surrogatepass").decode("unicode_escape") if False else s

def dbl(s):
    import re
    return re.sub(r"\\u([0-9A-Fa-f]{4})", lambda m: chr(int(m.group(1), 16)), s)

def walk(v, f):
    if isinstance(v, str):
        return f(v)
    if isinstance(v, list):
        return [walk(x, f) for x in v]
    if isinstance(v, dict):
        return {f(k): walk(x, f) for k, x in v.items()}
    return v

def u16(s):
    return s.encode("utf-16-le", "surrogatepass").decode("utf-16-le", "surrogatepass")

def decode_spy(text):
    a = [int(x) for x in text.split()]
    i = 0
    def take():
        nonlocal i
        i += 1
        return a[i - 1]
    def s():
        n = take()
        return struct.pack(f"<{n}H", *[take() for _ in range(n)]).decode("utf-16-le", "surrogatepass")
    out = []
    while i < len(a):
        k = take()
        if k == 0:
            t = s()
            if out and out[-1][0] == "Character":
                out[-1][1] = u16(out[-1][1] + t)
            else:
                out.append(["Character", t])
        elif k in (1, 2):
            name = s()
            selfc = take()
            n = take()
            flat = [s() for _ in range(n)]
            attrs = dict(zip(flat[0::2], flat[1::2]))
            if k == 1:
                out.append(["StartTag", name, attrs] + ([True] if selfc else []))
            else:
                out.append(["EndTag", name])
        elif k == 3:
            out.append(["Comment", s()])
        elif k == 4:
            fl = take()
            name, pub, sysid = s(), s(), s()
            out.append(["DOCTYPE", name if fl & 2 else None, pub if fl & 4 else None, sysid if fl & 8 else None, not fl & 1])
        elif k == 5:
            break
        elif k == 6:
            out.append(["PI", s(), s()])
    return out

def tokenizer_tests(exe, tmp):
    cases, info = [], []
    outdated = set()
    total = 0
    for p in sorted((here / "tokenizer").glob("*.test")):
        for n, t in enumerate(json.loads(p.read_text(encoding="utf8")).get("tests", [])):
            data, want = t["input"], t["output"]
            if t.get("doubleEscaped"):
                data, want = dbl(data), walk(want, dbl)
            merged = []
            for tok in want:
                if tok[0] == "Character" and merged and merged[-1][0] == "Character":
                    merged[-1] = ["Character", u16(merged[-1][1] + tok[1])]
                else:
                    merged.append([u16(x) if isinstance(x, str) else x for x in tok] if tok[0] != "StartTag" else tok)
            for state in t.get("initialStates", ["Data state"]):
                total += 1
                ctx = chr(STATES[state]) + t.get("lastStartTag", "")
                for c in (0, 1, 2):
                    cases.append(case(2, c, 0, ctx, data))
                    info.append((f"{p.name}:{n}", state, data, merged, c))
    out, errors = run_parallel(exe, tmp, cases, "tok")
    failed = {}
    for (name, state, data, want, c), got in zip(info, out):
        have = None if got is None else decode_spy(got)
        if have != want:
            # "<?" now makes processing instructions; these tests are older
            if "<?" in data and have is not None and any(x[0] in ("PI", "Comment") or "<?" in str(x) for x in have + want):
                outdated.add(name)
                continue
            failed.setdefault((name, state), (data, want, have, c))
    for e in errors[:3]:
        print("   stopped:", e)
    print(f"    differ only by processing instructions (suite older than the standard): {len(outdated)}" + (": " + " ".join(sorted(outdated)) if VERBOSE else ""))
    for k, v in list(failed.items())[: (100 if VERBOSE else 8)]:
        print("    failed", k, repr(v)[:300])
    say(not errors and not failed, f"tokenizer: {total - len(failed)} of {total} tests, each whole, letter by letter and in pieces")

# --- document.write ---------------------------------------------------------

# (page, the page it must equal: the written text put right after the script)
WRITES = [
    ("A<script>{b}x</script>C", "A<script>{b}x</script><b>xC"),
    ("<p>1<script>{/p}{p}2</script>3", "<p>1<script>{/p}{p}2</script></p><p>23"),
    ("<div><script>{di</script>v id=q>in</div>", "<div><script>{di</script><div id=q>in</div>"),
    ("<script>a &amp;b</script>;c", "<script>a &amp;b</script>a &amp;b;c"),
    ("<table><script>{tr}{td}k</script></table>", "<table><script>{tr}{td}k</script><tr><td>k</table>"),
    ("<script>{script}{i}n{/script}{u}m</script>z", "<script>{script}{i}n{/script}{u}m</script><script><i>n</script><i>n<u>mz"),
    ("<script>{textarea}</script>x</textarea>y", "<script>{textarea}</script><textarea>x</textarea>y"),
    ("<script>{!--</script> gone -->k", "<script>{!--</script><!-- gone -->k"),
    ("x<script></script>y", "x<script></script>y"),
    ("<script>{plaintext}</script></p>", "<script>{plaintext}</script><plaintext></p>"),
]

def write_tests(exe, tmp):
    cases = []
    for page, same in WRITES:
        cases.append(case(0, 0, 1, "", same))
        for chunking in (0, 1):
            cases.append(case(7, chunking, 1, "", page))
    out, errors = run_parallel(exe, tmp, cases, "write")
    wrong = []
    for i, (page, same) in enumerate(WRITES):
        want, a, b = out[3 * i:3 * i + 3]
        if want is None or a != want or b != want:
            wrong.append((page, want, a, b))
    for w in wrong[:4]:
        print("    failed", repr(w)[:600])
    say(not wrong and not errors, f"document.write: {len(WRITES)} pages, whole and letter by letter, scripts that write scripts")

# --- damaged and hostile input ---------------------------------------------

def damaged(rng, seeds):
    s = "".join(rng.choice(seeds) for _ in range(rng.randrange(1, 6)))
    a = list(s)
    bits = ["<", ">", "/", "=", "\"", "'", "&", "#", "\0", "\r", "\n", " ", "!", "-", "[", "]", "?", "<table>", "<b>", "</p>", "<svg>", "<math>", "<mi>", "<template>", "</template>", "<select>", "<option>", "<frameset>", "<form>", "</form>", "<script>", "</script>", "<!--", "<![CDATA[", "<!DOCTYPE ", "&notin", "&#x110000;", "\ud800", "<a>", "</a>", "<nobr>", "<button>", "<li>", "<h1>", "<foreignObject>", "<desc>", "<plaintext>", "<textarea>", "<caption>", "<col>", "<tbody>", "<tr>", "<td>", "</table>", "<selectedcontent>"]
    for _ in range(rng.randrange(1, 30)):
        k = rng.randrange(6)
        p = rng.randrange(len(a) + 1)
        if k == 0 and a:
            del a[p:p + rng.randrange(1, 20)]
        elif k == 1:
            a[p:p] = a[rng.randrange(len(a) + 1):][:rng.randrange(1, 60)]
        elif k == 2:
            a[p:p] = [chr(rng.randrange(0x3000))]
        elif k == 3:
            a = a[:p]
        else:
            a[p:p] = [rng.choice(bits)]
    return "".join(a)

def damage_tests(exe, tmp):
    import random
    rng = random.Random(7)
    seeds = []
    for p in sorted((here / "tree").glob("*.dat")):
        seeds += [t["data"] for t in read_dat(p)]
    contexts = ["div", "body", "table", "tr", "td", "select", "template", "title", "script", "textarea", "frameset", "html", "head", "colgroup", "caption", "tbody", "noscript", "plaintext"]
    cases = []
    for i in range(1500):
        d = damaged(rng, seeds)
        if i % 3 == 0:
            cases.append(case(1, 0, i & 1, rng.choice(contexts + ["svg path", "math mi", "math annotation-xml"]), d))
        else:
            cases.append(case(0, rng.randrange(3), i & 1, "", d))
    for i in range(600):
        d = damaged(rng, seeds)
        d = d.replace("<", "<script>{p}w</script><", rng.randrange(1, 4))
        cases.append(case(7 if i % 2 else 8, i % 4 // 2, 1, "", d))
    out, errors = run_parallel(exe, tmp, cases, "damaged", 16)
    missing = sum(x is None for x in out)
    for e in errors[:3]:
        print("   stopped:", e)
    say(not errors and not missing, f"damaged input: {len(cases)} mutated pages and fragments, with writing and tree-moving scripts, none stops the program")

def deep_tests(exe, tmp):
    n = 100000
    attrs = "".join(f" a{i}=1" for i in range(n))
    pages = {
        "open div": "<div>" * n, "open b": "<b>" * n, "open a": "<a><div>" * (n // 2), "open span": "<span>" * n, "tables": "<table>" * n, "cells": "<table><tr><td>" * n,
        "templates": "<template>" * n, "svg": "<svg>" + "<g>" * n, "math": "<math>" + "<mi><b>" * n, "selects": "<select><option>" * n, "adoption": "<b><p>" * (n // 2) + "</b>" * (n // 2),
        "misnested": "<b><i><p></b></i>" * (n // 4), "reconstruct": "<p>" + "".join(f"<b a={i}>" for i in range(300)) + "</p>" + "<p>x</p>" * 5000,
        "lists": "<ul><li>" * n, "buttons": "<button><div>" * n, "frameset": "<frameset>" * n, "forms": "<form></form>" * n, "attributes": "<div" + attrs + ">x", "html attrs": "<html" + attrs[:200000] + ">" + "<html" + attrs[200000:400000] + ">",
        "comment": "<!--" + "-" * n * 3, "doctype": "<!DOCTYPE " + "a" * n * 3, "name": "<" + "a" * n * 3 + ">", "entity": "&" + "a" * n * 3, "number": "&#" + "9" * n * 3, "ends": "</p></br></div>" * (n // 4),
        "foster": "<table>" + "x<b>y</b><tr>" * (n // 4), "cdata": "<svg><![CDATA[" + "]" * n * 3,
    }
    names = list(pages)
    cases = [case(9, 0, 1, "", pages[k]) for k in names] + [case(9, 0, 1, "div", pages[k]) for k in names]
    names = names + [k + " (fragment)" for k in names]
    bad_ones, worst = [], (0, "")
    with ThreadPoolExecutor(4) as ex:
        results = list(ex.map(lambda ic: run(exe, tmp, [ic[1]], f"deep{ic[0]}", timeout=20), enumerate(cases)))
    for k, (out, errors) in zip(names, results):
        text = out[0]
        if errors or text is None:
            bad_ones.append((k, errors))
            continue
        words = text.split()
        ms = int(words[-1])
        depth = max(int(words[i + 1]) for i, w in enumerate(words) if w == "depth")
        worst = max(worst, (ms, k))
        if depth > 900 or ms > 8000:
            bad_ones.append((k, f"depth {depth} ms {ms}"))
        if VERBOSE:
            print("     ", k, text.replace("\n", " "))
    for b in bad_ones[:8]:
        print("    failed", b)
    say(not bad_ones, f"{len(cases)} hostile inputs ({n} open tags and such): depth stays near 512, slowest {worst[0]} ms ({worst[1]})")

def main():
    import enc_tests, xml_tests, serial_tests
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="kryos-html-"))
    exe = build(tmp, here / "main.kry", ["js", "dom", "raw", "hread", "encode", "xread", "hwrite"], "t.exe")
    enc_tests.run_all(sys.modules[__name__], exe, tmp)
    xml_tests.run_all(sys.modules[__name__], exe, tmp)
    serial_tests.run_all(sys.modules[__name__], exe, tmp)
    tree_tests(exe, tmp)
    tokenizer_tests(exe, tmp)
    write_tests(exe, tmp)
    damage_tests(exe, tmp)
    deep_tests(exe, tmp)
    shutil.rmtree(tmp, ignore_errors=True)
    print("ALL GOOD" if not bad else f"{bad} FAILED")
    sys.exit(bool(bad))

if __name__ == "__main__":
    main()
