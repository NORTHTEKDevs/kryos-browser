#!/bin/sh
# build.sh <main file> <out.exe>: builds a test program with the script engine only
r="$(cd "$(dirname "$0")/../.." && pwd)"; d="$r/out/js/$(basename "$1" .kry)"
mkdir -p "$d/src" && rm -f "$d"/src/*.kry && cp "$r"/src/j*.kry "$r/src/raw.kry" "$d/src/" && cp "$r/test/js/jtest.kry" "$r/test/js/jhost.kry" "$d/src/" && cp "$r/test/js/$1" "$d/src/main.kry" && cp "$r/kryos.toml" "$d/" && python "$r/tools/names.py" "$d" && sh "$r/kb.sh" "$(cygpath -m "$d")" "$2"
