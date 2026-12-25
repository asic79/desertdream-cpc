"""balls.py: the model of disk 2's two big balls, as the original computes them, frame by frame.

The balls' program at 0x4F500 (loaded by the text page's program during "BY THE WAY..."): read from its code in the FS-UAE
states (cache/work/disk2/home/Save States/dd5, saved from cube1.uss).  The screen is two playfields of 3 bitplanes (dual
playfield, 280 lines from beam line 0x1C): one ball each.  Each line's six bitplane pointers are set by a copper list: a
ball's line points into a library of 160 shaded chords (chords.bin: row k is 2k + 2 pixels wide, centred on x 160, 3
bitplanes of 80 bytes; pen 1 the brightest), so the program draws nothing: it chooses, for each line of each ball, the
chord of its width, shifted to the ball's x (word steps by the pointer, the rest by BPLCON1).

frames(n) -> one entry a frame interrupt k = 0, 1, ...: a dict with
  balls      two (x, y, r, z): x the centre's offset from the screen's middle, y its line, r the radius (lines from
             y - r to y + r - 1; drawn only if r >= 8), z the depth
  front      the ball in front (0 or 1: the nearer, ball 1 when equal)
  pal        the 14 colours (12 bits): ball 0's pens 1-7, ball 1's pens 1-7; from frame kblack on towards black (0x4F65C:
             the tune's position 15, row 48, tick 5900; the recording black by ~5958)
  rows       rows(r): the library row of each of the 2r lines
"""
import pathlib
import struct

HERE = pathlib.Path(__file__).resolve().parent
SINE = HERE.parent / "bars/sine.bin"            # the sine table at 0x44600, 1024 words; the cosine 256 words on
CHORDS = HERE / "chords.bin"                    # the library at 0x50000: 160 rows of 240 bytes (3 planes of 80)

LINES = 280                                     # the display: beam lines 0x1C to 0x133
RBALL = 400                                     # the balls: at -400 and +400 on one axis, turned by three angles
ANG0 = (0x200, 0x258, 0x600)                    # the angles at the start (byte offsets into the sine table)
DANG = (0x10, 8, -8)                            # their steps a frame (0x4F64C: 0x100008 to the first two, -8)
Z0, V0, ZMIN = 2400, -20, 0xD2                  # the depth, its speed (one less a frame, half of it added), the floor
CY, CX = 140, 0                                 # the centre: line 140, x the middle
FADEEVERY = 4                                   # the colours step every 4th frame, a new pair every 16 steps
FADE0 = 80                                      # the first pair after 80 steps (from black)
PAIRS = [                                       # 0x4F7BE: ball 0's 7 pens, ball 1's 7 pens; then round again
    "fee dcc baa a99 877 766 655 fff ddd bbb aaa 888 777 555",
    "eaf e7f c3d a0b 809 607 506 fae d8c b4a a29 807 706 605",
    "cef 8ef 3cd 0ab 089 067 056 ffe ddc bba aa9 887 776 665",
    "bfe 7fe 3dc 0ba 098 076 065 eef ccd aab 99a 778 667 556",
    "eaf e7f c3d a0b 809 607 506 fae d8c b4a a29 807 706 605",
    "fee dcc baa a99 877 766 655 fff ddd bbb aaa 888 777 555",
    "bfe 7fe 3dc 0ba 098 076 065 ffe ddc bba aa9 887 776 665",
    "cef 8ef 3cd 0ab 089 067 056 eef ccd aab 99a 778 667 556",
    "fee dcc baa a99 877 766 655 eef ccd aab 99a 778 667 556",
    "eaf e7f c3d a0b 809 607 506 ffe ddc bba aa9 887 776 665",
    "cef 8ef 3cd 0ab 089 067 056 fae d8c b4a a29 807 706 605",
    "bfe 7fe 3dc 0ba 098 076 065 fff ddd bbb aaa 888 777 555"]
PAIRS = [[int(c, 16) for c in p.split()] for p in PAIRS]

_sine = None


def sine():
    global _sine
    if _sine is None:
        _sine = struct.unpack(">1024h", SINE.read_bytes()[:2048])
    return _sine


def s16(v):
    v &= 0xFFFF
    return v - 0x10000 if v & 0x8000 else v


def hi(v):                                      # SWAP: the high word of a 32-bit product
    return s16(v >> 16)


def divs(a, b):                                 # DIVS.W: the quotient, towards zero
    q = abs(a) // abs(b)
    return s16(q if (a < 0) == (b < 0) else -q)


def sc(off):                                    # the table's sine and cosine at a byte offset
    s = sine()
    return s[(off >> 1) & 1023], s[((off + 0x200) >> 1) & 1023]


