#!/bin/sh
# Build the demo's first part -> build/part1.xpr (docs/SCENES.md): block 0 the opening
# (poc/intro, with the way into the next block), block 1 the desert (poc/egypt), block 2 its last part (poc/ending).  The tune's
# pages are in all three, at the same place.  Runs tools/build_intro.sh first.
set -e
TOP="$(cd "$(dirname "$0")/.." && pwd)"
cd "$TOP"
SJ=${SJASMPLUS:-tools/sjasmplus}
PY=python3
[ -x .venv/bin/python ] && PY=.venv/bin/python
if [ "${FINAL:-0}" = 1 ]; then ASFLAGS="${ASFLAGS:-} -DFINAL"; export ASFLAGS; fi   # (the final cart: no pad read, music.inc)
tools/build_intro.sh
IN=${BUILDDIR:-build}/intro
OUT=${BUILDDIR:-build}/part1
rm -rf "$OUT" "${BUILDDIR:-build}"/part1.xpr                             # (no test may run on an old cart)
mkdir -p "$OUT"
PM() { $PY poc/cart/pmap.py pg 1 "$@"; }                    # PM BLOCK PAGE: its cart page (poc/cart/pmap.py, $CARTMAP)
TPG() { $PY poc/cart/pmap.py tpg "$@"; }                    # TPG PAGE: the tune's page N, the cart's
export PMAP=1
P0="-DPMAP -I$IN/pm0"; P1="-DPMAP -I$IN/pm1"; P2="-DPMAP -I$IN/pm2"   # (each block's code: its pages, its page 0's, tools/build_intro.sh's)
$PY poc/egypt/egypt.py "$OUT"
$PY poc/egypt/flight.py "$OUT"
$PY poc/egypt/far.py "$OUT"
$PY poc/egypt/melon.py "$OUT"
$PY poc/egypt/blast.py "$OUT"
$PY poc/ending/ending.py "$OUT"
"$SJ" --nologo $P0 -DSHIPPAGE=$(PM 0 1) -DSHIPSET=$(PM 0 2) -DEARTHPAGE=$(PM 0 3) -DFLYPAGE=$(PM 0 4) -DFLYSET=$(PM 0 5) -DSCENEROM -DNEXTAT=4181 -Isrc -I$IN -Ipoc/intro -Ipoc/music $ASFLAGS \
    --raw="$OUT"/intro0.raw --sym="$OUT"/intro.sym --lst="$OUT"/intro.lst poc/intro/intro.asm
# (the scenes' pages know the opening's routines and variables by address)
for n in $(sed -n 's/^\([a-z0-9_]*\): .*/\1/p' $IN/introsym.inc); do grep -E "^$n: " "$OUT"/intro.sym; done > "$OUT"/introsym.inc
SHARED="isp rptr rnext inks border tick last evp vtime newr12 nowr12 rompage newga garom uppage musmode m_ptr m_page m_loop sect
    m_buf sh7 over d_go d_src d_page d_left d_list d_next d_hold d_pk m_cnt m_ret m_retp pad_was pad_new"
for n in $SHARED; do grep -E "^$n: " "$OUT"/intro.sym; done > "$OUT"/shared.inc
head -c 16384 "$OUT"/intro0.raw > "$OUT"/page0.bin          # (the interrupt's bytes, for the scenes' pages)
INC="-Isrc -I$OUT -I$IN -Ipoc/intro -Ipoc/vector"
"$SJ" --nologo $P0 $INC $ASFLAGS --raw="$OUT"/a.raw poc/intro/ship.asm
"$SJ" --nologo $P0 -DFLY -DBGPAGE=$(PM 0 6) $INC $ASFLAGS --raw="$OUT"/b.raw poc/intro/ship.asm
"$SJ" --nologo $P0 -DEARTHPAGE=$(PM 0 3) $INC $ASFLAGS --raw="$OUT"/c.raw poc/intro/earth.asm
cut() { tail -c +$(($2 * 16384 + 1)) "$OUT/$1.raw" | head -c 16384 > "$OUT/block0_$3.bin"; }
cut intro0 0 0; cut a 0 1; cut a 1 2; cut c 0 3; cut b 0 4; cut b 1 5
rm "$OUT"/a.raw "$OUT"/b.raw "$OUT"/c.raw
FLYSETPG=8; FLYSETORG=0xE000                              # (the flight's setup: in the far ship's second page, from 0x2000)
"$SJ" --nologo $P1 -DSCENEROM -DTUNE0=4181 -DFLYPAGE=$(PM 1 1) -DFLYSETPG=$(PM 1 $FLYSETPG) -DFLYSETPGL=$FLYSETPG -DFLYSETORG=$FLYSETORG -Isrc -I"$OUT" -I$IN -Ipoc/egypt -Ipoc/intro -Ipoc/music $ASFLAGS --raw="$OUT"/egypt.raw \
    --sym="$OUT"/egypt.sym --lst="$OUT"/egypt.lst poc/egypt/egypt.asm
