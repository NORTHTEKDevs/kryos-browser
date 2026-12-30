#!/bin/sh
# build.sh: builds every test program the checks need, one after the other. Says which failed.
r="$(cd "$(dirname "$0")/.." && pwd)"; cd "$r" || exit 1; bad=0
mkdir -p out/js out/page out/paint out/svg out/build
one() { n=$1; f=$2; shift 2; rm -f "$f"; if "$@" > "out/build/$n.txt" 2>&1 && [ -f "$f" ]; then echo "ok     $n"; else echo "FAILED $n"; tail -5 "out/build/$n.txt"; bad=$((bad + 1)); fi; }
one page out/page/page.exe sh test/page/build.sh
one paint out/paint/paint.exe sh test/paint/build.sh
one svg out/svg/t.exe sh test/svg/build.sh
one t262 out/t262.exe sh test/js/build.sh t262_main.kry "$(cygpath -m "$r/out/t262.exe")"
[ $bad = 0 ] && echo "ALL GOOD" || { echo "$bad FAILED"; exit 1; }
