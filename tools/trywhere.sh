# trywhere.sh NAME [exe map]: like try.sh, and prints the call stack of everything that stops.
r="$(cd "$(dirname "$0")/.." && pwd -W)"
cd "$r" && mkdir -p out/b
sed "s|@|$r/out/b/|g; s|\$T|$r/test/browser|g; s|\$P|${KB_PORT:-8156}|g" "test/browser/$1.txt" > "out/b/$1.list"
timeout "${KB_LIMIT:-90}" python -X utf8 tools/where.py "${3:-out/browser/t.map}" "$r/${2:-out/browser/t.exe}" --home "$r/out/browser" --folder "${KB_FOLDER:-none}" --test "$r/out/b/$1.list" 2>&1
echo "exit $?"
