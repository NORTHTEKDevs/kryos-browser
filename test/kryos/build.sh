#!/bin/sh
# build.sh <out.exe>: the machine for Kryos page programs in a small program of its own
r="$(cd "$(dirname "$0")/../.." && pwd)"; d="$r/out/kp/run"
mkdir -p "$d/src" && rm -f "$d"/src/*.kry && cp "$r"/src/j*.kry "$r/src/raw.kry" "$r/src/kpread.kry" "$r/src/kpfacts.kry" "$r/src/kpc.kry" "$r/src/kprun.kry" "$d/src/" && cp "$r/test/js/jtest.kry" "$r/test/js/jhost.kry" "$r/test/kryos/kpweb.kry" "$d/src/" && cp "$r/test/kryos/main.kry" "$d/src/" && cp "$r/kryos.toml" "$d/" && python "$r/tools/names.py" "$d" && sh "$r/kb.sh" "$(cygpath -m "$d")" "$1"
