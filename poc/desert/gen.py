#!/usr/bin/env python3
"""Desert PoC generator: scene.py's frames -> the cart pages desert.asm plays.
Both screen buffers are simulated byte by byte; an edge is drawn with the fast
DDA op only on the lines where the simulation proves it exact, every other
changed line becomes a RAW op (explicit bytes).  Writes build/desert/:
tables.inc (page 0 tables) and page1.bin ... (frame data), and prints sizes."""
import pathlib
import sys

sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
from PIL import Image  # noqa: E402
import ship  # noqa: E402
from path import FLY_KEYS, HOLD, KEYS  # noqa: E402
from scene import H, camera, chains, polygons  # noqa: E402

FPS = 25
SLOTS = 8
CHECK = (10, 75, 110, 200, 246, 265, 281, 300, 350, 389, 391, 460, 524, 526, 560, 600, 640)
OUT = ROOT / "build" / "desert"
PAT = {0: (0x00, 0x00), 1: (0xF0, 0xF0), 2: (0x0F, 0x0F), 3: (0xA5, 0x5A), 4: (0xAA, 0x55), 5: (0xFF, 0xFF),
       6: (0xAF, 0x5F), 8: (0xFF, 0x5F), 9: (0x0F, 0xAF)}
MASKR = (0xFF, 0x77, 0x33, 0x11)                 # pixels >= sub in a byte


def comp(l, r, sub):
    m = MASKR[sub]
    return (l & ~m & 0xFF) | (r & m)


def render(left, chain, y):
    row = bytearray([PAT[left][y & 1]] * 80)
    for x, _, _, r in chain:
        c, s = x >> 8, (x >> 6) & 3
        rb = PAT[r][y & 1]
        row[c] = comp(row[c], rb, s)
        row[c + 1:] = bytes([rb]) * (79 - c)
    return row


class Buffer:
    def __init__(self):
        self.row = [bytearray(80) for _ in range(H)]
        self.col = [[None] * H for _ in range(SLOTS)]
        self.sig = [(0, ())] * H


def runs(old, new):
    """[(col, bytes)] covering every differing byte, gaps under 3 merged"""
    d = [i for i in range(80) if old[i] != new[i]]
    out = []
    for i in d:
        if out and i - out[-1][1] <= 3:
            out[-1][1] = i
        else:
            out.append([i, i])
    res = []
    for a, b in out:                             # split off long constant parts
        i = a
        lit = a
        while i <= b:
            j = i
            while j + 1 <= b and new[j + 1] == new[i]:
                j += 1
            if j - i >= 4:
                if i > lit:
                    res.append((lit, bytes(new[lit:i])))
                res.append((i, bytes(new[i:j + 1])))
                lit = j + 1
            i = j + 1
        if lit <= b:
            res.append((lit, bytes(new[lit:b + 1])))
    return res


pairs, stats = {}, dict(edge=0, edgelines=0, raw=0, rawbytes=0)


def encode(buf, lines, edges, text):
    ops = bytearray()
    raws, fast = [], []                          # fast: (slot, line, edge, x, l, r)
    for y, (left, chain) in enumerate(lines):
        want = render(left, chain, y)
        t = text.get(y)
        if t:
            want = bytearray(t(want))
        have = buf.row[y]
        sig = (left, tuple((c[2], c[3]) for c in chain)) if not t else None
        cols = [c[0] >> 8 for c in chain]
        if want != have:
            ok = False
            if sig is not None and sig == buf.sig[y] and len(chain) <= SLOTS:
                sim, good = bytearray(have), True
                for s, (x, e, l, r) in enumerate(chain):
                    o, n = buf.col[s][y], x >> 8
                    if o is None:
                        good = False
                        break
                    lb, rb = PAT[l][y & 1], PAT[r][y & 1]
                    for i in range(o, n):
                        sim[i] = lb
                    sim[n] = comp(lb, rb, (x >> 6) & 3)
                    for i in range(n + 1, o + 1):
                        sim[i] = rb
                ok = good and sim == want
            if ok:
                fast += [(s, y) + c for s, c in enumerate(chain)]
            else:
                raws.append((y, cols[:SLOTS], runs(have, want)))
            for s, c in enumerate(cols[:SLOTS]):
                buf.col[s][y] = c
        elif [buf.col[s][y] for s in range(min(len(cols), SLOTS))] != cols[:SLOTS]:
            for s in range(SLOTS):
                buf.col[s][y] = None             # unchanged picture, stale columns: RAW next time
        buf.row[y] = want
        buf.sig[y] = sig
    fast.sort(key=lambda f: (f[0], f[1]))
    i = 0
    for_order = []
    while i < len(fast):
        s, y, x, e, l, r = fast[i]
        j = i
        while j + 1 < len(fast) and fast[j + 1][0] == s and fast[j + 1][1] == fast[j][1] + 1 and fast[j + 1][3:] == (e, l, r):
            j += 1
        for_order.append((s, y, j - i + 1, x, edges[e][2], l, r))
        i = j + 1
    for s, y, h, x, k, l, r in for_order:        # slots ascend: a boundary after its left neighbour
        p = pairs.setdefault((l, r), len(pairs))
        ops += bytes([1, y, h, s]) + (x & 0xFFFF).to_bytes(2, "little") + (k & 0xFFFF).to_bytes(2, "little") + bytes([p])
        stats["edge"] += 1
        stats["edgelines"] += h
    for y, cols, rr in raws:
        ops += bytes([2, y, len(cols)])
        for s, c in enumerate(cols):
            ops += bytes([s, c])
        ops.append(len(rr))
        for c, b in rr:
            ops += bytes([c, len(b)]) + b[:1] if len(b) > 3 and len(set(b)) == 1 else bytes([c, len(b) | 0x80]) + b
        stats["raw"] += 1
        stats["rawbytes"] += sum(len(b) for _, b in rr)
    return bytes(ops) + b"\0"


