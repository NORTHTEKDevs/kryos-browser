#!/bin/sh
# build.sh [out.exe]: the page engine without a window, painting what it loaded.
r="$(cd "$(dirname "$0")/../.." && pwd)"; d="$r/out/paint/build"
rm -f "${1:-$r/out/paint/paint.exe}"; mkdir -p "$d/src" && rm -f "$d"/src/*.kry && cp "$r"/src/*.kry "$d/src/" && rm -f "$d"/src/page.kry "$d"/src/layout.kry "$d"/src/css.kry "$d"/src/html.kry "$d"/src/web.kry
mkdir -p "$d/res" && cp "$r"/res/webidl.json "$d/res/"
cp "$r/test/page/bwait.kry" "$d/src/" && cp "$r/test/paint/main.kry" "$d/src/main.kry" && cp "$r/kryos.toml" "$d/" && sed -i 's/^@capabilities(ffi, crypto, compute)/@capabilities(all)/' "$d/src/bview.kry" "$d/src/pgproc.kry" "$d/src/prc.kry" "$d/src/bmedia.kry" "$d/src/pdfview.kry" && python "$r/tools/names.py" "$d" && sh "$r/kb.sh" "$(cygpath -m "$d")" "${1:-$(cygpath -m "$r/out/paint/paint.exe")}"
