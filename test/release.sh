#!/bin/sh
# Everything 1.0 has to pass (spec/1.0.md). Ends with "RELEASE OK" or "NOT READY".
cd "$(dirname "$0")/.." && exec python -X utf8 test/release.py "$@"
