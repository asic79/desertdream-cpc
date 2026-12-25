#!/usr/bin/env python3
"""ARCHIVED (2026-12-16): the wipe stored as code, 50 pictures a second - set aside, as it needs ~205 KB of cart (README.md).

The wipe's pictures as Z80 code (wipe.py's model).  Picture k goes into screen k & 1 (stars.asm's A and B: mode 1, 44 words),
over picture k - 2 there: only the bytes that differ, written by PUSH from the top of each stretch of addresses, the interrupts
off for at most WIN us at a time (the tune's interrupt waits that long at most).

The pens: 1 the band; the background 2 in strip 0 (the window's bottom 64 lines), 3 in strip 1, 0 above.  A strip turns band
colour on its 24th picture by its pen: strips 0 and 1 are not drawn again from then; strip 2 (pen 0, as the top) is filled then.
The screens start with each strip's background drawn.

On entry: BC = 0x0000, DE = 0xF0F0 (band), IX = 0x0F0F (pen 2), IY = 0xFFFF (pen 3); SP = WSP - 2 (called from WSP); the
interrupts on.  The code leaves them on, SP as it was, and returns.

Measured here: the slowest picture 11.7 ms (picture 16), 205,619 bytes of code in all (13 pages of 16 KB).

    stored_gen.py OUT       OUT/wipe0.bin ... (the cart's pages), OUT/wdir.inc (each picture's page and address), OUT/wtimes.txt
"""
import importlib.util
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import wipe  # noqa: E402

_spec = importlib.util.spec_from_file_location("stars_gen", HERE.parents[1] / "stars/gen.py")
stars = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(stars)

NPIC = 100
SWEEP = (23, 48, 73)                    # strip j turns band colour with picture SWEEP[j]
PAGES = (1, 2, 3, 4, 5, 6, 30, 31)      # block 2's pages but the tune's (7 to 29 in every block): too few (13 needed)
WSP = 0xB000                            # the kernel's STACK: the caller calls each picture from there
WIN = 160                               # us with the interrupts off at most (2.5 lines)
BUDGET = 15500                          # us a picture at most: a frame (19968) less the tune (3500 at most) and the handlers
BAND, PEN0, PEN2, PEN3 = 0xF0, 0x00, 0x0F, 0xFF
REGS = {PEN0: (0xC5, 4), BAND: (0xD5, 4), PEN2: (0xDD, 0xE5, 5), PEN3: (0xFD, 0xE5, 5)}   # push bc / de / ix / iy: code, us


def strip(s):
    """the strip of window line s (0 the window's top): 0 the bottom 64, 1, 2; 3 the top 64 (never swept)"""
    return (wipe.H - 1 - (wipe.TOP + s)) // 64


