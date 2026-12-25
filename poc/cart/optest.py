#!/usr/bin/env python3
"""A test placement for the opening's blocks (gen.py's $OPPLACE) in disk 2's own cart: the ticks in turn in blocks 1, 2, 0 (the
data off its home block: each tick its block switched), first fit in pages empty there (the identity map).

    python3 poc/cart/optest.py OUT/opsizes.txt OUT.json"""
import json
import sys

FREE = {0: [27, 28, 29], 1: [22, 23, 24, 26], 2: [20, 21, 22, 23, 24]}
sizes = [int(v) for v in open(sys.argv[1]).read().split()]
used = {(b, p): 0 for b in FREE for p in FREE[b]}
out = []
for k, n in enumerate(sizes):
    for b in ((1, 2, 0)[k % 3], 1, 2, 0):
        pg = next((p for p in FREE[b] if used[b, p] + n <= 0x4000), None)
        if pg is not None:
            out.append([b, pg, used[b, pg]])
            used[b, pg] += n
            break
    else:
        raise SystemExit(f"no room for block {k} ({n} bytes)")
open(sys.argv[2], "w").write(json.dumps(out) + "\n")
print(len(out), "blocks:", {b: sum(1 for o in out if o[0] == b) for b in FREE})
