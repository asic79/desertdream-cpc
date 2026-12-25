#!/bin/sh
# The single cart: the whole demo in one 1.5 MB cart (96 pages, 3 PicoGX blocks).  Disk 1 (FINAL) and disk 2 are built as they
# are alone, poc/cart/cart.py lays their pages out over the cart (map.json, opplace.json, bxplace.json in $CARTDIR), both are built
# again on that layout, and poc/cart/combine.py lays them into $OUT/cart.xpr.  Also $OUT/cart_d2first.xpr: the same with disk 2
# first (D1HOP=0), for disk 2's tests; $OUT/test1, $OUT/test2: CPCDEV_BUILD folders for disk 1's and disk 2's tests.
#
#   tools/build_cart.sh                 (BUILDDIR=build: build/cart; SEED, TRIES: cart.py's)
#   RELEASE=1 tools/build_cart.sh       also copies the cart to release/desert-dream.xpr, with its md5
set -e
cd "$(dirname "$0")/.."
PY=python3
[ -x .venv/bin/python ] && PY=.venv/bin/python
B=${BUILDDIR:-build}
OUT=$B/cart
CARTDIR=$OUT/layout
rm -rf "$OUT"
mkdir -p "$CARTDIR"
# 1. each disk alone, the layout's input
FINAL=1 BUILDDIR=$OUT/d1 sh tools/build_part1.sh
BUILDDIR=$OUT/d2 sh tools/build_welcome.sh
$PY poc/cart/cart.py "$OUT/d1/part1.xpr" "$OUT/d2" "$CARTDIR" "${SEED:-1}" "${TRIES:-60}"
L=$(cd "$CARTDIR" && pwd)
# 2. both on the layout; disk 2 also as the cart's first (tests)
CARTMAP=$L/map.json FINAL=1 BUILDDIR=$OUT/c1 sh tools/build_part1.sh
CARTMAP=$L/map.json OPPLACE=$L/opplace.json BXPLACE=$L/bxplace.json BUILDDIR=$OUT/c2 sh tools/build_welcome.sh
D1HOP=0 CARTMAP=$L/map.json OPPLACE=$L/opplace.json BXPLACE=$L/bxplace.json BUILDDIR=$OUT/c2t sh tools/build_welcome.sh
# 3. the cart
$PY poc/cart/combine.py "$OUT/c1/part1.xpr" "$OUT/c2/welcome.xpr" "$OUT/cart.xpr"
$PY poc/cart/combine.py "$OUT/c1/part1.xpr" "$OUT/c2t/welcome.xpr" "$OUT/cart_d2first.xpr"
mkdir -p "$OUT/test1" "$OUT/test2"
ln -s ../c1/part1 "$OUT/test1/part1"
ln -s ../c1/intro "$OUT/test1/intro"
cp "$OUT/cart.xpr" "$OUT/test1/part1.xpr"
ln -s ../c2t/welcome "$OUT/test2/welcome"
cp "$OUT/cart_d2first.xpr" "$OUT/test2/welcome.xpr"
echo "$OUT/cart.xpr: the whole demo"
if [ -n "$RELEASE" ]; then
  mkdir -p release
  cp "$OUT/cart.xpr" release/desert-dream.xpr
  (cd release && md5sum desert-dream.xpr > desert-dream.md5)
  echo "release/desert-dream.xpr: $(cut -d' ' -f1 release/desert-dream.md5)"
fi