head -c 16384 "$OUT"/egypt.raw > "$OUT"/block1_0.bin
grep -E "^(frame|newr12|nowr12|buf|style|drew|top|f_tick|horizon|spread|garom|uppage): " "$OUT"/egypt.sym > "$OUT"/flysym.inc
grep -E "^(ramtx|frame): " "$OUT"/egypt.sym > "$OUT"/rtsym.inc       # (the texts' unpacking in the RAM: poc/egypt/rtcode.asm)
"$SJ" --nologo $P1 -Isrc -I"$OUT" $ASFLAGS --raw="$OUT"/rtcode.bin --sym="$OUT"/rtcode.sym --lst="$OUT"/rtcode.lst poc/egypt/rtcode.asm
"$SJ" --nologo $P1 -DSETORG=$FLYSETORG $INC -Ipoc/egypt $ASFLAGS --raw="$OUT"/a.raw --sym="$OUT"/flight.sym --lst="$OUT"/flight.lst poc/egypt/flight.asm
head -c 16384 "$OUT"/a.raw > "$OUT"/block1_1.bin
head -c $((16384 + 0x10000 - FLYSETORG)) "$OUT"/a.raw | tail -c $((0x10000 - FLYSETORG)) > "$OUT"/flyset.bin
EDPG=18                                                     # (the ending's records for the melon's page: after part 1's tune in its page 18, unidata.py)
EDAT=$($PY -c "import sys; d = open(sys.argv[1], 'rb').read(); print(len(d.rstrip(b'\0')) + 8 & ~7)" $IN/page$EDPG.bin)
$PY poc/egypt/unidata.py "$OUT" $EDAT
"$SJ" --nologo $P1 -DUNI -DEDPG=$(TPG $EDPG) -DSETORG=$FLYSETORG $INC -Ipoc/egypt $ASFLAGS --raw="$OUT"/b.raw --sym="$OUT"/melon.sym --lst="$OUT"/melon.lst poc/egypt/flight.asm
head -c 16384 "$OUT"/b.raw > "$OUT"/block1_6.bin
for k in 0 1; do mv "$OUT/melon$k.bin" "$OUT/block1_$((10+k)).bin"; done
head -c $((16384 + 0x10000 - FLYSETORG)) "$OUT"/b.raw | tail -c $((0x10000 - FLYSETORG)) | cmp - "$OUT"/flyset.bin      # (one code in the RAM for both pages)
rm -f "$OUT"/block1_3.bin "$OUT"/block1_4.bin "$OUT"/block1_5.bin
while read n pg org end; do                                 # the texts over a moving picture: pieces in flight.py's TSLOTS
    "$SJ" --nologo $P1 "-DLETTERS=\"text$n.bin\"" "-DTABLE=\"text$n.inc\"" -DPORG=$org -DPEND=$end -I"$OUT" $ASFLAGS --raw="$OUT"/piece.raw poc/egypt/letters.asm
    if [ $org = 256 ]; then mv "$OUT"/piece.raw "$OUT"/block1_$pg.bin
    else $PY -c "import sys; f, r, o = sys.argv[1], open(sys.argv[2], 'rb').read(), int(sys.argv[3]); b = bytearray(open(f, 'rb').read())
assert len(b) == 16384 and not any(b[o:o + len(r)]), (f, o, len(r)); b[o:o + len(r)] = r; open(f, 'wb').write(b)" "$OUT"/block1_$pg.bin "$OUT"/piece.raw $org
        rm "$OUT"/piece.raw; fi
