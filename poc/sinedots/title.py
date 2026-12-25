"""title.py: the model of SINEDOTS 3D's title ("4250 SINEDOTS 3D", disk 2's 0x45000), as the original's code computes it.

The program (0x45000; FS-UAE dd7 states before it, dd8 after it; cache/work/sinedots/dis1.txt):
- The digits 4, 2, 5, 0: one polygon each (0x4595a: n, then n + 1 points; design units, scaled at the start to (x - 96) 64,
  (y - 7) 64).  Drawn each frame by the blitter (lines in fill mode, then a descending fill: even-odd) into a plane of
  352 x 280 (44 bytes a line; DIW from line 0x1C, x 0x71), clipped to it, double-buffered (a picture shows the frame after).
- A point (x, y) at angle a (0x456aa, 0 to 0x7FE: SINE[a / 2], the 1024 words at 0x44600) and scale s (0x456ac):
  c = (COS s 2) >> 16, n = (SIN s 2) >> 16; x' = (x c + y n) >> 16 + X (0x456a6's high word), y' = (y c - x n) >> 16 + 140.
- "SINEDOTS 3D": a second plane (0x45b92, 40 bytes a line; text.bin), colour 2 (088F) shown only right of the copper's
  x 0x80 (the plane's "4250" left of it hidden); unrolled one line each 2 frames, 15 lines (DIWSTOP 0xA0 to 0xAF).
- Then 120 frames: draw, X -= 0x8800 (16.16), a += 8, s -= d, d -= 2 (d from 0x180: the shrink slows); every 8th frame
  colours 1 and 3 one step (each component +-1) towards 0CCF (from black: the polygons hide the text where they cross it).
- Then s = 0x420, a = 0: 3 more pictures; the line in one plane (0x45b94) in 0CCF, +0x110 a frame to FFF, then an interrupt
  takes 0x111 off every 4th frame to black (60 frames); then the dots (sinedots.py).

On the Plus the number says "950" (the dots it shows; our choice, 2026-12-19): a 9 drawn in the digits' style (NINE) in the
2's place, so the number still ends by the text.

The ticks (the recording, cache/work/disk2/disk2.mkv, frame by frame): the text unrolls from TREVEAL, the 120 frames from
TSPIN (frame j's picture drawn at TSPIN + j, shown at TSPIN + j + 1).
"""
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
W, H = 352, 280
RAW = None  # ASSET REMOVED: the title's letter outlines (Kefrens' Desert Dream; see MISSING.md)
# the Plus's 9: the 0's top and its gap, a middle bar, the right stem down to the 0's bottom corner, a bottom bar
NINE = [(x + 85, y) for x, y in ((2, 0), (7, 0), (9, 2), (9, 11), (7, 13), (0, 13), (0, 12), (6, 12), (8, 10), (8, 7),
                                     (0, 7), (0, 3), (1, 3), (1, 6), (8, 6), (8, 3), (6, 1), (1, 1))]
DIGITS = {"4250": RAW, "950": [NINE, RAW[2], RAW[3]]}
SINE = None
NSPIN = 120
X0, A0, S0, D0 = 0xB00000, 0x44C, 0x7FFF, 0x180
TREVEAL = 9036                  # the first text line (the recording)
TSPIN = 9065                    # frame 0 of the 120 drawn (the recording: picture j shown at 9066 + j, 69 to 76% overlap)
VIOLET, GREY = 0x088F, 0x0CCF


def sine():
    global SINE
    if SINE is None:
        d = (HERE / "tsine.bin").read_bytes()
        SINE = [int.from_bytes(d[2 * i:2 * i + 2], "big", signed=True) for i in range(1024)]
    return SINE


def params(j):
    """frame j's (X high word, angle, scale); j = NSPIN on: the end's"""
    if j >= NSPIN:
        return (X0 - NSPIN * 0x8800) >> 16, 0, 0x420
    s = S0 - (D0 * j - j * (j - 1))
    return (X0 - j * 0x8800) >> 16, (A0 + 8 * j) & 0x7FE, s


def polys(j, digits="4250"):
    """frame j's polygons, the screen's (x, y) points (the original's integer arithmetic)"""
    X, a, s = params(j)
    sn = sine()
    n, c = sn[a >> 1], sn[((a >> 1) + 256) & 1023]
    c = (c * s * 2) >> 16
    n = (n * s * 2) >> 16
    out = []
    for p in DIGITS[digits]:
        q = []
        for x, y in p:
            x, y = (x - 96) * 64, (y - 7) * 64
            q.append((((x * c + y * n) >> 16) + X, ((y * c - x * n) >> 16) + 140))
        out.append(q)
    return out


def spans(ps, w=W, h=H, dx=0, dy=0):
    """even-odd fill of the polygons (each alone: they do not overlap), moved by dx, dy, clipped to w x h: {row: [(x0, x1)]}
    (pixels x0 to x1 - 1; a row's crossing at the edge's x at the row, rounded down; an edge's rows from its top, not its
    bottom)"""
    rows = {}
    for p in ps:
        cross = {}
        for (x0, y0), (x1, y1) in zip(p, p[1:] + p[:1]):
            x0, y0, x1, y1 = x0 + dx, y0 + dy, x1 + dx, y1 + dy
            if y0 == y1:
                continue
            if y0 > y1:
                x0, y0, x1, y1 = x1, y1, x0, y0
            for r in range(max(y0, 0), min(y1, h)):
                cross.setdefault(r, []).append(x0 + (r - y0) * (x1 - x0) // (y1 - y0))
        for r, xs in cross.items():
            xs.sort()
            for a, b in zip(xs[::2], xs[1::2]):
                a, b = max(a, 0), min(b, w)
                if a < b:
                    rows.setdefault(r, []).append((a, b))
    return rows


def text():
    """the text plane's 14 rows of 352 pixels (0/1), "4250 SINEDOTS 3D" (the left part hidden by the copper)"""
    d = (HERE / "ttext.bin").read_bytes()
    return [[(d[r * 44 + x // 8] >> (7 - x % 8)) & 1 for x in range(W)] for r in range(14)]


TEXTY = 0xA0 - 0x1C            # the text's first line on the title's screen
TEXTX = 0x100 - 0x71           # colour 2 shown from here (the copper's x 0x80: lores 0x100)


def fade(c, t):
    """one fade step of colour c towards t (each component +-1)"""
    out = 0
    for sh in (8, 4, 0):
        a, b = (c >> sh) & 15, (t >> sh) & 15
        out |= (a + (a < b) - (a > b)) << sh
    return out


def state(t):
    """tick t: (text lines shown, the polygons' frame shown (None: none), colour 1 (and 3), colour 2, the end's one
    colour (None: not yet))"""
    lines = 0 if t < TREVEAL else min(15, (t - TREVEAL) // 2 + 1)
    if t <= TSPIN:
        return lines, None, 0, VIOLET, None
    j = t - TSPIN - 1                           # the picture drawn a frame before
    c = 0
    for k in range(min(j, NSPIN - 1) + 1):      # the fade's steps at frames 7, 15, ... (its counter from 0, +1 then & 7)
        if (k + 1) % 8 == 0:
            c = fade(c, GREY)
    if j < NSPIN + 3:
        return lines, min(j, NSPIN), c, VIOLET, None
    k = j - (NSPIN + 3)                         # the end: the one colour
    if k < 3:
        return lines, NSPIN, c, VIOLET, (GREY + 0x110 * (k + 1))
    m = (k - 3) // 4 + 1
    return lines, NSPIN, c, VIOLET, max(0, 0xFFF - 0x111 * m)
