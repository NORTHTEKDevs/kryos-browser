#!/bin/sh
# kb.sh                    build browser.exe, optimised
# kb.sh debug              build it quickly, slow code
# kb.sh <folder> <out.exe> build another program
# KRYOS_TURN=<script>: the build waits for its turn through that script (one heavy job at a time); unset, it runs at once
[ -z "$KB_TURN" ] && [ -n "$KRYOS_TURN" ] && exec sh "$KRYOS_TURN" sh "$0" "$@"
# The Rust runtime of Kryos, with the C runtime inside the program (KRYOS_CRT=static), so that it starts without the
# Visual C++ package. KRYOS_RT_OBJ=<kryos_rt_kry.obj>: the runtime written in Kryos instead (not in public Kryos yet);
# KRYOS_RT=rust: the Rust runtime even when KRYOS_RT_OBJ is set.
if [ "$KRYOS_RT" = rust ]; then unset KRYOS_RT_OBJ; elif [ -n "$KRYOS_RT_OBJ" ]; then export KRYOS_RT_OBJ="$(cygpath -m "$KRYOS_RT_OBJ")"; fi
export KRYOS_CRT=static
# The compiler: KRYOS=<path to kryos.exe>, or kryos on PATH (public Kryos 1.5.1 or later).
K="${KRYOS:-$(command -v kryos)}"
if [ -z "$K" ] || [ ! -f "$K" ]; then
    echo "kb.sh: no Kryos compiler. Install Kryos 1.5.1 or later (https://github.com/NORTHTEKDevs/kryos-lang/releases) and put kryos on PATH, or set KRYOS to the path of kryos.exe." >&2; exit 2
fi
# LLVM: LLVM_PATH=<its bin folder>, or clang on PATH, or C:\Program Files\LLVM\bin.
if [ -z "$LLVM_PATH" ]; then
    c="$(command -v clang)"
    if [ -n "$c" ]; then LLVM_PATH="$(dirname "$c")"; elif [ -f "/c/Program Files/LLVM/bin/clang.exe" ]; then LLVM_PATH="/c/Program Files/LLVM/bin"; fi
fi
if [ -z "$LLVM_PATH" ] || { [ ! -f "$LLVM_PATH/clang.exe" ] && [ ! -f "$LLVM_PATH/clang" ]; }; then
    echo "kb.sh: no LLVM clang${LLVM_PATH:+ in $LLVM_PATH}. Install LLVM and put clang on PATH, or set LLVM_PATH to its bin folder." >&2; exit 2
fi
export LLVM_PATH="$(cygpath -m "$LLVM_PATH")"
if [ "$1" = debug ]; then set -- build . -o browser.exe
elif [ -n "$2" ]; then set -- build "$1" --release -o "$2"
else cd "$(dirname "$0")" && set -- build . --release -o browser.exe; fi
E=mainCRTStartup; [ -n "$KRYOS_RT_OBJ" ] && E=kryos_entry   # with the runtime written in Kryos the program starts there, not in C's start
[ -n "$MAP" ] && export _LINK_="-MAP:$MAP ${RES:+\"$RES\" -SUBSYSTEM:WINDOWS -ENTRY:$E}"   # MAP=name.map: list of functions for tools/prof.py
[ "$3" = --release ] && [ -n "$5" ] && rm -f "$5"
"$K" "$@" >"${TMPDIR:-/tmp}/kb.$$" 2>&1; code=$?
sed 's/\x1b\[[0-9;]*m//g' "${TMPDIR:-/tmp}/kb.$$" | head -${KB_LINES:-60}
rm -f "${TMPDIR:-/tmp}/kb.$$"
exit $code
