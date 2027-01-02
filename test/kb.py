# The compiler all tests use. Imported by the check scripts.
# The same choices as kb.sh: KRYOS or kryos on PATH, LLVM_PATH or clang on PATH or C:\Program Files\LLVM\bin,
# the Rust runtime with the C runtime inside unless KRYOS_RT_OBJ names the runtime written in Kryos.
import os, pathlib, shutil, subprocess, sys
if os.environ.get("KRYOS_RT") == "rust": os.environ.pop("KRYOS_RT_OBJ", None)
elif os.environ.get("KRYOS_RT_OBJ"): os.environ["KRYOS_RT_OBJ"] = os.environ["KRYOS_RT_OBJ"].replace("\\", "/")
os.environ["KRYOS_CRT"] = "static"
_k = os.environ.get("KRYOS") or shutil.which("kryos")
if not _k or not os.path.isfile(_k):
    sys.exit("kb.py: no Kryos compiler. Install Kryos 1.5.1 or later (https://github.com/NORTHTEKDevs/kryos-lang/releases) and put kryos on PATH, or set KRYOS to the path of kryos.exe.")
kryos = pathlib.Path(_k)
_llvm = os.environ.get("LLVM_PATH")
if not _llvm:
    _c = shutil.which("clang")
    _llvm = os.path.dirname(_c) if _c else r"C:\Program Files\LLVM\bin"
if not any(os.path.isfile(os.path.join(_llvm, n)) for n in ("clang.exe", "clang")):
    sys.exit("kb.py: no LLVM clang in %s. Install LLVM and put clang on PATH, or set LLVM_PATH to its bin folder." % _llvm)
os.environ["LLVM_PATH"] = _llvm.replace("\\", "/")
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
