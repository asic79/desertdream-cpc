#!/usr/bin/env python3
"""Part 2's eleventh scene, the white cog: it grows teeth, spins up, gets smaller and turns over, flies past the eye, a burst of stray memory, away.
cog.py OUT PAGE: the page with the list of what to draw, where the cog is at each time (path.txt, from the recording), the inks;
cog.py OUT code RAW PAGE: the code behind them.  The model draws as the Z80 does, bit for bit (tools/test_medal.py compares)."""
import math
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "cart"))
import pmap  # noqa: E402  (disk 1 block 2's pages: the cart's)

sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tunnel"))
import tunnel as tn  # noqa: E402

BEGIN, TEETH, SPIN, ONE, AWAY, FLY, BURST, WHITE, GREY, GONE, END = 9062, 9092, 9148, 9273, 9296, 9492, 9522, 9594, 9598, 9640, 9658
OUTER, INNER, STEEP = 110.5, 79.5, 1.0                  # radii in the recording's points; a tooth's steep side in degrees
FOCAL, NEAR = 360., 15.
CX, CY = 71 * 256, 112 * 256                            # the middle in the window: pixels of mode 0 (two points wide), lines
LOW, MID, HIGHB = 0x00, 0x40, 0xC0                      # the three screens
SHIFT = {LOW: 0x58, MID: 0, HIGHB: 0}                   # where the window begins in them: the first one's gap has the interrupt's 0x38
STRIDE, LINES = 72, 224
LEN = 0x0B00                                            # room for the code
NOISE = 0x03                                            # the bits of pen 8


# ---- the Z80's arithmetic
def s16(v):
    return (v + 32768 & 65535) - 32768


def ring(f0, f1):
    """24 values a twelfth of half a turn apart, from the first two: 2 cos 15 is 2 - 1/16 - 1/256 - 1/512"""
    r = [s16(f0), s16(f1)]
    while len(r) < 12:
        f = r[-1]
        r.append(s16(2 * f - r[-2] - (f >> 4) - (f >> 8) - (f >> 9) - 1))
    return r + [s16(-v) for v in r]


def seeds(fn):
    """the two first values with the smallest errors later on"""
    want = [fn(k) * 256 for k in range(12)]
    best = None
    a, b = round(want[0]), round(want[1])
    for i in range(-24, 25, 4):
        for j in range(-24, 25, 4):
            e = max(abs(x - y) for x, y in zip(ring(a + i, b + j), want))
            if best is None or e < best[0]:
                best = e, a + i, b + j
    return best[1:]


def corners(rec):
    """a record's corners: [(x, 8 bits behind the point; line)]"""
    if rec[0] == "list":
        return rec[1]
    s = rec[1]
    xo, yo, xi, yi = (ring(*s[k:k + 2]) for k in (0, 2, 4, 6))
    out = []
    for k in range(24):
        for x, y in ((xo, yo), (xi, yi)):
            out.append((x[k] + CX & 65535, (y[k] + CY + 128 & 65535) >> 8))
    return out


def edges(pts):
    """{line: [pixels]}, as the Z80 steps"""
    for (xa, ya), (xb, yb) in zip(pts, pts[1:] + pts[:1]):
        if ya == yb:
            continue
        if ya > yb:
            xa, ya, xb, yb = xb, yb, xa, ya
        n = yb - ya
        step = abs(xb - xa) // n
        step = -step if xb < xa else step
        x = xa + 128
        for y in range(ya, yb):
            yield y, (x & 65535) >> 8
            x += step


# ---- where it is
def path():
    """[(tick, spin, turn, tilt, distance, x, y)]"""
    return [tuple(map(float, r.split())) for r in (HERE / "path.txt").read_text().split("\n") if r and r[0] != "#"]


def pose(t, rows=[]):
    if not rows:
        rows += path()
    t = min(max(t, rows[0][0]), rows[-1][0])
    k = next(k for k in range(len(rows) - 1) if t <= rows[k + 1][0])
    a, b = rows[k], rows[k + 1]
    u = (t - a[0]) / (b[0] - a[0])
    return [p + u * (q - p) for p, q in zip(a[1:], b[1:])]