# ---- background bands: lines from the horizon, 12-bit RGB (read off the original)
BANDS = [(-999, 0x39F), (-16, 0x49F), (-14, 0x5AF), (-12, 0x6BF), (-10, 0x7CF), (-7, 0x8DF), (-5, 0x9EF),
         (-3, 0xAFF), (0, 0xA74), (2, 0xA85), (4, 0xB96), (8, 0xCA6), (13, 0xDB7), (24, 0xDC8), (44, 0xED9), (62, 0xFEA)]
LOW = BANDS[:8] + [(0, 0xA74), (2, 0xB96), (4, 0xCA6), (6, 0xDB7), (9, 0xDC8), (12, 0xED9), (41, 0xFEA)]
SAND_INKS = (0xFD9, 0xEC8, 0x111)
SHIP_INKS = (0xFD9, 0xBBB, 0x555)


def rgb(c):
    return bytes([(c >> 8) << 4 | (c & 15), (c >> 4) & 15])


class Sprites:
    """the player's shadow table: ops 3 (attributes, shown at the flip),
    4 (an image, from a sprite page) and 5 (inks 1-3, at the flip)"""

    def __init__(self):
        self.now = [(0, 0, 0)] * 16
        self.images, self.bytes = {}, bytearray()

    def show(self, want):
        want = want + [(0, 0, 0)] * (16 - len(want))
        d = [i for i in range(16) if want[i] != self.now[i] and (want[i][2] or self.now[i][2])]
        self.now = want
        if not d:
            return b""
        out = bytearray([3, len(d)])
        for i in d:
            x, y, m = want[i]
            out += bytes([i]) + (x & 0xFFFF).to_bytes(2, "little") + (y & 0xFFFF).to_bytes(2, "little") + bytes([m])
        return bytes(out)

    def load(self, n, img):
        at = self.images.get(img)
        if at is None:
            at = self.images[img] = len(self.bytes)
            self.bytes += img
        return bytes([4, n, 0x81 + (at >> 14)]) + (0xC000 + (at & 0x3FFF)).to_bytes(2, "little")


def bandtable(hor, white, bands=BANDS):
    ev = [(hor + a if a > -999 else 0, 0x00, c) for a, c in bands if hor + a < H] + [(H, 0x00, 0x000)]
    if white:
        ev += [(a, 0x04, 0xFFF) for a, b in white] + [(b, 0x04, SAND_INKS[1]) for a, b in white]
    # two interrupts need two lines between them (the handler is longer than a
    # line): a caption edge wins over a background step, which moves or drops
    res = sorted(e for e in ev if e[1])
    for e in sorted((e for e in ev if not e[1]), key=lambda e: (e[0] not in (0, H), e[0])):
        for d in (0, 1, -1):
            if all(abs(e[0] + d - r[0]) >= 2 for r in res) and (e[0] not in (0, H) or not d):
                res.append((e[0] + d,) + e[1:])
                break
    res.sort()
    # moved steps keep their order
    bg = [r[2] for r in res if not r[1]]
    order = [c for _, p, c in sorted(ev, key=lambda e: e[0]) if not p and c in bg]
    it = iter(order)
    res = [(l, p, c if p else next(it)) for l, p, c in res]
    out = []
    for i, (line, pen, c) in enumerate(res):     # each entry: pen, colour, then the NEXT interrupt's line
        nxt = res[i + 1][0] - 1 if i + 1 < len(res) else 200
        out += [pen, (c >> 8) << 4 | (c & 15), (c >> 4) & 15, nxt]
    return out + [0xFF]


def pens(row):
    return [((row[x >> 2] >> (7 - (x & 3))) & 1) | ((row[x >> 2] >> (3 - (x & 3))) & 1) << 1 for x in range(320)]


