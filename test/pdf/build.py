# Builds the reader alone (test/pdf/main.kry) to out/pdf/t.exe. "check" only lists errors.
import os, pathlib, shutil, subprocess, sys
here = pathlib.Path(__file__).resolve().parent; root = here.parent.parent
sys.path.insert(0, str(root / "test"))
import kb
work = root / "out/pdf/t"
def build(check=False):
    src = work / "src"
    shutil.rmtree(src, ignore_errors=True); src.mkdir(parents=True)
    main = here / "main.kry"
    for n in kb.reach(root / "src", [main]): shutil.copy(root / "src" / (n + ".kry"), src)
    shutil.copy(main, src / "main.kry")
    shutil.copy(root / "kryos.toml", work)
    env = dict(os.environ, KB_TURN="1")
    if check: env["KRYOS_CHECK"] = "1"
    exe = root / "out/pdf/t.exe"
    r = subprocess.run([str(kb.kryos), "build", ".", "--release", "-o", str(exe)], cwd=work, env=env, capture_output=True, text=True, encoding="utf8", errors="replace")
    if r.returncode or check: print((r.stdout + r.stderr)[-6000:])
    return r.returncode, exe
if __name__ == "__main__":
    sys.exit(build(len(sys.argv) > 1)[0])
