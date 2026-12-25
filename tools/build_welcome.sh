#!/bin/sh
# Disk 2's first scene alone, a cart to look at and test: build/welcome.xpr (poc/welcome).
# Block 0: page 0 the scene, the bars' runs (poc/bars), the wipe (poc/wipe, page 6), subtune 3 (poc/sid2ay) from page 7, the strip of letters.  Block 1 (the
# starfield on, poc/stars): page 0 again, the starfield's pages 1 to 6, the tune again, the starfield's 30 and 31.
set -e
TOP="$(cd "$(dirname "$0")/.." && pwd)"
cd "$TOP"
SJ=${SJASMPLUS:-tools/sjasmplus}
PY=python3
[ -x .venv/bin/python ] && PY=.venv/bin/python
B=${BUILDDIR:-build}                    # (BUILDDIR: another build folder, e.g. to test while build/ is in use)
OUT=$B/welcome
rm -rf "$OUT" "$B"/welcome.xpr
mkdir -p "$OUT"
$PY poc/cart/pmap.py inc 2 "$OUT"                          # pmap.inc: the cart's pages (poc/cart/pmap.py, $CARTMAP: the single cart)
PM() { $PY poc/cart/pmap.py pg 2 "$@"; }                    # PM BLOCK PAGE: its cart page
$PY poc/stars/gen.py "$OUT" > /dev/null
DLT=${DLATE-1}; export DLATE=$DLT                           # (single cart, DLATE=1 (default; 0: as before): the tune's late parts in the extra RAM, pack.py's late)
rm -f "$OUT"/dlate.txt "$OUT"/dlate.inc
$PY poc/sid2ay/gen.py "$OUT" 7 3 > /dev/null                # the tune: pages 7 on, in both blocks
for n in $(seq 7 29); do [ -f "$OUT/page$n.bin" ] || : > "$OUT/page$n.bin"; done   # (its samples packed take fewer: the rest empty, as the layout was)
$PY poc/disk2/rooms.py "$OUT"                                # rooms.inc: LPOFF
$PY poc/welcome/welcome.py "$OUT" > /dev/null
set -- $($PY poc/disk2/rooms.py "$OUT" strip)               # (single cart: the strip at the top of a tune page's free room)
WSTRIP=$1; WSOFF=$2; WSTRIPC=$(PM 0 $WSTRIP)
$PY poc/bars/runs.py "$OUT" > /dev/null
$PY poc/wipe/kgen.py "$OUT" > /dev/null                      # the wipe: wpkern.inc, wpdata.inc
$PY poc/rainbow/rgen.py "$OUT" > /dev/null                   # the cube: rtab.bin, rtab.inc, rkern.inc, rcorn.inc
$PY poc/balls/btext.py "$OUT" > /dev/null                    # "BY THE WAY...": btext.inc
$PY poc/balls/bgen.py "$OUT" > /dev/null                     # the balls: balls12.bin to balls15.bin, bgen.inc
$PY poc/dottunnel/tgen.py "$OUT" > /dev/null                 # the tunnel: its rings in tb2st*.bin, tb2sdat.bin (block 2's pages 1 to 6), tun20, tun21, tun23, tgen.inc
$PY poc/sinedots/sgen.py "$OUT" > /dev/null
$PY poc/sinedots/stgen.py "$OUT" > /dev/null                 # its title: sttrap25/29.bin, sttext.bin, streveal.bin, stpal.bin, stgen.inc                  # SINEDOTS 3D: srow15.bin, swave*.bin, sltab.bin, stab.bin, srec.bin, sgen.inc
$PY poc/floor/fgen.py "$OUT" > /dev/null                     # the floor: fl21.bin (page 21's free room), frb*.bin (its rows), fgen.inc
$PY poc/logo/lgen.py "$OUT" > /dev/null                      # the KEFRENS logo: l0p*.bin (block 0's free room), lcp29.bin (its copy plan), lg17.inc, lgen.inc
$PY poc/credits/crgen.py "$OUT" > /dev/null                   # the credits: crdata.inc (the font's patterns, the text), crgen.inc
$PY poc/creature/cgen.py "$OUT" > /dev/null                  # the creature: c7.bin, its data in block 2's free room (c*.bin), cgen.inc, ckern.inc, cpswap.inc
BPG0=$((0x80 + $(PM 0 1)))                                 # the bars' pages: 1 to 5 (the cart's in a row)
OPJ=${OPJOIN-1}                                             # (the single cart: disk 2 from its opening, poc/opening, its data in block 0's
OPF=""; [ "$DLT" = 1 ] && OPF="-DDLATE"                       # pages from 26, its scene in the RAM: welcome.asm's OPJOIN; OPJOIN=0: the welcome alone)
if [ "$OPJ" = 1 ]; then
    OPPAGE0=26 $PY poc/opening/gen.py "$OUT" > /dev/null
    np=$(sed -n 's/^OPAGES equ //p' "$OUT"/opening.inc); OMPG=$((26 + np - 1))
    [ $OMPG -le 30 ] || { echo "the opening's data runs past page 30"; exit 1; }
    OMAT=$(( ($(stat -c%s "$OUT/op$OMPG.bin") + 255) / 256 * 256 ))
    OPF="$OPF -DOPJOIN -DOMPG=$OMPG -DOMPGC=$(PM 0 $OMPG) -DOMAT=$OMAT -Ipoc/opening"
