# chkprog.sh <main.kry>: does this program compile with the sources of src? Only the analysis. Old prototype files stay out.
r="$(cd "$(dirname "$0")/.." && pwd)"; d="$r/out/chk/$(basename "$1" .kry)"
mkdir -p "$d/src" "$d/res" && rm -f "$d"/src/*.kry && cp "$r"/src/*.kry "$d/src/" && for f in main page layout css html web draw box big; do rm -f "$d/src/$f.kry"; done
cp "$r/res/webidl.json" "$d/res/"; cp "$1" "$d/src/main.kry"; cp "$r/kryos.toml" "$d/"
python "$r/tools/names.py" "$d" && KRYOS_CHECK=1 KB_TURN=1 KB_LINES=9000 sh "$r/kb.sh" "$(cygpath -m "$d")" "$(cygpath -m "$d/x.exe")" > "$d/log.txt" 2>&1
python "$r/test/page/errors.py" < "$d/log.txt" | head -60; tail -1 "$d/log.txt" | cut -c1-200
