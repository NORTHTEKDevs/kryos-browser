# The lock on page processes: Windows must refuse everything, talking must work.
import os, pathlib, re, shutil, subprocess, sys, tempfile
root = pathlib.Path(__file__).resolve().parents[2]; here = pathlib.Path(__file__).resolve().parent
tmp = pathlib.Path(tempfile.mkdtemp(prefix="kryos-box-")); (tmp/"src").mkdir()
for f in ("src/raw.kry", "src/box.kry", "test/box/main.kry"): shutil.copy(root/f, tmp/"src")
shutil.copy(root/"kryos.toml", tmp)
b = subprocess.run(["sh", str(root/"kb.sh"), tmp.as_posix(), (tmp/"box.exe").as_posix()], capture_output=True, text=True, encoding="utf8", errors="replace")
if not (tmp/"box.exe").exists(): print(b.stdout, b.stderr); print("1 FAILED"); sys.exit(1)
secret = tmp/"secret.txt"; secret.write_text("mine")
r = subprocess.run([str(tmp/"box.exe"), str(secret)], capture_output=True, text=True, timeout=50, errors="replace"); out = r.stdout; bad = 0
def say(ok, what):
    global bad; bad += not ok; print("ok  " if ok else "FAIL", what)
say(out.count("refused ") == 8 and "ALLOWED" not in out, "a locked page is refused files, network, programs, code, settings, other programs")
say("ready view True" in out or "ready view true" in out, "it shares its picture memory")
say("8 MB there and back: 1000002 numbers" in out and "last 999999" in out, "large messages arrive whole")
say("alive true" in out and "after a crash: message length 0" in out and r.returncode == 0, "its crash is noticed and harms nobody else")
if bad: print(out, r.stderr)
shutil.rmtree(tmp, ignore_errors=True)
print("ALL GOOD" if not bad else f"{bad} FAILED"); sys.exit(bool(bad))
