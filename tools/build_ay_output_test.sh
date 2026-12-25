#!/bin/sh
# Build build/ay_output_test.cpr: its 4-bit sample, then tools/build_emutest.sh.
set -e
TOP="$(cd "$(dirname "$0")/.." && pwd)"
cd "$TOP"
mkdir -p build
python3 - <<'P'
import math
D = [0, .01, .0145, .0211, .0307, .0455, .0645, .1074, .1266, .205, .2922, .3728, .4925, .6353, .8056, 1]
w = [.5 + .25 * math.sin(i * math.tau * 28 / 512) + .2 * math.sin(i * math.tau * 35 / 512) for i in range(512)]
open("build/ay_output_test.sin", "wb").write(bytes(min(range(16), key=lambda v: abs(D[v] - x)) for x in w))
P
exec tools/build_emutest.sh ay_output_test
