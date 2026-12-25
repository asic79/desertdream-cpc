#!/bin/sh
# Build the opening (poc/intro: the eyes, the KEFRENS letters, the credits, the ship) with
# the first part's tune (poc/sid2ay, subtune 1) -> build/intro.cpr.
set -e
TOP="$(cd "$(dirname "$0")/.." && pwd)"
cd "$TOP"
SJ=${SJASMPLUS:-tools/sjasmplus}
PY=python3
[ -x .venv/bin/python ] && PY=.venv/bin/python
OUT=${BUILDDIR:-build}/intro                  # (BUILDDIR: another build folder)
rm -rf "$OUT"
for h in 0 1 2; do $PY poc/cart/pmap.py inc 1 "$OUT"/pm$h $h; done   # pmap.inc for each block's code (poc/cart/pmap.py: $CARTMAP)
PM() { $PY poc/cart/pmap.py pg 1 "$@"; }                    # PM BLOCK PAGE: its cart page
export PMAP=1                                               # (the generators: page names as pmap.inc's)
P0="-DPMAP -I$OUT/pm0"
$PY poc/intro/gen.py "$OUT"
$PY poc/intro/earth.py "$OUT" 7
$PY poc/sid2ay/gen.py "$OUT" 12 1
for n in $(seq 12 30); do [ -f "$OUT/page$n.bin" ] || : > "$OUT/page$n.bin"; done   # (its samples packed take fewer: the rest empty, as the layout was)
"$SJ" --nologo $P0 -DSHIPPAGE=$(PM 0 1) -DSHIPSET=$(PM 0 2) -DEARTHPAGE=$(PM 0 3) -DFLYPAGE=$(PM 0 4) -DFLYSET=$(PM 0 5) -DSCENEROM -Isrc -I"$OUT" -Ipoc/intro -Ipoc/music $ASFLAGS --raw="$OUT"/page0.raw \
    --sym="$OUT"/intro.sym --lst="$OUT"/intro.lst poc/intro/intro.asm
head -c 16384 "$OUT"/page0.raw > "$OUT"/page0.bin
grep -E "^(tick|buf|newr12|nowr12|drawnct|frame|rompage|newga|garom|uppage|vtime|e_on|e_arg|o_on|o_blk|o_sky): " "$OUT"/intro.sym > "$OUT"/introsym.inc
"$SJ" --nologo $P0 -Isrc -I"$OUT" -Ipoc/intro -Ipoc/vector $ASFLAGS --raw="$OUT"/page1.raw \
    --sym="$OUT"/ship.sym --lst="$OUT"/ship.lst poc/intro/ship.asm
head -c 32768 "$OUT"/page1.raw | tail -c 16384 > "$OUT"/page2.bin
head -c 16384 "$OUT"/page1.raw > "$OUT"/page1.bin
"$SJ" --nologo $P0 -DFLY -DBGPAGE=$(PM 0 6) -Isrc -I"$OUT" -Ipoc/intro -Ipoc/vector $ASFLAGS --raw="$OUT"/page4.raw \
    --sym="$OUT"/fly.sym --lst="$OUT"/fly.lst poc/intro/ship.asm
head -c 32768 "$OUT"/page4.raw | tail -c 16384 > "$OUT"/page5.bin
head -c 16384 "$OUT"/page4.raw > "$OUT"/page4.bin
"$SJ" --nologo $P0 -DEARTHPAGE=$(PM 0 3) -Isrc -I"$OUT" -Ipoc/intro $ASFLAGS --raw="$OUT"/page3.raw \
    --sym="$OUT"/earth.sym --lst="$OUT"/earth.lst poc/intro/earth.asm
head -c 16384 "$OUT"/page3.raw > "$OUT"/page3.bin
set --
n=0
keeps() { [ -z "$CARTMAP" ] || [ $1 -lt 12 ] || grep -q "^final 0 \(.* \)\?$1\( \|$\)" tools/tunepages.txt; }   # (with a map: only the
while [ -f "$OUT/page$n.bin" ]; do                          # pages the single cart has in this block, the final cart's, no pad skip)
    keeps $n && set -- "$@" "$(PM 0 $n) $OUT/page$n.bin"
    n=$((n+1))
done                                                        # (each at its cart page: the map's)
if [ "$(PM 0 0)" != 0 ]; then                               # (the kernel elsewhere: a page 0 that starts it, poc/cart/hop.asm)
    "$SJ" --nologo -DJ=$(PM 0 0) -Isrc $ASFLAGS --raw="$OUT"/hop.bin poc/cart/hop.asm
    set -- "$@" "0 $OUT/hop.bin"
fi
set -- $(for a in "$@"; do echo "$a"; done | sort -n | sed 's/ /:/')
$PY tools/mkcpr.py "$OUT.cpr" "$@"
