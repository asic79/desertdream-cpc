#!/usr/bin/env python3
"""Part 2's eighth scene: the wire tunnel (tunnel.asm).  Read from the recording: rings 50 apart, 7 nearer a picture; the camera goes an eighth
of the way to the ring after the next at each picture; nothing turns, so a ring is a size and a middle.  The same arithmetic as the Z80's is
in `steps` and `picture`.

    poc/tunnel/tunnel.py OUT CODEPAGE PAGE      tunnel.inc, tunpath.inc; the lines' code, packed, behind what is in CODEPAGE
    poc/tunnel/tunnel.py OUT code RAW PAGE      the assembled scene behind what is in PAGE
"""
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "cart"))
import pmap  # noqa: E402  (disk 1 block 2's pages: the cart's)

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from path import ACROSS, DOWN                           # noqa: E402

TOP = 24                                                # the window's first line
INKS = 0x52A, 0x74E, 0x418                              # pens 1 to 3: the middle, the near, the far ones

WIDE, HIGH = 288, 224
ZERO = 6520                                             # the tick of step 0
APART, SPEED = 50, 7
SIZE = 7316                                             # a wall's distance from the middle, pixels x depth
NEAR = 31                                               # the near plane: there it is 236 pixels, off the screen
RINGS = 4                                               # cross bars
START = (-100, -19460)                                  # the camera, 1024 = half the width
FIRST, LAST, BEGIN, END = 8, 90, 6520, 7760
WAIT = 1                                                # x 4 us: from the pens' interrupt to the pens
SINK = 578                                              # from this step on the camera sinks, at a constant speed


def place(i):
    """ring i's middle, 1024 = half the width"""
    n = max(0, min(i - FIRST, len(ACROSS)))
    return 8 * sum(ACROSS[:n]), 8 * sum(DOWN[:n])


PLACE = [place(i) for i in range(LAST + 8)]


