#!/bin/sh
# The raster wipe alone, a cart to look at and test: build/wipe.xpr (poc/wipe/wpoc.asm; page 0 the code, page 1 the pictures).
set -e
TOP="$(cd "$(dirname "$0")/.." && pwd)"
cd "$TOP"
SJ="$TOP/${SJASMPLUS:-tools/sjasmplus}"
PY=python3
[ -x .venv/bin/python ] && PY="$TOP/.venv/bin/python"
OUT=build/wipe
rm -rf "$OUT" build/wipe.xpr
mkdir -p "$OUT"
$PY poc/wipe/kgen.py "$OUT"
cd "$OUT"
"$SJ" --nologo -I"$TOP/src" -I"$TOP/poc/wipe" -I. $ASFLAGS --sym=wpoc.sym --lst=wpoc.lst "$TOP/poc/wipe/wpoc.asm"
cd "$TOP"
$PY tools/mkcpr.py build/wipe.xpr "$OUT"/page0.bin "$OUT"/page1.bin
