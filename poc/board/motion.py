"""How the board moves, from the recording (cache/work/fit*.py): part 2's ticks, in this port's units: lines and widths are 0.95
of the Amiga's, so that the box at its widest is 304 of mode 1's pixels.  h: half the width in mode 0 pixels."""
import math
import pathlib

BEGIN, TURN, END = 1470, 1912, 3034                     # it falls in; the turning box; the flash
LINES, WIDE, SCREEN = 194, 140, 208                     # the picture on the board; the screen's lines
REST, SHOOT = 7, .6                                     # at rest its first line; the corners go that much as far beyond it as the original's
A0 = 88                                                 # a corner's path: from -88 to 88, 64 a quarter turn
# the path, from the recording's pixels (2.125 an Amiga pixel; 0 is the screen's top): x = angle / 64
_Y = (220.4, 560.587, -579.14, 306.75, -69.555)
_W = (679.155, -207.589, 21.916, 5.506)


def corner(a):
    """(line, 8 h - 352) of the box's corner at angle a"""
    q = a / 64
    y = _Y[0] + _Y[1] * q + _Y[2] * q ** 3 + _Y[3] * q ** 5 + _Y[4] * q ** 7
    w = _W[0] + _W[1] * q ** 2 + _W[2] * q ** 4 + _W[3] * q ** 6
    if abs(a) == 32:                                    # flat: exactly the picture
        return (REST if a < 0 else REST + LINES), 8 * (WIDE // 2) - 352
    y = y * .95 / 2.125 - 2                             # 0 to 194 at rest there, but up to 11 lines more: too high for the window
    y = y * SHOOT if y < 0 else LINES + (y - LINES) * SHOOT if y > LINES else y
    return round(y) + REST, max(0, min(251, round(w / 2.125 * .2375 * 8) - 352))


def angle(t):
    """the box's angle at tick t: 64 a quarter turn, one way only so far as the faces go; and the sides it has (None: all)"""
    if t < 2256:                                        # half a turn back, with two sides only
        if t < 2000:
            return 0, 0
        if t < 2126:
            return -64 * ((t - 2000) / 126) ** 2, 0
        return 64 * (max(0, 2252 - t) / 126) ** 2, 0
    if t < 2384:
        return (t - 2256) ** 2 / 256, None
    if t < 2832:
        return t - 2384 + 64, None
    return -max(0, t - 2835) ** 2 / 66, None


def phase(t):
    """a byte: 0 to 63; + 64: not the upper side, + 128: not the lower"""
    a, two = angle(t)
    p = round(a)
    if two is None:
        return p % 64
    return p % 64 | (0x80 if p < 0 else 0x40)


def jelly():
    """every second tick from BEGIN to TURN: (bottom line + 1, lines, 8 x the bulge's h, 8 x h at the ends)"""
    rows = (pathlib.Path(__file__).resolve().parent / "jelly.txt").read_text().split("\n")
    rows = [tuple(map(int, r.split())) for r in rows if r and r[0] != "#"]
    down = lambda t: min(REST - 2, max(0, (t - 1884) // 5))     # (as it comes to rest, to where the box turns)
    return [(y + down(BEGIN + 2 * i), *r) for i, (y, *r) in enumerate(rows)]


DU = [0] + [min(65535, round(LINES * 256 / n)) for n in range(1, 256)]
R = [0] + [65535 // n for n in range(1, 256)]
SIN = [round(255 * math.sin(math.pi * (4 * i + 1) / LINES)) for i in range(LINES // 4 + 1)]
PATH = [corner(a) for a in range(-A0, A0 + 1)]
JELLY = jelly()


def lines(t):
    """the model of board.asm's `shape`: [(h, line of the picture)] for the screen's lines, (0, 0) where there is none"""
    out = [(0, 0)] * SCREEN

    def put(y0, n, width):
        u = DU[n] >> 1
        for k in range(n):
            if 0 <= y0 + k < SCREEN:
                out[y0 + k] = (width(k, u >> 8), u >> 8)
            u = u + DU[n] & 0xFFFF
    if t < TURN:
        y1, n, a, hb = JELLY[(t - BEGIN) // 2]
        bulge = [(hb + (abs(a) * s >> 8) * (1 if a >= 0 else -1) + 4) >> 3 for s in SIN]
        put(y1 - n, n, lambda k, u: bulge[u >> 2])
    else:
        p = phase(min(t, END - 2) & ~1)
        a = p & 63
        for off, a0 in ((0x40, a - 96), (0x80, a - 32)):
            if p & off or a0 < -A0 or a0 + 64 > A0:
                continue
            (y0, h0), (y1, h1) = PATH[a0 + A0], PATH[a0 + 64 + A0]
            n = y1 - y0
            if n < 2:
                continue
            d = abs(h1 - h0) * R[n] >> 8
            d = d if h1 >= h0 else -d
            put(y0, n, lambda k, u: ((((h0 * 256 + (d >> 1) + k * d) & 0xFFFF) >> 8) + 4 >> 3) + 44)
    return out
