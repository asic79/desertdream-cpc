#!/usr/bin/env python3
"""Part 2's ninth scene, the five discs: the model, to the bit, of what discs.asm does, and its data.

    discs.py OUT PAGE.bin          discs.inc, disdata.inc
    discs.py OUT code RAW PAGE.bin the code into its page

Read from the recording (README.md).  The discs sit on a ring, 72 degrees apart; the ring turns by Rz(-a) Rx(a) Rz(2a), a one 256th
of a turn a tick.  Units: 64 = a disc's radius; its radius is seen 34500 / (distance) half lines long.
"""
import math
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "cart"))
import pmap  # noqa: E402  (disk 1 block 2's pages: the cart's)

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tunnel"))
import tunnel as tn  # noqa: E402  (put, end_of)

WIDE, HIGH, TOP = 104, 160, 56                          # mode 0's pixels, lines, two always alike; lines above it
EVERY, SLOW, THEN = 3, 8292, 4                          # ticks a picture; once the ring is near
CX, CY = 52, 82                                        # the eye's middle in it
NAMES = "IBORG"                                         # round the ring: indigo, blue, orange, red, green
INKS = (0x45B, 0x59B, 0xB95, 0xB54, 0x6B5)
CODES = (1, 2, 4, 8, 15)                                # exclusive or: one, two or none of them have a pen each; three have the other two's
FLASH, WHITE, TEAL, BEGIN, SIT, RING, OFF, GREY, END = 7844, 7888, 7900, 7968, 8072, 8136, 8008, 8820, 8862
NEARER, NEAREST = 8164, 305                             # the ring comes nearer, 2 a tick
KMIN = 72                                               # grey: the ring closes to this x 128 at most (all five on each other: pen 0, black)
DEEP = 4                                                # grey: the ring goes so much further a tick
THROUGH = 8524                                          # from here on they are seen through
F = 34500
LENS = 0x0E00, 0x0B40                                   # the code's two pieces, at 0x8000 and at 0x9000
GREENS = [0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 6, 6, 7, 8, 8, 9, 10, 11, 12, 13, 14, 15]          # the first flash's green, 2 ticks each
SIN = [round(127 * math.sin(i * math.pi / 128)) for i in range(256)]
DROP = None  # ASSET REMOVED: the discs' drop (Kefrens' Desert Dream; see MISSING.md)
DROP = None  # ASSET REMOVED: the discs' drop (Kefrens' Desert Dream; see MISSING.md)
START = (0, 40, 10, 30, 20)                             # when each falls, ticks after BEGIN
# from the row to the ring, 8 ticks apart: the front one's Y, Z; the next two's X, Y, Z; the last two's
KEYS = None  # ASSET REMOVED: the discs' path (Kefrens' Desert Dream; see MISSING.md)
RMIN, RMAX = 14, 115                                    # the radii that come, the last one + 1


def sin(a):
    return SIN[a & 255]


def mul(a, b):
    return a * b >> 7


def space(t):
    """the five (X, Y, Z) at tick t, and how far each is behind the ring's middle (None: not a ring yet)"""
    if t < SIT:
        x, y, z = (0, KEYS[0][2], KEYS[0][5]), DROP, (KEYS[0][1], KEYS[0][4], KEYS[0][7])
        out = []
        for k, (g, s) in enumerate(((0, 0), (1, 1), (2, -1), (2, 1), (1, -1))):
            n = t - BEGIN - START[k] >> 1
            out.append(None if n < 0 else (s * x[g], max(y[min(n, len(y) - 1)], -320 if k == 0 else -999), z[g]))     # (16 bits)
        # (seen from behind, so far: blue is on the left)
        return [out[0], mirror(out[1]), out[2], out[3], mirror(out[4])], None
    if t < RING:
        k, n = divmod(t - SIT, 8)
        v = [a + ((b - a) * n >> 3) for a, b in zip(KEYS[k], KEYS[k + 1])]
        return [(0, v[0], v[1]), (-v[2], v[3], v[4]), (-v[5], v[6], v[7]), (v[5], v[6], v[7]), (v[2], v[3], v[4])], None
    a = t - OFF & 255
    s, c = sin(a), sin(a + 64)
    ox, oy = -mul(11, sin(2 * a)), mul(11, sin(2 * a + 64))
    middle = 735 if t < NEARER else max(NEAREST, 735 - 2 * (t - NEARER))
    if t > GREY:                                        # grey: away again as they gather, smaller (the original's), less to draw
        middle += DEEP * (t - GREY)
    out, behind = [], []
    for k in range(5):
        th = (k * 256 + 2) // 5 + 2 * a
        px, py = mul(113, sin(th)), mul(113, sin(th + 64))
        if t > GREY:                                    # grey: the ring closes, the five gather into one disc (the medal's)
            k = max(KMIN, 3 * (END - t))
            px, py = mul(k, px), mul(k, py)
        x, y = px + ox, oy - py
        y2, z = mul(y, c), mul(y, s)
        out.append((x * c + y2 * s >> 7, y2 * c - x * s >> 7, middle + z))
        behind.append(z)
    return out, behind


