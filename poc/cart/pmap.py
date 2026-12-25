#!/usr/bin/env python3
"""The single cart's page map: every logical page (a disk's block and page, as each disk's build lays it out) -> the cart's
block and page.  The map is a JSON file named by $CARTMAP; without one every page is where its disk's own cart has it (identity:
the disks' own carts, byte for byte as before the map).

    {"D1": {"blocks": [b0, b1, b2], "pages": [[32 pages], [32], [32]]}, "D2": {...}}     (a page null: not in the cart)

Python (the generators):  import pmap; pmap.pg(2, b, n) -> the cart page of disk 2's block b page n; pmap.blk(2, b) its block
Shell:  python3 poc/cart/pmap.py pg DISK BLOCK PAGE -> the cart page
Assembler:  python3 poc/cart/pmap.py inc DISK OUT  -> OUT/pmap.inc:  PBLKb (block b's cart block), PGb_n (its page n), for that disk"""
import json
import os
import pathlib
import sys


def _load():
    f = os.environ.get("CARTMAP")
    if not f:
        return None
    return json.loads(pathlib.Path(f).read_text())


_MAP = _load()


def blk(disk, b):
    """disk's block b -> the cart's block (0 to 2)"""
    m = _MAP and _MAP.get(f"D{disk}")                    # (a disk the map leaves out: where its own cart has it)
    return m["blocks"][b] if m else b


def pg(disk, b, n):
    """disk's block b, page n -> the cart page (0 to 31) in blk(disk, b)"""
    m = _MAP and _MAP.get(f"D{disk}")
    if not m:
        return n
    p = m["pages"][b][n]
    assert p is not None, (disk, b, n)
    return p


def tpg(n):
    """disk 1's tune (sid2ay subtune 1) page n -> the cart page: one for every block that keeps it (poc/cart/rules.py's SAME,
    RUNS: its records and samples in a row), the final cart's keeps (tools/tunepages.txt); a page none keeps: block 0's"""
    t = pathlib.Path(__file__).resolve().parents[2] / "tools" / "tunepages.txt"
    for ln in t.read_text().split("\n"):
        w = ln.split()
        if w[:1] == ["final"] and str(n) in w[2:]:
            return pg(1, int(w[1]), n)
    return pg(1, 0, n)


def inc(disk, out, home=None):
    """OUT/pmap.inc; home (disk 1: the block an assembly is for): also PGH_n, its pages, KPAGE its page 0 (plus.inc's RMR2), PBLKH"""
    lines = [f"; made by poc/cart/pmap.py: disk {disk}'s pages in the cart ({os.environ.get('CARTMAP') or 'its own cart'})",
             "        define PMAPINC"]                # (sjasmplus's ifdef sees defines, not labels: kernel.inc's, plus.inc's)
    for b in range(3):
        lines.append(f"PBLK{b}   equ {blk(disk, b)}")
    for b in range(3):
        for n in range(32):
            p = pg(disk, b, n) if (_MAP or {}).get(f"D{disk}") is None or _MAP[f"D{disk}"]["pages"][b][n] is not None else None
            if p is not None:
                lines.append(f"PG{b}_{n} equ {p}")
    if disk == 2 and _MAP and _MAP.get("D1") and os.environ.get("D1HOP", "1") == "1":   # (the single cart: disk 2's page 0
                                                        # starts disk 1's kernel at a power-on; D1HOP=0: disk 2 first, its tests)
        lines += [f"D1BLK   equ {blk(1, 0)}", f"D1KPG   equ {pg(1, 0, 0)}", "        define D1HOP"]
    if disk == 1:                                       # (disk 1's end: on to disk 2's block 0, its kernel at its page 0)
        lines.append(f"D2BLK   equ {blk(2, 0)}")
    if home is not None:
        lines.append(f"PBLKH   equ {blk(disk, home)}")
        lines.append(f"KPAGE   equ {pg(disk, home, 0)}")
        lines.append("        define KPAGEDEF")
        for n in range(32):
            p = pg(disk, home, n) if (_MAP or {}).get(f"D{disk}") is None or _MAP[f"D{disk}"]["pages"][home][n] is not None else None
            if p is not None:
                lines.append(f"PGH_{n} equ {p}")
    pathlib.Path(out).mkdir(parents=True, exist_ok=True)
    (pathlib.Path(out) / "pmap.inc").write_text("\n".join(lines) + "\n")


if __name__ == "__main__" and sys.argv[1:2] == ["inc"]:
    inc(int(sys.argv[2]), sys.argv[3], int(sys.argv[4]) if sys.argv[4:] else None)   # inc DISK OUT [HOME]
elif __name__ == "__main__" and sys.argv[1:2] == ["pg"]:            # pg DISK BLOCK PAGE -> the cart page (the builds' shell)
    print(pg(*map(int, sys.argv[2:5])))
elif __name__ == "__main__" and sys.argv[1:2] == ["tpg"]:           # tpg PAGE -> disk 1's tune page, the cart's
    print(tpg(int(sys.argv[2])))
elif __name__ == "__main__" and sys.argv[1:2] == ["blk"]:           # blk DISK BLOCK -> the cart block
    print(blk(*map(int, sys.argv[2:4])))
