"""check.py: code that works on pages may only compute. The page process starts in pg_main, which has the rights
"ffi, crypto, compute": memory shared with the browser, random numbers, computing. So Kryos has to refuse every
file, connection, program or variable of the computer anywhere below it. Tried out: cheats are put into the page
code and must not build. Also: only three modules speak to Windows at all, and what comes from a web page is read
by functions with the single right "compute"."""
import concurrent.futures as cf, os, pathlib, re, shutil, subprocess, sys, tempfile
root = pathlib.Path(__file__).resolve().parents[2]; src = root / "src"; bad = 0
def say(ok, what):
    global bad; print("ok  " if ok else "FAIL", what, flush=True); bad += not ok
text = {f.stem: f.read_text(encoding="utf-8") for f in src.glob("*.kry")}
def reach(n, seen):
    for m in re.findall(r"(?m)^use (\w+)", text[n]):
        if m in text and m not in seen: seen.add(m); reach(m, seen)
    return seen
page = reach("pgproc", {"pgproc"})
rights = {(m, f): set(re.split(r",\s*", a)) for m in page for a, f in re.findall(r"@capabilities\(([^)]*)\)\s*\n(?:pub )?fn (\w+)", text[m])}
say(rights[("pgproc", "pg_main")] == {"ffi", "crypto", "compute"}, "the page process starts without a right to files, network, programs")
free = sorted(m + "." + f for (m, f), r in rights.items() if "all" in r)
say(free == ["raw.net_close", "raw.net_write", "raw.raw_codes", "raw.raw_data", "raw.raw_load", "raw.raw_save"], f"functions with all rights in its {len(page)} modules are the browser's own six: {' '.join(free)}")
takes = {m: {w.strip() for l in re.findall(r"(?m)^use std::ffi::\{([^}]*)\}", text[m]) for w in l.split(",")} for m in page if re.search(r"(?m)^use std::ffi", text[m])}
ffi = sorted(m for m, w in takes.items() if not w or any(not re.fullmatch(r"(read|write)_\w+", x) for x in w))
say(ffi == ["jzone", "prc", "raw"], "modules that speak to Windows: " + " ".join(ffi))
memory = sorted(set(takes) - set(ffi))
say(memory == ["aes", "bmedia", "cipher", "pgproc"], "modules that only read and write memory they were given: " + " ".join(memory))
READ = "hread.hr_feed encode.en_decode cstok.ct_tokens cshost.cs_sheet pict.pict_read webp.wp_read svgfile.sv_open font.font_face woff.woff_open brot.brotli pict.inflate jre.re_compile http.hp_unpack csp.pol_read url.url_parse shape.shape_run path.pa_fill".split()
wide = [n for n in READ if rights.get(tuple(n.split("."))) != {"compute"}]
say(not wide, f"{len(READ)} readers of what comes from outside may only compute" + (": not " + " ".join(wide) if wide else ""))
CHEATS = [("nothing added", None, None, None), ("the HTML reader reads a file", "hread", "hr_token", 'let zz = file_read("C:/Users/x/.ssh/id_rsa")'), ("the script engine starts a program", "jrun", "jr_runtop", 'let zz = command("calc.exe").run_simple()'),
    ("the layout opens a connection", "lablock", "la_blockchildren", 'let zz = tcp_connect("example.com", 80)'), ("a picture writes a file", "webp", "wp_read", 'file_write("C:/x.txt", "x")'),
    ("the painter reads a variable of the computer", "ptrun", "pt_paint", 'let zz = env_get("PATH")'), ("the style sheets speak to Windows", "cstok", "ct_tokens", 'let zz = raw_ms()')]
tmp = pathlib.Path(tempfile.mkdtemp(prefix="kb-pure-"))
def cheat(c):
    name, mod, fn, line = c; d = tmp / re.sub(r"\W+", "_", name); (d / "res").mkdir(parents=True); shutil.copytree(src, d / "src"); shutil.copy(root / "kryos.toml", d); shutil.copy(root / "res/webidl.json", d / "res")
    if mod:
        p = d / "src" / (mod + ".kry"); s = p.read_text(encoding="utf-8"); new, n = re.subn(r"(?m)^(fn " + fn + r"\([^\n]*\{)$", lambda m: m[1] + "\n    " + line, s, count=1); assert n == 1, name
        if "raw_ms" in line and "use raw" not in new: new = re.sub(r"(?m)^use ", "use raw\nuse ", new, count=1)
        if "command(" in line: new = re.sub(r"(?m)^use ", "use std::process::{command}\nuse ", new, count=1)
        p.write_text(new, encoding="utf-8", newline="\n")
    subprocess.run([sys.executable, str(root / "tools/names.py"), str(d)], check=True, capture_output=True)
    r = subprocess.run(["sh", str(root / "kb.sh"), d.as_posix(), (d / "x.exe").as_posix()], capture_output=True, text=True, encoding="utf-8", errors="replace", env=dict(os.environ, KRYOS_CHECK="1", KB_TURN="1", KB_LINES="4000"))
    out = r.stdout + r.stderr; codes = sorted(set(re.findall(r"error\[(E\d{4})\]", out))); need = re.search(r"requires (?:capabilities )?\[?`?([\w:, ]+)`?\]?", out)
    if not mod: return name + " builds", not codes and "checked" in out, codes
    return name + ": refused" + (f" ({need[1].strip()})" if need else ""), bool(codes) and all(c.startswith("E05") for c in codes), codes
with cf.ThreadPoolExecutor(int(os.environ.get("JOBS", 2))) as ex:
    for name, ok, codes in ex.map(cheat, CHEATS): say(ok, name + ("" if ok else f" {codes}"))
shutil.rmtree(tmp, ignore_errors=True)
print("ALL GOOD" if not bad else f"{bad} FAILED"); sys.exit(bool(bad))
