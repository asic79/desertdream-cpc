#!/usr/bin/env python3
"""The single cart's layout: both disks' pages in 3 blocks of 32 (docs: cache/work/layout-plan.md).

    python3 poc/cart/cart.py D1.xpr D2DIR OUTDIR [SEED] [TRIES]

D1.xpr: disk 1's own cart (tools/build_part1.sh, FINAL=1, no map); D2DIR: disk 2's own build (tools/build_welcome.sh, no map, no
placements: BUILDDIR's folder with welcome.xpr and welcome/).  Writes OUTDIR/map.json ($CARTMAP), opplace.json ($OPPLACE: the
opening's blocks), bxplace.json ($BXPLACE: the balls' lists) and layout.txt.

The cart's blocks: 0 = disk 1's block 0 + disk 2's block 1 (the boot block: disk 2's kernel at page 0, disk 1's elsewhere in the
lower ROM), 1 = disk 1's blocks 1 and 2, 2 = disk 2's blocks 0 and 2.  A page is its 256-byte pieces (zero gaps of up to 2 KB
inside counted used: tables may read zeros); two pages share a cart page where their pieces do not meet (or are the same bytes).
poc/cart/rules.py says what the code needs (FIXED, LOW, SAME, RUNS).  Then the fillers in the holes, each where its code reads it
by a record: the opening's ticks (any block: it switches with interrupts off), the balls' lists (a block with disk 2's kernel at
page 0: 0 or 2); a piece's margin after a page's bytes (they may be read past their last)."""
import json
import pathlib
import random
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / "tools"))
import rules  # noqa: E402

BLOCKS = {1: [0, 1, 1], 2: [2, 0, 2]}                   # each disk's block -> the cart's
GAP = 8                                                 # zero gaps inside a page counted used (pieces)
OPPAGES = (26, 27, 28, 29)                              # disk 2's block 0: the opening's ticks
OMPG = 30                                               # its module's page (build_welcome.sh's OMPG)
BXPAGES = {(0, n): f"bx0_{n}" for n in range(12, 17)} | {(1, n): f"bx1_{n}" for n in range(12, 17)}
BXGROUP = {0: 1, 2: 0}
SKIP = {int(g) for g in __import__("os").environ.get("CARTSKIP", "").split(",") if g}   # (cart blocks left out: a trial)                                  # the balls' lists: cart block -> disk 2's block there (b0.inc's bblk1)


def xpr_pages(f):
    from xprpages import pages
    return [p.ljust(0x4000, b"\0") for p in pages(str(f))] + [bytes(0x4000)] * 96


def mask(img, gap=GAP):
    m = sum(1 << i for i in range(64) if any(img[i * 256:i * 256 + 256]))
    used = [i for i in range(64) if m >> i & 1]
    for a, b in zip(used, used[1:]):
        if 1 < b - a <= gap:
            for i in range(a + 1, b):
                m |= 1 << i
    return m


def load(d1, d2):
    p1 = xpr_pages(d1)
    d2 = pathlib.Path(d2)
    p2 = xpr_pages(d2 / "welcome.xpr")
    o = d2 / "welcome"
    pages = {}
    for b in range(3):
        for n in range(32):
            pages[1, b, n] = p1[32 * b + n]
            img = bytearray(p2[32 * b + n])
            if b == 0 and n in OPPAGES:
                img = bytearray(0x4000)
            if b == 0 and n == OMPG:                    # (the module's page: with the ticks placed, only the module, at 0)
                mod = (o / "omod.bin").read_bytes()
                img = bytearray(mod.ljust(0x4000, b"\0"))
            if (b, n) in BXPAGES and (o / f"{BXPAGES[b, n]}.bin").exists():
                bx = (o / f"{BXPAGES[b, n]}.bin").read_bytes()
                for i, v in enumerate(bx):
                    if v and img[i] == v:
                        img[i] = 0
            if n == 0:
                img[0x3FFB] = 0                         # (the block's number: the cart's, the same in a shared page)
            pages[2, b, n] = bytes(img)
    op = [int(v) for v in (o / "opsizes.txt").read_text().split()]
    bx = [int(v) for v in (o / "bxsizes.txt").read_text().split()]
    return pages, op, bx