def flat(spin, inner=INNER, scale=1., turn=0., tilt=0.):
    """a record: the cog without perspective; spin, turn, tilt in degrees"""
    ca, sa, cb = math.cos(math.radians(turn)), math.sin(math.radians(turn)), math.cos(math.radians(tilt))
    sb, s = math.sin(math.radians(tilt)), []
    thin = 1.5 / (scale * OUTER / 2)                    # edge on: no thinner than three pixels, or it falls apart in steps and dots (HW-121)
    if abs(ca) < thin:
        ca = math.copysign(thin, ca)
    for r, o in ((OUTER, 0), (inner, STEEP)):
        ang = lambda k: math.radians(spin + o + 15 * k)
        s += seeds(lambda k: scale * r * (math.cos(ang(k)) * ca + math.sin(ang(k)) * sb * sa) / 2)
        s += seeds(lambda k: scale * r * math.sin(ang(k)) * cb)
    return "flat", s


def clip(p):
    """a polygon in (pixels, lines) cut to the window's lines, its sides pushed to the window's"""
    for lim, sign in ((0, 1), (LINES, -1)):
        out = []
        for a, b in zip(p[-1:] + p[:-1], p):
            ia, ib = sign * (a[1] - lim) >= 0, sign * (b[1] - lim) >= 0
            if ia != ib:
                out.append((a[0] + (b[0] - a[0]) * (lim - a[1]) / (b[1] - a[1]), lim))
            if ib:
                out.append(b)
        p = out
        if not p:
            return p
    for lim, sign in ((0, 1), (144, -1)):               # (a corner where an edge leaves, then along the side)
        out = []
        for a, b in zip(p[-1:] + p[:-1], p):
            ia, ib = sign * (a[0] - lim) >= 0, sign * (b[0] - lim) >= 0
            if ia != ib:
                out.append((lim, a[1] + (b[1] - a[1]) * (lim - a[0]) / (b[0] - a[0])))
            out.append(b if ib else (lim, b[1]))
        p = out
    q = [(min(round(x * 256), 144 * 256 - 1 if x < 144 else 144 * 256), int(y + .5)) for x, y in p]
    out = []
    for k, c in enumerate(q):                           # no corner twice, none in the middle of a side
        a, b = q[k - 1], q[(k + 1) % len(q)]
        if c != a and not (a[0] == c[0] == b[0] and c[0] in (0, 144 * 256)):
            out.append(c)
    return out


