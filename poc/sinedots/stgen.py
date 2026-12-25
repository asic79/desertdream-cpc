"""stgen.py OUT: SINEDOTS 3D's title for welcome.xpr (block 1), from title.py's model: "950 SINEDOTS 3D" (our choice, 2026-12-19).

Picture m shows the original's frame FRAMES[m] (tick TSPIN + 1 + that), 0 to 120 (the end's): each as soon after the one
before as the Z80 has time for (schedule(): its time modelled from konCePCja's), at least 3 frames, 23 pictures.  The screens are the dots' (sgen.py: mode 1, A in bank 3, B in bank 0, lines 200 to 231 by the split): the Plus's
pixel x - 15 and line y - 17 of the title's screen.  The number in pen 1 (the high nibble), the text in pen 2 (the low), pen 3
as pen 1 (the number hides the text, as there).

Each picture is trapezoids (traps()): each digit clipped to x 0 to 320, cut where its edges begin or end and at line 200
(the split), a band's edges paired left to right (even-odd); a trapezoid's two edges as 16-bit x 64 (6 bits of fraction),
stepped each line.  Line by line the Plus fills its pixels xl >> 6 to xr >> 6 (xr: the last pixel's): the end bytes ORed
with the pixels' bits (the text kept), the bytes between written 0xF0.  cpc(m) is that, byte for byte.

A byte two spans share (about one a picture) is written after the trapezoids, whole (fixups()).  Nothing is read back
from the screens (under the ROMs, as the dots'): in the text's lines every byte written is the text's bits | the number's.

Writes to OUT: sttrapNN.bin (the pictures in block 1's page NN: a count, 10 bytes a trapezoid: line, lines, xl, dxl, xr,
dxr; a count, 3 bytes a shared byte: line, byte, value; sttrapix: each picture's page and address), stfr.bin (each picture's frame), sttext.bin (the text's
14 lines, bytes STTXB0 on), streveal.bin (those lines over picture 0), stpal.bin (each tick's pens), stgen.inc.
"""
import pathlib
import sys
from fractions import Fraction as F

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import title as T  # noqa: E402
import sgen as G  # noqa: E402

DX, DY = -15, -17
SW, SH = 320, G.NLINE
# the Z80's time (konCePCja, 2026-12-19: fitted to the pictures' times): a line of a trapezoid drawn or erased, a byte, a
# trapezoid, a picture; a frame's time beside the tune; at least GMIN frames a picture
ROWUS, BYTEUS, TRAPUS, PICUS = 72, 3, 60, 6000
FRAMEUS, GMIN, FIRSTUS = 16500, 3, 12000
FRAMES = []
DIGITS = "950"
TSTART = 9034                           # the title's start (the creature's end: cpart.inc waits for it)
TEND = 9246                             # its end: the dots' part from here (black by then)
TXL0 = 115                              # the text's first line on the Plus (title.py's TEXTY - 17; 14 of them)
PAGES = ((25, 16384 - 7574, 7574), (19, 0, 0x2000))    # block 1's pages: (page, offset, room) for the pictures (single cart: 19's
                                                    # free room below SINEDOTS's records, page 29 not used)


def tick(m):
    """picture m's first tick"""
    return T.TSPIN + 1 + FRAMES[m]


def _clip(p):
    def cl(pts, inside, inter):
        out = []
        for a, b in zip(pts, pts[1:] + pts[:1]):
            if inside(b):
                if not inside(a):
                    out.append(inter(a, b))
                out.append(b)
            elif inside(a):
                out.append(inter(a, b))
        return out

    def ix(xc):
        return lambda a, b: (F(xc), a[1] + (F(xc) - a[0]) * (b[1] - a[1]) / (b[0] - a[0]))
    p = [(F(x), F(y)) for x, y in p]
    p = cl(p, lambda q: q[0] >= 0, ix(0))
    return cl(p, lambda q: q[0] <= SW, ix(SW))


def _xat(e, y):
    (x0, y0), (x1, y1) = e
    return x0 + (F(y) - y0) * (x1 - x0) / (y1 - y0)


