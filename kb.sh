#!/bin/sh
# kb.sh                    build browser.exe, optimised
# kb.sh debug              build it quickly, slow code
# kb.sh <folder> <out.exe> build another program
T="$HOME/kryos-tools/work/turn.sh"   # one heavy job at a time, at low priority
[ -z "$KB_TURN" ] && [ -f "$T" ] && exec sh "$T" sh "$0" "$@"
# The runtime written in Kryos: the program then holds no Rust and no C. KRYOS_RT=rust: the Rust runtime as before
# (then the program carries its C runtime, so that it starts without the Visual C++ package).
RT="$HOME/kryos-tools/kr/lib/kryos_rt_kry.obj"
if [ "$KRYOS_RT" = rust ]; then unset KRYOS_RT_OBJ; elif [ -z "$KRYOS_RT_OBJ" ] && [ -f "$RT" ]; then export KRYOS_RT_OBJ="$(cygpath -m "$RT")"; fi
export KRYOS_CRT=static
export LLVM_PATH="$(cygpath -m "$HOME/kryos-tools/llvm-dl/clang+llvm-19.1.7-x86_64-pc-windows-msvc/bin")"
K="$HOME/kryos-tools/kr/bin/kryos.exe"
[ -x "$K" ] || K="$HOME/knet/kryos/bin/kryos.exe"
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
