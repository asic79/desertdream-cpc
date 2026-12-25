"""gen.py: the starfield's data for the Plus (README.md), and the model of every tick.  python3 gen.py OUT

Screen: mode 1, 352 x 256, 88 bytes a line; line s is the original's line s + 12; a mirror at 255 - s, x 351 - x, in its own
bitplane (the original's far stars' mirror is a line higher; 255 - s keeps its address a constant less the star's).  Two screens: A at 0x4000 (banks 1 and 2), B at 0xC000 (banks 3 and 0).
Pictures: picture m shows at ticks T0 + 2m and T0 + 2m + 1, the original's draw 2m - 2 (loop frame 2m - 2 mod 64, so loop picture
q = (m - 1) mod 32), its first n entries (2n stars and their mirrors), n at most NMAX.  Picture m goes into screen m & 1: A for odd q.
Out: sdir.inc (each loop picture's page and its 16 groups' addresses), stA*.bin / stB*.bin (the groups: a star's address and its
mirror's, a word each: the mirror's stored saves 3 us a star drawn and 3 erased),
sdat.bin (16 counts for each picture m, then each tick's band: top, bottom, text), sband.bin (the two texts in the CRTC's order),
sdata.inc."""
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import stars  # noqa: E402
sys.path.insert(0, str(HERE.parent / "cart"))
import pmap  # noqa: E402

T0 = 2370                       # the tick of the original's draw 0 (its first stars show at 2373, draw 1)
NMAX = 325                      # entries: 650 stars and their 650 mirrors (our 1300, 2026-12-16: 1800 left no time where the tune plays samples)
NCUBE = 25                      # the rainbow cube's part (pictures from SPCUBE): 100 stars with their mirrors (our choice, 2026-12-17;
TEND = 4844                     # the original's 256 pairs, one fewer a frame from 4616, never below 28 by TEND, poc/rainbow)
Y0 = 12                         # the original's first line shown
VTOP = 0x1C + Y0                # the copper's line of our line 0
BLACK, NEAR, FAR, BOTH = 0x000, 0xDEF, 0x79A, 0xFFF
BANDPAL = (0x023, 0xABD, 0x78A, 0x246)
EDGE = 0xEEF
ORIGPAL = (0x023, 0xEEF, 0xABD, 0x89C, 0x78A, 0x569, 0x358, 0x246)
CEDGE, CMID = 0xFAFF, 0xC2FF    # the mirror's address: C - the star's (C by where the star's offset is in the line's 2816)
PAGES = {0: (4, 5, 30), 1: (1, 2, 3)}     # the cart's pages of A's tables (the upper ROM: any) and B's (the lower ROM's: 0 to 7)


def addr(s, b, screen):
    """line s, byte b -> the address in screen 0 (A) or 1 (B)"""
    o = (s >> 3) * 88 + b
    a = (0x4000, 0xC000)[screen] + (s & 7) * 0x800 + o + (0x3800 if o >= 2048 else 0)
    return a & 0xFFFF, o


def mask(x, plane):
    return (0x80 if plane == 0 else 0x08) >> (x & 3)


