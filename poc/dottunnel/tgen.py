"""tgen.py OUT: the dot tunnel on the Plus (tunnel.py's model): its pictures, the rings' code, the line tables, the colours.

ASiC's choice (2026-12-19): every 2nd dot of the original's; every 2nd ring took ~55 ms a picture (a picture every 4
frames), so every RSTEP = 3rd ring, a picture every PER = 3 frames (TRSTEP=, TPER= to try others).
Mode 1, the balls' screens (88 bytes x 256 lines, the Amiga's lines 12 to 267, x + 16): pen 1 the far plane, 2 the middle,
3 the near (the near's over the others: far rings first, the middle's clear the far's bit).

Picture n (1 .. NP) = the original's draw 2 + PER (n - 1), shown from tick T0SHOW + PER (n - 1) into screen n & 1 (A even).  Each ring's code
(block 2's pages 1 to 5, in the gaps the stars' lists leave: b2free.txt) runs through the lower ROM, at 0x0000 while screen A
is drawn and at 0x4000 for B (under the ROMs): per row L = Lc + dy its line from two tables (IX: the low bytes, IY: the high,
at the ring's centre Lc), per byte `ld e,col / add hl,de / ld a,(hl) / [and] / or / ld (hl),a / push hl` (D = 0; the push
lists the byte for the wipe two pictures later), `jp TRET` at the end.  Lines 184 to 191 (row 23, the bank's end at column 24)
go to a buffer, copied out after the picture; lines off the screen to a scratch line.
"""
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import tunnel as T                                          # noqa: E402
sys.path.insert(0, str(HERE.parent / "cart"))
import pmap                                                 # noqa: E402

import os                                                   # noqa: E402
RSTEP = int(os.environ.get("TRSTEP", "3"))      # every RSTEP-th ring call of the original's
PER = int(os.environ.get("TPER", "3"))          # a picture every PER frames: picture n the original's draw 2 + PER (n - 1)
NP = (766 - 2) // PER + 1                       # pictures 1 .. NP (draw 766: the last ring)
TTAKE = 5960                                    # the tunnel's part from here (the balls black from 5958: bgen.py)
T0SHOW = 5977                                   # picture n shown from T0SHOW + PER (n - 1) (the original's draw then: T.TON, draw 2)
TEND = 6760                                     # the colours table to here (black from TOFF)
RINGPG = (1, 2, 3)                              # the rings' pages (block 2's: the lower ROM's)
CRE1 = (0x1300, 12996 - 16)                     # page 1's creature part (welcome.asm's cre1.bin)
TPPAGE = 30                                     # the code's and tables' page (the upper ROM: its first 10384 bytes)
RECS = ((16, 0x2300, 0x4000), (30, 13984, 0x4000))    # the pictures' records: block 2's free room (after the balls' part;
                                                # after the stars' third table)
CY = 128                                        # the rings' centre line (the Amiga's 140, less 12)
XOFF = 176                                      # the centre's x (160 + 16)

# RAM (bank 2's gaps, 0x8300-0x87F7, 0xB360-0xB7FF, 0xBB00-0xBFFF; their images in bank 0 xor 0x8000 for screen B's)
LTLO = 0x8300                                   # the lines' low bytes (both screens)
LTHI = 0x8480                                   # the high bytes, screen A's; B's at LTHI ^ 0x8000 (xor 0x80)
BUF = 0xB400                                    # row 23's lines (8 x 88), A's; B's at BUF ^ 0x8000
SCR = 0xB6C0                                    # the scratch line (88 bytes), A's; B's at SCR ^ 0x8000
TRAM = 0xBB08                                   # the RAM code (IVT at 0xBB00): TDONE (the list's end) first, then TRET
TEND_ADDR = TRAM                                # (tpart.inc's TDONE)
TRET = TRAM + 6                                 # (where a ring's code ends)
TOPS = ((0x1000, 0x1800, 0x2000), (0x2800, 0x3000, 0x4000))    # each screen's wipe lists: 3 pieces, each from its top down 1280 bytes
WL, WR = 4, 84