def mirror(p):
    return p and (-p[0], *p[1:])


def seen(p):
    """-> x, y, radius"""
    s = F // p[2]
    assert s < 256 and -32768 <= p[0] * s < 32768 and -32768 <= p[1] * s < 32768
    return CX + (p[0] * s >> 8), CY + (p[1] * s >> 7), s >> 1


def widths():
    """half the width, in mode 0's pixels, of a disc of each radius at each line from its middle"""
    return [[int(math.sqrt(r * r - d * d) / 2 + .5) if r else 0 for d in range(r + 1)] for r in range(RMAX + 1)]


W = widths()


def edges(c, y):
    """the line's pixels, from - to"""
    if c is None:
        return 0, 0
    x, cy, r = c
    y &= ~1
    d = abs(y - cy)
    w = W[r][d] if d <= r else 0
    clip = lambda v: max(0, min(WIDE, v))
    return clip(x - w), clip(x + w)


def codes(cs):
    """the window: a pen each pixel"""
    rows = []
    for y in range(HIGH):
        row = [0] * WIDE
        for k, c in enumerate(cs):
            a, b = edges(c, y)
            for x in range(a, b):
                row[x] ^= CODES[k]
        rows.append(row)
    return rows


def colour(k, t, behind):
    c = [INKS[k] >> s & 15 for s in (8, 4, 0)]
    sh = 0 if behind is None else (14 - behind[k]) // 28
    c = [max(0, min(15, v + sh)) for v in c]
    if t >= GREY:
        n, g = min(8, t - GREY >> 1), 12 + (sh >> 1)
        c = [v + ((g - v) * n >> 3) for v in c]
    return c


def touch(a, b):
    """(in mode 0's pixels: two lines)"""
    if a is None or b is None:
        return False
    dx, dy, r = abs(a[0] - b[0]), abs((a[1] >> 1) - (b[1] >> 1)), a[2] + b[2] >> 1
    return dx < r and dy < r and dx * dx + dy * dy < r * r


def pens(t, cs, pts, behind):
    """the 16 inks, and from which line on one changes: [line, pen, ink]"""
    col = [colour(k, t, behind) for k in range(5)]
    out, splits = [[0, 0, 0] for _ in range(16)], []
    for k in range(5):
        out[CODES[k]] = col[k]

    def mix(ks):
        if t >= THROUGH:
            m = [a + b >> 1 for a, b in zip(col[ks[0]], col[ks[1]])]
            return m if len(ks) == 2 else [a + b >> 1 for a, b in zip(m, col[ks[2]])]
        return col[min(ks, key=lambda k: pts[k][2] if pts[k] else 9999)]
    t2 = {(j, i): touch(cs[i], cs[j]) for i in range(5) for j in range(i)}
    for (j, i), two in t2.items():
        o = [k for k in range(5) if k not in (i, j)]
        three = t2[o[0], o[1]] and t2[o[0], o[2]] and t2[o[1], o[2]]
        p = CODES[i] ^ CODES[j]
        # (neither: they may be on each other while one is already where it is to be and the other is not)
        out[p] = mix(o) if three and not two else mix([j, i])
        if two and three:                               # both are to be seen, one above the other
            s = sum(cs[k][1] for k in o)
            y2, y3 = cs[i][1] + cs[j][1] >> 1, (s >> 2) + (s >> 4) + (s >> 6)
            y = y2 + y3 >> 1
            upper, lower = (mix([j, i]), mix(o)) if y2 < y3 else (mix(o), mix([j, i]))
            out[p] = lower if y < 1 else upper
            if 1 <= y < HIGH and len(splits) < 2 and not (splits and abs(y - splits[0][0]) < 4):
                # (two at most, inks.asm's dcsplit: the gathered five ask for more; not within 3 lines: the interrupts' order)
                splits.append([y, p, lower])
    return out, sorted(splits)


