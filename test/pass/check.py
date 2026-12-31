# The store of saved logins (src/hpass.kry): origins, lines of the file, files of other browsers, what Windows seals,
# damaged files, suggested passwords.   python test/pass/check.py
import pathlib, shutil, subprocess, sys, tempfile
here = pathlib.Path(__file__).resolve().parent; root = here.parent.parent
sys.path.insert(0, str(here.parent)); sys.dont_write_bytecode = True
import kb
tmp = pathlib.Path(tempfile.mkdtemp(prefix="kbpass")); (tmp / "src").mkdir(); (tmp / "data").mkdir()
shutil.copy(root / "kryos.toml", tmp / "kryos.toml")
for n in kb.reach(root / "src", [here / "main.kry"]): shutil.copy(root / "src" / (n + ".kry"), tmp / "src")
shutil.copy(here / "main.kry", tmp / "src/main.kry")
r = kb.build(tmp, "t.exe")
if r.returncode or not (tmp / "t.exe").exists(): print(r.stdout[-4000:], r.stderr[-2000:]); print("1 FAILED"); sys.exit(1)
r = subprocess.run([str(tmp / "t.exe"), (tmp / "data").as_posix()], capture_output=True, timeout=600, creationflags=0x08004000)
out = r.stdout.decode("utf8", "replace")
bad = 0
# nothing of what was saved may be readable in the files
for f in (tmp / "data").rglob("*"):
    b = f.read_bytes() if f.is_file() else b""
    for w in ("Tr0ub4dor", "kristin@", "shop.example", "Zwiebel"):
        if w.encode() in b or w.encode("utf-16-le") in b: print("READABLE", f.name, w); bad += 1
if bad: out = out.replace("ALL GOOD", f"{bad} FAILED")
print(out, end="")
if r.returncode: print("stopped", r.returncode, r.stderr.decode("utf8", "replace")[-600:])
good = not r.returncode and out.rstrip().endswith("ALL GOOD")
if good: shutil.rmtree(tmp, ignore_errors=True)
else: print("files in", tmp)
sys.exit(0 if good else 1)
