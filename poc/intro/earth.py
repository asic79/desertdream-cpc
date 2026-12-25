#!/usr/bin/env python3
"""The Earth's artwork and tables (poc/intro/earth.asm).
  earth.py --art       pixels of the original, from cache/ref/desert-dream-amiga.mkv into
                       earth.bin (once; the build needs only that)
  earth.py OUT PAGE    OUT/earthdata.inc, the disc in OUT/pagePAGE.bin and the next one,
                       at rest as the screen has it in the one before

The disc, 170 x 160 Amiga pixels in 9 blue greys, goes to mode 0 (two of them a pixel, 16
pens), four times: each half a mode 0 pixel further right, averaged there, so it moves
as finely as the original.  A row: the bytes to skip, the jump into the copying, the
bytes; with as much sky beside it as covers what the disc left since two pictures ago."""
import pathlib
import subprocess
import sys

sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REF, ART = ROOT / "cache/ref/desert-dream-amiga.mkv", HERE / "earth.bin"
MID, UP, SKY = 188, 43, 16                              # as in gen.py
X0, Y0, W, H = 98, 59, 172, 160                         # the disc at rest, in the recording's pixels
T0, STEP, T1 = 2201, 4, 2787                            # it rises: a step in 4 ticks, 156 lines up and
RISE, LEFT = 156, 78                                    # 78 pixels to the left in all
# pens: 0 the sky, 1 the text, 2 and 3 stars, then these (R, G, B)
EARTH = [0x124, 0x235, 0x345, 0x456, 0x567, 0x678, 0x789, 0x89A, 0x9AB]
SHADOW = 13                                             # a text's, and a grey of the ship's
PENS = EARTH + [0x555, 0x888, 0xBBB]
TEXTS = None  # ASSET REMOVED: the intro's texts (Kefrens' Desert Dream; see MISSING.md)
LDIS = 48
# names the original has not: the authors of the SID's tune and of the AY's (part 2).  A and T
# are LAXITY's, F is made of E's strokes, N after the small letters' one, R and H after A, G after
# A and Y
MORE = [("FANTA", 122), ("TARGHAN", 152)]
# what the threshold of `art` lost of LAXITY's T and Y: the left pixel of these rows
LOST = {4: [1], 5: [*range(9), *range(13, 20)]}
GLYPHS = None  # ASSET REMOVED: the intro font's letters (Kefrens' Desert Dream; see MISSING.md)


def rgb(c):
    return [(c >> s & 15) * 17 for s in (8, 4, 0)]


def frames(second, n=1):
    p = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", str(second), "-i", str(REF), "-frames:v", str(n), "-vf",
                        "scale=376:287:flags=neighbor", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    size = 376 * 287 * 3
    return [p[i:i + size] for i in range(0, len(p), size)]


def specks(on):
    """without what is no letter: a star is a pixel or two, a letter's smallest part more"""
    left, out = set(on), set()
    while left:
        part, todo = set(), [left.pop()]
        while todo:
            x, y = todo.pop()
            part.add((x, y))
            near = {(x + u, y + v) for u in (-1, 0, 1) for v in (-1, 0, 1)} & left
            left -= near
            todo += near
        if len(part) > 4:
            out |= part
    return out


def art():
    """the disc, a pixel a nibble (0 the sky, 1 to 9 EARTH), then each text: line, x / 8, bytes,
    lines, 8 pixels a byte"""
    f = frames(90.2, 13)
    far = lambda a, b: sum((p - q) ** 2 for p, q in zip(a, b))
    cols = [rgb(0x013)] + [rgb(c) for c in EARTH]
    px = []
    for y in range(Y0, Y0 + H):
        row = []
        for x in range(X0, X0 + W):
            o = (y * 376 + x) * 3
            c = [sorted(g[o + i] for g in f)[6] for i in range(3)]
            row.append(min(range(10), key=lambda k: far(c, cols[k])))
        px.append(row)
    # the stars beside it away, no sky within: a row is what lies between the circle's sides
    cx, cy = (W - 1) / 2, (H - 1) / 2
    best = min(((sum((px[y][x] > 0) != (((x - a) / r) ** 2 + ((y - b) / r) ** 2 <= 1) for y in range(0, H, 3) for x in range(0, W, 3)), a, b, r)
                for a in [cx + d / 2 for d in range(-8, 9)] for b in [cy + d / 2 for d in range(-8, 9)] for r in [78 + d / 2 for d in range(16)]))
    print("the circle: %d pixels off, middle %.1f, %.1f, radius %.1f" % best)
    _, a, b, r = best
    for y in range(H):
        on = [x for x in range(W) if px[y][x] and ((x - a) ** 2 + (y - b) ** 2) ** .5 <= r + 1.5]
        px[y] = [max(1, v) if on and on[0] <= x <= on[-1] else 0 for x, v in enumerate(px[y])]
    out = bytearray(px[y][x] << 4 | px[y][x + 1] for y in range(H) for x in range(0, W, 2))
    for s, y0, y1, x0, x1 in TEXTS:
        g = frames(s)[0]
        on = {(x - MID + 160, y - UP) for y in range(y0, y1) for x in range(x0, x1) if min(g[(y * 376 + x) * 3:][:3]) > 165}
        on = specks(on)
        top, end = min(y for _, y in on), max(y for _, y in on)
        b0, b1 = min(x for x, _ in on) // 8, max(x for x, _ in on) // 8
        out += bytes([top, b0, b1 - b0 + 1, end - top + 1])
        for y in range(top, end + 1):
            out += bytes(sum(0x80 >> k for k in range(8) if (b * 8 + k, y) in on) for b in range(b0, b1 + 1))
    ART.write_bytes(out)
    print(len(out), "bytes of art")


