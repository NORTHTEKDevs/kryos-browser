# The compiler all tests use. Imported by the check scripts.
import os, pathlib, subprocess
home = pathlib.Path.home()
# The runtime written in Kryos (no Rust, no C in the program); KRYOS_RT=rust asks for the Rust runtime as before.
_rt = home / "kryos-tools/kr/lib/kryos_rt_kry.obj"
if os.environ.get("KRYOS_RT") == "rust": os.environ.pop("KRYOS_RT_OBJ", None)
elif not os.environ.get("KRYOS_RT_OBJ") and _rt.exists(): os.environ["KRYOS_RT_OBJ"] = str(_rt).replace("\\", "/")
os.environ["KRYOS_CRT"] = "static"
os.environ["LLVM_PATH"] = str(home / "kryos-tools/llvm-dl/clang+llvm-19.1.7-x86_64-pc-windows-msvc/bin")
kryos = home / "kryos-tools/kr/bin/kryos.exe"
def build(cwd, out="t.exe", release=True):
    r = subprocess.run([str(kryos), "build", "."] + (["--release"] if release else []) + ["-o", out], cwd=cwd, capture_output=True, text=True, encoding="utf8", errors="replace")
    return r
def reach(src, files, leave=()):
    "All modules of src the given files need, directly or not: names without .kry."
    import re
    have, todo = set(), [pathlib.Path(f) for f in files]
    while todo:
        for n in re.findall(r"(?m)^use (\w+)", todo.pop().read_text(encoding="utf8")):
            f = pathlib.Path(src) / (n + ".kry")
            if n not in have and n not in leave and f.exists(): have.add(n); todo.append(f)
    return sorted(have)
