#!/usr/bin/env python3
"""Part 2's twelfth scene: a teal disc, uncovered from below; it shrinks, lines grow out of it on all sides, turning in space, and beat with the tune;
at last it sinks out of the picture.  ball.py OUT head PAGE N: where in the page, the N-th, the code will be; ball.py OUT PAGE OUTLINES STEPS...: the list of pictures
and the tables; in another page the disc's outlines, in others its two largest steps as code; ball.py OUT code RAW PAGE: the code.
The model draws as the Z80 does, bit for bit (tools/test_ball.py compares)."""
import math
import pathlib
import random
import re
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "cart"))
import pmap  # noqa: E402  (disk 1 block 2's pages: the cart's)

sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tunnel"))
import tunnel as tn  # noqa: E402

BEGIN, WHOLE, SHRINK, LINES, BEAT, LARGE, SINK, TALL, END = 9800, 9918, 10230, 10364, 10728, 11516, 11892, 12048, 12240
MX, MY = 144, 104                                       # the middle, in the window's 288 x 224 points
STRIDE, HIGH = 72, 224
DOWN = 32                                               # from TALL on the window begins so many lines lower, in rows of 64 bytes, and ends with the picture
MOST = 26                                               # lines
AMP = 336                                               # the sine's: 336 / 32 is half a point's 256th for a corner 12.2 long
LEN, LEN2 = 0x0D80, 0x0680                              # room for the code's two pieces
# the radius, every fourth tick of the beat's 48; on its way at the beginning and at the end; the middle's line while it sinks (all measured)
PULSE = None  # ASSET REMOVED: the ball's radius on the beat (Kefrens' Desert Dream; see MISSING.md)
SMALLER = None  # ASSET REMOVED: the ball's size as it goes (Kefrens' Desert Dream; see MISSING.md)
FARTHER = None  # ASSET REMOVED: the ball's size as it flies off (Kefrens' Desert Dream; see MISSING.md)
SINKING = None  # ASSET REMOVED: the ball's sinking (Kefrens' Desert Dream; see MISSING.md)
TEAL, MAGENTA, FAINT = (0, 7, 8), (13, 0, 13), (5, 8, 10)


def between(keys, t):
    if t <= keys[0][0]:
        return keys[0][1]
    for (a, x), (b, y) in zip(keys, keys[1:]):
        if t < b:
            return x + (y - x) * (t - a) / (b - a)
    return keys[-1][1]


def radius(t):
    if t < LINES:
        return round(between(SMALLER, t))
    if t < BEAT:
        return 23
    if t < LARGE:
        k = (t - BEAT) % 48
        if t >= LARGE - 4:
            return 54
        return round(between([(4 * n, r) for n, r in enumerate(PULSE)] + [(48, PULSE[0])], k))
    return round(between(FARTHER, t))


