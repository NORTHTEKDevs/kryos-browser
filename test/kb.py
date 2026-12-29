# The compiler all tests use. Imported by the check scripts.
import os, pathlib, subprocess
home = pathlib.Path.home()
os.environ["LLVM_PATH"] = str(home / "kryos-tools/llvm-dl/clang+llvm-19.1.7-x86_64-pc-windows-msvc/bin")
kryos = home / "kryos-tools/kr/bin/kryos.exe"
def build(cwd, out="t.exe", release=True):
    r = subprocess.run([str(kryos), "build", "."] + (["--release"] if release else []) + ["-o", out], cwd=cwd, capture_output=True, text=True, encoding="utf8", errors="replace")
    return r
