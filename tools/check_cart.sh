#!/bin/sh
# Every test on the single cart built by tools/build_cart.sh (CART=build/cart by default): disk 2's tests on cart_d2first
# (test2), disk 1's on the cart (test1), disk 1 screen for screen against its own FINAL build (samecart), the hand-over.
# One line per test in $LOG (build/check_cart.out), each test's output in build/check_cart_<name>.txt; "done" at the end.
#   tools/check_cart.sh            (after RELEASE=1 tools/build_cart.sh or tools/build_cart.sh)
cd "$(dirname "$0")/.."
ROOT=$PWD
PY=python3
[ -x .venv/bin/python ] && PY=.venv/bin/python
C=$ROOT/${CART:-build/cart}
O=$ROOT/build
LOG=$O/check_cart.out
mkdir -p "$O"
t() { n=$1; lim=$2; shift 2; s=$(date +%s); timeout $lim "$@" > "$O/check_cart_$n.txt" 2>&1; rc=$?; echo "$n: exit $rc $(grep -E '^\[' "$O/check_cart_$n.txt" | tail -1) ($(($(date +%s)-s)) s)" >> "$LOG"; }
: > "$LOG"
export KCWATCH=0xA300
export CPCDEV_BUILD=$C/test2
for n in opening welcome bars stars rbwel balls dottunnel creature sinedots stitle floor logo d2music; do t $n 1500 $PY -u tools/test_$n.py; done
t credits 1500 python3 -u tools/test_credits.py
unset KCWATCH
export SINGLECART=1
export CPCDEV_BUILD=$C/test1
for n in intro part1 ship flight ending picture medal; do t d1_$n 1500 $PY -u tools/test_$n.py; done
FRAMES=30000 A=$C/d1/part1.xpr B=$C/cart.xpr SYM=$C/d1/part1/intro.sym t samecart 9000 $PY -u tools/test_samecart.py
CART=$C/cart.xpr TWIN=$C/cart_d2first.xpr SYM1=$C/c1/part1/intro.sym SYM2=$C/c2/welcome/welcome.sym t handover 4000 $PY -u tools/test_handover.py
echo done >> "$LOG"