done < "$OUT"/textslots.txt
[ ! -f "$OUT"/block1_5.bin ]                                # (page 5 free; the far ship's pages: FARPAGE; then the melon's: melon.py)
k=0; while [ -f "$OUT/far$k.bin" ]; do mv "$OUT/far$k.bin" "$OUT/block1_$((7+k)).bin"; k=$((k+1)); done   # (the far ship packed: 2 pages)
$PY -c "import sys; f, r, o = sys.argv[1], open(sys.argv[2], 'rb').read(), int(sys.argv[3], 0) - 0xC000; b = bytearray(open(f, 'rb').read())
assert len(b) == 16384 and not any(b[o:o + len(r)]), (f, o); b[o:o + len(r)] = r; open(f, 'wb').write(b)" "$OUT"/block1_$FLYSETPG.bin "$OUT"/flyset.bin $FLYSETORG
$PY poc/egypt/ramtext.py "$OUT" $IN 8 14 $FLYSETPG   # (the texts' two whole pieces: packed, for the RAM at 0)
rm "$OUT"/a.raw "$OUT"/b.raw
$PY poc/picture/picture.py "$OUT" 8,9,10,11,21              # (before the ending: it makes part 2's skull tables, picgen.inc)
E="$OUT"/ending                                             # the last part: the same pages made of its own data
cp "$OUT"/shared.inc "$E"
INC="-DENDING -DTUNE0=4181 -Isrc -I$IN -I$OUT -I$E -Ipoc/ending -Ipoc/egypt -Ipoc/intro -Ipoc/vector -Ipoc/music -Ipoc/picture"
"$SJ" --nologo $P2 $INC $ASFLAGS --raw="$E"/0.raw --sym="$E"/ending.sym --lst="$E"/ending.lst poc/ending/ending.asm
head -c 16384 "$E"/0.raw > "$E"/page0.bin
cp "$E"/page0.bin "$E"/block1_0.bin                         # (flight.asm's name for it)
grep -E "^(frame|newr12|nowr12|buf|style|drew|top|f_tick|horizon|spread|garom|uppage): " "$E"/ending.sym > "$E"/flysym.inc
cp "$E"/flysym.inc "$E"/introsym.inc
"$SJ" --nologo $P2 $( [ "${ENDUNI:-1}" = 1 ] && echo "-DUNI -DEDPG=$(TPG $EDPG)") $INC $ASFLAGS --raw="$E"/1.raw --sym="$E"/flight.sym --lst="$E"/flight.lst poc/egypt/flight.asm
"$SJ" --nologo $P2 $INC $ASFLAGS --raw="$E"/3.raw --sym="$E"/ship.sym --lst="$E"/ship.lst poc/intro/ship.asm
cp "$E"/page0.bin "$OUT"/block2_0.bin
for n in 1 3; do
    head -c 16384 "$E/$n.raw" > "$OUT/block2_$n.bin"
    head -c 32768 "$E/$n.raw" | tail -c 16384 > "$OUT/block2_$((n+1)).bin"
done
[ "${ENDUNI:-1}" = 1 ] && [ "$(PM 1 0)" = "$(PM 2 0)" ] && $PY -c "import sys; a, b = open(sys.argv[1], 'rb').read(), open(sys.argv[2], 'rb').read(); d = [i for i in range(16384) if a[i] != b[i]]
t = int(sys.argv[3]); assert all(i == 5 or i >= t for i in d) and not any(a[t:]), [hex(i) for i in d[:8]]" "$OUT"/block2_1.bin "$OUT"/block1_6.bin $(sed -n "s/^MELTXT *equ //p" "$OUT"/textat.inc)
[ "${ENDUNI:-1}" = 1 ] && [ "$(PM 1 0)" = "$(PM 2 0)" ] && cp "$OUT"/block1_6.bin "$OUT"/block2_1.bin                 # (the melon's page, the same code: one page; not in the single cart, whose blocks 1 and 2 have their pages 0 apart: a scene's page has its kernel's interrupt bytes)
$PY -c "import sys; t, e, o = open(sys.argv[1], 'rb').read(), open(sys.argv[2], 'rb').read(), int(sys.argv[4])
b = bytearray(t.ljust(16384, b'\0')); assert not any(b[o:]) and o + len(e) <= 16384; b[o:o + len(e)] = e; open(sys.argv[3], 'wb').write(b)" \
    $IN/page$EDPG.bin "$E"/edata.bin "$OUT"/block2_$EDPG.bin $EDAT   # (the tune's page, kept by this block only: tools/tunepages.txt)