def units(pages):
    """the rules -> the items to place: a unit is pages that move together (SAME, RUNS), each (group, key, delta)"""
    R = {1: rules.D1, 2: rules.D2}
    group = {(d, b): BLOCKS[d][b] for d in (1, 2) for b in range(3)}
    # pages alike in one cart block: one item
    items, key = {}, {}
    for (d, b, n), img in pages.items():
        if not any(img):
            continue
        g = group[d, b]
        if g in SKIP:
            continue
        fx = R[d]["FIXED"].get((b, n))
        # (pages alike merge only where a rule puts them at one page: alike in the disks' own carts, a map can part them, as a
        # scene's page with its kernel's interrupt bytes, the kernels at two pages)
        k = items.setdefault((g, img, fx) if fx is not None else (g, img, d, b, n), {"g": g, "img": img, "mask": mask(img), "real": mask(img, 0), "who": [], "fixed": None, "low": False, "min": 0})
        k["who"].append((d, b, n))
        key[d, b, n] = (g, img, fx) if fx is not None else (g, img, d, b, n)
        f = R[d]["FIXED"].get((b, n))
        if f is not None:
            assert k["fixed"] in (None, f), (d, b, n)
            k["fixed"] = f
        if (b, n) in R[d].get("TAIL", ()):
            k["mask"] |= (1 << 64) - (1 << (k["mask"].bit_length() - 1))   # (read as zeros past its data: kept, a gap)
        for lo, hi in R[d].get("ZERO", {}).get((b, n), ()):
            k["mask"] |= (1 << ((hi + 255) >> 8)) - (1 << (lo >> 8))       # (zeros the code reads: kept)
        k["low"] |= (b, n) in R[d]["LOW"]
        k["min"] = max(k.get("min", 0), R[d].get("MIN", {}).get((b, n), 0))
    parent = {k: k for k in items}
    off = {k: 0 for k in items}

    def find(k):
        if parent[k] == k:
            return k, 0
        r, o = find(parent[k])
        return r, o + off[k]

    def join(a, b, delta):                              # b at a + delta
        ra, oa = find(a)
        rb, ob = find(b)
        if ra == rb:
            assert ob - oa == delta, (a, b)
            return
        parent[rb] = ra
        off[rb] = oa + delta - ob
    for d in (1, 2):
        for t, s in enumerate(R[d]["SAME"]):
            ks = [key[(d,) + w] for w in s if (d,) + w in key]
            for k in ks:
                items[k]["tie"] = (d, t)                # (these may share pieces where their bytes agree: one data)
            for k in ks[1:]:
                join(ks[0], k, 0)
            # one code reads them in either cart block: what one has, the others read there too (zeros where theirs has none, as
            # in the disk's own cart): their pieces are kept from anything else in every cart block of the tie
            for k in ks:
                for k2 in ks:
                    if items[k2]["g"] != items[k]["g"]:
                        items[k]["mask"] |= items[k2]["mask"]
        for r in R[d]["RUNS"]:
            ks = [(key.get((d,) + w), i) for i, w in enumerate(r)]
            k0 = next(k for k, i in ks if k)
            i0 = next(i for k, i in ks if k)
            for k, i in ks:
                if k and k != k0:
                    join(k0, k, i - i0)
    us = {}
    for k in items:
        r, o = find(k)
        us.setdefault(r, []).append((k, o))
    out = []
    for r, mem in us.items():
        lo = -min(o for _, o in mem)
        out.append([(items[k], o + lo) for k, o in mem])
    return out, items


def fits(bn, it):
    """it on the cart page bn: where their pieces meet, bytes that agree (one zero, or the same: a shared tune page whose
    copies end apart); a zero gap of either (read as zeros) only over zeros"""
    o = bn["mask"] & it["mask"]
    if not o:
        return True
    if bn["img"] is None or it.get("tie") is None or it["tie"] not in bn["ties"]:
        return False                                    # (bytes alike by chance: the map may part them)
    for i in range(64):
        if not o >> i & 1:
            continue
        a, b = bn["img"][i * 256:i * 256 + 256], it["img"][i * 256:i * 256 + 256]
        if bn["real"] >> i & it["real"] >> i & 1:
            if any(x and y and x != y for x, y in zip(a, b)):
                return False
        elif a != b:
            return False
    return True


def place(us, rnd, jitter):
    bins = {g: [{"mask": 0, "real": 0, "img": None, "ties": set()} for _ in range(32)] for g in range(3)}
    where = {}

    def doms(u):
        xs = range(32)
        for it, dl in u:
            if it["fixed"] is not None:
                xs = [x for x in xs if x + dl == it["fixed"]]
            if it["low"]:
                xs = [x for x in xs if x + dl <= 7]
            xs = [x for x in xs if x + dl >= it["min"]]
            xs = [x for x in xs if x + dl <= 31]
        return list(xs)
    order = sorted(us, key=lambda u: (min(len(doms(u)), 99), -sum(bin(it["mask"]).count("1") for it, _ in u) * (1 + jitter * rnd.random())))
    for u in order:
        best = None
        for x in doms(u):
            if not all(fits(bins[it["g"]][x + dl], it) for it, dl in u):
                continue
            # prefer a page in use (shared), the fuller the better; else the first empty
            fill = sum(bin(bins[it["g"]][x + dl]["mask"]).count("1") for it, dl in u)
            score = (fill > 0, fill, -x)
            if best is None or score > best[0]:
                best = (score, x)
        if best is None:
            return None, [it["who"] for it, _ in u]
        x = best[1]
        for it, dl in u:
            bn = bins[it["g"]][x + dl]
            if bn["img"] is None:
                bn["img"] = bytearray(it["img"])
            else:
                for i, v in enumerate(it["img"]):
                    if v:
                        bn["img"][i] = v
            bn["mask"] |= it["mask"]
            bn["real"] |= it["real"]
            if it.get("tie") is not None:
                bn["ties"].add(it["tie"])
            where[id(it)] = x + dl
    return {g: [bn["mask"] for bn in bins[g]] for g in range(3)}, where


