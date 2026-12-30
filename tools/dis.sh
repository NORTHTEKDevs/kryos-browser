#!/bin/sh
# dis.sh <program.exe> <from hex> <to hex>: machine code of a stretch (see IN= in prof.py)
DB="$(ls -d "/c/Program Files (x86)/Microsoft Visual Studio/2022/"*/VC/Tools/MSVC/*/bin/Hostx64/x64/dumpbin.exe "/c/Program Files/Microsoft Visual Studio/"*/*/VC/Tools/MSVC/*/bin/Hostx64/x64/dumpbin.exe 2>/dev/null | head -1)"
MSYS2_ARG_CONV_EXCL='*' "$DB" /nologo /disasm:nobytes "/range:0x$2,0x$3" "$(cygpath -m "$1")" | sed -n '/^ /p' | cut -c14-
