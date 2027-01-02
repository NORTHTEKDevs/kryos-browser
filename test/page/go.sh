#!/bin/sh
# go.sh <folder or file ...>: builds the page program and runs these web-platform-tests, in one turn
cd "$(dirname "$0")/../.." || exit 1
[ -z "$KB_TURN" ] && [ -n "$KRYOS_TURN" ] && exec sh "$KRYOS_TURN" sh "$0" "$@"   # KRYOS_TURN: one heavy job at a time
KB_LINES=9000 sh test/page/build.sh > out/page/build.txt 2>&1; python test/page/errors.py < out/page/build.txt | head -${ERRORS:-40}
[ -f out/page/page.exe ] || exit 1
if [ "$1" = -p ]; then shift; ./out/page/page.exe "http://web-platform.test:8000/$1" "${MS:-2000}" "$(cygpath -m out/page/t)" "$(cygpath -m "${WPT:-$HOME/kryos-tools/suites/wpt}")"; exit; fi
[ -n "$1" ] && python -X utf8 test/page/check.py "$@"
