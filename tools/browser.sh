# browser.sh: builds the browser into out/browser (the exe and the files it needs), from the sources as they are now.
r="$(cd "$(dirname "$0")/.." && pwd)"
if [ -z "$KB_TURN" ]; then
    # the sources of this moment, whatever changes while the job waits for its turn
    d="$r/out/browser/snap/$$"; mkdir -p "$d/src" "$d/res" && cp "$r"/src/*.kry "$d/src/" && cp "$r/res/webidl.json" "$d/res/" && cp "$r/kryos.toml" "$d/" || exit 1
    rm -f "$d/src/box.kry"; python -X utf8 "$r/tools/names.py" "$d" || exit 1
    SNAP="$d" sh "$HOME/kryos-tools/work/turn.sh" env KB_TURN=1 sh "$0"; code=$?
    rm -rf "${d:?}"; exit $code
fi
o="$r/out/browser"; mkdir -p "$o/res"
python -X utf8 "$r/tools/mkres.py" "$o/kryos.res" || exit 1
RES="$(cygpath -m "$o/kryos.res")" MAP="$(cygpath -m "$o/kryos.map")" KB_LINES=9000 sh "$r/kb.sh" "$(cygpath -m "$SNAP")" "$(cygpath -m "$o/new.exe")" > "$o/build.txt" 2>&1
python "$r/test/page/errors.py" < "$o/build.txt" | head -40
[ -f "$o/new.exe" ] || exit 1
python -X utf8 "$r/tools/needs.py" "$o/new.exe" || exit 1
cp "$r"/res/*.bin "$r"/res/*.txt "$r"/res/*.css "$o/res/" 2>/dev/null
mv -f "$o/new.exe" "$o/Kryos Browser.exe" && ls -la "$o" | tail -4
