"""sgen.py OUT: SINEDOTS 3D's dots for welcome.xpr (block 1), from sinedots.py's model: every 2nd row and dot (38 x 25), mode 1, a
picture every 2 frames (25 a second; ASiC's choice, 2026-12-19), the original's draw due at the picture's first tick.

What the Plus shows (cpc(n)): row k (even) of draw n, its dots j (even), at line y + YOFF and pixel x + XOFF; pen 3 the near
band, 2 the middle, 1 the far, drawn far first and written whole (a byte two dots share shows the nearer's).  The wave row
a row picks: the original's (s K) >> 16 with s's lowest bit dropped (wrow(): a table a row).

Writes to OUT: srow.bin (the rows' code, run as the upper ROM: pages 15 and 16), swave1/2/3.bin (each surface's heights,
dot-major: 25 pages of 256), sltab.bin (the line tables: A's low and high bytes, B's), stab.bin (RSU, the rows' WT, the
palettes), srec.bin (the pictures' records), sgen.inc.
"""
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sinedots as S  # noqa: E402

YOFF, XOFF = 9, 153                 # the Plus's line y + 9 (the Amiga's 54 + y is the creature's 13 + y; 4 higher to fit 232
                                    # lines), pixel x + 153 (the original's 152 + 1: 15 pixels left, in the 80-byte screen)
ROWS = list(range(0, 75, 2))        # the rows drawn (k), far first in time: drawn from the last
DOTS = list(range(0, 50, 2))
NR, ND = len(ROWS), len(DOTS)
TS = 9251                           # picture 0 (draw 1's tick); picture m from tick TS + 2 m
TEND = 10786                        # past the last draw's
NPIC = (TEND - TS + 1) // 2
NLINE = 232                         # lines 0 to 199: the main bank; 200 to 231: bank 2's first 640 bytes of each 2 KB (A's, B's)
WAVE = 0x4000                       # the current surface's heights (bank 1): dot j's page WAVE + 256 j
LT = 0x5900                         # the line tables: A's low, high; B's low, high
SCRATCH = 0x8280                    # (a line no dot reaches)
ROWPAGE = (15, 16)                  # the rows' code: the upper ROM's pages (block 1)
P16CODE = 0x2400                    # page 16: the part's code and tables below this; the rows' code from here


def addr(buf, ln, col=0):
    """screen buf's (0: A, bank 3; 1: B, bank 0) address of line ln"""
    if not 0 <= ln < NLINE:
        return SCRATCH + col
    if ln < 200:
        return (0xC000 if buf == 0 else 0x0000) + (ln >> 3) * 80 + (ln & 7) * 0x800 + col
    return 0x8000 + 320 * buf + ((ln - 200) >> 3) * 80 + (ln & 7) * 0x800 + col


def mask(x, pen):
    p = x & 3
    return (0x80 >> p if pen & 1 else 0) | (0x08 >> p if pen & 2 else 0)


def pen(k):
    return 3 if k < 22 else 2 if k < 48 else 1


RSU = [v + 128 for v in S.RS]                     # the rows' sine + 128
WT = [[((2 * i - 256) * S.ROWS[k][0]) >> 16 for i in range(256)] for k in ROWS]    # drawn row r's wave row at s = 2 i - 256


def wrow(r, p, q):
    """drawn row r's wave row (-128 to 127) at the rows' sine indexes p, q: the original's (s K) >> 16, s's lowest bit dropped"""
    return WT[r][(RSU[p] + RSU[q]) >> 1]