def near(t, dx=0., n=None):
    """a record: the cog in perspective, cut to the window; n: the n-th picture from BURST on.  These are so far apart that at its own speed the teeth
    would come to lie nearly where the others were, and it would seem to stand (HW-121): a third of a tooth each, that is seen to turn"""
    spin, turn, tilt, dist, x, y = pose(t)
    if n is not None:
        spin = pose(BURST)[0] - 5 * (n + 1)
    a, b = math.radians(turn), math.radians(tilt)
    p = []
    for k in range(48):
        r, th = (INNER if k & 1 else OUTER), math.radians(spin + 15 * (k // 2) + (STEEP if k & 1 else 0))
        u, v = r * math.cos(th), r * math.sin(th)
        Y, Z = v * math.cos(b), v * math.sin(b)
        X, Z = u * math.cos(a) + Z * math.sin(a), Z * math.cos(a) - u * math.sin(a)
        p.append((X + x, Y + y, dist + Z))
    q = []
    for a, b in zip(p[-1:] + p[:-1], p):                # nothing behind the eye
        if (a[2] < NEAR) != (b[2] < NEAR):
            u = (NEAR - a[2]) / (b[2] - a[2])
            q.append(tuple(i + u * (j - i) for i, j in zip(a, b)))
        if b[2] >= NEAR:
            q.append(b)
    return "list", clip([(CX / 256 + (FOCAL * x / z + dx) / 2, CY / 256 + FOCAL * y / z) for x, y, z in q])


def triangles(x0, y0, wide=139, high=228):
    """some of the stray memory: triangles on their bases, points up"""
    out = []
    for y in (y0 - high, y0):
        for x in range(x0 - wide, x0 + 3 * wide, wide):
            q = clip([(x, y), (x + wide * .4, y + high), (x - wide * .4, y + high)])
            if len(q) > 2 and len({p[0] for p in q}) > 1 and len({p[1] for p in q}) > 1:
                out.append(("list", q))
    return out


# ---- what to draw: (free from, screen, noise?, [(pens, record)])
def growth(first):
    """15 cogs in each other, the inner radius a point less each: pen n is inside the first n"""
    return [((n - 1) ^ n, flat(angle(SPIN), OUTER - (first + n - 1) * (OUTER - INNER) / 29)) for n in range(1, 16)]


def angle(t, rows=[]):
    """while it spins up (spin.txt)"""
    if not rows:
        rows += [tuple(map(float, r.split())) for r in (HERE / "spin.txt").read_text().split("\n") if r and r[0] != "#"]
    a = [r for r in rows if r[0] <= t]
    b = [r for r in rows if r[0] > t]
    if not a or not b:
        return (a[-1:] or b)[0][1]
    (ta, pa), (tb, pb) = a[-1], b[0]
    return pa + (pb - pa) * (t - ta) / (tb - ta)


# the pictures of its way, four in a screen: (first tick, ticks between them); the three screens in turn, two of them ahead of what is seen
STEPS = [(AWAY, 4), (AWAY + 16, 3), (AWAY + 52, 2), (9476, 3), (BURST - 4, 2)]
EXIT = 4
BURSTS = 18                                             # ticks for three pictures of the burst


def times():
    t, out = AWAY, []
    while t < BURST:
        out.append(t)
        t += [s for a, s in STEPS if t >= a][-1]
    assert t == BURST and len(out) % 4 == 0, (t, len(out))
    return out


def script():
    """(jobs, shows): shows are (tick, screen, inks)"""
    jobs, shows = [], []
    jobs += [(0, LOW, 0, growth(0)), (0, MID, 0, growth(15))]
    for n in range(0, 30):
        t = TEETH + 2 * n
        if t < SPIN:
            shows.append((t, LOW if n < 15 else MID, grow(n % 15 + 1)))
    shows.insert(0, (BEGIN, LOW, grow(1)))
    first = angle(SPIN)
    turn = lambda q: [(1 << k, flat(first + 1.25 * (q + 3 * k))) for k in range(4)]
    mid = TEETH + 30
    jobs += [(BEGIN, HIGHB, 0, turn(1)), (mid + 1, LOW, 0, turn(0)), (SPIN + 1, MID, 0, turn(2))]
    last, spun = None, None
    for t in range(SPIN, AWAY):
        if t < ONE:
            n = round((angle(t) - first) / 1.25)
            if n % 3 == 2 and t < SPIN + 25:            # (that screen is not there yet)
                n += 1 if (angle(t) - first) / 1.25 > n else -1
            spun = n
        else:
            spun = spun + 3 if spun % 3 == 0 else spun + 3 - spun % 3
        if spun != last:
            shows.append((t, [LOW, HIGHB, MID][spun % 3], plane(1 << spun % 12 // 3)))
            last = spun
    spin, when = first + 1.25 * spun, times()
    scr, free = [HIGHB, MID, LOW], [ONE, ONE] + [t + 1 for t in when[::4]]
    for k in range(0, len(when), 4):
        s, recs = scr[k // 4 % 3], []
        for n, t in enumerate(when[k:k + 4]):
            spin += 6
            if t < FLY:
                _, a, b, d, _, _ = pose(t)
                recs.append((1 << n, flat(spin, scale=FOCAL / d, turn=a, tilt=b)))
            else:
                recs.append((1 << n, near(t)))
            shows.append((t, s, plane(1 << n)))
        assert s != LOW or not any(y > 216 and x < 32 * 256 for _, q in recs for x, y in corners(q))    # (there the last row is not in one piece)
        jobs.append((free[k // 4], s, 0, recs))
    free = {HIGHB: when[-8] + 1, MID: when[-4] + 1}
    assert len(when) // 4 % 3 == 0                      # the last one was LOW: from now on only the two others, they are in one piece
    nxt = HIGHB
    for k, t in enumerate(range(BURST, WHITE, BURSTS)):
        kind = k % 3
        recs = [(1 << j, near(t + (2 * j + 1) * BURSTS // 6, n=3 * k + j)) for j in range(3)]
        if kind == 2:                                   # itself, beside itself
            recs += [(8, near(t + 9, 110, n=3 * k))]
        else:
            x = 30 + 47 * k % 139
            recs += [(8, q) for q in triangles(x, 60 + 31 * k % 100) + (triangles((x + 70) % 139, 30 + 53 * k % 100) if kind else [])]    # (the noise takes its time)
        jobs.append((free[nxt], nxt, int(kind == 0), [(m, r) for m, r in recs if len(r[1]) > 2]))
        for u in range(t, t + BURSTS, 2):
            shows.append((u, nxt, stray((u - BURST) // 2, 1 << (u - t) // (BURSTS // 3))))
        nxt = {HIGHB: MID, MID: HIGHB}[nxt]
        free[nxt] = max(free[nxt], t + 1)
    shows.append((WHITE, None, tuple([(15, 15, 15)] * 17)))
    t, n0 = GREY, 3 * (WHITE - BURST) // BURSTS
    while t < GONE:
        recs = [(1 << n, near(t + EXIT * n, n=n0 + n + (t - GREY) // EXIT)) for n in range(4) if t + EXIT * n < GONE]
        jobs.append((free[nxt], nxt, 0, [(m, r) for m, r in recs if len(r[1]) > 2]))
        for n in range(4):
            if t + EXIT * n < GONE:
                shows.append((t + EXIT * n, nxt, plane(1 << n, grey(t + EXIT * n))))
        nxt = {HIGHB: MID, MID: HIGHB}[nxt]
        free[nxt] = t + 1
        t += 4 * EXIT
    while t < END:
        shows.append((t, None, tuple([(grey(t),) * 3] * 17)))
        t += 4
    return jobs, shows


def grey(t):
    return max(0, 14 - int(t - GREY) // 4)


# ---- the inks: 16 pens and the border, (r, g, b)
def grow(n):
    return tuple([(15,) * 3 if p >= n else (0,) * 3 for p in range(16)] + [(0,) * 3])


def plane(bit, ground=0):
    return tuple([(15,) * 3 if p & bit else (ground,) * 3 for p in range(16)] + [(ground,) * 3])


def stray(k, bit):
    """the burst's every second tick: the cog black, the other plane yellow or teal, in turn"""
    ground = (4 + 8 * (k & 1), k // 4, (2, 6, 10, 14)[k % 4])
    other = (0, 10, 10) if k & 1 else (10, 10, 0)
    return tuple([((10, 10, 10) if p & 8 else (0, 0, 0)) if p & bit else other if p & 8 else ground for p in range(16)] + [ground])


# ---- the screens
def address(s, row, left):
    a = SHIFT[s] + STRIDE * row + left
    return (s << 8) + (a - 0x800 if a >= 0x800 else a)


def extent(recs):
    """(left byte, how many, first line, end), an even number of bytes"""
    p = [c for _, r in recs for c in corners(r)]
    if not p:
        return None
    a, b = min(x + 128 >> 9 for x, _ in p), min(max(x + 128 >> 9 for x, _ in p), 71)
    a &= -2
    return a, (b + 2 & -2) - a, min(y for _, y in p), max(y for _, y in p)


def boxes(s, e):
    """as the Z80 wants them: (first row, rows, left, bytes); in the first screen the last row wraps at its 16th byte"""
    a, n, y, z = e
    y, z = y >> 3, z + 7 >> 3
    if s != LOW or z < 28:
        return [(y, z - y, a, n)]
    out = [(y, 27 - y, a, n)] if y < 27 else []
    if a < 16:
        assert n + a > 16
        return out + [(27, 1, a, 16 - a), (27, 1, 16, a + n - 16)]
    return out + [(27, 1, a, n)]


WHOLE = (0, 72, 0, 224)


def rnd(v):
    return v * 5 + 0x3A35 & 65535


class Screens:
    """what the jobs draw"""

    def __init__(self):
        self.mem = {s: [bytearray(STRIDE) for _ in range(LINES)] for s in SHIFT}
        self.was = {s: WHOLE for s in SHIFT}
        self.seed = 0x1234

    def job(self, s, noise, recs):
        m, e = self.mem[s], extent(recs)
        if noise:
            e = WHOLE
        for k, (r, n, a, w) in enumerate(boxes(s, WHOLE if noise else self.was[s])):
            for y in range(8 * r, 8 * (r + n)):
                if noise:
                    self.seed = rnd(self.seed)
                    h, lo = (self.seed >> 8) & NOISE, self.seed & NOISE
                    m[y][a:a + w] = bytes([lo, h]) * (w // 2)
                else:
                    m[y][a:a + w] = bytes(w)
        for pens, rec in recs:
            both = sum(((pens & 1) << 7, (pens & 2) << 2, (pens & 4) << 3, (pens & 8) >> 2))
            both |= both >> 1
            for y, x in edges(corners(rec)):
                if x < 144:
                    m[y][x >> 1] ^= both & 0x55 if x & 1 else both
        for r, n, a, w in boxes(s, e) if e else []:
            for y in range(8 * r, 8 * (r + n)):
                c = 0
                if s == LOW and r == 27 and a == 16:    # (goes on from the piece before)
                    c = m[y][15]
                for x in range(a, a + w):
                    c = m[y][x] ^ (c & 0x55) * 3
                    m[y][x] = c
        self.was[s] = e or (34, 2, 0, 8)
        return m


def word(v):
    v &= 65535
    return bytes([v & 255, v >> 8])


def packed(jobs):
    """each job's bytes"""
    was, res = dict.fromkeys(SHIFT, WHOLE), []
    for free, s, noise, recs in jobs:
        new = WHOLE if noise else extent(recs) or (34, 2, 0, 8)
        bx = lambda e: b"".join(bytes(b) for b in boxes(s, e)) + b"\xFF"
        out = word(free) + bytes([s, noise]) + bx(WHOLE if noise else was[s])
        was[s] = new
        for pens, rec in recs:
            page = PAGES.index(pens)
            if rec[0] == "flat":
                out += bytes([page, 0]) + b"".join(map(word, rec[1]))
            else:
                assert 2 < len(rec[1]) < 60, len(rec[1])
                out += bytes([page, len(rec[1])]) + b"".join(word(x) + bytes([y]) for x, y in rec[1])
        res.append(out + b"\xFF" + bx(new))
    return res


def data():
    jobs, shows = script()
    out = b"".join(packed(jobs)) + word(0xFFFF)
    raw, where = out, {}
    for _, _, p in shows:
        if p not in where:
            where[p] = len(raw)
            raw += b"".join(bytes([r << 4 | b, g]) for r, g, b in p)
    sched, at = b"", None
    for t, s, p in shows:
        at = s if s is not None else at
        sched += word(t) + word(0xC000 + where[p]) + bytes([at >> 2 & 0x30, SHIFT[at] // 2])
    return raw, sched + word(0xFFFF)


PAGES = [1, 2, 4, 8, 3, 7, 15]


def main():
    out, rest = pathlib.Path(sys.argv[1]), sys.argv[2:]
    if rest[0] == "code":
        raw = pathlib.Path(rest[1]).read_bytes()[:LEN]
        tn.put(pathlib.Path(rest[2]), tn.end_of(pathlib.Path(rest[2])), raw)
        return
    raw, sched = data()
    page = pathlib.Path(rest[0])
    page.write_bytes((raw + sched).ljust(0x4000, b"\0"))
    jobs, shows = script()
    print(f"cog: {len(jobs)} jobs, {len(shows)} shows, {len(raw)} + {len(sched)} bytes")
    (out / "cog.inc").write_text("; by poc/cog/cog.py\n" + "".join(f"{k} equ {v}\n" for k, v in dict(
        CGPG=0x80 + pmap.pg(1, 2, int(page.stem.split("_")[-1])), CGAT=0xC000 + tn.end_of(page), CGLEN=LEN, CGSCHED=0xC000 + len(raw), CGBEGIN=BEGIN, CGBURST=BURST, CGEND=END,
        CGSHIFT=SHIFT[LOW]).items()))


if __name__ == "__main__":
    main()
