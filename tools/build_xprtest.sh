#!/bin/sh
# Build the XPR block-switch test cart (tools/emutests/xpr_switch_test.asm):
# three 512 KB blocks into build/xpr_switch_test.xpr.  Run it on a PicoGX
# (green = pass) and on konCePCja (tools/test_xpr.py).
set -e
TOP="$(cd "$(dirname "$0")/.." && pwd)"
cd "$TOP"
SJ=${SJASMPLUS:-tools/sjasmplus}
PY=python3
[ -x .venv/bin/python ] && PY=.venv/bin/python
mkdir -p build
set --
for b in 0 1 2; do
    "$SJ" --nologo -DBLOCK=$b --raw="build/xpr_k$b.bin" tools/emutests/xpr_switch_test.asm
    $PY -c "import sys; open(sys.argv[1],'wb').write(bytes([int(sys.argv[2])])*16384)" "build/xpr_id$b.bin" $b
    set -- "$@" "$((b*32)):build/xpr_k$b.bin" "$((b*32+1)):build/xpr_id$b.bin" "$((b*32+31)):build/xpr_id$b.bin"
done
$PY tools/mkcpr.py build/xpr_switch_test.xpr "$@"