fi
# the packed pieces (ZXP: NAME.bin, assembled on its own output, goes packed into NAME.zxp, which the parts incbin and unpack):
# assembled again until every piece is as packed (a piece's code may name labels after it)
ZXP="cfram"
for z in $ZXP; do : > "$OUT/$z.zxp"; done
for pass in 1 2 3 4 5; do
    "$SJ" --nologo -DWSTRIP=$WSTRIP -DWSTRIPC=$WSTRIPC -DWSOFF=$WSOFF -DBPG0=$BPG0 -Isrc -I"$OUT" -Ipoc/disk2 -Ipoc/music -Ipoc/bars -Ipoc/stars -Ipoc/wipe -Ipoc/rainbow -Ipoc/balls -Ipoc/dottunnel -Ipoc/creature -Ipoc/sinedots -Ipoc/floor -Ipoc/logo -Ipoc/credits $ASFLAGS $OPF --outprefix="$OUT"/ --raw="$OUT"/page0.raw \
        --sym="$OUT"/welcome.sym --lst="$OUT"/welcome.lst poc/welcome/welcome.asm || exit 1
    same=1
    for z in $ZXP; do
        $PY -c "import sys; sys.path.insert(0, 'tools'); import zxpack; d = open(sys.argv[1], 'rb').read(); e = zxpack.encode(d)
assert zxpack.decode(e) == d; open(sys.argv[2], 'wb').write(e)" "$OUT/$z.bin" "$OUT/$z.new" || exit 1
        cmp -s "$OUT/$z.new" "$OUT/$z.zxp" || { mv "$OUT/$z.new" "$OUT/$z.zxp"; same=0; }
    done
    [ $same = 1 ] && break
    [ $pass = 5 ] && { echo "the packed pieces do not settle"; exit 1; }
done
head -c 16384 "$OUT"/page0.raw > "$OUT"/page0.bin
for k in 1 2 0; do                                          # page 0's 0x3FFB: its block, the cart's (music.inc's tune reader)
    $PY -c "import sys; d=bytearray(open(sys.argv[1],'rb').read()); assert not d[0x3FFB]; d[0x3FFB]=$($PY poc/cart/pmap.py blk 2 $k); open(sys.argv[2],'wb').write(d)" \
        "$OUT"/page0.bin "$OUT"/page0b$k.bin