def record(n):
    """draw n (None: nothing): (p, q of the first row drawn, that row's index r0, the surface, pstep) """
    if n is None:
        return None
    s = S.surface(n)
    P, Q = S.phases(n)
    first = S.first(n)
    k0 = first + (first & 1)
    pstep = -6 if s == 0 else -8
    P = (P + (k0 - first) * pstep) & 0xFFFF
    Q = (Q + (k0 - first) * -10) & 0xFFFF
    return ((P >> 1) & 255, (Q >> 1) & 255, k0 // 2, s, pstep // 2 * 2)


_TABS = {}


def cpc(n):
    """draw n as the Plus shows it: {(line, byte): value} (pixels: mode 1 masks), and the 3 pens"""
    if n is None:
        return {}, (0, 0, 0)
    p, q, r0, s, dp = record(n)
    if s not in _TABS:
        _TABS[s] = S.table(s)
    tab = _TABS[s]
    out = {}
    for r in range(NR - 1, r0 - 1, -1):                 # far first: the near ones written over them
        pr = (p + (r - r0) * dp) & 255
        qr = (q + (r - r0) * -10) & 255
        w = wrow(r, pr, qr)
        k = ROWS[r]
        K, x0, st, line, plane = S.ROWS[k]
        for j in DOTS:
            out_x = xs(k)[j]
            y = line + tab[128 + w][j] + YOFF
            out[(y, out_x >> 2)] = mask(out_x, pen(k))
    c = S.colours(n)
    return out, (c[3], c[1], c[0])


_XS = {}


def xs(k):
    """row k's dots' pixels (the original's x stepping, 16 bits)"""
    if k not in _XS:
        K, x0, st, line, plane = S.ROWS[k]
        x, out = x0, []
        for j in range(S.NDOT):
            out.append((x >> 7) + XOFF)
            x = S.s16(x + st)
        _XS[k] = out
    return _XS[k]


def shown(m):
    """picture m's draw (None: none)"""
    return S.timeline(TS + 2 * m)


def heights(s):
    """surface s's heights, dot-major: page jj, byte 128 + w: the height (signed) of dot DOTS[jj] in wave row w"""
    tab = S.table(s)
    out = bytearray()
    for j in DOTS:
        out += bytes(tab[e][j] & 255 for e in range(256))
    return bytes(out)


def line_tables():
    out = bytearray()
    for buf in (0, 1):
        a = [addr(buf, ln) for ln in range(256)]
        out += bytes(v & 255 for v in a) + bytes(v >> 8 for v in a)
    return bytes(out)


def asic(c):
    return bytes((((c >> 8) & 15) << 4 | (c & 15), (c >> 4) & 15))


def row_code(r, lts):
    """drawn row r's code (D: the heights' page - 1, E: 128 + w, B: the line table's page; SP the erase list, IY the return)"""
    k = ROWS[r]
    K, x0, st, line, plane = S.ROWS[k]
    base = (line + YOFF) & 255
    code = bytearray((0x0E, base))                                       # ld c,base
    for j in DOTS:
        px = xs(k)[j]
        xb, m = px >> 2, mask(px, pen(k))
        code += bytes((0x14, 0x1A, 0x81, 0x6F, 0x60, 0x7E))               # inc d / ld a,(de) / add a,c / ld l,a / ld h,b / ld a,(hl)
        carry = False
        if xb:
            code += bytes((0xC6, xb))                                    # add a,xb
            carry = any((lo + xb) > 255 for lo in lts)
        code += bytes((0x24, 0x66, 0x6F))                                 # inc h / ld h,(hl) / ld l,a
        if carry:
            code += bytes((0x30, 0x01, 0x24))                             # jr nc,$+3 / inc h
        code += bytes((0x36, m, 0xE5))                                    # ld (hl),m / push hl
    code += bytes((0xFD, 0xE9))                                           # jp (iy)
    return bytes(code)


def main():
    out = pathlib.Path(sys.argv[1])
    lt = line_tables()
    lts = set(lt[0:256]) | set(lt[512:768])
    # the rows' code: page 15 from 0, then page 16 from P16CODE
    rows, at, page, ent = [bytearray(), bytearray()], 0, 0, []
    for r in range(NR):
        c = row_code(r, lts)
        if len(rows[0]) + len(c) > 0x4000:
            page = 1
        base = 0 if page == 0 else P16CODE
        ent.append((ROWPAGE[page], 0xC000 + base + len(rows[page])))
        rows[page] += c
    assert P16CODE + len(rows[1]) <= 0x4000, len(rows[1])
    (out / "srow15.bin").write_bytes(bytes(rows[0]))
    (out / "srow16.bin").write_bytes(bytes(rows[1]))
    # each surface's heights packed in pieces of 8 pages (2 KB: spart.inc's swpiece unpacks one a frame), one after another; swz.inc
    # their offsets
    sys.path.insert(0, str(HERE.parent.parent / "tools"))
    import zxpack
    swz = []
    for s in range(3):
        h = heights(s)
        assert len(h) <= 32 * 256
        h = bytes((h[i] - (h[i - 1] if i % 256 else 0)) & 255 for i in range(len(h)))   # each page's steps (spart.inc's slsum adds them up)
        pk = bytearray()
        for i in range(0, len(h), 2048):
            swz.append(len(pk))
            pk += zxpack.encode(bytes(h[i:i + 2048]))
        swz += [0] * (4 - len(swz) % 4 if len(swz) % 4 else 0)
        (out / f"swave{s + 1}.bin").write_bytes(bytes(pk))
    (out / "swz.inc").write_text("swz:    defw " + ",".join(str(v) for v in swz) + "\n")
    # surface 0's heights as sload would leave them in SWAVE, unpacked (block 1's page 18: spart.inc copies them at the start; unpacking
    # took 10 frames there, and the title leaves the dots 5 before picture 0)
    h0 = bytes(heights(0))
    assert len(h0) == ND * 256, len(h0)
    (out / "swave1r.bin").write_bytes(h0)
    (out / "sltab.bin").write_bytes(lt)
    # stab.bin (page-aligned): RSU, then each drawn row's WT (128 + w), a page each; the palettes
    tab = bytearray(bytes(RSU))
    for r in range(NR):
        tab += bytes((v + 128) & 255 for v in WT[r])
    pals, palidx = [], {}
    recs = bytearray()
    for m in range(NPIC):
        n = shown(m)
        rec = record(n)
        c = cpc(n)[1] if n is not None else (0, 0, 0)
        if c not in palidx:
            palidx[c] = len(pals)
            pals.append(c)
        if rec is None:
            recs += bytes((0, 0, NR, palidx[c]))
        else:
            p, q, r0, s, dp = rec
            recs += bytes((p, q, r0 | (s << 6), palidx[c]))
    assert len(pals) <= 256
    palat = len(tab)
    for c in pals:
        tab += b"".join(asic(v) for v in c)
    (out / "stab.bin").write_bytes(bytes(tab))
    (out / "srec.bin").write_bytes(bytes(recs))
    lines = [f"; sgen.py's: SINEDOTS 3D's dots",
             f"SNR     equ {NR}", f"SND     equ {ND}", f"STS     equ {TS}", f"SNPIC   equ {NPIC}",
             f"SWAVE   equ 0x{WAVE:04X}", f"SLT     equ 0x{LT:04X}", f"SSCRATCH equ 0x{SCRATCH:04X}",
             f"SP16CODE equ 0x{P16CODE:04X}", f"STABLEN equ {len(tab)}", f"SPALAT  equ {palat}",
             f"SRECLEN equ {len(recs)}",
             "; the rows' entries: the upper ROM's page, the address"]
    lines.append("srowent:")
    for pg, a in ent:
        lines.append(f"        defb PG1_{pg}")
        lines.append(f"        defw 0x{a:04X}")
    (out / "sgen.inc").write_text("\n".join(lines) + "\n")
    print(f"rows' code: {len(rows[0])} + {len(rows[1])} bytes; tables {len(tab)}; records {len(recs)}; palettes {len(pals)}")


if __name__ == "__main__":
    main()
