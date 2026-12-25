#!/bin/sh
# The rainbow cube alone, a cart to look at and test: build/rainbow.xpr (poc/rainbow/rpoc.asm; page 0 the code, page 1 the tables).
set -e
TOP="$(cd "$(dirname "$0")/.." && pwd)"
cd "$TOP"
SJ="$TOP/${SJASMPLUS:-tools/sjasmplus}"
PY=python3
[ -x .venv/bin/python ] && PY="$TOP/.venv/bin/python"
OUT=build/rainbow
rm -rf "$OUT" build/rainbow.xpr
mkdir -p "$OUT"
$PY poc/rainbow/rgen.py "$OUT"
cd "$OUT"
"$SJ" --nologo -I"$TOP/src" -I"$TOP/poc/rainbow" -I. $ASFLAGS --sym=rpoc.sym --lst=rpoc.lst "$TOP/poc/rainbow/rpoc.asm"
cd "$TOP"
$PY tools/mkcpr.py build/rainbow.xpr "$OUT"/page0.bin "$OUT"/rtab.bin
