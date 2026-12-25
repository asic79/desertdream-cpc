#!/bin/sh
# How many dots at 50 and at 25 pictures a second? -> build/dots.xpr (poc/dotbench): the benchmark in the cube's place of part 2,
# with its tune.  Needs build/part1.xpr (tools/build_part1.sh).
set -e
cd "$(dirname "$0")/.."
SJ=${SJASMPLUS:-tools/sjasmplus}
OUT=build/dots
rm -rf "$OUT" build/dots.xpr; mkdir -p "$OUT"
python3 poc/dotbench/dots.py data "$OUT"
for n in tick tune pad pad_new rm_set dark garom rompage uppage irqv VARS; do grep -E "^$n: " build/part1/picture.sym; done > "$OUT"/syms.inc
grep -E "^CUC(PG|AT) " build/part1/cube.inc >> "$OUT"/syms.inc
"$SJ" --nologo -Isrc -I"$OUT" --raw="$OUT"/dots.raw --sym="$OUT"/dots.sym --lst="$OUT"/dots.lst poc/dotbench/dots.asm
python3 poc/dotbench/dots.py cart "$OUT" "$OUT"/dots.raw build/dots.xpr
