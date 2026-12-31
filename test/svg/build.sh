#!/bin/sh
# build.sh [main file] [out.exe]: the SVG harness (default test/svg/main.kry)
r="$(cd "$(dirname "$0")/../.." && pwd)"; m="${1:-$r/test/svg/main.kry}"; o="${2:-$r/out/svg/t.exe}"; d="$r/out/svg/build"
mkdir -p "$d/src" "$d/res" "$r/out/svg" && rm -f "$d"/src/*.kry "$o" && cp "$r"/src/*.kry "$d/src/" && rm -f "$d"/src/page.kry "$d"/src/layout.kry "$d"/src/css.kry "$d"/src/html.kry "$d"/src/web.kry
cp "$r/res/webidl.json" "$d/res/" && cp "$r/test/page/bwait.kry" "$d/src/" && cp "$m" "$d/src/main.kry" && cp "$r/kryos.toml" "$d/" && sed -i 's/^@capabilities(ffi, crypto, compute)/@capabilities(all)/' "$d/src/bview.kry" "$d/src/pgproc.kry" "$d/src/prc.kry" "$d/src/bmedia.kry" "$d/src/pdfview.kry" && python "$r/tools/names.py" "$d" && sh "$r/kb.sh" "$(cygpath -m "$d")" "$(cygpath -m "$o")"
