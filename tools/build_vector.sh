#!/bin/sh
# Build the vector PoC (poc/vector: live 3D on the Z80) with the music player
# (poc/music) and Checknobankh -> build/vector.cpr.
# tools/build_vector.sh tune1 | tune3: with subtune 1 or 3 of the SID instead
# (poc/sid2ay), in versions to compare -> build/tune1.cpr, build/tune3.cpr.
# tools/build_vector.sh voices: part 2's tune, the music under its voices at three levels -> build/voices.cpr.
# tools/build_vector.sh tunes: both in one build/tunes.xpr, tune 3 first; left or
# right on the pad changes over.
set -e
TOP="$(cd "$(dirname "$0")/.." && pwd)"
cd "$TOP"
SJ=${SJASMPLUS:-tools/sjasmplus}
PY=python3
[ -x .venv/bin/python ] && PY=.venv/bin/python
NAME=${1:-vector}
if [ "$NAME" = tunes ]; then
    "$0" tune3
    "$0" tune1
    set --
    for t in 3 1; do
        n=0
        while [ -f "build/tune$t/page$n.bin" ]; do
            set -- "$@" "$(( (t == 1) * 32 + n )):build/tune$t/page$n.bin"
            n=$((n+1))
        done
    done
    exec $PY tools/mkcpr.py build/tunes.xpr "$@"
fi
MUSIC=poc/music/gen.py
TUNE=
case $NAME in
    tune3) MUSIC=poc/sid2ay/gen.py; TUNE=3; ASFLAGS="$ASFLAGS -DSIDV -DOTHER=0x3FFE" ;;
    tune1) MUSIC=poc/sid2ay/gen.py; TUNE=1; ASFLAGS="$ASFLAGS -DSIDV -DOTHER=0x3FFF" ;;
    voices) TUNE=voices ;;
esac
OUT=build/$NAME
rm -rf "$OUT"
$PY poc/vector/gen.py "$OUT"
$PY $MUSIC "$OUT" 1 $TUNE
"$SJ" --nologo -Isrc -I"$OUT" -Ipoc/vector -Ipoc/music $ASFLAGS --raw="$OUT"/page0.raw \
    --sym="$OUT"/vector.sym --lst="$OUT"/vector.lst poc/vector/vector.asm
head -c 16384 "$OUT"/page0.raw > "$OUT"/page0.bin
set -- "$OUT"/page0.bin
n=1
while [ -f "$OUT/page$n.bin" ]; do set -- "$@" "$OUT/page$n.bin"; n=$((n+1)); done
$PY tools/mkcpr.py "$OUT.cpr" "$@"
