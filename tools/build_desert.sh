#!/bin/sh
# Build the desert PoC (poc/desert): the frame generator, the player and the
# cart build/desert.cpr.
set -e
TOP="$(cd "$(dirname "$0")/.." && pwd)"
cd "$TOP"
SJ=${SJASMPLUS:-tools/sjasmplus}
PY=python3
[ -x .venv/bin/python ] && PY=.venv/bin/python
rm -rf build/desert
$PY poc/desert/gen.py
"$SJ" --nologo -Isrc -Ibuild/desert $ASFLAGS --raw=build/desert/page0.raw \
    --sym=build/desert/desert.sym --lst=build/desert/desert.lst poc/desert/desert.asm
head -c 16384 build/desert/page0.raw > build/desert/page0.bin
set -- build/desert/page0.bin
n=1
while [ -f "build/desert/spr$n.bin" ]; do set -- "$@" "build/desert/spr$n.bin"; n=$((n+1)); done
n=1
while [ -f "build/desert/page$n.bin" ]; do set -- "$@" "build/desert/page$n.bin"; n=$((n+1)); done
$PY tools/mkcpr.py build/desert.cpr "$@"