def project(r, ang, z):
    """0x4F9D2 (and 0x4FA50): a ball at r on the axis, turned by the angles, seen from depth z -> (x, y, diameter, depth)"""
    s1, c1 = sc(ang[0]); s2, c2 = sc(ang[1]); s3, c3 = sc(ang[2])
    d1 = hi(r * c1)
    d2 = hi(-(r * s1))
    d0 = d2
    d2 = d2 * c2
    d0 = -(2 * (d0 * s2))
    d2 = 2 * d2
    d0, d2 = hi(d0), hi(d2)
    d3, d4 = d0, d1
    e0 = d0 * c3 + d4 * s3
    e1 = d1 * c3 - d3 * s3
    d0, d1 = hi(2 * e0) * 128, hi(2 * e1) * 128
    dep = s16((d2 >> 2) + z)
    return divs(d0, dep) + CX, divs(d1, dep) + CY, divs(0xC800, dep), dep


_tab = {}


def rows(rad):
    """the library rows of a ball's 2r lines (the table built at 0x4F558 for diameter 2r, its words / 0xF0)"""
    if rad in _tab:
        return _tab[rad]
    s = sine()
    circ, d1 = [], hi(0x140 * s[0x100])         # 0x4F518: the half widths, one for each new height
    for i in range(0x100, 0x300):
        d0 = hi(0x140 * s[i])
        if d0 == d1:
            continue
        d1 = d0
        circ.append(hi(0x280 * s[i - 0x100]))
        if len(circ) == 0x140:
            break
    d = 2 * rad
    step = (0x10000 // d) * 0x140
    acc, out = 0, []
    for _ in range(d):
        k = acc >> 16                           # the word at 0x60000 (the sum's high word): an index into 0x60004
        v = (hi(circ[k] * s16(0x66 * d)) * 0xF0) & 0xFFFF     # the word stored: the row's byte offset
        out.append(v // 0xF0)
        acc += step
    _tab[rad] = out
    return out


def frames(n, kblack=None):
    ang, z, v, cnt, tgt, fade, out = list(ANG0), Z0, V0, 0, 0, FADE0, []
    pal = [0] * 14
    for k in range(n):
        a = [x & 0x7FE for x in ang]
        b0 = project(-RBALL, a, z)
        b1 = project(0x190, a, z)
        balls = [(x, y, dia >> 1, dep) for x, y, dia, dep in (b0, b1)]
        cnt = (cnt + 1) & 3
        if cnt == 0:                            # 0x4F69E: each pen's R, G, B one step towards the pair
            for i in range(14):
                c, t = pal[i], 0 if kblack is not None and k >= kblack else PAIRS[tgt][i]
                pal[i] = sum(((c >> sh & 15) + ((t >> sh & 15) > (c >> sh & 15)) - ((t >> sh & 15) < (c >> sh & 15))) << sh
                             for sh in (8, 4, 0))
            fade -= 1
            if fade == 0:
                fade, tgt = 16, (tgt + 1) % len(PAIRS)
        out.append({"balls": balls, "front": 1 if b1[3] < b0[3] else 0, "pal": list(pal)})
        z += v >> 1                             # the interrupt, after drawing: the bounce
        v -= 1
        if z < ZMIN:
            z, v = ZMIN, -v >> 1
        ang = [ang[0] + DANG[0], ang[1] + DANG[1], ang[2] + DANG[2]]
    return out


_lib = None


def library():
    """the 160 chords' pens: 160 lists of 640 (0 = none, 1 the brightest to 7)"""
    global _lib
    if _lib is None:
        b = CHORDS.read_bytes()
        _lib = []
        for k in range(160):
            row = b[240 * k:240 * k + 240]
            _lib.append([sum(((row[80 * pl + (x >> 3)] >> (7 - (x & 7))) & 1) << pl for pl in range(3)) for x in range(640)])
    return _lib


def picture(f):
    """a frame's screen: 280 lines of 320 12-bit colours (the background black)"""
    lib = library()
    scr = [[0] * 320 for _ in range(LINES)]
    order = [1 - f["front"], f["front"]]
    for bi in order:
        x, y, r, _ = f["balls"][bi]
        if r < 8:
            continue
        rw = rows(r)
        for j in range(2 * r):
            ln = y - r + j
            if not 0 <= ln < LINES:
                continue
            src = lib[rw[j]]
            line = scr[ln]
            for p in range(320):
                q = p - x
                if 0 <= q < 640 and src[q]:
                    line[p] = f["pal"][7 * bi + src[q] - 1]
    return scr
