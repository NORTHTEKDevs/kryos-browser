# try.sh NAME [exe]: runs test/browser/NAME.txt without a window; pictures the list saves in out/b come out as PNG too.
r="$(cd "$(dirname "$0")/.." && pwd -W)"
cd "$r" && mkdir -p out/b && rm -f out/b/*.bmp
sed "s|@|$r/out/b/|g; s|\$T|$r/test/browser|g; s|\$P|${KB_PORT:-8156}|g" "test/browser/$1.txt" > "out/b/$1.list"
timeout "${KB_LIMIT:-60}" "$r/${2:-out/browser/t.exe}" --home "$r/out/browser" --folder "${KB_FOLDER:-none}" --test "$r/out/b/$1.list" 2>&1
echo "exit $?"
for f in out/b/*.bmp; do [ -f "$f" ] && python tools/bmp2png.py "$f"; done