def picture(t):
    pts, behind = space(t)
    cs = [p and seen(p) for p in pts]
    return codes(cs), pens(t, cs, pts, behind), cs


def times():
    """the pictures' ticks"""
    return [*range(BEGIN, SLOW, EVERY), *range(SLOW, END, THEN)]


def inks_at(pens, y):
    """the line's 16 inks, as they are seen"""
    p = [q and tuple(v * 17 for v in q) for q in pens[0]]
    for at, n, q in pens[1]:
        if y >= at:
            p[n] = tuple(v * 17 for v in q)
    return p


def rgb(t, where=None):
    """the window as it is to be seen (the discs as they are at `where`)"""
    c, p = picture(where or t)[0], picture(t)[1]
    return [[ink[q] for q in r] for ink, r in ((inks_at(p, y), r) for y, r in enumerate(c))]


def words(name, v, form="defw"):
    return "".join(f"{name if i == 0 else ''}\t{form} " + ",".join(str(x) for x in v[i:i + 16]) + "\n" for i in range(0, len(v), 16))


def main():
    out, rest = pathlib.Path(sys.argv[1]), sys.argv[2:]
    if rest[0] == "code":
        raw = pathlib.Path(rest[1]).read_bytes()
        raw = raw[:LENS[0]] + raw[0x1000:0x1000 + LENS[1]]
        tn.put(pathlib.Path(rest[2]), tn.end_of(pathlib.Path(rest[2])), raw)
        return
    page, at = pathlib.Path(rest[0]), tn.end_of(pathlib.Path(rest[0]))
    num = page.stem.split("_")[-1]
    (out / "discs.inc").write_text("; by poc/discs/discs.py\n" + "".join(f"{k} equ {v}\n" for k, v in dict(
        DCWIDE=WIDE, DCHIGH=HIGH, TOP=TOP, CX=CX, CY=CY, RMIN=RMIN, RMAX=RMAX, DCF=F, DCEVERY=EVERY, DCSLOW=SLOW, DCTHEN=THEN, DCFLASH=FLASH, DCTEAL=TEAL, DCBEGIN=BEGIN, DCSIT=SIT,
        DCRING=RING, DCOFF=OFF, DCGREY=GREY, DCEND=END, DCKMIN=KMIN, DCDEEP=DEEP, DCTHROUGH=THROUGH, NEARER=NEARER, NEAREST=NEAREST, DCNEAR=14, DCSPARE=200,
        ).items()))
    (out / "dischead.inc").write_text(f"; by poc/discs/discs.py\nDCAT equ {0xC000 + at}\nDCPG equ {0x80 + pmap.pg(1, 2, int(num))}\nDCLEN1 equ {LENS[0]}\nDCLEN2 equ {LENS[1]}\n")
    rows, pairs = [], []
    for k, (x, z) in enumerate(((0, 1), (-2, 4), (-5, 7), (5, 7), (2, 4))):
        rows.append(f"\tdefb {START[k]}\n\tdefw {(x > 0) * KEYS[0][abs(x)] - (x < 0) * KEYS[0][abs(x)]},{KEYS[0][z]}\n")
    two = [(j, i) for i in range(5) for j in range(i)]
    for j, i in two:
        o = [k for k in range(5) if k not in (i, j)]
        pairs += [8 * j, 8 * i, two.index((j, i)), *(two.index(q) for q in ((o[0], o[1]), (o[0], o[2]), (o[1], o[2]))), 8 * j, 8 * i, *(8 * k for k in o), 2 * (CODES[i] ^ CODES[j])]
    (out / "disdata.inc").write_text(
        "; by poc/discs/discs.py\n" + words("dcsine:", SIN, "defb") + words("dcgreen:", GREENS, "defb") + "dcrow:\n" + "".join(rows) + words("dcdrop:", DROP)
        + words("dckeys:", sum(KEYS, [])) + words("dcangle:", [(k * 256 + 2) // 5 for k in range(5)], "defb")
        + words("dcbase:", [c >> s & 15 for c in INKS for s in (8, 4, 0)], "defb") + words("dcpairs:", pairs, "defb"))


if __name__ == "__main__":
    main()
