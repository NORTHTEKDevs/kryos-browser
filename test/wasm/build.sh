#!/bin/sh
# build.sh <out.exe> [check]: the script engine with WebAssembly and no page, as test/js/run_main.kry.
# With "check" it only lists errors.
r="$(cd "$(dirname "$0")/../.." && pwd)"; d="$r/out/wasm/run"
mkdir -p "$d/src" && rm -f "$d"/src/*.kry && cp "$r"/src/j*.kry "$r"/src/wa*.kry "$r/src/bwasm.kry" "$r/src/raw.kry" "$d/src/" && cp "$r/test/js/jtest.kry" "$r/test/wasm/jhost.kry" "$d/src/" && cp "$r/test/js/run_main.kry" "$d/src/main.kry" && cp "$r/kryos.toml" "$d/" && python "$r/tools/names.py" "$d" || exit 1
if [ "$2" = check ]; then KRYOS_CHECK=1 sh "$r/kb.sh" "$(cygpath -m "$d")" "$1"; else sh "$r/kb.sh" "$(cygpath -m "$d")" "$1"; fi