def ring_dots(r):
    """ring r's kept dots: (dy, x) on the 352-wide screen"""
    k, pl, pts = T.rings()[r]
    return pl, [(dy, XOFF + dx) for d, (dx, dy) in enumerate(pts) if d % 2 == 0]


def pictures():
    """per picture n (index n - 1): [(ring, Lc)] far first"""
    f = T.frames()
    rs, wv = T.rings(), T.wave()
    out = []
    for n in range(1, NP + 1):
        fr = f[2 + PER * (n - 1)]
        pa, pb = fr["pa"], fr["pb"]
        rings = []
        for i in range(fr["calls"]):
            y0 = T.s16(((wv[pa >> 1] + wv[pb >> 1]) * T.s16(rs[fr["off"] + 6 * i][0])) >> 16)
            pa, pb = (pa + 4) & 0x1FE, (pb + 6) & 0x1FE
            if i % RSTEP == 0:
                rings.append((fr["off"] + 6 * i, CY + y0))
        out.append(rings[::-1])
    return out


def picture(n):
    """picture n's pens: 256 rows of 352 (0 none, 1 far, 2 middle, 3 near)"""
    pic = [[0] * 352 for _ in range(256)]
    for r, lc in pictures()[n - 1]:
        pl, dots = ring_dots(r)
        pen = 3 - pl
        for dy, x in dots:
            y = lc + dy
            if 0 <= y < 256 and pic[y][x] < pen:
                pic[y][x] = pen
    return pic


