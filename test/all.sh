#!/bin/sh
# Runs the independent test programs at the same time.
cd "$(dirname "$0")/.." || exit 1
d=$(mktemp -d); bad=0
one() { s=$(date +%s); python "$1" $3 >"$d/$2" 2>&1; echo "$? $(( $(date +%s) - s ))" >"$d/$2.end"; }
one test/check.py page still & one test/check.py window window & one test/pict/check.py pict & one test/crypto/check.py crypto & one test/crypto/tls_check.py tls & one test/box/check.py box &
wait
for n in page window pict crypto tls box; do
  read -r code took <"$d/$n.end"; echo "== $n: exit $code, $took s"
  if [ "$code" = 0 ] && [ -z "$V" ]; then tail -1 "$d/$n"; else cat "$d/$n"; [ "$code" = 0 ] || bad=1; fi
done
rm -rf "$d"; exit $bad
