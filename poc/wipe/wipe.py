#!/usr/bin/env python3
"""Disk 2: the light blue band that wipes over the bars' purple (subtune 3, tick 2235 to about 2365), read from the original's code.

The bars' program (disk 2 at 0x400, loaded at 0x45000) goes on after the bars (0x450CE): the purple window (0x306, 352 x 256 from
line 0x29), and when the tune's clock (0x1436) reaches 0x270, a band of 0x66E, 352 x 64 pixels, hinged at a corner of a 64-line
strip, swings down over it like a closing door, 25 pictures at 50 a second (the angle 0x1F8 down by 0x15 to 0).  The strip then
keeps the band's colour (the copper), and the next strip up is swept from the other side; four strips.  Then the band lies flat
25 frames more, the window turns white (0xFFF) and fades by 0x111 a frame to black, and the stars' program follows (0x45C92).

Each picture: the band's four corners turned (the 68000's MULS / SWAP exactly), clipped to x 0..351 and y 0..268 (its DIVS
exactly), its edges drawn by the blitter in line mode, one dot a row, XORed in (the error term starts at minor - major, not
the usual 2 minor - major), an edge cut at the right border closed by a line down the last column, then the blitter's exclusive
fill (bottom right first: the right edge's dot kept, the left's not).  The buffer is 352 x 269 from line 0x1C; the window is its
rows 13 to 268.

    wipe.py              the frames' spans, checked; wipe.py STATE.bin: a chip RAM dump against the model
"""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
SINE = HERE.parent / "bars/sine.bin"                   # the bars' sine table, 1024 words (the same at 0x44600)
W, H, ROW = 352, 269, 44                               # the buffer: 22 words a row
TOP = 13                                               # the window's first row in the buffer (line 0x29)
CORNERS = ((0, 0), (0, -128), (704, -128), (704, 0))   # 0x45BF2
BAND, PAPER = 0x66E, 0x306
Y0, DY, A0, DA = 0x10D, 0x40, 0x1F8, 0x15              # the first strip's bottom; the angle and its step
START = 2235                                            # the tune's tick of the first picture (the recording: 2235)


def s16(v):
    v &= 0xFFFF
    return v - 0x10000 if v & 0x8000 else v


def s32(v):
    v &= 0xFFFFFFFF
    return v - 0x100000000 if v & 0x80000000 else v


def muls(a, b):                                        # MULS.W: the low words, signed, a 32-bit product
    return s16(a) * s16(b)


def divs(n, d):                                        # DIVS.W: 32 / 16, the quotient towards 0 in the low word (no overflow here)
    n, d = s32(n), s16(d)
    q = abs(n) // abs(d)
    q = q if (n < 0) == (d < 0) else -q
    assert -32768 <= q <= 32767, (n, d)
    return q


def sine():
    b = SINE.read_bytes()
    return [s16(b[2 * i] << 8 | b[2 * i + 1]) for i in range(1024)]


SIN = sine()


def corners(angle, y0, mirror):
    """0x4598E: the four corners and the first again"""
    k = (angle & 0x7FE) >> 1
    sn, cs = SIN[k], SIN[(k + 256) & 1023]
    out = []
    for x, y in CORNERS:
        d0, d1, d2, d3 = muls(x, cs), muls(y, cs), muls(x, sn), muls(y, sn)
        d1 = s32(d1 - d2)
        d0 = s32(d0 + d3)
        px, py = s16(d0 >> 16), s16(s16(d1 >> 16) + y0)
        if mirror:
            px = s16(0x160 - px)
        out.append((px, py))
    return out + out[:1]


class Blitter:
    def __init__(self):
        self.m = bytearray(ROW * H)

    def word(self, a):
        return self.m[a] << 8 | self.m[a + 1]

    def put(self, a, v):
        self.m[a], self.m[a + 1] = v >> 8, v & 255

    def line(self, at, ash, con1, aptl, amod, bmod, n):
        """line mode as UAE has it: D = A xor C (0x5A), one dot a row (SING)"""
        cpt, shift, sign, apt, onedot = at & ~1, ash, bool(con1 & 0x40), aptl, False
        for _ in range(n):
            if not (onedot and con1 & 2):
                self.put(cpt, self.word(cpt) ^ (0x8000 >> shift))
            onedot = True
            apt = s16(apt + (bmod if sign else amod))
            def incy(d):
                nonlocal cpt, onedot
                cpt += d * ROW
                onedot = False
            def incx(d):
                nonlocal cpt, shift
                shift += d
                if shift == 16:
                    shift, cpt = 0, cpt + 2
                elif shift == -1:
                    shift, cpt = 15, cpt - 2
            if not sign:
                if con1 & 0x10:
                    incy(-1 if con1 & 8 else 1)
                else:
                    incx(-1 if con1 & 8 else 1)
            if con1 & 0x10:
                incx(-1 if con1 & 4 else 1)
            else:
                incy(-1 if con1 & 4 else 1)
            sign = apt < 0

    def fill(self):
        """exclusive fill, descending: each row from its right, the carry from 0"""
        for r in range(H):
            fc = 0
            for a in range(ROW * r + ROW - 2, ROW * r - 2, -2):
                d, out = self.word(a), 0
                for b in range(16):
                    bit = d >> b & 1
                    o = bit ^ fc
                    out |= o << b
                    if bit:
                        fc ^= 1
                self.put(a, out)