done
mv "$OUT"/page0b0.bin "$OUT"/page0.bin
head -c 16384 /dev/zero > "$OUT"/empty.bin
# block 0: page 0, the bars (1 to 5), the wipe (6: welcome.asm's W6PAGE), the tune (its pages 12 to 16, unused: the balls' lists,
# poc/balls/bgen.py's bx0_*), the strip; empty pages to 31
set -- "$OUT"/page0.bin
k=0; while [ -f "$OUT/bars$k.bin" ]; do set -- "$@" "$OUT/bars$k.bin"; k=$((k+1)); done
[ $k -le 5 ] || { echo "the bars' runs need more than 5 pages"; exit 1; }
while [ $# -lt 6 ]; do set -- "$@" "$OUT"/empty.bin; done
if [ -f "$OUT"/wipe6.bin ]; then set -- "$@" "$OUT"/wipe6.bin; else set -- "$@" "$OUT"/empty.bin; fi
n=7; while [ -f "$OUT/page$n.bin" ]; do f="$OUT/page$n.bin"; [ -f "$OUT/bx0_$n.bin" ] && f="$OUT/bx0_$n.bin"; set -- "$@" "$f"; n=$((n+1)); done
[ $# -le 32 ] || { echo "block 0 holds more than 32 pages"; exit 1; }
while [ $# -lt 32 ]; do set -- "$@" "$OUT"/empty.bin; done   # (the strip packed: its pages' room for the others)
if [ -f "$OUT"/lg17c.bin ]; then                            # the KEFRENS logo (poc/logo): its part in page 17's free room, the picture
    B0=""; i=0; for f in "$@"; do B0="$B0 $i:$f"; i=$((i+1)); done   # the floor copies in the others' (lgen.py's FREE0)
    $PY - "$OUT" $B0 <<'PYEOF'
import pathlib, sys
o = pathlib.Path(sys.argv[1])
src = {int(a.split(":")[0]): pathlib.Path(a.split(":", 1)[1]) for a in sys.argv[2:]}
sys.path.insert(0, "poc/disk2")
import rooms
FREE0 = rooms.free0(o)                                       # (the logo's and the credits' room: after the tune's data)
def lay(pg, f):
    img = bytearray(src[pg].read_bytes())
    assert len(img.rstrip(b"\0")) <= FREE0[pg], (pg, len(img.rstrip(b"\0")))
    img += bytes(0x4000 - len(img))
    d = (o / f).read_bytes()
    at = FREE0[pg]
    assert at + len(d) <= 0x4000 and not any(img[at:at + len(d)]), (pg, f)
    img[at:at + len(d)] = d
    (o / f"l0q{pg}.bin").write_bytes(bytes(img))
FREE0[rooms.lpage(o)] = rooms.end(o, rooms.lpage(o))
lay(rooms.lpage(o), "lg17c.bin")                              # (the logo's and the credits' code: LPAGE)
for pg in sorted(FREE0):
    if (o / f"l0p{pg}.bin").exists():
        lay(pg, f"l0p{pg}.bin")
if (o / "crlay.txt").exists():                              # the credits' tables, picture and sprites (crgen.py): after the rest
    for ln in (o / "crlay.txt").read_text().split("\n"):
        if not ln:
            continue
        pg, at, f = ln.split()
        pg, at = int(pg), int(at)
        q = o / f"l0q{pg}.bin"
        img = bytearray((q if q.exists() else src[pg]).read_bytes())
        img += bytes(0x4000 - len(img))
        d = (o / f).read_bytes()
        assert at + len(d) <= 0x4000 and not any(img[at:at + len(d)]), (pg, f)
        img[at:at + len(d)] = d
        q.write_bytes(bytes(img))
PYEOF
    i=0; B0=""; for f in "$@"; do [ -f "$OUT/l0q$i.bin" ] && f="$OUT/l0q$i.bin"; B0="$B0 $f"; i=$((i+1)); done
    set -- $B0
fi
while [ $# -lt 32 ]; do set -- "$@" "$OUT"/empty.bin; done
i=0; B0=""; for f in "$@"; do                               # the welcome strip at the top of page WSTRIP (single cart: rooms.py's strip)
    if [ $i = $WSTRIP ]; then
        $PY -c "import sys; b = bytearray(open(sys.argv[1], 'rb').read()); b += bytes(16384 - len(b)); s = open(sys.argv[2], 'rb').read(); o = int(sys.argv[3])
assert o + len(s) <= 16384 and not any(b[o:]), (o, len(s)); b[o:o + len(s)] = s; open(sys.argv[4], 'wb').write(b)" "$f" "$OUT"/wstrip0.bin $WSOFF "$OUT"/ws0.bin
        f="$OUT"/ws0.bin
    fi
    B0="$B0 $f"; i=$((i+1))
done
set -- $B0
if [ "$OPJ" = 1 ]; then                                     # the opening's data pages (26 on), its scene's module in the last at OMAT
    i=0; B0=""; for f in "$@"; do
        if [ $i -ge 26 ] && [ -f "$OUT/op$i.bin" ]; then
            g="$OUT/op$i.bin"; [ $i = $OMPG ] && g="$OUT/opm.bin"
            $PY -c "import sys; a = open(sys.argv[1], 'rb').read(); assert not any(a), sys.argv[1]
d = bytearray(open(sys.argv[2], 'rb').read()); m = open(sys.argv[3], 'rb').read() if sys.argv[5] == '1' else b''; o = int(sys.argv[4])
if m: d += bytes(o - len(d)); d += m
assert len(d) <= 16384, len(d); open(sys.argv[6], 'wb').write(d)" "$f" "$OUT/op$i.bin" "$OUT/omod.bin" $OMAT $([ $i = $OMPG ] && echo 1 || echo 0) "$g" || exit 1
            f="$g"
        fi
        B0="$B0 $f"; i=$((i+1)); done
    set -- $B0
fi
# block 1 (from the starfield, stars.asm): page 0 again, the starfield's pages 1 to 6 (B's tables 1 to 3: the lower ROM's 8; A's 4 and 5,
# the counts), the tune at the same pages (12 to 16: the balls' lists, bx1_*), then A's third (30) and the texts (31): gen.py's PAGES, stars.asm's SPDAT and SPBAND
set -- "$@" "$OUT"/page0b1.bin "$OUT"/stB0.bin "$OUT"/stB1.bin "$OUT"/stB2.bin "$OUT"/stA0.bin "$OUT"/stA1.bin "$OUT"/sdat.bin
n=7; while [ -f "$OUT/page$n.bin" ]; do f="$OUT"/empty.bin; [ -f "$OUT/bx1_$n.bin" ] && f="$OUT/bx1_$n.bin"
    k=0; for q in $(sed -n 2p "$OUT"/dramz.txt); do [ $q = $n ] && f="$OUT/dramz$k.bin"; k=$((k+1)); done   # (the samples for the extra RAM, packed: pack.py's ram_pages)
    set -- "$@" "$f"; n=$((n+1)); done   # (the tune: block 0's only)
[ $# -le 62 ] || { echo "block 1: the tune runs past page 29"; exit 1; }
if [ -f "$OUT"/sd16.bin ]; then                             # SINEDOTS 3D (poc/sinedots): block 1's pages 14 to 18 and 19's free room
    B1=""; i=0; for f in "$@"; do i=$((i+1)); p=$((i-33)); [ $i -gt 32 ] || continue; B1="$B1 $p:$f"; done
    $PY - "$OUT" $B1 <<'PYEOF'
import pathlib, sys
o = pathlib.Path(sys.argv[1])
src = {int(a.split(":")[0]): pathlib.Path(a.split(":", 1)[1]) for a in sys.argv[2:]}
def lay(name, base, parts):
    img = bytearray(base.read_bytes() if base else bytes(0x4000))
    img += bytes(0x4000 - len(img))
    for f, at in parts:
        d = (o / f).read_bytes()
        assert at + len(d) <= 0x4000 and not any(img[at:at + len(d)]), (name, f)
        img[at:at + len(d)] = d
    (o / name).write_bytes(bytes(img))
lay("s1p14.bin", src.get(14), [("swave1.bin", 0x0A00), ("swave2.bin", 0x2300)])
lay("s1p15.bin", None, [("srow15.bin", 0)])
lay("s1p16.bin", None, [("sd16.bin", 0)])
fl = (o / "fl11.bin").exists()                              # (the floor's rows: page 17's and 19's free room, fpart.inc's FRB*)
lay("s1p17.bin", src.get(17), [("swave3.bin", 0x2300)] + ([("frb3b.bin", 15360)] if fl else []))
lay("s1p19.bin", src.get(19), [("srec.bin", 0x2A00), ("sttrap19.bin", 0)] + ([("frb1.bin", 13824)] if fl else [])
    + ([("lcp29.bin", 0x2000)] if (o / "lcp29.bin").exists() else []))   # (single cart: SINEDOTS's second pictures and the logo's plan)
lay("s1p25.bin", src.get(25), [("sttrap25.bin", 16384 - 7574)])
lay("s1p18.bin", src.get(18), [("swave1r.bin", 0)])            # (surface 0's heights unpacked: spart.inc's start copies them)
if (o / "fl11.bin").exists():                             # the floor (poc/floor): page 11's free room, page 21's
    assert len(src[11].read_bytes().rstrip(b"\0")) <= 9952 and len(src[21].read_bytes().rstrip(b"\0")) <= 13684
    lay("s1p11.bin", src.get(11), [("fl11.bin", 9952)])
    lay("s1p21.bin", src.get(21), [("fl21.bin", 13684)])
PYEOF
    i=0; B1=""; for f in "$@"; do i=$((i+1)); p=$((i-33))
        if [ $i -gt 32 ]; then case $p in 11|14|15|16|17|18|19|21|25|29) [ -f "$OUT/s1p$p.bin" ] && f="$OUT/s1p$p.bin";; esac; fi
        B1="$B1 $f"; done
    set -- $B1
fi
while [ $# -lt 62 ]; do set -- "$@" "$OUT"/empty.bin; done
set -- "$@" "$OUT"/stA2.bin "$OUT"/sband.bin
# block 2 (the cube's part, from the starfield's picture SPCUBE - 2: stars.asm's cgo): block 1 again, page 31 the cube's (poc/rainbow,
# welcome.asm's RCPAGE: the band's texts are over by then); pages 12 to 16 the balls' (poc/balls: the tune's second version's, which
# this cart does not play); pages 1 to 6 the starfield's with only what the cube's part reads, and the tunnel's rings in the
# rest (poc/dottunnel/tgen.py); 16 and 30 the tunnel's too (its part, its pictures)
if [ -f "$OUT"/tun30.bin ]; then                            # the tunnel's pages 16 and 30: its records in the room left
    $PY - "$OUT" <<'PYEOF'
import pathlib, sys
o = pathlib.Path(sys.argv[1])
def lay(name, parts):
    img = bytearray(0x4000)
    for f, at in parts:
        d = (o / f).read_bytes().rstrip(b"\0") if f.startswith("t") and f != "tb2stA2.bin" else (o / f).read_bytes()
        for i, v in enumerate(d):
            if v:
                assert img[at + i] == 0, (name, f, at + i)
                img[at + i] = v
    (o / name).write_bytes(bytes(img))
assert len((o / "balls16.bin").read_bytes()) <= 0x2300 and len((o / "tun30.bin").read_bytes()) <= 10384
lay("t2p16.bin", [("balls16.bin", 0), ("trec16.bin", 0)])
lay("t2p30.bin", [("b2stA2.bin", 0), ("tun30.bin", 0), ("trec30.bin", 0)])
if (o / "cre1.bin").exists():                               # the creature's part in page 1's free room (from 0xC000: cgen.py)
    lay("c2p1.bin", [("tb2stB0.bin", 0), ("cre1.bin", 0x1300)])   # (welcome.asm's org)
PYEOF
fi
i=0; for f in "$@"; do i=$((i+1)); p=$((i-33)); [ $i -gt 32 ] && [ $i -le 63 ] || continue
    if [ $p -ge 12 ] && [ $p -le 16 ] && [ -f "$OUT/balls$p.bin" ]; then f="$OUT/balls$p.bin"; fi
    case $p in 17|19|21|25|29) f="$OUT"/empty.bin;; esac     # (block 1's SINEDOTS, its title, the floor: read in block 1 only)
    for q in $(sed -n 2p "$OUT"/dramz.txt); do [ $q = $p ] && f="$OUT"/empty.bin; done   # (the samples for the extra RAM: block 1's)
    case $p in 1) g=tb2stB0;; 2) g=tb2stB1;; 3) g=tb2stB2;; 4) g=tb2stA0;; 5) g=tb2stA1;; 6) g=tb2sdat;; 16) g=t2p16;; 30) g=t2p30;; *) g=none;; esac
    [ -f "$OUT/$g.bin" ] && f="$OUT/$g.bin"
    case $p in 1) c=c2p1;; 3) c=ctb2stB2;; 4) c=ctb2stA0;; 5) c=ctb2stA1;; 6) c=ctb2sdat;; 7) c=c7;; 11) c=cz11;; 12|13|14|15) c=cballs$p;; *) c=none;; esac
    [ -f "$OUT/$c.bin" ] && f="$OUT/$c.bin"; [ $p = 0 ] && f="$OUT"/page0b2.bin
    if [ "$DLT" = 1 ]; then k=0; for q in $(cat "$OUT"/dlate.txt); do   # (the late banks' streams: unpacked by the creature, cpart.inc's clate)
        if [ $q = $p ]; then [ "$(basename $f)" = empty.bin ] || { echo "block 2's page $p is not empty for dlatez$k"; exit 1; }; f="$OUT/dlatez$k.bin"; fi
        k=$((k+1)); done; fi
    B2="$B2 $f"; done
set -- "$@" $B2 "$OUT"/cube31.bin
i=0; for f in "$@"; do echo "$((i/32)):$((i%32)) $(basename $f)"; i=$((i+1)); done > "$OUT"/layout.txt
if [ -n "$CARTMAP" ] || [ -f "$OUT"/opfill.txt ] || [ -f "$OUT"/bxfill.txt ]; then   # (a map: disk 2's pages where it puts them,
    i=0; for f in "$@"; do set -- "$@" "$i:$f"; i=$((i+1)); done; shift $i   # poc/cart/pmap.py; the fillers: the opening's, the balls')
    set -- $($PY poc/cart/phys.py 2 "$OUT" "$OUT"/opfill.txt "$OUT"/bxfill.txt -- "$@")
fi
$PY tools/mkcpr.py "$B"/welcome.xpr "$@"