T="$OUT"/tune2                                              # part 2's tune and its first scene, the picture
mkdir -p "$T"
$PY poc/music/gen.py "$T" 22 part2
for n in $(seq 22 29); do [ -f "$T/page$n.bin" ] || : > "$T/page$n.bin"; done   # (its samples packed take fewer: the rest empty, as the layout was)
$PY poc/scroll/scroll.py "$OUT"
: > "$T"/page30.bin                                         # (the tune has 22 to 29; behind it in 26 there is room)
$PY poc/board/board.py "$OUT" "$T"/page30.bin 22 "$T"/page26.bin "$OUT"/block2_31.bin
$PY poc/zoom/zoom.py "$OUT" "$T"/page26.bin
$PY poc/cube/cube.py "$OUT" "$OUT"/block2_4.bin "$OUT"/block2_2.bin
$PY poc/dots/dots.py "$OUT"
$PY poc/curves/curves.py "$OUT"
$PY poc/tunnel/tunnel.py "$OUT" "$T"/page30.bin "$OUT"/end1.bin
$PY poc/discs/discs.py "$OUT" "$OUT"/block2_0.bin
$PY poc/theend/theend.py "$OUT" "$OUT"/block2_$EDPG.bin   # (after the ending's records: one page for both)
$PY poc/medal/medal.py "$OUT" "$OUT"/block2_12.bin            # (pages 12 and 13 have the tune's first half: not played in this block)
$PY poc/cog/cog.py "$OUT" "$OUT"/block2_13.bin
$PY poc/ball/ball.py "$OUT" head "$OUT"/pic3.bin 11
"$SJ" --nologo $P2 -Isrc -I"$OUT" -Ipoc/theend -Ipoc/intro -Ipoc/music -Ipoc/scroll -Ipoc/board -Ipoc/zoom -Ipoc/cube -Ipoc/dots -Ipoc/curves $ASFLAGS --raw="$OUT"/picture.raw --sym="$OUT"/picture.sym \
    --lst="$OUT"/picture.lst poc/picture/picture.asm