def _ceil(v):
    return -((-v.numerator) // v.denominator)


def traps(m):
    """picture m's trapezoids: (line, lines, xl, dxl, xr, dxr), x 64"""
    return traps_at(FRAMES[m])


def traps_at(frame):
    """the original's frame's trapezoids"""
    out = []
    for poly in T.polys(frame, DIGITS):
        p = _clip([(x + DX, y + DY) for x, y in poly])
        if not p:
            continue
        edges = []
        for a, b in zip(p, p[1:] + p[:1]):
            if a[1] != b[1]:
                edges.append((a, b) if a[1] < b[1] else (b, a))
        ys = {0, 200, SH, TXL0, TXL0 + 14}             # (the text's lines: their own routine)
        for e in edges:
            ys |= {_ceil(e[0][1]), _ceil(e[1][1])}
        ys = sorted(y for y in ys if 0 <= y <= SH)
        bands = []
        for ya, yb in zip(ys, ys[1:]):
            act = [e for e in edges if e[0][1] <= ya and e[1][1] > ya]
            ym = F(2 * ya + 1, 2)
            act.sort(key=lambda e: _xat(e, ym))
            bands.append((ya, yb, list(zip(act[::2], act[1::2]))))
        merged = []                                     # a pair going on in the next band: one trapezoid (not over line 200)
        for ya, yb, pairs in bands:
            for pr in pairs:
                for t in merged:
                    if t[2] == pr and t[1] == ya and ya not in (200, TXL0, TXL0 + 14):
                        t[1] = yb
                        break
                else:
                    merged.append([ya, yb, pr])
        for ya, yb, (l, r) in merged:
            out += _dda(ya, yb, l, r)
    return out


def _dda(ya, yb, l, r):
    """the trapezoid's records (more if its lines would step out of the screen)"""
    def fx(e, y, last):
        v = _xat(e, y) * 64
        return int(v // 1) - (64 if last else 0)
    h = yb - ya
    xl, xr = fx(l, ya, False), fx(r, ya, True)
    dl = round((_xat(l, ya + 1) - _xat(l, ya)) * 64) if h > 1 else 0
    dr = round((_xat(r, ya + 1) - _xat(r, ya)) * 64) if h > 1 else 0
    ok = all(0 <= xl + k * dl < SW * 64 and 0 <= xr + k * dr < SW * 64 for k in range(h))
    if ok:
        return [(ya, h, xl, dl, xr, dr)]
    out = []                                            # (a line at a time; none where it is empty: the Z80 takes x as
    for y in range(ya, yb):                             # 0 to 319 only)
        a, b = max(0, min(fx(l, y, False), SW * 64 - 1)), min(fx(r, y, True), SW * 64 - 1)
        if b >= 0 and a >> 6 <= b >> 6:
            out.append((y, 1, a, 0, b, 0))
    return out


def _cost(ts):
    rows = sum(t[1] for t in ts)
    byts = sum(((t[4] + k * t[5]) >> 8) - ((t[2] + k * t[3]) >> 8) + 1 for t in ts for k in range(t[1]))
    return ROWUS * rows + BYTEUS * byts + TRAPUS * len(ts)


def schedule():
    """the pictures' frames: each as soon after the last as the Z80 has time for (erase the one before it in its screen,
    draw it), at least GMIN; the last the end's (120)"""
    FRAMES[:] = [0]
    cost = [_cost(traps_at(0))]
    while FRAMES[-1] < T.NSPIN:
        g = GMIN
        while True:
            f = min(FRAMES[-1] + g, T.NSPIN)
            c = _cost(traps_at(f))
            first = FIRSTUS if len(FRAMES) == 1 else 0      # (picture 1 after the text's copy into A)
            if PICUS + first + c + (cost[-2] if len(cost) > 1 else 0) <= g * FRAMEUS or f == T.NSPIN:
                break
            g += 1
        FRAMES.append(f)
        cost.append(c)
    return FRAMES


def masks(p0, p1):
    """pixels p0 to p1 of a byte, pen 1"""
    return sum(0x80 >> p for p in range(p0, p1 + 1))


def rows(m):
    """picture m as the Plus fills it: {line: [(first pixel, last pixel)]}"""
    out = {}
    for y, h, xl, dl, xr, dr in traps(m):
        for k in range(h):
            a, b = (xl + k * dl) >> 6, (xr + k * dr) >> 6
            if a <= b:
                out.setdefault(y + k, []).append((a, b))
    return out


def text():
    """the text's lines on the Plus: 14 lists of 80 bytes (pen 2: the low nibble)"""
    tx = T.text()
    out = []
    for r in range(14):
        b = [0] * 80
        for x in range(T.TEXTX, T.W):
            c = x + DX
            if tx[r][x] and 0 <= c < SW:
                b[c >> 2] |= 0x08 >> (c & 3)
        out.append(b)
    return out


def poly(m):
    """picture m's bytes as its spans make them: {(line, byte): bits} (a byte two spans share: both's)"""
    out = {}
    for y, sp in rows(m).items():
        for a, b in sp:
            ba, bb = a >> 2, b >> 2
            if ba == bb:
                out[(y, ba)] = out.get((y, ba), 0) | masks(a & 3, b & 3)
                continue
            out[(y, ba)] = out.get((y, ba), 0) | masks(a & 3, 3)
            out[(y, bb)] = out.get((y, bb), 0) | masks(0, b & 3)
            for i in range(ba + 1, bb):
                out[(y, i)] = 0xF0
    return out


def fixups(m):
    """the bytes two spans share: (line, byte, value with the text) (the Z80 writes each span's end alone, then these)"""
    tx = text()
    seen, shared = {}, set()
    for y, sp in rows(m).items():
        for a, b in sp:
            for i in {a >> 2, b >> 2}:
                if (y, i) in seen:
                    shared.add((y, i))
                seen[(y, i)] = 1
    pb = poly(m)
    out = []
    for y, i in sorted(shared):
        t = tx[y - TXL0][i] if TXL0 <= y < TXL0 + 14 else 0
        out.append((y, i, pb[(y, i)] | t))
    return out


def cpc(m, lines=14):
    """the screen with picture m (None: none) and the text's first lines: {(line, byte): value} (the zero bytes left out):
    the text's bits | the picture's (in the text's lines the number's bytes keep the text's bits: pen 3 is pen 1's)"""
    out = {}
    for r, row in enumerate(text()[:lines]):
        for i, v in enumerate(row):
            if v:
                out[(TXL0 + r, i)] = v
    if m is not None:
        for k, v in poly(m).items():
            out[k] = out.get(k, 0) | v
    return out


def pens(t):
    """tick t's pens 1, 2, 3 (12-bit)"""
    lines, j, c1, c2, one = T.state(t)
    if one is not None:
        return one, one, one
    return c1, c2, c1


schedule()
NPIC = len(FRAMES)


def main():
    out = pathlib.Path(sys.argv[1])
    (out / "stfr.bin").write_bytes(bytes(FRAMES))
    pics = []
    for m in range(NPIC):
        ts, fx = traps(m), fixups(m)
        assert len(ts) < 256 and len(fx) < 256
        d = bytearray((len(ts),))
        for y, h, xl, dl, xr, dr in ts:
            d += bytes((y, h)) + b"".join((v & 0xFFFF).to_bytes(2, "little") for v in (xl, dl, xr, dr))
        d.append(len(fx))
        for y, i, v in fx:
            d += bytes((y, i, v))
        pics.append(bytes(d))
    ix, room = [], list(PAGES)                         # the pictures in the pages' free room, in turn
    blobs = {pg: bytearray() for pg, _, _ in PAGES}
    for d in pics:
        while len(blobs[room[0][0]]) + len(d) > room[0][2]:
            room.pop(0)
            assert room, "the title's pictures do not fit"
        pg, at, _ = room[0]
        ix.append((pg, 0xC000 + at + len(blobs[pg])))
        blobs[pg] += d
    for pg, at, _ in PAGES:
        (out / f"sttrap{pg}.bin").write_bytes(bytes(blobs[pg]))
    data = b"".join(pics)
    tx = text()
    cols = [i for row in tx for i, v in enumerate(row) if v]
    b0, b1 = min(cols), max(cols)
    (out / "sttext.bin").write_bytes(bytes(v for row in tx for v in row[b0:b1 + 1]))
    p0 = cpc(0)                                         # the text's lines over picture 0 (its unrolling: drawn line by line)
    (out / "streveal.bin").write_bytes(bytes(p0.get((TXL0 + r, i), 0) for r in range(14) for i in range(b0, b1 + 1)))
    pals, pidx = [], []
    for t in range(TSTART, TEND + 1):
        p = pens(t)
        if p not in pals:
            pals.append(p)
        pidx.append(pals.index(p))
    (out / "stpal.bin").write_bytes(bytes(pidx) + b"".join(G.asic(c) for p in pals for c in p))
    nmax = max(d[0] for d in pics)
    lines = ["; stgen.py's: SINEDOTS 3D's title",
             f"STNPIC  equ {NPIC}", f"STSHOW  equ {tick(0)}", f"STSTART equ {TSTART}",
             f"STEND   equ {TEND}", f"STREVEAL equ {T.TREVEAL}", f"STTXL0  equ {TXL0}", f"STTXB0  equ {b0}",
             f"STTXW   equ {b1 - b0 + 1}", f"STNPAL  equ {len(pals)}", f"STTRAPLEN equ {len(data)}",
             f"STNMAX  equ {nmax}", f"STBUFLEN equ {max(len(d) for d in pics)}", "sttrapix:"]
    for pg, a in ix:
        lines += [f"        defb 0x80+PG1_{pg}", f"        defw 0x{a:04X}"]
    (out / "stgen.inc").write_text("\n".join(lines) + "\n")
    print(f"title: {NPIC} pictures (frames {FRAMES}), {len(data)} bytes of trapezoids (at most {nmax} a picture); text bytes {b0} to {b1};"
          f" {len(pals)} palettes")


if __name__ == "__main__":
    main()