def holes(bins):
    """free runs: (group, page, start, end) in bytes, a piece's margin after a page's used pieces"""
    out = []
    for g in range(3):
        if g in SKIP:
            continue
        for n in range(32):
            m = bins[g][n]
            i = 0
            while i < 64:
                if m >> i & 1:
                    i += 1
                    continue
                j = i
                while j < 64 and not m >> j & 1:
                    j += 1
                a = i + (1 if i > 0 else 0)                 # (after used pieces: one free piece left)
                if j > a:
                    out.append([g, n, a * 256, j * 256])
                i = j
    return out


def fillers(hs, op, bx, rnd):
    """first fit decreasing into the holes: the balls' lists in blocks 0 and 2, the opening's ticks anywhere"""
    hs = [h[:] for h in hs]
    items = [("bx", k, n, (0, 2)) for k, n in enumerate(bx)] + [("op", k, n, tuple(g for g in (0, 1, 2) if g not in SKIP)) for k, n in enumerate(op)]
    items.sort(key=lambda t: -t[2])
    got = {}
    for kind, k, n, gs in items:
        cand = [h for h in hs if h[0] in gs and h[3] - h[2] >= n]
        if not cand:
            return None, (kind, k, n)
        h = min(cand, key=lambda h: (h[3] - h[2], rnd.random()))   # best fit
        got[kind, k] = (h[0], h[1], h[2])
        h[2] += n
    return got, None


def main(argv):
    d1, d2, out = argv[1], argv[2], pathlib.Path(argv[3])
    seed = int(argv[4]) if len(argv) > 4 else 1
    tries = int(argv[5]) if len(argv) > 5 else 400
    pages, op, bx = load(d1, d2)
    us, items = units(pages)
    rnd = random.Random(seed)
    best, why = None, None
    for t in range(tries):
        bins, where = place(us, rnd, 0 if t == 0 else 0.5)
        if bins is None:
            why = where
            continue
        hs = holes(bins)
        got, miss = fillers(hs, op, bx, rnd)
        used = sum(1 for g in range(3) for n in range(32) if bins[g][n])
        free = sum(h[3] - h[2] for h in hs) - sum(op) - sum(bx)
        score = (got is not None, free)
        if best is None or score > best[0]:
            best = (score, bins, where, got, miss, used)
    if best is None:
        raise SystemExit(f"no layout: these pages find no place: {why}")
    (ok, free), bins, where, got, miss, used = best
    print(f"rigid pages: {used} cart pages in use; fillers {'placed' if ok else 'NOT placed: ' + str(miss)}; {free} bytes left in holes")
    out.mkdir(parents=True, exist_ok=True)
    m = {f"D{d}": {"blocks": BLOCKS[d], "pages": [[None] * 32 for _ in range(3)]} for d in (1, 2)}
    lay = []
    for it in items.values():
        x = where[id(it)]
        for d, b, n in it["who"]:
            m[f"D{d}"]["pages"][b][n] = x
            lay.append(f"{it['g']}:{x:02d} D{d}B{b}:{n}  {bin(it['mask']).count('1')} pieces")
    if 1 in SKIP:                                       # (a trial without cart block 1: disk 1's blocks 1, 2 as its own cart has them, in
        m["D1"]["blocks"] = [0, 1, 2]                   # blocks 1 and 2 of a cart of disk 1 alone)
        m["D1"]["pages"][1:] = [list(range(32)), list(range(32))]
    for d in (1, 2):                                    # (an empty page: the first page free in its block: nothing reads it)
        for b in range(3):
            taken = {x for x in m[f"D{d}"]["pages"][b] if x is not None}
            spare = iter(x for x in range(32) if x not in taken)
            m[f"D{d}"]["pages"][b] = [x if x is not None else next(spare) for x in m[f"D{d}"]["pages"][b]]
    (out / "map.json").write_text(json.dumps(m) + "\n")
    if ok:
        (out / "opplace.json").write_text(json.dumps([list(got["op", k]) for k in range(len(op))]) + "\n")
        (out / "bxplace.json").write_text(json.dumps([[BXGROUP[got["bx", k][0]], got["bx", k][1], got["bx", k][2]] for k in range(len(bx))]) + "\n")
    for g in range(3):
        lay.append(f"cart block {g}: {sum(1 for n in range(32) if bins[g][n])} pages, {sum(64 - bin(bins[g][n]).count('1') for n in range(32))} pieces free before the fillers")
    (out / "layout.txt").write_text("\n".join(sorted(lay)) + "\n")
    print("\n".join(lay[-3:]))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