head -c 16384 "$OUT"/picture.raw > "$OUT"/block2_7.bin
$PY poc/cube/cube.py "$OUT" code "$OUT"/picture.raw "$OUT"/block2_2.bin
for n in tune pad rm_set dark boleave medals balls theend1 uppage discs boquiet tosect zooms irqv tick pad_new garom rompage; do grep -E "^$n: " "$OUT"/picture.sym; done > "$OUT"/tunsym.inc
"$SJ" --nologo $P2 -Isrc -I"$OUT" $ASFLAGS --raw="$OUT"/tunnel.raw --sym="$OUT"/tunnel.sym --lst="$OUT"/tunnel.lst poc/tunnel/tunnel.asm
$PY poc/tunnel/tunnel.py "$OUT" code "$OUT"/tunnel.raw "$OUT"/end1.bin
"$SJ" --nologo $P2 -Isrc -I"$OUT" -Ipoc/discs $ASFLAGS --raw="$OUT"/discs.raw --sym="$OUT"/discs.sym --lst="$OUT"/discs.lst poc/discs/discs.asm
$PY poc/discs/discs.py "$OUT" code "$OUT"/discs.raw "$OUT"/block2_0.bin
"$SJ" --nologo $P2 -Isrc -I"$OUT" -Ipoc/medal $ASFLAGS --raw="$OUT"/medal.raw --sym="$OUT"/medal.sym --lst="$OUT"/medal.lst poc/medal/medal.asm
$PY poc/medal/medal.py "$OUT" code "$OUT"/medal.raw "$OUT"/block2_12.bin
for n in mdink mdirq mdback; do grep -E "^$n: " "$OUT"/medal.sym; done > "$OUT"/medsym.inc
"$SJ" --nologo $P2 -Isrc -I"$OUT" -Ipoc/cog $ASFLAGS --raw="$OUT"/cog.raw --sym="$OUT"/cog.sym --lst="$OUT"/cog.lst poc/cog/cog.asm
$PY poc/cog/cog.py "$OUT" code "$OUT"/cog.raw "$OUT"/block2_13.bin
$PY poc/ball/ball.py "$OUT" "$OUT"/block2_13.bin "$T"/page26.bin "$T"/page25.bin "$T"/page26.bin "$T"/page27.bin
"$SJ" --nologo $P2 -Isrc -I"$OUT" -Ipoc/ball $ASFLAGS --raw="$OUT"/ball.raw --sym="$OUT"/ball.sym --lst="$OUT"/ball.lst poc/ball/ball.asm
$PY poc/ball/ball.py "$OUT" code "$OUT"/ball.raw "$OUT"/pic3.bin "$T"/page26.bin "$T"/page25.bin "$T"/page26.bin "$T"/page27.bin
set -- 8 9 10 11 21
n=0
for p in "$@"; do [ ! -f "$OUT/pic$n.bin" ] || mv "$OUT/pic$n.bin" "$OUT/block2_$p.bin"; n=$((n+1)); done   # (single cart: 3 and 4 only)
for n in 22 23 24 25 26 27 28 29 30; do mv "$T/page$n.bin" "$OUT/block2_$n.bin"; done
n=0
while [ -f "$OUT/end$n.bin" ]; do mv "$OUT/end$n.bin" "$OUT/block2_$((5+n)).bin"; n=$((n+1)); done
set --
for n in 0 1 2 3 4 5; do set -- "$@" "$n:$OUT/block0_$n.bin"; done
if [ "${FINAL:-0}" = 1 ]; then KEEP="final "; else KEEP=""; fi    # FINAL=1: the final cart, no pad skips, so no pages for them
keeps() { grep -q "^$KEEP$1 \(.* \)\?$2\( \|$\)" tools/tunepages.txt; }     # block $1 keeps page $2 of part 1's tune (tools/test_tunepages.py)
HEAD0=$(awk -v k="${KEEP}1" 'index($0, k " ") == 1 { print $(split(k, w, " ") + 1) }' tools/tunepages.txt)   # block 1's first tune page: block 0's
head -c 256 "$IN/page$HEAD0.bin" > "$OUT/tunehead.bin"     # interrupt plays its first frame before the switch (intro.asm's NEXTAT), so
n=6                                                         # block 0 has at least its first 256 bytes (poc/cart/rules.py: one cart page)
while [ -f "$IN/page$n.bin" ]; do
    if [ $n -lt 12 ] || keeps 0 $n; then set -- "$@" "$n:$IN/page$n.bin"
    elif [ $n = "$HEAD0" ]; then set -- "$@" "$n:$OUT/tunehead.bin"
    else set -- "$@" "$n:/dev/null"; fi
    n=$((n+1))
done
for b in 1 2; do                                            # (each block has only those of the tune's pages it plays: the rest is room)
    n=0
    while [ $n -lt 32 ]; do
        if [ -f "$OUT/block${b}_$n.bin" ]; then f="$OUT/block${b}_$n.bin"
        elif [ $n -ge 12 ] && [ -f "$IN/page$n.bin" ] && keeps $b $n; then f="$IN/page$n.bin"
        else f=/dev/null; fi
        set -- "$@" "$((32*b+n)):$f"; n=$((n+1))
    done
done
if [ -n "$CARTMAP" ]; then                                  # (a map: disk 1's pages where it puts them, poc/cart/pmap.py)
    if [ "$(PM 0 0)" != 0 ] && [ "$($PY -c "import json, os; print(int('D2' in json.load(open(os.environ['CARTMAP']))))")" = 0 ]; then
                                                            # (its block 0's kernel elsewhere, no disk 2 in the map: a page 0 that
                                                            # starts it, poc/cart/hop.asm; the single cart's is disk 2's, D1HOP)
        "$SJ" --nologo -DJ=$(PM 0 0) -Isrc $ASFLAGS --raw="$OUT"/hop.bin poc/cart/hop.asm
        set -- "$@" "P$((32 * $($PY poc/cart/pmap.py blk 1 0))):$OUT/hop.bin"
    fi
    set -- $($PY poc/cart/phys.py 1 "$OUT" -- "$@")
fi
$PY tools/mkcpr.py "${BUILDDIR:-build}"/part1.xpr "$@"
