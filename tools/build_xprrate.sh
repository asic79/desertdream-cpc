#!/bin/sh
# Build the XPR block-switch rate test cart (tools/emutests/xpr_rate_test.asm): three 512 KB blocks into build/xpr_rate_test.xpr.
# Each block: page 0 the kernel (its IDBYTE the block), page 7 all 0xA0 + the block.  tools/test_xprrate.py runs it on konCePCja.
set -e
TOP="$(cd "$(dirname "$0")/.." && pwd)"
cd "$TOP"
SJ=${SJASMPLUS:-tools/sjasmplus}
PY=python3
[ -x .venv/bin/python ] && PY=.venv/bin/python
mkdir -p build/xprrate
set --
for b in 0 1 2; do
    "$SJ" --nologo -DBLOCK=$b --raw="build/xprrate/k$b.bin" tools/emutests/xpr_rate_test.asm
    $PY -c "import sys; open(sys.argv[1],'wb').write(bytes([0xA0 + int(sys.argv[2])])*16384)" "build/xprrate/p7_$b.bin" $b
    set -- "$@" "$((b*32)):build/xprrate/k$b.bin" "$((b*32+7)):build/xprrate/p7_$b.bin"
done
$PY tools/mkcpr.py build/xpr_rate_test.xpr "$@" 95:/dev/null
