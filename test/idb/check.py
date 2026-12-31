# The store of indexedDB (src/hidb.kry): random work against a model, transactions, a log cut at every byte,
# damaged logs, compaction, quota, nonsense messages.   python test/idb/check.py
import pathlib, shutil, subprocess, sys, tempfile
here = pathlib.Path(__file__).resolve().parent; root = here.parent.parent
sys.path.insert(0, str(here.parent)); sys.dont_write_bytecode = True
import kb
tmp = pathlib.Path(tempfile.mkdtemp(prefix="kbidb")); (tmp / "src").mkdir(); (tmp / "logs").mkdir()
shutil.copy(root / "kryos.toml", tmp / "kryos.toml")
for n in kb.reach(root / "src", [here / "main.kry"]): shutil.copy(root / "src" / (n + ".kry"), tmp / "src")
shutil.copy(here / "main.kry", tmp / "src/main.kry")
r = kb.build(tmp, "t.exe")
if r.returncode or not (tmp / "t.exe").exists(): print(r.stdout[-4000:], r.stderr[-2000:]); print("1 FAILED"); sys.exit(1)
r = subprocess.run([str(tmp / "t.exe"), (tmp / "logs").as_posix()], capture_output=True, timeout=600, creationflags=0x08004000)
out = r.stdout.decode("utf8", "replace")
print(out, end="")
if r.returncode: print("stopped", r.returncode, r.stderr.decode("utf8", "replace")[-600:])
good = not r.returncode and out.rstrip().endswith("ALL GOOD")
if good: shutil.rmtree(tmp, ignore_errors=True)
else: print("files in", tmp)
sys.exit(0 if good else 1)