def load():
    d = ART.read_bytes()
    n = W * H // 2
    disc = [[d[(y * W + x) // 2] >> (0 if x & 1 else 4) & 15 for x in range(W)] for y in range(H)]
    for r in disc:                                      # stars behind its hazy edge are in it: there it only grows brighter inwards
        for side in (range(W), range(W - 1, -1, -1)):
            on = [x for x in side if r[x]][:7]
            for a, b in reversed(list(zip(on, on[1:]))):
                if r[b] <= 4 or a == on[0]:
                    r[a] = min(r[a], r[b])
    far = lambda x, y: ((x - 85.7) ** 2 + (y - 79) ** 2) ** .5      # and what still stands out from its neighbours' line
    for side in (range(W // 2), range(W // 2, W)):
        out = {y: max(far(x, y) for x in side if disc[y][x]) for y in range(H) if any(disc[y][x] for x in side)}
        for y in out:
            near = sorted(out[k] for k in range(y - 5, y + 6) if k in out)
            for x in side:
                if far(x, y) > near[len(near) // 2] + 1:
                    disc[y][x] = 0
    texts, p = [], n
    for _ in TEXTS:
        y, b, w, h = d[p:p + 4]
        bits = d[p + 4:p + 4 + w * h]
        texts.append((y, b, w, h, bits, {(b * 8 + i % w * 8 + k, y + i // w) for i, v in enumerate(bits) for k in range(8) if v >> (7 - k) & 1}))
        p += 4 + w * h
    on = texts[1][5]
    ys = rows_of(on)[1]
    laxity = letters(on, ys)
    for k, rows in LOST.items():
        on |= {(laxity[k][0], ys[0] + v) for v in rows}
    laxity = letters(on, ys)
    has = {"A": laxity[1], "T": laxity[4]}
    for more, line in MORE:
        x = round(min(x for x, y in on if y in ys) / 2 + max(x for x, y in on if y in ys) / 2 - (17 * len(more) - 4) / 2)
        for ch in more:
            px = has[ch][1] if ch in has else {(u, v) for v, r in enumerate(GLYPHS[ch]) for u, c in enumerate(r) if c == "#"}
            on |= {(x + u, line + v) for u, v in px}
            x += 17
    return disc, texts


def mode0(a, b):
    """two pens -> the byte"""
    f = lambda p: (p & 1) << 7 | (p >> 1 & 1) << 3 | (p >> 2 & 1) << 5 | (p >> 3 & 1) << 1
    return f(a) | f(b) >> 1


def place(k):
    """step k -> (line in the window, x in mode 1 pixels) of the disc's corner"""
    up = RISE * max(0, 1 - k * STEP / (T1 - T0))
    return round(up), X0 - MID + 160 + round(up * LEFT / RISE)


STEPS = (T1 - T0 + STEP - 1) // STEP + 1
# the zoom, measured: so much a tick about a fixed middle (mode 0 pixels, window lines); then all
# colours go to white, a step in 2 ticks, and from there to black
ZT0, ZT1, ZRATE, ZX, ZY = 4011, 4139, .0135, 74.75, 78
WHITE, BLACK, DIM = 4140, 4219, 17.5


def phases(disc):
    """the four: rows of (first byte, [bytes]) from the corner's byte on"""
    cols = [rgb(0x013)] + [rgb(c) for c in EARTH]
    far = lambda a, b: sum((p - q) ** 2 for p, q in zip(a, b))
    moves = {(place(k - 2)[0] - place(k)[0], place(k - 2)[1] - place(k)[1]) for k in range(2, STEPS)} | {(place(0)[0] - place(1)[0], place(0)[1] - place(1)[1])}
    span = [(min((x for x in range(W) if r[x]), default=W), max((x for x in range(W) if r[x]), default=-1)) for r in disc]
    near = {}
    out = []
    for ph in range(4):
        rows = []
        for y, r in enumerate(disc):
            line = [0] * ph + r + [0] * 8
            pens = []
            for x in range(0, len(line) - 1, 2):
                a, b = line[x], line[x + 1]
                if (a, b) not in near:
                    c = [(p + q) / 2 for p, q in zip(cols[a], cols[b])]
                    k = min(range(10), key=lambda k: far(c, cols[k]))
                    near[a, b] = 0 if not a and not b else 3 + max(1, k)
                pens.append(near[a, b])
            lo, hi = span[y]
            for dy, dx in moves:                        # where it was on this line of the screen
                if y - dy >= 0 and span[y - dy][1] >= 0:
                    lo, hi = min(lo, span[y - dy][0] + dx), max(hi, span[y - dy][1] + dx)
            b0, b1 = (lo + ph) // 4, (hi + ph) // 4
            rows.append((b0, [mode0(pens[2 * b], pens[2 * b + 1]) for b in range(b0, b1 + 1)]))
        out.append(rows)
    return out


def rows_of(on):
    """the lines with pixels, as runs"""
    ys, runs = sorted({y for _, y in on}), []
    for y in ys:
        if runs and runs[-1][-1] == y - 1:
            runs[-1].append(y)
        else:
            runs.append([y])
    return [r for r in runs if len(r) > 3]


def letters(on, ys):
    """a line's letters: [(x, {(x, y) from its corner}, width)]"""
    xs, runs = sorted({x for x, y in on if y in ys}), []
    for x in xs:
        if runs and runs[-1][-1] == x - 1:
            runs[-1].append(x)
        else:
            runs.append([x])
    return [(r[0], {(x - r[0], y - ys[0]) for x, y in on if y in ys and r[0] <= x <= r[-1]}, len(r)) for r in runs]


def name(on, ys):
    """a name in mode 0, its letters on whole pixels: {(x, y): pen} (1 white, SHADOW)"""
    out = {}
    white = set()
    for x, px, w in letters(on, ys):
        at = round(x / 2)
        odd = max((0, 1), key=lambda k: sum(u % 2 == k for u, _ in px))     # every other column: a stroke keeps its width
        white |= {(at + u // 2, ys[0] + v) for u, v in px if u % 2 == odd}
    for x, y in white:
        out[x + 1, y + 1] = SHADOW
    out.update({q: 1 for q in white})
    return out


def pg(n):
    """page n (the opening's block, disk 1's 0) as the assembler names it: the cart's with poc/cart/pmap.py's pmap.inc (PMAP)"""
    return f"PGH_{n}" if __import__("os").environ.get("PMAP") else str(n)


def data(out, page, stars):
    disc, texts = load()
    b = lambda v: "\n".join("        defb " + ",".join(str(x & 255) for x in v[i:i + 24]) for i in range(0, len(v), 24))
    t = ["; generated by poc/intro/earth.py"]
    mac = lambda name, *lines: t.extend(["        macro " + name, *lines, "        endm"])
    bins, four = [], phases(disc)
    for k in range(STEPS):                              # (all of it within the screen's 80 bytes)
        y, x = place(k)
        assert all(x // 4 + b0 + len(px) <= 80 for b0, px in four[x & 3][:H - y]), k
    for rows in four:
        v = bytearray()
        for b0, px in rows:
            v += bytes([b0, 2 * (LDIS - len(px)), *px])
        assert len(v) <= 0x2000, len(v)
        bins.append(v.ljust(0x2000, b"\0"))
    for i in range(2):
        (out / f"page{page + i}.bin").write_bytes(bins[2 * i] + bins[2 * i + 1])
    k = [place(k) for k in range(STEPS)]
    mac("EARTHPATH", b([v for y, x in k for v in (y, x // 4, x & 3)]))
    t += [f"ET0     equ {T0}", f"ESTEPS  equ {STEPS}", f"EPAGE   equ 0x80+{pg(page)}", f"LDIS    equ {LDIS}"]
    swap = lambda c: ((c >> 8) << 4 | c & 15, c >> 4 & 15)
    mac("EARTHPENS", b([v for c in PENS for v in swap(c)]))
    mac("SHADOWPEN", b(swap(0x555)))
    # the stars, as in the mode 1 picture, a pixel twice as wide
    adr = lambda y: (y >> 3) * 80 + (y & 7) * 0x800
    st = []
    for i in range(stars[0]):
        x, y, h = stars[1 + 3 * i:4 + 3 * i]
        x |= (h & 1) << 8
        if SKY <= y < SKY + 160:
            q = x >> 1 & 1
            pen = 2 if h & 128 else 3
            st += [(adr(y) + x // 4) & 255, (adr(y) + x // 4) >> 8, 0x55 if q else 0xAA, mode0(0, pen) if q else mode0(pen, 0)]
    mac("EARTHSTARS", f"        defb {len(st) // 4}", b(st))
    # at rest, as it lies on the screen: the page before
    y0, x0 = place(STEPS - 1)
    v = bytearray(0x4000)
    for y, (b0, px) in enumerate(four[x0 & 3][:H - y0]):
        o = adr(y0 + y + SKY) + x0 // 4 + b0
        v[o:o + len(px)] = bytes(px)
    for lo, hi, m, p in zip(*[iter(st)] * 4):
        if not v[hi << 8 | lo] & m:
            v[hi << 8 | lo] |= p
    (out / f"page{page - 1}.bin").write_bytes(v)
    # the zoom's source: a row a page, its pixels i as the bytes (i, i) at i and (i, i + 1) at 128 + i
    left = x0 // 4 * 2
    v = bytearray()
    for b0, px in four[x0 & 3]:
        row = [0] * 129
        for i, c in enumerate(px):
            for k in (0, 1):
                row[2 * (b0 + i) + k] = sum((c >> n - k & 1) << m for m, n in enumerate((7, 3, 5, 1)))
        v += bytes([mode0(p, p) for p in row[:128]] + [mode0(p, q) for p, q in zip(row, row[1:])])
    for i in range(3):
        (out / f"page{page + 2 + i}.bin").write_bytes(v[i * 0x4000:(i + 1) * 0x4000].ljust(0x4000, b"\0"))
    z = []
    for n in range((ZT1 - ZT0) // 2 + 1):
        s = 1 + 2 * n * ZRATE
        src = lambda p: ZX + (p + .5 - ZX) / s - left
        bs = [b for b in range(80) if src(2 * b) >= 0 and src(2 * b + 1) < 88]
        z += [round(256 / s), round(256 * src(2 * bs[0])), 4 * (80 - len(bs)) << 0, bs[0], round(256 * (ZY + (.5 - ZY) / s))]
    mac("ZOOMS", *(f"        defw {z[i]},{z[i + 1]},{z[i + 2]}\n        defb {z[i + 3]},0\n        defw {z[i + 4]}" for i in range(0, len(z), 5)))
    t += [f"ZT0     equ {ZT0}", f"ZN      equ {len(z) // 5}", f"ZPAGE   equ 0x80+{pg(page + 2)}"]
    mac("WHITES", *(f"        defw {WHITE + 2 * k}\n        defb {k + 1}" for k in range(15)),
        *(f"        defw {round(BLACK + DIM * k)}\n        defb {0x80 + 14 - k}" for k in range(15)), "        defw 0xFFFF")
    y, x, w, h, bits, _ = texts[0]
    mac("CREDIT", b([y, 2 * x, w, h]), b(bits))
    for n, (_, _, _, _, _, on) in enumerate(texts[1:]):
        small, *names = rows_of(on)
        pic = {(x + 1, y + 1): 2 for x, y in on if y in small} | {(x, y): 1 for x, y in on if y in small}
        x0 = min(x for x, _ in pic)
        count = (max(x for x, _ in pic) - x0) // 16 + 1
        assert count <= 16 and len(small) < 16
        v = []
        for s in range(count):
            for r in range(16):
                for c in range(0, 16, 4):
                    v.append(sum(pic.get((x0 + s * 16 + c + i, small[0] + r), 0) << (6 - 2 * i) for i in range(4)))
        mac(f"CAPTION{n}", f"        defb {count},{small[0]}\n        defw {2 * x0}", b(v))
        v = []
        for ys in names:
            pic = name(on, ys)
            b0, b1 = min(x for x, _ in pic) // 2, max(x for x, _ in pic) // 2
            y0, y1 = min(y for _, y in pic), max(y for _, y in pic)
            v += [y0, b0, b1 - b0 + 1, y1 - y0 + 1]
            for y in range(y0, y1 + 1):
                for c in range(b0, b1 + 1):
                    p, q = pic.get((2 * c, y), 0), pic.get((2 * c + 1, y), 0)
                    v += [0xFF & ~((0xAA if p else 0) | (0x55 if q else 0)), mode0(p, q)]
        mac(f"NAMES{n}", b(v + [0]))
    (out / "earthdata.inc").write_text("\n".join(t) + "\n")


if __name__ == "__main__":
    if sys.argv[1] == "--art":
        art()
    else:
        import gen
        a = gen.ART.read_bytes()
        o = pathlib.Path(sys.argv[1])
        data(o, int(sys.argv[2]), a[gen.offsets(a)[1] + 30 + 512 * len(gen.EYES):])