def stars_of(f):
    """loop frame f -> each star (in the original's order) as (x, s, plane), or None off our screen"""
    out = []
    for off, bit in TABLE[f]:
        y, c = divmod(off, 88)                  # (the original's line starts 0x16 bytes before x = 0: x 0 is the middle)
        x = (c % 44) * 8 + 7 - bit
        s = y - Y0
        out.append((x, s, c // 44) if 0 <= s < 256 and 0 <= y < 279 else None)
    return out


def groups(f, screen):
    """loop frame f -> 16 lists of (star index, address, its mirror's): group = pixel (x & 3) + 4 plane + 8 (the middle's C)"""
    g = [[] for _ in range(16)]
    for i, st in enumerate(stars_of(f)[:2 * NMAX]):
        if st is None:
            continue
        x, s, plane = st
        a, o = addr(s, x >> 2, screen)
        mid = 768 <= o < 2048
        a2, o2 = addr(255 - s, 87 - (x >> 2), screen)
        assert a2 == ((CMID if mid else CEDGE) - a) & 0xFFFF
        g[(x & 3) + 4 * plane + 8 * mid].append((i, a, a2))
    return g


def pictures():
    """picture m -> (q, n) or None (nothing shown), for m = 0 .. the stars' last"""
    tl = stars.timeline()
    out = []
    for m in range(len(tl) // 2 + 1):
        d = 2 * m - 2
        out.append(None if d < 2 else ((m - 1) % 32, min(tl[d][0], NMAX)))
    while T0 + 2 * len(out) <= TEND:             # the cube's part: its counts by loop picture alone (scnt1)
        out.append(((len(out) - 1) % 32, NCUBE))
    return out


SPCUBE = len(stars.timeline()) // 2 + 1         # the cube's part's first picture


def band_pixels(txt):
    """text 1 or 2 (textN.bin: the original's 3 bitplanes as colours 0 to 7, 88 lines of 352): 88 lists of 352 pens 0 to 3"""
    a = HERE.joinpath(f"text{txt}.bin").read_bytes()
    rgb = lambda c: ((c >> 8) & 15, (c >> 4) & 15, c & 15)
    near = [min(range(4), key=lambda j: sum((u - v) ** 2 for u, v in zip(rgb(ORIGPAL[i]), rgb(BANDPAL[j])))) for i in range(8)]
    return [[near[v] for v in a[352 * y:352 * y + 352]] for y in range(88)]


def band_bytes(txt):
    """the CRTC's order: line y in slice y & 7, row y >> 3, 88 bytes a row: 8 slices of 11 rows"""
    p = band_pixels(txt)
    out = bytearray(8 * 968)
    for y in range(88):
        for b in range(88):
            v = 0
            for i in range(4):
                pen = p[y][4 * b + i]
                v |= ((pen & 1) << (7 - i)) | ((pen >> 1) << (3 - i))
            out[(y & 7) * 968 + (y >> 3) * 88 + b] = v
    return out


def ticks():
    """tick -> (picture m or None, band (top, bottom, text) or None), in our lines, from T0 to the stars' end"""
    tl = stars.timeline()
    out = {}
    for i, (_, top, bot, txt) in enumerate(tl):
        out[T0 + i] = (i // 2, (top - VTOP, bot - VTOP, txt) if txt else None)
    for t in range(T0 + len(tl), T0 + 2 * len(pictures())):
        out[t] = ((t - T0) // 2, None)
    return out


def frame(tick, pics=None, tk=None):
    """the model's picture at a tick: 256 lists of 352 12-bit colours"""
    pics = pics or pictures()
    m, band = (tk or ticks())[tick]
    p = pics[m]
    pen = [[0] * 352 for _ in range(256)]
    if p:
        q, n = p
        for st in stars_of(2 * q)[:2 * n]:
            if st:
                x, s, plane = st
                pen[s][x] |= 1 << plane
                pen[255 - s][351 - x] |= 1 << plane       # the mirror: through the middle, in its own bitplane
    pal = (BLACK, NEAR, FAR, BOTH)
    img = [[pal[v] for v in row] for row in pen]
    if band:
        top, bot, txt = band
        bp = band_pixels(txt)
        for s in range(top, bot + 1):
            if 0 <= s < 256:
                img[s] = [EDGE] * 352 if s in (top, bot) else [BANDPAL[v] for v in bp[s - top - 1]]
    return img


TABLE = stars.table()

if __name__ == "__main__":
    out = pathlib.Path(sys.argv[1])
    pics = pictures()
    pages = {scr: [bytearray() for _ in PAGES[scr]] for scr in (0, 1)}     # screen -> its pages
    used = []                                                       # (screen, page, from, bytes, q or None: the cube's)
    d = ["; made by poc/stars/gen.py: loop picture q -> its page, its 16 groups' addresses", "sdir:"]
    sizes = {}
    for q in range(32):
        scr = 0 if q % 2 else 1
        g = groups(2 * q, scr)
        data = b"".join(struct.pack("<HH", a, a2) for gr in g for _, a, a2 in gr)
        pg = pages[scr]
        k = next(k for k in range(len(pg)) if len(pg[k]) + len(data) <= 0x4000)
        used.append((scr, k, len(pg[k]), len(data), q))
        base = (0xC000 if scr == 0 else 0x4000) + len(pg[k])
        starts, at = [], base
        for gr in g:
            starts.append(at)
            at += 4 * len(gr)
        pg[k] += data
        d.append(f"        defb {pmap.pg(2, 1, PAGES[scr][k])}  ; q {q}, screen {'AB'[scr]}")   # (the cart's: block 2's the same)
        d.append("        defw " + ",".join(f"0x{a:04X}" for a in starts))
        sizes[q] = len(data)
    d.append("; the cube's part (from picture SPCUBE + 2): loop picture q -> its page, its list (a count, then each pixel's address and mask)")
    d.append("cdir:")
    for q in range(32):
        scr = 0 if q % 2 else 1
        data = bytearray()
        for st in stars_of(2 * q)[:2 * NCUBE]:
            if st:
                x, sl, plane = st
                a, _ = addr(sl, x >> 2, scr)
                a2, _ = addr(255 - sl, 87 - (x >> 2), scr)
                data += struct.pack("<HB", a, mask(x, plane)) + struct.pack("<HB", a2, mask(351 - x, plane))
        assert 0 < len(data) // 3 < 256
        data = bytes((len(data) // 3,)) + data
        pg = pages[scr]
        k = next(k for k in range(len(pg)) if len(pg[k]) + len(data) <= 0x4000)
        d.append(f"        defb {pmap.pg(2, 1, PAGES[scr][k])}  ; q {q}, screen {'AB'[scr]}")   # (the cart's: block 2's the same)
        d.append(f"        defw 0x{(0xC000 if scr == 0 else 0x4000) + len(pg[k]):04X}")
        used.append((scr, k, len(pg[k]), len(data), None))
        pg[k] += data
    cnt = bytearray()
    for p in pics[:SPCUBE] + pics[SPCUBE:SPCUBE + 32]:   # (from SPCUBE: row SPCUBE + (m - SPCUBE) % 32, q = (m - 1) % 32)
        if p is None:
            cnt += bytes(16)
            continue
        q, n = p
        scr = 0 if q % 2 else 1
        g = groups(2 * q, scr)
        c = [sum(1 for i, _, _ in gr if i < 2 * n) for gr in g]
        assert max(c) < 256
        cnt += bytes(c)
    for scr in (0, 1):
        for k in range(len(PAGES[scr])):
            (out / f"st{'AB'[scr]}{k}.bin").write_bytes(bytes(pages[scr][k]).ljust(0x4000, b"\0"))
    # block 2 (the cube's part from SPCUBE - 2: stars.asm's cgo): only the lists it reads, the rest free for later parts (the dot
    # tunnel's code, poc/dottunnel): the big tables of pictures SPCUBE - 4 to SPCUBE + 1 (block 2 draws from SPCUBE - 1, sdpic,
    # each erasing the one two before; one spare) and the cube's lists; b2free.txt: the cart page, the free bytes' first and last
    # + 1 (within the page); page 6's end too (sdat.bin: the counts, the band's rows)
    keep = {(m - 1) % 32 for m in range(SPCUBE - 4, SPCUBE + 2)}
    free = []
    for scr in (0, 1):
        for k in range(len(PAGES[scr])):
            img = bytearray(0x4000)
            src = bytes(pages[scr][k]).ljust(0x4000, b"\0")
            spans = sorted((a, a + n) for s2, k2, a, n, q in used if s2 == scr and k2 == k and (q is None or q in keep))
            for a, e in spans:
                img[a:e] = src[a:e]
            (out / f"b2st{'AB'[scr]}{k}.bin").write_bytes(bytes(img))
            at = 0
            for a, e in spans + [(0x4000, 0x4000)]:
                if a > at:
                    free.append((PAGES[scr][k], at, a))
                at = max(at, e)
    (out / "b2free.txt").write_text("".join(f"{pg} {a} {e}\n" for pg, a, e in free))
    bt = bytearray()
    for i, (_, top, bot, txt) in enumerate(stars.timeline()):
        bt += bytes((top - VTOP, bot - VTOP, txt)) if txt else bytes(3)
    assert len(cnt) + len(bt) <= 0x4000
    (out / "sdat.bin").write_bytes(bytes(cnt + bt).ljust(0x4000, b"\0"))
    # block 2's page 6 (b2sdat.bin): only the counts the cube's part reads (pictures SPCUBE - 6 on: it draws from SPCUBE - 1, each
    # erasing the one two before) and the band's last rows: stars.asm's frame reads a row each frame until the cube's mode is on,
    # a few frames into block 2 (3735 to 3740, rows 1365 to 1370), text 0 but read (a row of other data there drew a band from
    # garbage and lost frames, 2026-12-22); the rest free (b2free.txt)
    k0 = 16 * (SPCUBE - 6)
    r0 = 3 * max(0, len(bt) // 3 - 64)                  # (the last 64 rows: from tick T0 + STICKS - 64 = 3677)
    (out / "b2sdat.bin").write_bytes((bytes(k0) + bytes(cnt[k0:]) + bytes(r0) + bytes(bt[r0:])).ljust(0x4000, b"\0"))
    with open(out / "b2free.txt", "a") as fh:
        fh.write(f"6 0 {k0}\n6 {len(cnt)} {len(cnt) + r0}\n6 {len(cnt) + len(bt)} {0x4000}\n")
    # sband.bin: text 1's 8 slices packed one after another (stars.asm's stext unpacks them), then text 2 as it is at SBT2 (read a
    # row at a time)
    sys.path.insert(0, str(HERE.parent.parent / "tools"))
    import zxpack
    t1 = band_bytes(1)
    pk = b"".join(zxpack.encode(bytes(t1[968 * i:968 * (i + 1)])) for i in range(8))
    (out / "sband.bin").write_bytes(bytes(pk + band_bytes(2)).ljust(0x4000, b"\0"))
    (out / "sdir.inc").write_text("\n".join(d) + "\n")
    tl = stars.timeline()
    (out / "sdata.inc").write_text(f"SPICS   equ {len(pics)}\nSPCUBE  equ {SPCUBE}\nSTICKS  equ {len(tl)}\nSBOFF   equ {len(cnt)}\nSBT2    equ {len(pk)}\n")
    print(f"{len(pics)} pictures; tables {sum(sizes.values())} bytes, the largest picture {max(sizes.values())}; counts {len(cnt)}")
