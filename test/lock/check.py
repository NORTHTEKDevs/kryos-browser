# The lock of page processes, tried out for real: python -X utf8 test/lock/check.py
import os, pathlib, shutil, socket, subprocess, sys, tempfile, threading
here = pathlib.Path(__file__).resolve().parent; root = here.parent.parent
work = root / "out" / "lock"; src = work / "src"; exe = work / "lock.exe"
if "--no-build" not in sys.argv:
    src.mkdir(parents=True, exist_ok=True)
    for f in src.glob("*.kry"): f.unlink()
    for f in ("raw.kry", "prc.kry"): shutil.copy(root / "src" / f, src / f)
    shutil.copy(here / "main.kry", src / "main.kry"); shutil.copy(root / "kryos.toml", work / "kryos.toml")
    if exe.exists(): exe.unlink()
    r = subprocess.run(["sh", str(root / "kb.sh"), work.as_posix(), exe.as_posix()], capture_output=True, text=True, encoding="utf8", errors="replace")
    if not exe.exists(): print(r.stdout[-3000:], r.stderr[-2000:]); print("1 FAILED"); sys.exit(1)
s = socket.socket(); s.bind(("127.0.0.1", 0)); s.listen(8)
def serve():
    while True:
        try: s.accept()[0].close()
        except OSError: return
threading.Thread(target=serve, daemon=True).start()
with tempfile.TemporaryDirectory() as t:
    pathlib.Path(t, "kryos-lock-secret.txt").write_text("secret")
    r = subprocess.run([str(exe), t, str(s.getsockname()[1])], capture_output=True, text=True, encoding="utf8", errors="replace", timeout=60)
print(r.stdout + r.stderr, end=""); sys.exit(r.returncode)
