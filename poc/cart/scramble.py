#!/usr/bin/env python3
"""A test map: disk 2's pages shuffled in each block (blocks as they are), by rules.py's rules; disk 1 as it is.  A cart built with
it (CARTMAP=the map tools/build_welcome.sh) must play as the plain one: a page number the code takes from anywhere but the map
shows as a wrong page.

    python3 poc/cart/scramble.py SEED OUT.json"""
import json
import random
import sys

import rules


def scramble(R, seed):
    rnd = random.Random(seed)
    pages = [[None] * 32 for _ in range(3)]
    free = [set(range(32)) for _ in range(3)]

    def put(b, n, p):
        assert pages[b][n] is None and p in free[b], (b, n, p)
        pages[b][n] = p
        free[b].discard(p)

    for (b, n), p in R["FIXED"].items():
        put(b, n, p)
    same = {}
    for grp in R["SAME"]:
        for x in grp:
            same[x] = grp
    low = set(R["LOW"])
    for grp in R["SAME"]:                                   # a group: low if any of it is; a page free in all its blocks
        lo = any(x in low for x in grp)
        ok = sorted(set.intersection(*(free[b] for b, _ in grp)) & (set(range(8)) if lo else set(range(32))))
        p = rnd.choice(ok)
        for b, n in grp:
            put(b, n, p)
    for run in R["RUNS"]:
        b = run[0][0]
        lo = any(x in low for x in run)
        starts = [s for s in range(32 - len(run) + 1) if all(s + i in free[b] for i in range(len(run)))
                  and (not lo or s + len(run) <= 8)]
        s = rnd.choice(starts)
        for i, (b2, n) in enumerate(run):
            put(b2, n, s + i)
    for b, n in sorted(low):
        if pages[b][n] is None:
            put(b, n, rnd.choice(sorted(free[b] & set(range(8)))))
    for b in range(3):
        rest = [n for n in range(32) if pages[b][n] is None]
        ps = sorted(free[b])
        rnd.shuffle(ps)
        for n, p in zip(rest, ps):
            put(b, n, p)
    return pages


if __name__ == "__main__":
    m = {"D1": {"blocks": [0, 1, 2], "pages": [list(range(32))] * 3},
         "D2": {"blocks": [0, 1, 2], "pages": scramble(rules.D2, int(sys.argv[1]))}}
    open(sys.argv[2], "w").write(json.dumps(m) + "\n")