def lines(k):
    """picture k: each window line's 88 bytes, None where nothing need be written (a strip swept by its pen)"""
    t, a, y, m, _ = wipe.timeline()[k]
    p = wipe.picture(a, y, m)
    out = []
    for s in range(256):
        j = strip(s)
        if j < 2 and k >= SWEEP[j]:
            out.append(None)
            continue
        if j == 2 and k >= SWEEP[2]:
            out.append(bytes([BAND]) * 88)
            continue
        r = wipe.TOP + s
        row = []
        for i in range(88):
            v = 0
            for q in range(4):
                x = 4 * i + q
                band = p[r * 44 + x // 8] >> (7 - x % 8) & 1
                pen = 1 if band else (2, 3, 0, 0)[j]
                v |= (pen & 1) << (7 - q) | (pen >> 1) << (3 - q)
            row.append(v)
        out.append(bytes(row))
    return out


def screenmap(screen):
    """address -> (line, byte) of a screen"""
    return {stars.addr(s, b, screen)[0]: (s, b) for s in range(256) for b in range(88)}


class Code:
    def __init__(self):
        self.c, self.us, self.off = bytearray(), 0, None   # off: us since the interrupts went off (None: on)
        self.hl = None

    def emit(self, bs, us):
        self.c += bytes(bs)
        self.us += us
        if self.off is not None:
            self.off += us

    def di(self):
        if self.off is None:
            self.emit([0xF3], 1)
            self.off = 0

    def ei(self):
        if self.off is not None:
            self.emit([0x31, (WSP - 2) & 255, (WSP - 2) >> 8, 0xFB], 4)    # ld sp,WSP-2 / ei
            self.off = None

    def pair(self, lo, hi):
        if lo == hi and lo in REGS:
            *op, us = REGS[lo]
            self.emit(op, us)
            return
        v = hi << 8 | lo
        if self.hl is None:
            self.emit([0x21, lo, hi], 3)
        elif self.hl >> 8 == hi:
            if self.hl & 255 != lo:
                self.emit([0x2E, lo], 2)
        elif self.hl & 255 == lo:
            self.emit([0x26, hi], 2)
        else:
            self.emit([0x21, lo, hi], 3)
        self.hl = v
        self.emit([0xE5], 4)                                # push hl


def code(old, new, amap):
    """the code that turns screen content old (address -> byte) into new (address -> byte, only the bytes that change)"""
    adr = sorted(new)
    stretches, i = [], 0
    while i < len(adr):                                     # contiguous addresses
        j = i
        while j + 1 < len(adr) and adr[j + 1] == adr[j] + 1:
            j += 1
        stretches.append([adr[i], adr[j] + 1])
        i = j + 1
    val = lambda a: new.get(a, old.get(a))                  # noqa: E731
    out = []
    for a, e in stretches:                                  # even lengths: one more byte, written as it is
        if (e - a) & 1:
            if e in amap:
                e += 1
            elif a - 1 in amap:
                a -= 1
            else:
                raise SystemExit(f"a stretch at {a:04X} cannot be made even")
        out.append([a, e])
    out.sort()
    merged = []                                             # (a stretch made longer may now touch the next)
    for a, e in out:
        if merged and a <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], e)
            if (merged[-1][1] - merged[-1][0]) & 1:
                raise SystemExit("odd after merging")
        else:
            merged.append([a, e])
    c = Code()
    for a, e in reversed(merged):
        n = (e - a) // 2
        cost = 3 + 4 * n
        if c.off is not None and c.off + cost > WIN:
            c.ei()
        c.di()
        c.emit([0x31, e & 255, (e >> 8) & 255], 3)          # ld sp,e (0x10000: 0, as PUSH wraps)
        for p in range(e - 2, a - 2, -2):
            if c.off > WIN - 6:                             # a long stretch: the interrupts on between two pairs
                c.ei()
                c.di()
                c.emit([0x31, (p + 2) & 255, ((p + 2) >> 8) & 255], 3)
            c.pair(val(p), val(p + 1))
    c.ei()
    c.emit([0xC9], 3)                                       # ret
    return c


def main():
    out = pathlib.Path(sys.argv[1])
    pics = [lines(k) for k in range(NPIC)]
    maps = [screenmap(0), screenmap(1)]
    addr = [{(s, b): a for a, (s, b) in m.items()} for m in maps]
    screen = [{a: (PEN2, PEN3, PEN0, PEN0)[strip(sb[0])] for a, sb in m.items()} for m in maps]   # the backgrounds drawn
    blobs, times = [], []
    for k in range(NPIC):
        sc = k & 1
        new = {}
        for s, row in enumerate(pics[k]):
            if row is None:
                continue
            for b, v in enumerate(row):
                a = addr[sc][(s, b)]
                if screen[sc][a] != v:
                    new[a] = v
        c = code(screen[sc], new, maps[sc])
        screen[sc].update(new)
        blobs.append(c.c)
        times.append(c.us)
    pages, where = {p: bytearray() for p in PAGES}, []
    for k, c in enumerate(blobs):
        p = next((p for p in PAGES if len(pages[p]) + len(c) <= 0x4000), None)
        if p is None:
            raise SystemExit(f"the wipe needs more than {len(PAGES)} pages ({sum(map(len, blobs))} bytes of code)")
        where.append((p, 0xC000 + len(pages[p])))
        pages[p] += c
    for i, p in enumerate(PAGES):
        (out / f"wipe{i}.bin").write_bytes(bytes(pages[p]).ljust(0x4000, b"\0"))
    (out / "wdir.inc").write_text("; generated by stored_gen.py: each picture's cart page (0x80 + page) and address\nwdir:\n" +
                                  "".join(f"        defb 0x{0x80 + p:02X}\n        defw 0x{a:04X}\n" for p, a in where))
    worst = max(range(NPIC), key=lambda k: times[k])
    print(f"  the wipe: {NPIC} pictures, {sum(map(len, blobs))} bytes of code; the slowest {times[worst]} us (picture {worst})")
    (out / "wtimes.txt").write_text("".join(f"{k} {t}\n" for k, t in enumerate(times)))
    if times[worst] > BUDGET:
        raise SystemExit(f"picture {worst} takes {times[worst]} us, more than {BUDGET}")


if __name__ == "__main__":
    main()