def pack(p):
    return bytes(sum((p[i + k] & 1) << (7 - k) | (p[i + k] >> 1) << (3 - k) for k in range(4)) for i in range(0, 320, 4))


def captioned(row, y, glyph, vis, white_line, patched):
    """A caption line.  On the text rows pen 2 is white (a raster interrupt),
    so the dark face there is lit sand under a sprite patch, or lower down
    a dither with the background sand; pen 3 is the letters' shadow."""
    p = pens(row)
    if white_line:
        p = [(1 if patched or (x + y) & 1 else 0) if v == 2 else v for x, v in enumerate(p)]
    for x in range(min(vis, 320)):
        if glyph[y][x]:
            p[x] = {255: 2, 128: 3}[glyph[y][x]]
    return pack(p)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cap = Image.open(HERE / "caption.png")
    glyph = [[cap.getpixel((x, y)) for x in range(320)] for y in range(H)]
    for y in range(H):                           # black only as a letter's shadow
        for x in range(320):
            if glyph[y][x] == 128 and not any(glyph[y - j][x - i] == 255 for j in (0, 1, 2) for i in (0, 1, 2) if y >= j and x >= i):
                glyph[y][x] = 0
    rows, y = [], 0
    while y < H:
        if 255 in glyph[y]:
            a = y
            while y < H and 255 in glyph[y]:
                y += 1
            rows.append((a, y))
        y += 1
    n1 = int(KEYS[-1][0] * FPS)
    n2, n3 = int(ship.T_A * FPS), int(ship.T_B * FPS)
    total = n1 + n2 + n3 & ~1
    h0, h1 = int(HOLD[0] * FPS), int(HOLD[1] * FPS)
    bufs = [Buffer(), Buffer()]
    frames, hors, peak = [], {}, (0, 0)
    spr = Sprites()
    # the sprite patches: the dark face on the text rows above the near sand
    cam = camera(KEYS, HOLD[0] + 0.1)
    hor = round(cam[4])
    still = chains(polygons(cam[:4] + (float(hor),)))[0]
    dark = [[v == 2 for v in pens(render(l, c, y))] for y, (l, c) in enumerate(still)]
    patches, patched = [], set()
    for i, (a, b) in enumerate(rows):
        xs = [x for y in range(a, b) for x in range(320) if dark[y][x]]
        if not xs or a >= hor + 20:
            continue
        patched.update(range(a, b))
        for x in range(min(xs), max(xs) + 1, 16):
            px = [(x + dx, a + dy) for dy in range(16) for dx in range(16)]
            on = [yy < b and xx < 320 and dark[yy][xx] for xx, yy in px]
            plain = bytes(6 if o else 0 for o in on)
            holed = bytes(6 if o and not glyph[yy][xx] else 0 for o, (xx, yy) in zip(on, px))
            if any(plain):
                patches.append((x, a, i, plain, holed))
    print(f"caption: {len(patches)} sprite patches")
    assert len(patches) <= 16
    ride, ride_at = ship.ride()
    for f in range(total):
        text, sp, hold, kind = {}, b"", False, 0
        if f < n1:                               # the pyramids
            cam = camera(KEYS, f / FPS)
            hor = round(cam[4])
            polys = polygons(cam[:4] + (float(hor),))
            hold = h0 <= f < h1
            if f == 0:
                sp += b"\5" + b"".join(map(rgb, SAND_INKS)) + spr.show([])
            if 1 <= f <= len(patches):
                sp += spr.load(f - 1, patches[f - 1][3])
            if f >= 1:
                sp += spr.show([(x * 2, y, 9) for x, y, _, _, _ in patches] if hold else [])
            if hold:                             # the letters' holes, when the typing gets there
                for k, (x, y, i, _, holed) in enumerate(patches):
                    at = i * 38 + x // 8
                    if at < (f - h0) * 3 - 7 <= at + 3:
                        sp += spr.load(k, holed)
        elif f < n1 + n2:                        # the ship carries the melon
            t = (f - n1) / FPS
            hor, kind = 82, 1
            polys = ship.ship_polys(t)
            if f == n1:
                sp += b"\5" + b"".join(map(rgb, SHIP_INKS))
                for k, c in enumerate(ride):
                    sp += spr.load(k, ride[c])
            dx, dy = ship.drift(t)
            sp += spr.show([(round((ride_at[0] + c * 16 + dx) * 2), round(ride_at[1] + r * 16 + dy), 9) for c, r in ride])
        else:                                    # the melon tumbles away
            t = (f - n1 - n2) / FPS
            cam = camera(FLY_KEYS, t)
            hor, kind = 82, 1
            polys = polygons(cam)
            if f == n1 + n2:
                sp += b"\5" + b"".join(map(rgb, SAND_INKS))
            i = (f - n1 - n2) // 2
            if (f - n1 - n2) % 2 == 0:
                m = ship.fly(i + 3) if i + 3 < 65 else None
                half = 8 * (i & 1)
                want = [(0, 0, 0)] * 16
                if m:
                    cells, x, y, pw, ph, mag = m
                    for k, c in enumerate(cells):
                        sp += spr.load(half + k, cells[c])
                        want[half + k] = ((x + c[0] * 16 * pw) * 2, y + c[1] * 16 * ph, mag)
                sp += spr.show(want)
        lines, edges = chains(polys)
        if hold:
            n = (f - h0) * 3 - 10                # typewriter: 3 columns of 8 pixels a frame
            for i, (a, b) in enumerate(rows):
                vis = max(0, min(40, n - i * 38)) * 8
                for yy in range(a, min(H, b + 2)):
                    if yy in text:
                        continue
                    text[yy] = (lambda row, yy=yy, vis=vis, w=yy < b: captioned(row, yy, glyph, vis, w, yy in patched))
        band = hors.setdefault((hor, hold, kind), len(hors))
        data = bytes([band]) + sp + encode(bufs[f & 1], lines, edges, text)
        if len(data) > peak[0]:
            peak = (len(data), f)
        frames.append(data)
        if f in CHECK:                           # for tools/test_desert.py: the buffer this frame leaves
            (OUT / f"expect_{f}.bin").write_bytes(b"".join(bytes(r) for r in bufs[f & 1].row))
    pages, ptr = [], [None] * len(frames)
    for i in sorted(range(len(frames)), key=lambda i: -len(frames[i])):   # first fit, largest first
        d = frames[i]
        n = next((n for n, p in enumerate(pages) if len(p) + len(d) <= 0x4000), None)
        if n is None:
            n = len(pages)
            pages.append(bytearray())
        ptr[i] = (n + 1, 0xC000 + len(pages[n]))
        pages[n] += d
    for i, p in enumerate(pages):
        (OUT / f"page{i + 1}.bin").write_bytes(bytes(p))
    spages = (len(spr.bytes) + 0x3FFF) >> 14
    for i in range(spages):
        (OUT / f"spr{i + 1}.bin").write_bytes(bytes(spr.bytes[i << 14:(i + 1) << 14]))
    db = lambda v: "\n".join("        defb " + ",".join(map(str, v[i:i + 24])) for i in range(0, len(v), 24))
    t = ["; generated by poc/desert/gen.py", f"NFRAMES equ {total}", f"FIRSTPAGE equ {spages + 1}", "        align 256", "CTAB:"]
    # the cut-byte tables, 2 pages a pair: the first 19 are made in RAM at start
    ram = ([0x93 + 2 * i for i in range(6)] + [0xA5 + 2 * i for i in range(13)])[:len(pairs)]
    for l, r in list(pairs)[len(ram):]:
        for par in (0, 1):
            t.append(db([comp(PAT[l][par], PAT[r][par], i >> 6) for i in range(256)]))
    t.append("RAMTAB:                            ; page, then 4 bytes: one for each 64 entries")
    for pg, (l, r) in zip(ram, pairs):
        for par in (0, 1):
            t.append(db([pg + par] + [comp(PAT[l][par], PAT[r][par], k) for k in range(4)]))
    t.append("        defb 0")
    t.append("PAIRTAB:")
    for i, (l, r) in enumerate(pairs):
        t.append(f"        defb {ram[i] if i < len(ram) else f'CTAB/256+{2 * (i - len(ram))}'}," + ",".join(str(v) for v in (*PAT[l], *PAT[r])) + ",0,0,0")
    t += ["        align 256", "LTLO:", db([(0x4000 + (y >> 3) * 80 + (y & 7) * 0x800) & 255 for y in range(256)]),
          "LTHI:", db([((0x4000 + (y >> 3) * 80 + (y & 7) * 0x800) >> 8) & 255 for y in range(256)])]
    t.append("BANDS0:")
    t += [f"        defw band_{i}" for i in range(len(hors))]
    for (hor, hold, kind), i in hors.items():
        t += [f"band_{i}:", db(bandtable(hor, rows if hold else None, LOW if kind else BANDS))]
    t.append("FRAMES:")
    t += [f"        defb {p}\n        defw {a}" for p, a in ptr]
    (OUT / "tables.inc").write_text("\n".join(t) + "\n")
    size = sum(map(len, frames))
    print(f"frames {total} ({n1} + {n2} + {n3}), {spages} sprite pages, {len(pages)} frame pages, {size} bytes ({size / (total / FPS):.0f} a second), largest {peak}, "
          f"pairs {len(pairs)}, bands {len(hors)}, {stats}")


if __name__ == "__main__":
    main()
