#!/bin/sh
# look.sh [main file] [files...]: copies the engine into a work folder and lists errors with their lines
r="$(cd "$(dirname "$0")/../.." && pwd)"; m="${1:-run_main}"; d="$r/out/js/look"
mkdir -p "$d/src" && rm -f "$d"/src/*.kry && cp "$r"/src/j*.kry "$r/src/raw.kry" "$r/test/js/jtest.kry" "$r/test/js/jhost.kry" "$d/src/" && cp "$r/test/js/$m.kry" "$d/src/main.kry" && python "$r/tools/names.py" "$d" || exit 1
[ -n "$1" ] && shift; [ -n "$1" ] || set -- jcode jrun jbase main
K="${KRYOS:-$(command -v kryos)}"; [ -n "$K" ] || { echo "look.sh: no Kryos compiler: put kryos on PATH or set KRYOS" >&2; exit 2; }
cd "$d/src"
for f in "$@"; do ("$K" check $f.kry 2>&1 | sed 's/\x1b\[[0-9;]*m//g' | grep -A3 -B1 -- "--> $f.kry" | grep -v "^ *|$\|^--$" | head -50 > "$d/$f.txt") & done; wait
for f in "$@"; do cat "$d/$f.txt"; done
