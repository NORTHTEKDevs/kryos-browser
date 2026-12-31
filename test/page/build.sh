#!/bin/sh
# build.sh [main file] [out.exe]: a page without a window. SRC: take the sources from that folder
r="$(cd "$(dirname "$0")/../.." && pwd)"; m="${1:-page_main.kry}"; d="$r/out/page/$(basename "$m" .kry)"
rm -f "${2:-$r/out/page/page.exe}"; mkdir -p "$d/src" && rm -f "$d"/src/*.kry && cp "${SRC:-$r/src}"/*.kry "$d/src/" && rm -f "$d"/src/page.kry "$d"/src/layout.kry "$d"/src/css.kry "$d"/src/html.kry "$d"/src/web.kry
mkdir -p "$d/res" && cp "$r/res/webidl.json" "$d/res/"
cp "$r/test/page/bwait.kry" "$d/src/" && cp "$r/test/page/$m" "$d/src/main.kry" && cp "$r/kryos.toml" "$d/" && sed -i 's/^@capabilities(ffi, crypto, compute)/@capabilities(all)/' "$d/src/bview.kry" "$d/src/pgproc.kry" "$d/src/prc.kry" "$d/src/bmedia.kry" "$d/src/pdfview.kry" && python "$r/tools/names.py" "$d" && sh "$r/kb.sh" "$(cygpath -m "$d")" "${2:-$(cygpath -m "$r/out/page/page.exe")}"
