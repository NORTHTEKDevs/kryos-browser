#!/bin/sh
# build.sh <out.exe>: the test program for the computing parts of the script engine
r="$(cd "$(dirname "$0")/../.." && pwd)"; d="$HOME/kryos-tools/work/jsparts/build"
mkdir -p "$d/src" && rm -f "$d"/src/*.kry && cp "$r"/src/{js,juni,jre,jnum,jbig,jdate,jintl,jzone,raw}.kry "$d/src/" 2>/dev/null
cp "$r/test/jsparts/main.kry" "$d/src/main.kry" && cp "$r/kryos.toml" "$d/" && python "$HOME/kryos-browser/tools/names.py" "$d" && sh "$HOME/kryos-browser/kb.sh" "$(cygpath -m "$d")" "$1"