def picture(angle, y0, mirror):
    """0x45958's buffer: 269 rows of 352 bits (bytes, the Amiga's order)"""
    bl, pts, right = Blitter(), corners(angle, y0, mirror), []
    for e in range(4):
        x0, y0_, x1, y1 = *pts[e], *pts[e + 1]
        if y1 - y0_ < 0:
            x0, y0_, x1, y1 = x1, y1, x0, y0_
        d0, d1, d2, d3 = x0, y0_, x1, y1
        if d0 < 0:                                     # 0x45A10: the left border
            if d2 < 0:
                continue
            d1 = s16(d1 - d3)
            d1 = muls(d1, d2)
            d0 = s16(d0 - d2)
            if d0:
                d1 = divs(d1, d0)
            d1 = s16(-d1 + d3)
            d0 = 0
        if d2 < 0:
            d3 = s16(d3 - d1)
            d3 = muls(d3, d0)
            d2 = s16(d2 - d0)
            if d2:
                d3 = divs(d3, d2)
            d3 = s16(-d3 + d1)
            d2 = 0
        d5 = 0x15F                                     # 0x45A3E: the right border
        if d0 >= d5:
            if d0 > d5:
                if d2 >= d5:
                    continue
                d4 = d5 - d2
                d1 = s16(d1 - d3)
                d1 = muls(d1, d4)
                d0 = s16(d0 - d2)
                if d0:
                    d1 = divs(d1, d0)
                d0 = d5
                d1 = s16(d1 + d3)
            right.append(min(max(d1, 0), 0x10C))
        if d2 >= d5:
            if d2 > d5:
                d4 = d5 - d0
                d3 = s16(d3 - d1)
                d3 = muls(d3, d4)
                d2 = s16(d2 - d0)
                if d2:
                    d3 = divs(d3, d2)
                d2 = d5
                d3 = s16(d3 + d1)
            right.append(min(max(d3, 0), 0x10C))
        if d1 < 0:                                     # 0x45AA4: the top
            if d3 < 0:
                continue
            d0 = s16(d0 - d2)
            d0 = muls(d0, d3)
            d1 = s16(d1 - d3)
            if d1:
                d0 = divs(d0, d1)
            d0 = s16(-d0 + d2)
            d1 = 0
        if d3 > 0x10C:                                 # the bottom
            d4 = 0x10C - d1
            d2 = s16(d2 - d0)
            d2 = muls(d2, d4)
            d3 = s16(d3 - d1)
            if d3:
                d2 = divs(d2, d3)
            d2 = s16(d2 + d0)
            d3 = 0x10C
        d3 = d3 - d1 - 1
        if d3 < 0:
            continue
        at = d1 * ROW + (d0 >> 3)
        dx = d2 - d0
        code = 5 if dx < 0 else 4
        dx = abs(dx)
        major, minor = dx, d3
        if not d3 - dx < 0:                            # 0x45B02: y the major axis
            major, minor = d3, dx
            code = (code - 4) * 2
        d4 = minor - major
        if d4 < 0:
            code += 0x10
        bl.line(at, d0 & 15, 3 | code << 2, d4, 4 * d4, 4 * minor, major + 1)
    right = right                                      # 0x45B5E: the last column, between the edges' crossings
    k = 0
    while k + 1 < len(right):
        a, b = sorted(right[k:k + 2])
        k += 2
        n = b - a - 1
        if n < 0:
            continue
        bl.line(a * ROW + 0x2B, 15, 0x43, -n, -4 * n, 0, n + 1)
    bl.fill()
    return bytes(bl.m)


def timeline():
    """(tick, angle, y, mirror, strips swept) of each wipe picture; then the hold and the fade's colours"""
    out, t, y, mirror, swept = [], START, Y0, False, 0
    while True:
        a = A0
        while a >= 0:
            out.append((t, a, y, mirror, swept))
            t += 1
            a -= DA
        mirror = not mirror
        y -= DY
        swept += 1
        if y <= 0xD:
            break
    return out


def bits(buf):
    return [[buf[r * ROW + x // 8] >> (7 - x % 8) & 1 for x in range(W)] for r in range(H)]


def main():
    if len(sys.argv) > 1:
        chip = pathlib.Path(sys.argv[1]).read_bytes()
        w = lambda a: chip[a] << 8 | chip[a + 1]
        angle, y, mirror = w(0x45BEE), w(0x45BF0), chip[0x4518A] != 0
        for name, at in (("drawn", w(0x45950) << 16 | w(0x45952)), ("shown", w(0x45954) << 16 | w(0x45956))):
            got = chip[at:at + ROW * H]
            hit = [a for a in range(0, 0x7FF, 1) if picture(a, y, mirror) == got]
            print(f"{name} buffer 0x{at:X}: the state's angle 0x{angle:X}, y 0x{y:X}, mirror {mirror}; equal to the model at angle",
                  ", ".join(f"0x{a:X}" for a in hit) or "none")
        return
    print(len(timeline()), "pictures")


if __name__ == "__main__":
    main()
