#!/usr/bin/env python3
"""Disk 2's bars: the model, an exact copy of the original's 68000 code (disk 2, offset 0x400, loaded at 0x45000).

Each Amiga frame (its vertical blank) moves 21 bars: each a point (y, z) turned about the horizontal axis, its height and its start in
the colour band.  A line of the 256 shows one row of the row library (row r: pixels 176 - r to 175 + r of 352, so 2r wide, centred) in
colour 1, which the copper sets each line; later bars are drawn over earlier ones, the list's order chosen by the angle's quarter.
`orig.bin`: the original's bytes 0x4553E to 0x4591F (colour band, angle, distance, the four lists); `sine.bin`: its sine table
(0x44600, 1024 words, made at run time, not a plain formula).

frames() -> for each frame, the 256 lines (row, colour); row 0 = nothing.  The copper list shown in a frame is the one made in the frame
before (`shown()`)."""
import pathlib
import struct

HERE = pathlib.Path(__file__).resolve().parent
ORIG = (HERE / "orig.bin").read_bytes()
SINE = struct.unpack(">1024h", (HERE / "sine.bin").read_bytes())
BAND = struct.unpack(">144H", ORIG[:0x120])                    # 0x4553E: 6 colours bands of 24


def word(a):
    return struct.unpack(">h", ORIG[a - 0x4553E:a - 0x4553C])[0]


def lists():
    """the four lists (0x45664...): 21 bars, each y, z, height, start in the band"""
    out = []
    for k in range(4):
        p = struct.unpack(">I", ORIG[0x45664 - 0x4553E + 4 * k:0x45668 - 0x4553E + 4 * k])[0]
        out.append([struct.unpack(">4h", ORIG[p - 0x4553E + 8 * n:p - 0x4553E + 8 * n + 8]) for n in range(21)])
    return out


LISTS = lists()
L32 = 0xFFFFFFFF


def s32(v):
    v &= L32
    return v - (1 << 32) if v >> 31 else v


def s16(v):
    v &= 0xFFFF
    return v - 0x10000 if v >> 15 else v


def divs(a, b):
    """68000 DIVS.W, the low word it leaves: the quotient towards zero; if that does not fit 16 bits, the dividend's (unchanged)"""
    q = abs(a) // abs(b) * (1 if (a < 0) == (b < 0) else -1)
    return s16(q if -0x8000 <= q <= 0x7FFF else a)


class Bars:
    def __init__(self):
        self.y = s32(0xF9C00000)                # 0x453CC
        self.d = s32(0x0BB80000)                # 0x45660: the distance, its upper word
        self.a = 0x0064                         # 0x4565E: the angle, 0x800 a turn
        self.vy = s32(0x001F4000)               # 0x4531C
        self.vd = s32(0xFFD80000)               # 0x45320
        self.phase = 0
        self.imm2 = 0x5800                      # 0x451FE, the phase 2's addition, 0x100 less each frame
        self.imm4 = 0x5000                      # 0x45266, the phase 4's, 0x90 less each frame
        self.sign, self.flip = 0, 0             # 0x45346, 0x45344
        self.done = False

    def draw(self):
        """0x453D8 (after the copper's swap and the blitter's clearing): the 256 lines; then the motion"""
        rows, cols = [0] * 256, [None] * 256
        self.who = [None] * 256                 # (for runs.py) each line's bar: its start in the band, height, line in it
        a = self.a & 0x7FE
        self.a = a
        sn, cs = SINE[a >> 1], SINE[((a + 0x200) & 0x7FF) >> 1]  # (a1), (a2): 0x44600 + a, + 0x200 (a stays below 0x800: the table runs on)
        dist = s16(self.d >> 16)
        for y, z, h, t in LISTS[min(a >> 9, 3)]:
            d1 = s32(y * cs - z * sn + self.y) >> 8
            d2 = s16(s32(z * cs + y * sn) >> 16)
            d2 = s16((s32(d2 * 0x5000) * 2 & L32) >> 16)
            d2 = s16(d2 + dist)
            if d2 <= 0:
                continue
            d1 = divs(d1, d2)
            d3 = divs(h * 0x100, d2)
            d1 = s16(d1 - d3)
            d6 = s16(2 * d3)
            d1 = s16(d1 + 0x80)
            if d1 < 0:
                d6, d1 = s16(d6 + d1), 0
            if d1 >= 0xFF:
                continue
            top = d1
            r = divs(0xF000, d2) & 0xFFFF
            r = min(r, 0xAF)                    # (unsigned)
            h2 = s16(2 * d3)
            if h2 == 0:
                continue
            over = s16(top + h2 - 0xFF)
            if over > 0:
                d6 = s16(d6 - over)
            step = (divs(0x10000, h2) * 0x18) & L32
            d6 -= 1
            if d6 < 0:
                continue
            pos = (t & 0xFFFF) << 16
            for k in range(d6 + 1):
                rows[top + k] = r
                self.who[top + k] = (t, h2, k)
                cols[top + k] = BAND[(pos >> 16) & 0xFFFF]
                pos = (pos + step) & L32
        # 0x45522: the motion
        self.y = s32(self.y + self.vy)
        self.d = s32(self.d + self.vd)
        self.a = (self.a + 0xA) & 0xFFFF
        return rows, cols

    def frame(self):
        """the vertical blank's interrupt: the phase's draw and its speeds"""
        if self.done:
            return None
        out = self.draw()
        p = self.phase
        if p == 0:
            self.vy = s32(self.vy - 0x4800)
            self.vd = s32(self.vd + 0x4E00)
            if self.vd >= 0:
                self.phase = 1
        elif p == 1:
            self.vy = s32(self.vy - 0x380)
            self.vd = s32(self.vd + 0x2F00)
            if self.vd >= 0x80000:
                self.phase = 2
        elif p == 2:
            self.vy = s32(self.vy + self.imm2)
            self.imm2 = s32(self.imm2 - 0x100)
            self.vd = s32(self.vd - 0x900)
            if self.y >= 0:
                self.phase = 3
        elif p == 3:
            self.vy = s32(self.vy - 0xF00)
            self.vd = s32(self.vd - 0xF00)
            if s16(self.d >> 16) <= 0x1F4:
                self.phase = 4
        elif p == 4:
            self.vd = s32(self.vd + self.imm4)
            self.imm4 = s32(self.imm4 - 0x90)
            self.vy = s32(self.vy + 0x1600)
            sign = (self.y >> 16) & 0x8000
            if sign != self.sign:
                self.sign = sign
                self.flip ^= 0xFF
                if not self.flip:
                    self.phase = 5
        elif p == 5:
            self.vy = s32(self.vy - 0x1100)
            self.vd = s32(self.vd - 0x5000)
            if s16(self.d >> 16) <= 0x12C:
                self.vd = s32(-self.vd)
                self.phase = 6
        elif p == 6:
            self.vy = s32(self.vy + 0x2400)
            self.vd = s32(self.vd - 0x2400)
            if s16(self.y >> 16) >= 0x680:
                self.done = True
        return out


def frames():
    b, out = Bars(), []
    while True:
        f = b.frame()
        if f is None:
            return out
        out.append(f)


if __name__ == "__main__":
    fr = frames()
    print(len(fr), "frames")