def pictures():
    """[(tick, radius, the lines' length, the middle's line, the disc's first line, lines)]"""
    out, t = [], BEGIN
    while t < END:
        r = radius(t)
        top = round(between([(BEGIN, MY + 68), (WHOLE, MY - 68)], t)) if t < WHOLE else 0
        top &= -2
        n = 0 if t < LINES else min(FULL, 4 + (t - LINES) // 10) if t < BEAT else FULL if t < LARGE else BIG
        out.append((t, r, int(2.5 * r - 7), MY + round(between(SINKING, t)) - (DOWN if t >= TALL else 0), top, n))
        t += 2 if t < WHOLE else 78 if t < SHRINK else 2 if t < LINES else EVERY
    return out


FULL, BIG, EVERY = 26, 22, 4

# ---- the triangle that flashes about the disc before the lines (the original's: measured in the recording, magenta, 474.04 s on)
TRION, TROFF = 9940, 10196                              # in both screens, its pens hidden; out again (the disc stands still: 9918 to 10230)
FLASH0, FLASHES = 9982, (0, 12, 192, 204)
TRCODE = 280                                            # room for its code (ball.asm's trrom), after the lists               # on for 6 ticks from FLASH0 + each
TRTIP, TRBASE, TRLEFT = -24, 173, 16                    # its tip's line (above the window: sprites), its base's line, the base's left end


def triangle():
    """its points {(x, y)} in the window's (y < 0: above it, the sprites')"""
    k = (MX - .5 - TRLEFT) / (TRBASE - TRTIP)
    out = set()
    for y in range(TRTIP, TRBASE):
        x = int(MX - .5 - (y - TRTIP) * k)
        out |= {(x, y), (2 * MX - 1 - x, y)}
    return out | {(x, TRBASE) for x in range(TRLEFT, 2 * MX - TRLEFT)}


def flash(t):
    u = t - FLASH0
    return any(0 <= u - f < 6 for f in FLASHES)


TRSPR = [(MX - 16 + 16 * (n & 1), TRTIP + 16 * (n >> 1)) for n in range(4)]   # the tip's four sprites: x (window points), line
TRUP = 24       # while the triangle is in, the window starts 3 rows higher, those rows black: the ASIC shows no sprite in the border (HW-139)
assert -TRUP <= TRTIP


# ---- the Z80's arithmetic
def sine():
    return [round(AMP * math.sin(math.pi * k / 256)) for k in range(512)]


SIN = sine()
LOG = [0] + [round(34 * math.log2(n)) for n in range(1, 176)]
EXP = [min(255, round(256 * 2 ** (-n / 34))) for n in range(256)]


def directions():
    """corners of a lattice, all 12.1 to 12.3 from its middle, spread by chance as the original's are"""
    rng = random.Random(1993)
    all_ = [(a, b, c) for a in range(-12, 13) for b in range(-12, 13) for c in range(-12, 13) if 146 <= a * a + b * b + c * c <= 152]
    rng.shuffle(all_)
    out = []
    for d in all_:                                      # not two in nearly the same direction
        if all(sum(x * y for x, y in zip(d, e)) < 138 for e in out):
            out.append(d)
        if len(out) == MOST:
            return out


DIRS = directions()


def matrix(t):
    s, u = (lambda a: SIN[a & 511]), t - 10380
    c = lambda a: s(a + 128)
    a, b, g = 6 - u, 420 + u, 404 + 4 * u
    # products of two and of three as sums
    sc = lambda p, q: s(p + q) + s(p - q)               # 2 sin p cos q
    ss = lambda p, q: c(p - q) - c(p + q)
    cc = lambda p, q: c(p - q) + c(p + q)
    m = [cc(b, g) >> 1, -sc(g, b) >> 1, s(b)]
    # sin a sin b cos g: sin a sin b = (cos(a-b) - cos(a+b)) / 2
    p, q = a - b, a + b
    m += [2 * sc(g, a) + cc(p, g) - cc(q, g) >> 2, 2 * cc(a, g) - sc(g, p) + sc(g, q) >> 2, -sc(a, b) >> 1]
    # cos a sin b = (sin(a+b) - sin(a-b)) / 2
    m += [2 * ss(a, g) - sc(q, g) + sc(p, g) >> 2, 2 * sc(a, g) + ss(q, g) - ss(p, g) >> 2, cc(a, b) >> 1]
    return m


def ends(t, length, n):
    """[(x, y, z)]: the lines' outer ends, from the middle"""
    m, res = matrix(t), []
    sc = lambda v: (abs(v) * length >> 5) * (1 if v >= 0 else -1)
    st = [sc(v) for v in m[:6]]
    dz = [v + (v >> 1) + (v >> 3) + (v >> 4) for v in m[6:]]
    for d in DIRS[:n]:
        x, y = (sum(st[3 * r + i] * d[i] for i in range(3)) + 64 >> 7 for r in (0, 1))
        res.append((x, y, sum(dz[i] * d[i] >> 8 for i in range(3))))
    return res


def shown(z):
    """how much of a line is seen, from its outer end, in 256ths: half of it in front; behind only what is beside the disc"""
    if z >= 0:
        return 132
    s = min(1, abs(z) / 64)
    return max(0, min(132, 256 - math.ceil(256 * .46 / math.sqrt(max(1e-9, 1 - s * s)))))


def line(x, y, z, cy):
    """its points, from the outer end on"""
    ax, ay = abs(x), abs(y)
    big, small = max(ax, ay), min(ax, ay)
    if not big:
        return []
    frac = EXP[LOG[big] - LOG[small]] if small else 0   # within 1 in 100 of small * 256 / big
    n = big * SHOWN[z & 127] >> 8
    px, py, dx, dy = MX + x, cy + y, -1 if x > 0 else 1, -1 if y > 0 else 1
    if x == 0:
        dx = 1
    if y == 0:
        dy = 1
    out, b = [], 128
    for _ in range(n):
        if 0 <= px < 2 * MX and 0 <= py < HIGH:
            out.append((px, py))
        b += frac
        c, b = b >> 8, b & 255
        if ay >= ax:
            py += dy
            px += dx * c
        else:
            px += dx
            py += dy * c
    return out


SHOWN = [shown(z if z < 64 else z - 128) for z in range(128)]


def disc(r, cy, top):
    """half its width at each line"""
    w = [0] * HIGH
    d, half = r, r
    for k in range(r):
        if k:
            d -= 2 * k
            while d <= 0:
                half -= 1
                d += 2 * half
        for y in (cy + k, cy - 1 - k):
            if top <= y < HIGH:
                w[y] = half
    return w


def picture(p):
    """the window's lines, two bits a point"""
    t, r, length, cy, top, n = p
    rows = [[2 if abs(2 * x + 1 - 2 * MX) < 2 * w else 0 for x in range(2 * MX)] for w in disc(r, cy, top)]
    for e in ends(t, length, n):
        for x, y in line(*e, cy):
            rows[y][x] |= 1
    if TRION <= t < TROFF:
        for x, y in triangle():
            if y >= 0:
                rows[y][x] |= 1
    return rows


def trlists():
    """the triangle's three lists of (offset, value), ended by 0xFF: into the ASIC's page (sprites, hidden pens), into a screen (bytes of
    the disc and the triangle; out again: and 0x0F), out of the ASIC's page"""
    put = lambda o, v: bytes([o & 255, o >> 8, v])
    pen = lambda o, c: put(o, word(c) & 255) + put(o + 1, word(c) >> 8)
    on = b""
    for n, (x, y) in enumerate(TRSPR):
        for u, v in triangle():
            if x <= u < x + 16 and y <= v < y + 16 and v < 0:
                on += put(n * 256 + (v - y) * 16 + u - x, 1)
        sx, sy = 2 * x, y + TRUP
        on += b"".join(put(0x2000 + 8 * n + i, b) for i, b in enumerate((sx & 255, sx >> 8, sy & 255, sy >> 8, 9)))     # x2 across, x1 down
    on += pen(0x2402, (0, 0, 0)) + pen(0x2406, TEAL) + pen(0x2422, (0, 0, 0))
    rows = picture((TRION, 68, 0, MY, 0, 0))
    plain = [[2 if abs(2 * x + 1 - 2 * MX) < 2 * w else 0 for x in range(2 * MX)] for w in disc(68, MY, 0)]
    scr = b""
    for y in range(HIGH):
        p, q = packed(plain[y]), packed(rows[y])
        scr += b"".join(put((y >> 3) * STRIDE + (y & 7) * 0x800 + b, q[b]) for b in range(STRIDE) if p[b] != q[b])
    off = pen(0x2402, MAGENTA) + pen(0x2406, FAINT) + b"".join(put(0x2004 + 8 * n, 0) for n in range(4))
    return [d + b"\0\xFF" for d in (on, scr, off)]


def stride(p):
    return 64 if p[0] >= TALL else STRIDE


def places(raw):
    """where the lines' code has to be another for rows of 64 bytes: [(address, byte)]"""
    out = []
    for pattern, at, new in ((rb"\x7D\xC6\xB8\x6F\x7C\xCE[\x37\x3F]\x67", 2, 0xC0), (rb"\x7D\xC6\x48\x6F\x7C\xCE\xC8\x67", 2, 0x40),
                             (rb"\xE6\x07\xFE\x07\x20.\x7D\xFE\x98", 3, 6), (rb"\xE6\x07\xFE\x07\x20.\x7D\xFE\x98", 8, 0xC0),
                             (rb"\x2A..\x26\x01\x7E\x24\x66", 4, 0x1A)):
        found = [m.start() for m in re.finditer(pattern, raw[:LEN], re.S)]
        assert len(found) == {0x1A: 1}.get(new, 10), (pattern, len(found))
        out += [(0x8000 + f + at, new) for f in found]
    return out


def packed(row):
    """as mode 1 has it"""
    return bytes(sum((p & 1) << 7 - i | (p >> 1) << 3 - i for i, p in enumerate(row[x:x + 4])) for x in range(0, len(row), 4))


def data():
    """the pictures, four bytes each: ticks from the one before, radius, the middle's line, lines or 128 + the disc's first line / 2; the sine's first
    quarter; what is seen of a line; the directions, as offsets in the tables of multiples; the way back from logarithms, and they"""
    out, last = b"", BEGIN
    for t, r, length, cy, top, n in pictures():
        out += bytes([t - last, r, cy, 128 | top >> 1 if top else n | (64 if t >= TALL else 0)])
        last = t
    dirs = bytes(v + 12 for d in DIRS[:MOST] for v in d)
    return out + bytes([0, 0]), b"".join(bytes([v & 255, v >> 8]) for v in SIN[:129]), bytes(SHOWN), dirs, bytes(EXP + LOG)


# the beat's two largest steps, (radius on this screen, the next one, screen): even with the outlines ready too slow to work out, so the cartridge has
# the code that writes their bytes, in as many pieces as its pages' ends have room for
STEPS = [(44, 63, 0), (36, 54, 1)]


def runs(old, new, screen):
    """the changed bytes, a piece of code for each run of them in a line; A = 0x0F"""
    a, b = disc(old, MY, 0), disc(new, MY, 0)
    look = lambda w: [[2 if abs(2 * x + 1 - 2 * MX) < 2 * v else 0 for x in range(2 * MX)] for v in w]
    for y, (p, q) in enumerate(zip(look(a), look(b))):
        p, q, x = packed(p), packed(q), 0
        while x < STRIDE:
            if p[x] == q[x]:
                x += 1
                continue
            to = (0x4000, 0xC000)[screen] + (y >> 3) * STRIDE + (y & 7) * 0x800 + x
            out = bytearray([0x21, to & 255, to >> 8])                                          # ld hl,nn
            while True:
                out += bytes([0x77]) if q[x] == 0x0F else bytes([0x36, q[x]])                   # ld (hl),a / ld (hl),n
                x, to = x + 1, to + 1
                if x == STRIDE or p[x] == q[x]:
                    break
                out += bytes([0x2C if to & 255 else 0x23])                                      # inc l / inc hl
            yield bytes(out)


def pieces(step, rooms):
    """the step's code, cut to the rooms: [(which room, code)]"""
    out, k = [(0, b"\x3E\x0F")], 0                                                              # ld a,0x0F
    for r in runs(*step):
        if len(out[-1][1]) + len(r) + 2 > rooms[k]:
            k += 1
            out.append((k, b"\x3E\x0F"))
        out[-1] = (k, out[-1][1] + r)
    return [(k, c + b"\xC9") for k, c in out]


def outlines():
    """(the smallest radius, half the widths from the middle on, for each radius)"""
    rs = [p[1] for p in pictures()]
    return min(rs), [bytes(disc(r, MY, 0)[MY:MY + r]) for r in range(min(rs), max(rs) + 1)]


def word(c):
    return c[1] << 8 | c[0] << 4 | c[2]


def main():
    out, rest = pathlib.Path(sys.argv[1]), sys.argv[2:]
    if rest[0] == "code":
        raw = pathlib.Path(rest[1]).read_bytes()
        raw, rom = raw.split(b"TRIROM")                 # the triangle's code, after its lists
        assert len(rom) <= TRCODE, len(rom)
        e = dict(re.findall(r"^(\w+) equ (\d+)$", (out / "ball.inc").read_text(), re.M))
        trpage = next(pathlib.Path(n) for n in rest[3:] if pathlib.Path(n).stem[4:] == str(int(e["BLTRPG"]) - 0x80))
        tn.put(trpage, int(e["BLTRCODE"]) - 0xC000, rom)
        assert len(raw) <= LEN + LEN2, len(raw)
        table = b"".join(a.to_bytes(2, "little") + bytes([v]) for a, v in places(raw)) + b"\0\0"
        at = raw.index(b"PLACES")
        raw = raw[:at] + table + raw[at + len(table):]
        pathlib.Path(rest[1]).write_bytes(raw)
        page = pathlib.Path(rest[2])
        at = tn.end_of(page)
        tn.put(page, at, raw)
        return
    if rest[0] == "head":                               # where the code will be
        code = pathlib.Path(rest[1])
        (out / "ballhead.inc").write_text(f"; by poc/ball/ball.py\nBLPG equ {0x80 + pmap.pg(1, 2, int(rest[2]))}\nBLAT equ {0xC000 + tn.end_of(code)}\nBLLEN equ {LEN}\nBLLEN2 equ {LEN2}\nBLMORE equ 0x9980\n")
        return
    page = pathlib.Path(rest[0])
    at, e = tn.end_of(page), {}
    for name, d in zip(("PICS", "SINE", "SEEN", "DIRS", "LOGS"), data()):
        tn.put(page, at, d + b"\xFF")                   # (its end is not empty, for the next one)
        e["BL" + name], e["BLN" + name] = 0xC000 + at, len(d)
        at += len(d) + 1
    e.update(BLDPG=0x80 + pmap.pg(1, 2, int(page.stem.split("_")[-1])), BLBEGIN=BEGIN, BLEND=END, BLMOST=MOST, BLTEAL=word(TEAL), BLMAG=word(MAGENTA), BLFAINT=word(FAINT))
    into = pathlib.Path(rest[1])
    at, (least, outs) = tn.end_of(into), outlines()
    first, index = 0xC000 + at + 2 * len(outs), b""
    for o in outs:
        index += first.to_bytes(2, "little")
        first += len(o)
    tn.put(into, at, index + b"".join(outs) + b"\xFF")
    e.update(BLPPG=0x80 + pmap.pg(1, 2, int(into.stem[4:])), BLPROF=0xC000 + at, BLLEAST=least, BLMY=MY)
    steps, beat, left = "", [p for p in pictures() if p[0] < LARGE], [pathlib.Path(n) for n in rest[2:]]
    for old, new, screen in STEPS:
        assert {i & 1 for i in range(2, len(beat)) if (beat[i - 2][1], beat[i][1]) == (old, new)} == {screen}
        for k, code in pieces((old, new, screen), [0x4000 - tn.end_of(n) - 1 for n in left]):
            at = tn.end_of(left[k])
            tn.put(left[k], at, code + b"\xFF")
            steps += f"        defb {old},{new},{0x80 + pmap.pg(1, 2, int(left[k].stem[4:]))}\n        defw {0xC000 + at}\n"
            print(f"ball: from {old} to {new}: {len(code)} bytes in {left[k].name}")
    tr = trlists()
    for page in left:
        at = tn.end_of(page)
        if at + sum(map(len, tr)) + 16 + TRCODE <= 0x4000:
            for name, d in zip(("BLTRON", "BLTRSCR", "BLTROFF"), tr):
                tn.put(page, at, d + b"\xFF")
                e[name], at = 0xC000 + at, at + len(d) + 1
            e["BLTRPG"], e["BLTRCODE"] = 0x80 + pmap.pg(1, 2, int(page.stem[4:])), 0xC000 + (at + 8 & ~7)
            assert at + 8 + TRCODE <= 0x4000
            print(f"ball: the triangle: {[len(d) for d in tr]} bytes in {page.name}")
            break
    else:
        raise SystemExit("ball: no room for the triangle")
    e.update(BLTRIN=TRION, BLTROUT=TROFF, BLFLASH0=FLASH0)
    (out / "ballstep.inc").write_text("; by poc/ball/ball.py\n" + steps + "        defb 0,0\n")
    (out / "ball.inc").write_text("; by poc/ball/ball.py\n" + "".join(f"{k} equ {v}\n" for k, v in e.items()))
    print(f"ball: {len(pictures())} pictures, {[len(d) for d in data()]} bytes")


if __name__ == "__main__":
    main()
