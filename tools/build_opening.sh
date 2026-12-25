#!/bin/sh
# Disk 2's opening alone, a cart to look at and test: build/opening.cpr (poc/opening).  Page 0 the code, pages 1 on the opening's data
# (gen.py), page 7 on subtune 3 (poc/sid2ay) as in build/welcome.xpr.  ASFLAGS: e.g. -DENINSTEP=14 -DSINSTEP=16.
set -e
TOP="$(cd "$(dirname "$0")/.." && pwd)"
cd "$TOP"
SJ=${SJASMPLUS:-tools/sjasmplus}
PY=python3
[ -x .venv/bin/python ] && PY=.venv/bin/python
B=${BUILDDIR:-build}
OUT=$B/opening
rm -rf "$OUT" "$B"/opening.cpr
mkdir -p "$OUT"
$PY poc/sid2ay/gen.py "$OUT" 7 3 > /dev/null
$PY poc/opening/gen.py "$OUT"
"$SJ" --nologo -Isrc -I"$OUT" -Ipoc/disk2 -Ipoc/music $ASFLAGS --raw="$OUT"/page0.raw --sym="$OUT"/opening.sym --lst="$OUT"/opening.lst \
    poc/opening/opening.asm
head -c 16384 "$OUT"/page0.raw > "$OUT"/page0.bin
head -c 16384 /dev/zero > "$OUT"/empty.bin
set -- "$OUT"/page0.bin
n=1; while [ $n -lt 7 ]; do if [ -f "$OUT/op$n.bin" ]; then set -- "$@" "$OUT/op$n.bin"; else set -- "$@" "$OUT"/empty.bin; fi; n=$((n+1)); done
n=7; while [ -f "$OUT/page$n.bin" ]; do set -- "$@" "$OUT/page$n.bin"; n=$((n+1)); done
[ $# -le 32 ] || { echo "more than 32 pages"; exit 1; }
$PY tools/mkcpr.py "$B"/opening.cpr "$@"
ls -l "$B"/opening.cpr