def steps(n):
    """after n steps: the place along the tunnel, the camera"""
    c = list(START)
    for k in range(n + 1):
        to = PLACE[max(FIRST, SPEED * (k - 2) // APART + 2)]
        c = [a + (b - a >> 3) for a, b in zip(c, to)] if k < SINK else [c[0] + (to[0] - c[0] >> 3), c[1] + 82]
    return SPEED * (n - 2), c


def signed(a, b, half, shift):
    return (1 if a >= 0 else -1) * (abs(a) * b + half >> shift)


def project(d, z):
    """-> the size, the middle"""
    s = min(255, SIZE // z)
    return s, *(WIDE // 2 * (1 - j) + HIGH // 2 * j + signed(d[j], s, 512, 10) for j in (0, 1))


def rings(n):
    """[(size, x, y, pen, bar)] from near to far; the pen is for its bars and the lines to the next"""
    at, c = steps(n)
    front = at // APART + 1                             # the first one before the eye
    m = max(FIRST, front + (front * APART - at <= NEAR))
    out, pen = [], lambda i: (2, 2, 1, 1, 3)[max(0, min(4, i - max(front, FIRST)))]
    rel = lambda i: [a - b for a, b in zip(PLACE[i], c)]
    if m > FIRST and m <= LAST:
        q = min(255, (m * APART - at - NEAR) * 41 >> 3)
        d = [r - signed(p - o >> 3, q, 0, 5) for r, p, o in zip(rel(m), PLACE[m], PLACE[m - 1])]
        out.append((*project(d, NEAR), pen(m - 1), 0))
    last = min(LAST, max(front, FIRST) + RINGS)
    for i in range(m, last + 1):
        out.append((*project(rel(i), i * APART - at), pen(i), i < last))
    return out


def inside(x, y):
    return 0 <= x < WIDE and 0 <= y < HIGH


def line(x, y, u, v):
    """from the far end out, as long as it is on the screen: how it goes, the pixels to set.  Those are in even columns if it goes more across
    than down, else in even lines; so it goes two steps at once.  From an odd place the first single step goes straight on: half a pixel at most"""
    if not inside(x, y):
        return "", []
    dx, dy, sx, sy = abs(u - x), abs(v - y), 1 if u >= x else -1, 1 if v >= y else -1
    n = max(dx, dy)
    while max(dx, dy) > 255:
        dx, dy = dx >> 1, dy >> 1
    steep = dy > dx
    a, b, odd = (dy, dx, y & 1) if steep else (dx, dy, x & 1)
    at = lambda i, k: (x + sx * k, y + sy * i) if steep else (x + sx * i, y + sy * k)
    k, e = 0, a >> 1                                    # how many steps there are: as with single ones
    for i in range(min(n, 255) + 1):
        if not inside(*at(i, k)):
            break
        d, e = i, e - b
        if e < 0:
            k, e = k + 1, e + a
    k, e, out = 0, max(0, (a >> 1) - b) if odd else a >> 1, []
    for i in range(odd, d + 1, 2):
        out.append(at(i, k))
        for _ in range(2):
            e -= b
            if e < 0:
                k, e = k + 1, e + a
    assert all(inside(*q) for q in out)
    return "steep" if steep else "flat", out


def lines(n):
    """[(pen, kind, pixels)]: across, upright, flat, steep"""
    r, out = rings(n), []
    for k, (s, x, y, pen, bar) in enumerate(r):
        h = s >> 1
        if bar:
            for v in (y - s, y + s):
                out.append((pen, "across", [(q, v) for q in range(x - h, x + h + 1) if inside(q, v)]))
            for q in (x - s, x + s):
                out.append((pen, "upright", [(q, v) for v in range(y - h, y + h + 1) if inside(q, v)]))
        if k:
            s0, x0, y0, pen0, _ = r[k - 1]
            h0 = s0 >> 1
            for a, b, a0, b0 in ((-h, -s, -h0, -s0), (h, -s, h0, -s0), (-h, s, -h0, s0), (h, s, h0, s0), (-s, -h, -s0, -h0), (-s, h, -s0, h0), (s, -h, s0, -h0), (s, h, s0, h0)):
                out.append((pen0, *line(x + a, y + b, x0 + a0, y0 + b0)))
    return [q for q in out if q[2]]


def seen(kind, px):
    """every second pixel: of a line that goes more across than down those in even columns, else in even lines (line() has no others)"""
    return [(q, w) for q, w in px if not (q if kind in ("across", "flat") else w) & 1]


def picture(n):
    """the bars come first; the bytes between the ends of one across are written whole"""
    im, al = {}, lines(n)
    for pen, kind, px in [q for q in al if q[1] in ("across", "upright")] + [q for q in al if q[1] not in ("across", "upright")]:
        if kind == "across":
            for q, w in px:
                if px[0][0] >> 2 < q >> 2 < px[-1][0] >> 2:
                    im.pop((q, w), None)
        for p in seen(kind, px):
            im[p] = im.get(p, 0) | pen
    return im


# ---- the drawing of sloped lines: code for the RAM under the lower ROM, at CODE.  A state is the place of a pixel to be set: its column in
# the byte, its line in the character.  Two pixels on, the line has gone 0 or 1 to the side (the smaller distance less than half the larger one,
# "low") or 1 or 2 ("high"): C = twice the smaller, or that less the larger.  Tables for flat or steep, low or high, each of two pens, left or right,
# up or down.  HL = the address, A = the error, IXH = the larger distance, B = the pixels to set, DE = a line on, for steep ones two; SP = the list
CODE, ENTRY, PENS = 0x0100, 0x3700, 2                   # ENTRY: the states' addresses: a page each for pen - 1 + 2 * flat + 4 * high, in it left * 128 +
#                                                         up * 64 + line * 8 + column * 2


def table(at, flat, high, left, up, pen, ends, where):
    w = lambda v: [v & 255, v >> 8 & 255]
    cols = (2, 0) if flat and left else (0, 2) if flat else (3, 2, 1, 0) if left else (0, 1, 2, 3)
    rows = (7, 6, 5, 4, 3, 2, 1, 0) if flat and up else tuple(range(8)) if flat else (6, 4, 2, 0) if up else (0, 2, 4, 6)
    aside = lambda k: [0x2B if left else 0x23] if k == cols[-1] else []         # DEC HL, INC HL
    nextk, nextr = (lambda k: cols[(cols.index(k) + 1) % len(cols)]), (lambda q: rows[(rows.index(q) + 1) % len(rows)])
    bit = 3 if flat else 4
    one = 0x800 if flat else 0x1000

    def down(q):                                        # to the next line, or the one after it
        if q == rows[-1]:
            o = (0x3800 if flat else 0x3000) - 72
            return [0x11, *w(o if up else -o), 0x19, 0x11, *w(-one if up else one)]
        if up and q >> bit - 3 & 1:
            return [0xCB, 0x84 | bit << 3]              # RES bit,H
        if not up and not q >> bit - 3 & 1:
            return [0xCB, 0xC4 | bit << 3]              # SET bit,H
        return [0x19]

    def state(q, k):
        """-> its code, what it does if there is a borrow, where it goes on, where then"""
        c = [0xCB, 0xC6 | (7 - k if pen == 1 else 3 - k) << 3] + ([] if flat else [0xE5]) + [0x05, 0xCA, *w(ends[flat])]
        x, nq, nk = [0xDD, 0x84], nextr(q), nextk(k)                            # ADD A,IXH
        if flat and high:
            return c + [0xE5] + aside(k) + down(q), x + down(nq), (nq, nk), (nextr(nq), nk)
        if flat:
            return c + ([0xE5] + aside(k) if k == cols[-1] else []), x + ([0xE5] if k == cols[0] else []) + down(q), (q, nk), (nq, nk)
        if high:
            return c + down(q) + aside(k), x + aside(nk), (nq, nk), (nq, nextk(nk))
        return c + down(q), x + aside(k), (nq, k), (nq, nk)
    out, ent, left_ = [], {}, [(q, k) for q in rows for k in cols]
    while left_:
        chain = [left_[0]]                              # states that follow each other
        while (n := state(*chain[-1])[2]) in left_ and n not in chain:
            chain.append(n)
        left_ = [q for q in left_ if q not in chain]
        borrow, jumps = {}, []

        def side(some):
            for q in some:
                _, x, _, to = state(*q)
                borrow[q] = len(out)
                out.extend(x + [0xC3, *w(where.get(to, 0))])
        half = len(chain) // 2
        side(chain[:half])                              # (a JR reaches 128 bytes)
        for q in chain:
            ent[q] = at + len(out)
            out += state(*q)[0] + [0x91, 0x38, 0]       # SUB C; JR C
            jumps.append((len(out), q))
        out += [0xC3, *w(where.get(state(*chain[-1])[2], 0))]
        side(chain[half:])
        for o, q in jumps:
            assert -128 <= borrow[q] - o < 128
            out[o - 1] = borrow[q] - o & 255
    return out, ent


def code(steep_end, flat_end):
    """the tables and the entries' addresses"""
    mem, at = bytearray(ENTRY + 4 * PENS * 256 - CODE), CODE
    for pen in range(1, PENS + 1):
        for t in range(16):
            a = (t >> 3 & 1, t >> 2 & 1, t >> 1 & 1, t & 1, pen, (steep_end, flat_end))
            b, e = table(at, *a, table(at, *a, {})[1])
            mem[at - CODE:at - CODE + len(b)] = bytes(b)
            at += len(b)
            for (q, k), v in e.items():
                o = ENTRY - CODE + (pen - 1 + 2 * a[0] + 4 * a[1]) * 256 + a[2] * 128 + a[3] * 64 + q * 8 + k * 2
                mem[o:o + 2] = bytes((v & 255, v >> 8))
    assert at <= 0x2800 < ENTRY, hex(at)                # (TNUNDER of tunnel.asm)
    return bytes(mem[:at - CODE]) + bytes(ENTRY - at) + bytes(mem[ENTRY - CODE:])


def end_of(page):
    b = page.read_bytes() if page.exists() else b""
    return len(b.rstrip(b"\0")) + 8 & ~7


def put(page, at, data):
    b = page.read_bytes().ljust(0x4000, b"\0") if page.exists() else bytes(0x4000)
    assert not any(b[at:]) and at + len(data) <= 0x4000, f"no room in {page.name}: {len(data)} at {at}"
    page.write_bytes(b[:at] + data + b[at + len(data):])


def main():
    out = pathlib.Path(sys.argv[1])
    num = lambda p: int("".join(c for c in p.stem.split("_")[-1] if c.isdigit()))
    if sys.argv[2] == "code":
        raw, page = pathlib.Path(sys.argv[3]).read_bytes()[:0x1870], pathlib.Path(sys.argv[4])
        inc = dict(r.split(" equ ") for r in (out / "tunnel.inc").read_text().split("\n") if " equ " in r)
        assert len(raw) <= int(inc["TNROOM"]), (len(raw), inc["TNROOM"])
        put(page, int(inc["TNAT"]) - 0xC000, raw)
        print(f"  the tunnel: {len(raw)} bytes")
        return
    sys.path.insert(0, str(HERE.parents[1] / "tools"))
    import zxpack
    blob, page = pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])
    flat, steep = 0x8003, 0x8004
    raw = code(steep, flat)
    packed, at, to = zxpack.encode(raw), end_of(blob), end_of(page)
    put(blob, at, packed)
    ink = lambda c: c >> 8 << 4 | c & 15 | (c >> 4 & 15) << 8
    e = dict(BEGIN=BEGIN, ZERO=ZERO, END=END, APART=APART, SPEED=SPEED, SCALE=SIZE, ENTRY=ENTRY >> 8, NEAR=NEAR, RINGS=RINGS, FIRST=FIRST, LAST=LAST, SINK=SINK,
             TOP=TOP, STEPS=len(ACROSS), ENDF=flat, ENDS=steep, INK1=ink(INKS[0]), INK2=ink(INKS[1]), INK3=ink(INKS[2]), WAIT=WAIT,
             BPG=0x80 + pmap.pg(1, 2, num(blob)), BAT=0xC000 + at, BLEN=len(packed), CODE=CODE, CLEN=len(raw), PG=0x80 + pmap.pg(1, 2, 5 + num(page)), AT=0xC000 + to, ROOM=0x4000 - to)
    (out / "tunnel.inc").write_text("; generated by poc/tunnel/tunnel.py\n" + "".join(f"TN{k} equ {v}\n" for k, v in e.items()))
    d = [v & 255 for q in zip(ACROSS, DOWN) for v in q]
    (out / "tunpath.inc").write_text("; generated by poc/tunnel/tunnel.py: a ring's step, across and down\n" + "\n".join("        defb " + ",".join(map(str, d[k:k + 16])) for k in range(0, len(d), 16)) + "\n")
    print(f"  the tunnel: {len(packed)} bytes of code for lines (unpacked {len(raw)}), {len(d)} for the way; room {0x4000 - to}")


if __name__ == "__main__":
    main()
