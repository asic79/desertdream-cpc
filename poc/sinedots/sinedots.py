"""sinedots.py: the model of disk 2's "4250 SINEDOTS 3D" dots, as the original computes them, frame by frame.

The program at 0x46000 (disk 2's plain ADF at byte 0x23000; loaded by the title's at 0x45000), read from its code and from
FS-UAE states taken in it (cache/work/disk2/home/Save States/dd8: 2 and 3 in the first surface, 4 in the third, 5 in the
floor).  data.bin: the sine at 0x44600 (1024 words, +-32767), the rows' sine at 0x464a4 (256 words, +-127), the colours
at 0x46202 (black, the violet and green sets: 7 each).

The screen: 3 bitplanes interleaved (120 bytes a line, 40 a plane), 320 x 228 from line 54; three screens in turn (one
cleared by the blitter, one drawn, one shown: a frame's drawing is shown from the next frame).

The dots: 75 depth rows of 50, drawn as generated code (0x462f8 makes it, 250 bytes a row: bset in the row's plane):
  row k (0 the nearest) has the depth d(k) = 256 + 4.25 k (16.16, the integer part used), x0 = (-0x4C0000 - k 0x12000) / d,
  a step of 0x34100 / d (1/128 pixels), its line 14 + 0x6400 / d (its base: + 0x6A3 bytes, line 14 byte 19), the plane
  0 for k < 22, 1 for k < 48, 2 after;
  each frame the phases P, Q (0x46494, 0x46496) step by (5, 3) ((6, 4) in the third surface); row k's are
  P - 6 k (the second surface on: P - 8 k) and Q - 10 k (0x4649a, 0x46498), as byte offsets into the
  rows' sine (masked 0x1FE): s = rs[P] + rs[Q], the wave row (s x (0x7FFF00 / d)) >> 16, -128 to 127;
  wave row w (0 to 255, 0x46292): the amplitude A(w) = 225 - 1.7578 w (16.16), dot j's height
  (sine[(p0 + 2 w + j step) & 1023] x A) >> 16 lines, p0 = 0x00B (+0x200 each table built: each surface), step 20.48
  (0x147AE1 / 65536; the second surface 40.96, the third 10.24).
  A surface grows in: the code is entered at row 74 - n, n one more each frame from 0 (0x46492, 0x4844 less 250 a frame).

The timeline (0x46000): table 1, the code; 3 frames; 650 frames (the first grows in); 16 to black; table 2 (step 40.96,
row Q step -8); 500 frames fading to violet, 16 to black; table 3 (10.24, phases (6, 4)), 300 frames (the floor loading
meanwhile, the frames from the interrupt) to green; 16 to black; the floor (0x37000).
"""
import pathlib
import struct

HERE = pathlib.Path(__file__).resolve().parent
D = (HERE / "data.bin").read_bytes()
SINE = struct.unpack(">1024h", D[:2048])
RS = struct.unpack(">256h", D[2048:2560])
COLSETS = struct.unpack(">22H", D[2560:2604])
BLUE = (0x04BF, 0x029E, 0x0FFF, 0x007C, 0x0FFF, 0x08CF, 0x0FFF)   # colours 1 to 7 at the start (the copper list's)
VIOLET = COLSETS[7:14]
GREEN = COLSETS[14:21]
NROW, NDOT, ROWB = 75, 50, 120
SURF = ((0x147AE1, (5, 3), -6), (0x28F5C2, (5, 3), -8), (0x0A3D70, (6, 4), -8))   # each table's step, the phases', row Q's


def s16(v):
    v &= 0xFFFF
    return v - 0x10000 if v & 0x8000 else v


def divs(a, b):
    """68000 divs.w: the quotient, toward 0"""
    q = abs(a) // abs(b)
    return q if (a < 0) == (b < 0) else -q


def table(surface, d3=0):
    """surface's 256 wave rows: each dot's height in lines (0x46292; d3: the register's low word at the call, a fraction)"""
    step = SURF[surface][0]
    imm = 0x00B + 0x200 * surface
    out, d5 = [], 0xE1
    for w in range(256):
        d3 = ((imm & 0xFFFF) << 16) | (d3 >> 16 & 0xFFFF)          # move.w #imm,d3 / swap d3
        row = []
        for j in range(NDOT):
            i = (d3 >> 16) & 0x3FF
            a = s16(d5)
            row.append((SINE[i] * a) >> 16)
            d3 = (d3 + step) & 0xFFFFFFFF
        out.append(row)
        d5 = ((d5 & 0xFFFF) << 16 | (d5 >> 16 & 0xFFFF))          # swap, subi.l #0x1C200, swap
        d5 = (d5 - 0x1C200) & 0xFFFFFFFF
        d5 = ((d5 & 0xFFFF) << 16 | (d5 >> 16 & 0xFFFF))
        imm += 2
    return out


