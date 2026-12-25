#!/usr/bin/env python3
"""Disk 2's block 0: where the free room starts in the tune's pages that other parts fill, from the tune's page files (pack.py:
their ends; the samples packed, they move).  LPAGE: the logo's and the credits' code (lpart.inc, crpart.inc: welcome.asm's lg17c.bin,
at LPOFF), the first empty page from 25 (else 17); the logo's copies (lgen.py) and the credits' data (crgen.py) in the others' free
room.  Page 31 is the strip's (13344 on).

    python3 poc/disk2/rooms.py OUT     -> OUT/rooms.inc (LPOFF)"""
import pathlib
import sys

STRIP31 = 13344
TUNE = range(11, 30)                    # the tune's pages with room (7 to 10: its stream)


def end(out, pg):
    f = pathlib.Path(out) / f"page{pg}.bin"
    return len(f.read_bytes()) if f.exists() else 0


def lpage(out):
    return next((pg for pg in range(25, 30) if not end(out, pg)), 17)


def strip(out):
    """single cart: the welcome strip (wstrip0.bin) at the top of the tune's page with the least room that holds it: (page, offset)"""
    n = len((pathlib.Path(out) / "wstrip0.bin").read_bytes())
    lp = lpage(out)
    ok = [(0x4000 - end(out, pg) - 8 - n, pg) for pg in TUNE if pg != lp and not 12 <= pg <= 16 and 0x4000 - end(out, pg) - 8 >= n]
    assert ok, n
    pg = min(ok)[1]
    return pg, 0x4000 - n & ~7


def top(out):
    """{page: where its free room ends}: the strip's page, before the strip"""
    pg, at = strip(out)
    return {pg: at}


def free0(out):
    """{page: its free room's start}: the tune's pages but LPAGE and the balls' lists' (12 to 16: bgen.py's bx0_*), and 31"""
    lp = lpage(out)
    r = {pg: end(out, pg) for pg in TUNE if pg != lp and not 12 <= pg <= 16}
    r[STRIP31 and 31] = STRIP31
    return r


if __name__ == "__main__" and sys.argv[2:] == ["strip"]:
    print(*strip(sys.argv[1]))
elif __name__ == "__main__":
    o = pathlib.Path(sys.argv[1])
    (o / "rooms.inc").write_text(f"; made by poc/disk2/rooms.py\nLPOFF   equ {end(o, lpage(o))}                    ; LPAGE's free room: the logo's part\n")