def due(t):
    """the picture tick t shows (0: none)"""
    if t < T.TON or t >= T.TOFF:
        return 0
    return min(NP, (t - T0SHOW) // PER + 1)


def screen_addr(line, col):
    """screen A's address of (line, column)"""
    o = (line >> 3) * 88 + col
    return (0x4000 if o < 2048 else 0x8000 - 2048) + o + (line & 7) * 0x800


def mask(x, pen):
    p = x & 3
    return (0x80 >> p if pen & 1 else 0) | (0x08 >> p if pen & 2 else 0)


def ring_code(r, lcs, tret):
    """ring r's code (its visible dots: those on the screen at some centre in lcs), and how many bytes it pushes"""
    pl, dots = ring_dots(r)
    pen = 3 - pl
    rows = {}
    for dy, x in dots:
        if not any(0 <= lc + dy < 256 for lc in lcs):
            continue
        assert WL <= x >> 2 < WR
        c = rows.setdefault(dy, {})
        c[x >> 2] = c.get(x >> 2, 0) | mask(x, pen)
    code = bytearray()
    shift = 0
    pushes = 0
    for dy in sorted(rows):
        if not -128 <= dy - shift <= 127:
            ns = dy + 100 if dy < 0 else dy - 100
            code += bytes((0x11,)) + struct.pack("<h", ns - shift)      # ld de,n
            code += bytes((0xDD, 0x19, 0xFD, 0x19, 0x16, 0x00))           # add ix,de / add iy,de / ld d,0
            shift = ns
        d = (dy - shift) & 0xFF
        code += bytes((0xDD, 0x6E, d, 0xFD, 0x66, d))                     # ld l,(ix+d) / ld h,(iy+d)
        at = 0
        for col in sorted(rows[dy]):
            m = rows[dy][col]
            code += bytes((0x1E, col - at, 0x19, 0x7E))                   # ld e,n / add hl,de / ld a,(hl)
            if pen == 2:
                code += bytes((0xE6, 0xFF ^ ((m & 0x0F) << 4)))           # and n: the far's bits of these pixels off
            code += bytes((0xF6, m, 0x77, 0xE5))                          # or n / ld (hl),a / push hl
            at = col
            pushes += 1
    code += bytes((0xC3,)) + struct.pack("<H", tret)                      # jp TRET
    return bytes(code), pushes, shift


def tables(lo_line, hi_line):
    """LTLO, LTHI (screen A's) for lines lo_line .. hi_line"""
    lo, hi = bytearray(), bytearray()
    for ln in range(lo_line, hi_line + 1):
        if 0 <= ln < 256 and not 184 <= ln < 192:
            a = screen_addr(ln, 0)
        elif 184 <= ln < 192:
            a = BUF + 88 * (ln - 184)
        else:
            a = SCR
        lo.append(a & 255)
        hi.append(a >> 8)
    return bytes(lo), bytes(hi)


def asic(c):
    return bytes((((c >> 8) & 15) << 4 | (c & 15), (c >> 4) & 15))


def write(out, tret):
    out = pathlib.Path(out)
    pics = pictures()
    used = {}
    for rings in pics:
        for r, lc in rings:
            used.setdefault(r, set()).add(lc)
    order = sorted(used)
    idx = {r: i for i, r in enumerate(order)}
    # the rings' code into block 2's free gaps (pages 1 to 5: the stars' block-2 images)
    names = {1: "b2stB0", 2: "b2stB1", 3: "b2stB2", 4: "b2stA0", 5: "b2stA1", 6: "b2sdat"}
    imgs = {p: bytearray((out / f"{nm}.bin").read_bytes()) for p, nm in names.items()}
    gaps = [tuple(map(int, ln.split())) for ln in (out / "b2free.txt").read_text().split("\n") if ln]
    gaps = [[p, a, e] for p, a, e in gaps if p in imgs]
    # (single cart: only in pages 1 to 3, which the lower ROM reads anyway, the stars' B tables: block 2's 4 to 6 the upper ROM's
    # only, and the cart's block of blocks 0 and 2 has the lower ROM's 7 pages for the rest; not in page 1's creature part, cre1.bin)
    cut = []
    for p, a, e in gaps:
        if p not in RINGPG:
            continue
        for a2, e2 in ((a, min(e, CRE1[0])), (max(a, CRE1[1]), e)) if p == 1 else ((a, e),):
            if e2 > a2:
                cut.append([p, a2, e2])
    gaps = cut
    tdir = bytearray()
    npush = {}
    lo_line, hi_line, maxpush, total = 999, -999, 0, 0
    for r in order:
        code, pushes, _ = ring_code(r, used[r], tret)
        npush[r] = pushes
        pl, dots = ring_dots(r)
        for dy, x in dots:
            if any(0 <= lc + dy < 256 for lc in used[r]):
                lo_line, hi_line = min(lo_line, min(used[r]) + dy), max(hi_line, max(used[r]) + dy)
        g = min((g for g in gaps if g[2] - g[1] >= len(code)), key=lambda g: g[2] - g[1])
        imgs[g[0]][g[1]:g[1] + len(code)] = code
        tdir += bytes((pmap.pg(2, 2, g[0]),)) + struct.pack("<H", g[1])   # (the cart's page: the lower ROM's, 0 to 7)
        g[1] += len(code)
        maxpush = max(maxpush, pushes)
        total += len(code)
    for p, nm in names.items():
        (out / f"t{nm}.bin").write_bytes(bytes(imgs[p]))
    # the tables: line L at TB0 + L
    lt_lo, lt_hi = tables(lo_line, hi_line)
    tb0 = -lo_line
    assert LTLO + len(lt_lo) <= LTHI and LTHI + len(lt_hi) <= 0x8600
    assert BUF + 8 * 88 <= SCR and SCR + 88 <= 0xB800
    # each ring r at slot r // RSTEP (the rings all alike mod RSTEP: 6 slots from a ring to the next): its page, its code's
    # address, 2 x its pushes
    assert len({r % RSTEP for r in order}) == 1
    rdir = bytearray(4 * (max(order) // RSTEP + 1))
    for r in order:
        rdir[4 * (r // RSTEP):4 * (r // RSTEP) + 4] = tdir[3 * idx[r]:3 * idx[r] + 3] + bytes((2 * npush[r],))
    # the pictures' records (RECS: block 2's free room): the count, 2 x the far ring's slot, each ring's centre line + TB0 (far first: the
    # rings 6 RSTEP apart); tpart.inc's tprep makes TLIST of it, placing each ring's pushes in its screen's wipe list (TOPS), as here
    regions = [list(g) for g in RECS]
    ptrs = bytearray()
    pmax = 0
    for n, rings in enumerate(pics, 1):
        b = n & 1
        sps, k = list(TOPS[b]), 0
        for i, (r, lc) in enumerate(rings):
            assert r == rings[0][0] - 6 * RSTEP * i and 0 <= tb0 + lc < 256
            if sps[k] - 2 * npush[r] < TOPS[b][k] - 1280:
                k += 1
            sps[k] -= 2 * npush[r]                      # (an IndexError: more than 3 pieces)
        rec = struct.pack("<BH", len(rings), 2 * (rings[0][0] // RSTEP)) + bytes(tb0 + lc for r, lc in rings)
        g = next(g for g in regions if g[2] - g[1] >= len(rec))
        ptrs += bytes((0x80 + pmap.pg(2, 2, g[0]),)) + struct.pack("<H", 0xC000 + g[1])
        g.append(rec)
        g[1] += len(rec)
        pmax = max(pmax, len(rings))
    for g, (pg, a0, e0) in zip(regions, RECS):
        img = bytearray(0x4000)
        img[a0:g[1]] = b"".join(g[3:])
        (out / f"trec{pg}.bin").write_bytes(bytes(img))
    # each tick from TTAKE: pens 1 to 3 (far, middle, near), the picture due (a word)
    ticks = bytearray()
    for t in range(TTAKE, TEND):
        dr, (near, mid, far) = T.display(t)
        ticks += asic(far) + asic(mid) + asic(near) + struct.pack("<H", due(t))
    tdir = rdir
    (out / "tdata.bin").write_bytes(bytes(tdir) + bytes(ptrs) + bytes(ticks) + lt_lo + lt_hi)
    (out / "tgen.inc").write_text(f"""; tgen.py: the dot tunnel's data (block 2: pages 1 to 6 the rings' code, {[g[0] for g in RECS]} the pictures, {TPPAGE} the rest)
TTAKE   equ {TTAKE}
TTEND   equ {TEND}
TNP     equ {NP}
TNRING  equ {len(order)}
TPMAX   equ {pmax}
TRMAX   equ {max(6 + 8 * (len(r) + 1) for r in pics)}
TRAWMAX equ {3 + pmax}
TPPAGE  equ PG2_{TPPAGE}
TLTN    equ {len(lt_lo)}
TB0     equ {tb0}
LTLO    equ 0x{LTLO:04X}
LTHI    equ 0x{LTHI:04X}
TBUF    equ 0x{BUF:04X}
TSCR    equ 0x{SCR:04X}
TRAM    equ 0x{TRAM:04X}
TD_DIR  equ 0                           ; (offsets in tdata.bin) each ring r at 4 r / 2: its page, its code's address, 2 x its pushes
TD_PTR  equ {len(tdir)}                 ; each picture's record: the page (0x80 +), the address
TD_TICK equ {len(tdir) + len(ptrs)}     ; each tick from TTAKE: pens 1 to 3 (ASIC), the picture due
TD_LTLO equ {len(tdir) + len(ptrs) + len(ticks)}
TD_LTHI equ {len(tdir) + len(ptrs) + len(ticks) + len(lt_lo)}
TD_END  equ {len(tdir) + len(ptrs) + len(ticks) + 2 * len(lt_lo)}
""")
    return dict(rings=len(order), code=total, recbytes=sum(g[1] - a for g, (_, a, e) in zip(regions, RECS)), maxpush=maxpush, lines=(lo_line, hi_line), pmax=pmax,
                free=sum(e - a for p, a, e in gaps))


if __name__ == "__main__":
    T.WELCOME = sys.argv[1]                                 # (the tune's hits from this build's expect.pickle)
    print(write(sys.argv[1], TRET))
