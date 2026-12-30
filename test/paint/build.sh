#!/bin/sh
# build.sh [out.exe]: the painter without a window.
r="$(cd "$(dirname "$0")/../.." && pwd)"; d="$r/out/paint/build"
rm -f "${1:-$r/out/paint/paint.exe}"; mkdir -p "$d/src" && rm -f "$d"/src/*.kry && cp "$r"/src/*.kry "$d/src/" && rm -f "$d"/src/page.kry "$d"/src/layout.kry "$d"/src/css.kry "$d"/src/html.kry "$d"/src/web.kry
cp "$r/test/paint/main.kry" "$d/src/main.kry" && cp "$r/test/paint/fieldstub.kry" "$d/src/field.kry" && cp "$r/test/paint/bview.kry" "$d/src/bview.kry"
[ -f "$r/src/svg.kry" ] || cp "$r/test/paint/svg.kry" "$d/src/svg.kry"
mkdir -p "$d/res" && cp "$r/res/webidl.json" "$d/res/" 2>/dev/null
cp "$r/kryos.toml" "$d/" && python "$r/tools/names.py" "$d" && sh "$r/kb.sh" "$(cygpath -m "$d")" "${1:-$(cygpath -m "$r/out/paint/paint.exe")}"
