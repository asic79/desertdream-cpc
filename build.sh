#!/bin/sh
# Build the cartridge: src/main.asm -> cart page 0, src/page1.asm -> cart page
# 1, packed into build/$NAME.cpr (NAME defaults to demo).  The assembler is
# sjasmplus 1.24.0: $SJASMPLUS, else tools/sjasmplus (tools/build_sjasmplus.sh
# builds it there).  Symbols and listings land in build/ for the tests and
# debugging.
set -e
TOP="$(cd "$(dirname "$0")" && pwd)"
cd "$TOP"
NAME=${NAME:-demo}
SJ=${SJASMPLUS:-tools/sjasmplus}
PY=python3
[ -x .venv/bin/python ] && PY=.venv/bin/python
if [ ! -x "$SJ" ]; then
    echo "build.sh: no assembler at $SJ - run tools/build_sjasmplus.sh, or set SJASMPLUS"
    exit 1
fi
mkdir -p build
"$SJ" --nologo -Isrc --raw=build/page0.bin --sym=build/main.sym --lst=build/main.lst src/main.asm
"$SJ" --nologo -Isrc --raw=build/page1.bin --sym=build/page1.sym src/page1.asm
$PY tools/mkcpr.py "build/$NAME.cpr" build/page0.bin build/page1.bin