def rows():
    """the 75 rows (0 the nearest): (K, x0, step, line, plane): 0x462f8"""
    out, d4, d0 = [], 0x100, -0x4C0000
    for k in range(NROW):
        dw = d4 & 0xFFFF
        K = divs(0x7FFF00, dw)
        x0 = s16(divs(d0, dw))
        st = s16(divs(0x34100, dw))
        line = 14 + divs(0x6400, dw)
        plane = 0 if k < 22 else 1 if k < 48 else 2
        out.append((K, x0, st, line, plane))
        d4 = ((d4 & 0xFFFF) << 16 | (d4 >> 16 & 0xFFFF))
        d4 = (d4 + 0x44000) & 0xFFFFFFFF
        d4 = ((d4 & 0xFFFF) << 16 | (d4 >> 16 & 0xFFFF))
        d0 -= 0x12000
    return out


ROWS = rows()


def dots(tab, P, Q, pstep, first=0):
    """a frame's dots: (x, y, plane) for rows first to 74 (the code entered at row first), phases P, Q (byte offsets:
    0x46494's two words; P steps pstep a row, Q -10)"""
    out = []
    for k in range(first, NROW):
        K, x0, st, line, plane = ROWS[k]
        s = RS[(Q & 0x1FE) >> 1] + RS[(P & 0x1FE) >> 1]
        w = (s * K) >> 16
        wave = tab[128 + w]
        x = x0
        for j in range(NDOT):
            out.append(((x >> 7) + 152, line + wave[j], plane))
            x = s16(x + st)
        P = (P + pstep) & 0xFFFF                 # 0x4649c += 0x4649a
        Q = (Q - 10) & 0xFFFF                    # 0x4649e += 0x46498
    return out


def fade(cols, target, k):
    """k calls of 0x461a2: each component of each colour one nearer the target"""
    out = []
    for c, g in zip(cols, target):
        cc = []
        for sh in (8, 4, 0):
            a, b = (c >> sh) & 15, (g >> sh) & 15
            cc.append(a + max(-k, min(k, b - a)))
        out.append(cc[0] << 8 | cc[1] << 4 | cc[2])
    return tuple(out)


BLACK = (0,) * 7
# the draws (1 to 1501, as the phases count them) and the tick each is shown at (the recording, 22 frames fitted: 96 to 99%)
S1, S2, S3, SEND = 1, 670, 1186, 1501
SHOW = ((S1, 9250), (S2, 9267), (S3, 9283))      # draw n of a surface is shown at tick base + n


def surface(n):
    return 0 if n < S2 else 1 if n < S3 else 2


def phases(n):
    """P, Q of draw n (0x46494's words: +5, +3 a draw; +6, +4 in the third surface)"""
    if n < S3:
        return (0xF0 + 5 * n) & 0xFFFF, (0x34 + 3 * n) & 0xFFFF
    m = n - (S3 - 1)
    return (0xF0 + 5 * (S3 - 1) + 6 * m) & 0xFFFF, (0x34 + 3 * (S3 - 1) + 4 * m) & 0xFFFF


def colours(n):
    """colours 1 to 7 while draw n is shown"""
    if n < S2:
        return BLUE if n <= 653 else fade(BLUE, BLACK, n - 653)
    if n < S3:
        v = fade(BLACK, VIOLET, n - (S2 - 1))
        return v if n < S3 - 16 else fade(VIOLET, BLACK, n - (S3 - 17))
    g = fade(BLACK, GREEN, n - (S3 - 1))
    return g if n <= SEND - 16 else fade(GREEN, BLACK, n - (SEND - 16))


def first(n):
    """the nearest row drawn (the first surface grows in: 0x46492 from 0x4844, 250 less a draw from the 4th)"""
    return max(0, 74 - max(0, n - 4)) if n < S2 else 0


_TABS = {}


def frame(n):
    """draw n: (dots (x, y, plane), colours 1 to 7)"""
    s = surface(n)
    if s not in _TABS:
        _TABS[s] = table(s)
    P, Q = phases(n)
    return dots(_TABS[s], P, Q, -6 if s == 0 else -8, first(n)), colours(n)


def timeline(t):
    """the draw tick t shows (None: none, black or the title)"""
    for lo, base in reversed(SHOW):
        n = t - base
        if n >= lo:
            return n if n <= (SEND if lo == S3 else (S2 - 1 if lo == S1 else S3 - 1)) else None
    return None
