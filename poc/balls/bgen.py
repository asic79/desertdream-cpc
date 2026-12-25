"""bgen.py: the balls on the Plus (README.md, "On the Plus"): the model of what the screen shows, and the cart's data.

ASiC's choice (2026-12-18, after 75%: too slow): the balls at 65% of the original's size (the centre's offset from the middle, its line's from line
140, the radius), a picture every PER frames.  Picture n is the original's frame k = PER * n (the model frame k shows at tick
TB + k), drawn by the Z80 into the screen n & 1 of two, mode 0: a mode-0 pixel is two of the original's (the left one, or the right
if the left is empty); the centre's x in mode-0 pixels (even original pixels), the lines 1 to 1 (our line 0 is the original's 12).
The back ball first, then the front: its pixels over the back's.  Ball 0's pens 1-7, ball 1's 9-15; the window as the original's
(320 pixels: bytes 4 to 83).

Pages of block 2 (the tune's second version's 12 to 16, unused by this cart):
  12, 13  ball 0's, ball 1's chords as code (the same addresses, the pens differ): chord k with the centre's mode-0 pixel at
          phase ph of its byte (index k | ph << 7) covers the columns centre - E to centre + E (ERL: E; an odd one's first byte
          empty): `ld bc,nn; push bc` from the right, then `jp (iy)`.  CLO, CHI: the code's address; ROW: each row's column 0 in
          screen A (B: + 0x8000)
  14      ROWS: each radius's chords, a line each (ROWP: their addresses by radius)
  blocks 0 and 1, pages 12 to 16 (page 0 is the same kernel in every block): each picture's list: what the old picture there
          had and the new does not cover (runs, within 256 bytes: the address, how many; 0, 0, 0 the end), then how many and the
          front's ends' bytes where the back's pixels show in their empty ones (address, byte); its screen's addresses
  15      SREF (a picture 4 bytes: the block, the page (0x80 + p), the list's address); REC (a picture 16 bytes: back, front: page, ph << 7 | clipped, the centre's column + 64, the first and last line
          drawn, the chords' address for the first, how many), DUE (by k: the picture due), PALS (by (k + 1) / 4: 32 bytes,
          ASIC colours of pens 1-7, 9-15)

python3 poc/balls/bgen.py OUT: balls12.bin to balls15.bin, bgen.inc
"""
import functools
import json
import os
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import balls                                    # noqa: E402
sys.path.insert(0, str(HERE.parent / "cart"))
import pmap                                     # noqa: E402
from btext import m0                            # noqa: E402

TB = 5139                                       # model frame 0 (the recording's fit)
TEND = 5996                                     # the next part
PER = 5
SN, SD = 13, 20                                 # the size: 65%
NK = TEND - TB                                  # frames k 0 .. NK - 1
NPIC = (NK + PER - 1) // PER
KBLACK = 5900 - TB
ORG = 0xC000
CLO, CHI, ERL, ROW, CODE = ORG, ORG + 0x100, ORG + 0x200, ORG + 0x300, ORG + 0x340
BIAS = 64                                       # columns + 64 (8 bits, no wrap)
WL, WR = 4, 84                                  # the window's bytes
SMA = {"A": (0x4000, 0x8000)}                   # screen A: bank 1 then bank 2 (B: + 0x8000)

_fr = None


def frames():
    global _fr
    if _fr is None:
        _fr = balls.frames(NK, KBLACK)
    return _fr


def scaled(k):
    """frame k's balls at SN / SD: (xc, line of the centre, r) or None, and the front"""
    f = frames()[k]
    out = []
    for x, y, r, _ in f["balls"]:
        if r < 8:
            out.append(None)
            continue
        out.append((2 * ((SN * x + SD) // (2 * SD)), 140 + (2 * SN * (y - 140) + SD) // (2 * SD) - 12, SN * r // SD))
    return out, f["front"]


@functools.lru_cache(maxsize=None)
def chord(k, ph):
    """chord k with the centre's mode-0 pixel at phase ph of its byte: (lo, the bytes as pen pairs)"""
    src = balls.library()[k]
    # a mode-0 pixel: the left original pixel's pen, or the right's if the left is empty
    pix = {}
    for m in range(-100, 100):
        a, b = src[(2 * m - 2 * ph + 160) % 640], src[(2 * m + 1 - 2 * ph + 160) % 640]
        if a or b:
            pix[m] = a or b
    lo_m, hi_m = min(pix), max(pix)
    lo, hi = lo_m >> 1, hi_m >> 1
    return lo, [(pix.get(2 * c, 0), pix.get(2 * c + 1, 0)) for c in range(lo, hi + 1)]


def erl(k, ph):
    """chord k at phase ph: columns centre - E to centre + E"""
    return ((k + 2 * ph) >> 2) + 1


@functools.lru_cache(maxsize=None)
def cbytes(k, ph, bi):
    """the chord's 2E bytes (ball bi's pens), from centre - E"""
    lo, pairs = chord(k, ph)
    e = erl(k, ph)
    row = [(0, 0)] * (lo + e) + pairs
    assert len(row) == 2 * e
    return bytes(m0(a + 8 * bi if a else 0, b + 8 * bi if b else 0) for a, b in row)


@functools.lru_cache(maxsize=None)
def picture(n):
    """picture n as the screen shows it: 256 lines of 176 pens"""
    bs, front = scaled(PER * n)
    scr = [[0] * 176 for _ in range(256)]
    for bi in (1 - front, front):
        if bs[bi] is None:
            continue
        xc, yc, r = bs[bi]
        cb, ph = (176 + xc) >> 2, ((176 + xc) >> 1) & 1
        rw = balls.rows(r)
        for j in range(2 * r):
            ln = yc - r + j
            if not 0 <= ln < 256:
                continue
            lo, pairs = chord(rw[j], ph)
            for i, (p0, p1) in enumerate(pairs):
                c = cb + lo + i
                if WL <= c < WR:
                    for h, p in ((0, p0), (1, p1)):
                        if p:
                            scr[ln][2 * c + h] = p + 8 * bi
    return scr


def colours(k):
    """frame k's 16 pens (12-bit colours)"""
    pal = frames()[min(k, NK - 1)]["pal"]
    return [0] + pal[:7] + [0] + pal[7:]


def asic(c):
    return bytes((((c >> 8) & 15) << 4 | (c & 15), (c >> 4) & 15))


@functools.lru_cache(maxsize=None)
def hidden(n):
    """picture n's back ball lines the front's chord covers (in the window), the longest run: the Z80 draws the back in two
    parts, (lines before it, the second part's first line, its first line's j, its lines); no run: (all, 0, 0, 0)"""
    bk, fr = records()[n]
    if not bk:
        return 0, 0, 0, 0
    bi, ph, cb, s, e, r, j0 = bk
    if not fr:
        return e - s + 1, 0, 0, 0
    span = {}
    for x in (bk, fr):
        rw = balls.rows(x[5])
        for ln in range(x[3], x[4] + 1):
            el = erl(rw[x[6] + ln - x[3]], x[1])
            span.setdefault(ln, []).append((max(WL, x[2] - el), min(WR, x[2] + el)))
    best, run = (0, 0), None
    for ln in range(s, e + 2):
        v = span.get(ln, [])
        cov = len(v) == 2 and (v[0][0] >= v[0][1] or (v[1][0] <= v[0][0] and v[0][1] <= v[1][1]))
        if cov and run is None:
            run = ln
        elif not cov and run is not None:
            if ln - run > best[1]:
                best = (run, ln - run)
            run = None
    c0, m = best
    if m < 2:
        return e - s + 1, 0, 0, 0
    return c0 - s, c0 + m, c0 + m - s, e - (c0 + m) + 1


def sbytes(n):
    """the screen as the Z80 leaves it before the list: each (line, column) the balls' code wrote (back, then front, the
    window's part); and the model's (line, column): byte where not 0"""
    from btext import m0
    scr = {}
    n1, s2, _, n2 = hidden(n)
    for x, b in enumerate(records()[n]):
        if not b:
            continue
        bi, ph, cb, s, e, r, j0 = b
        rw = balls.rows(r)
        for ln in range(s, e + 1):
            if x == 0 and s + n1 <= ln < s2:
                continue
            k = rw[j0 + ln - s]
            el = erl(k, ph)
            by = cbytes(k, ph, bi)
            for i in range(2 * el):
                c = cb - el + i
                assert 0 <= c < 88                  # (a line past the window's left edge goes onto the screen too:
                scr[(ln, c)] = by[i]                # never past column 0; the list clears what the model has black)
    pic = picture(n)
    fin = {}
    for ln in range(256):
        for c in range(88):
            v = m0(pic[ln][2 * c], pic[ln][2 * c + 1])
            if v:
                fin[(ln, c)] = v
    return scr, fin


def addr(ln, c):
    """screen A's address of (line, column)"""
    o = (ln >> 3) * 88 + c
    return (0x4000 if o < 2048 else 0x8000 - 2048) + o + (ln & 7) * 0x800


def streams():
    """each picture's list (bytes)"""
    out, prev = [], {}
    for n in range(NPIC):
        scr, fin = sbytes(n)
        old = prev.get(n & 1, {})
        b = bytearray()
        must = sorted(set(q for q in old if q not in scr) | set(q for q, v in scr.items() if v and q not in fin))
        runs = []
        for ln, c in must:
            if runs and runs[-1][0] == ln and all((ln, x) not in scr for x in range(runs[-1][2], c)) and c - runs[-1][2] <= 4 \
                    and not (ln >> 3 == 23 and runs[-1][1] < 24 <= c):
                runs[-1][2] = c + 1
            else:
                runs.append([ln, c, c + 1])
        x = 0x8000 if n & 1 else 0                 # (picture n's screen: A if even, B if odd: b0.inc's BXORF, BXORT)
        for ln, a, e in runs:
            v = addr(ln, a) ^ x
            while a < e:                            # (the Z80 steps the low byte only)
                m = min(e - a, 256 - (v & 255))
                b += bytes((v & 255, v >> 8, m))
                a += m
                v += m
        b += bytes(3)
        mg = [(q, v) for q, v in sorted(fin.items()) if scr.get(q) != v]
        assert len(mg) < 256
        b.append(len(mg))
        for q, v in mg:
            a = addr(*q) ^ x
            b += bytes((a & 255, a >> 8, v))
        assert all(q in scr for q in fin)
        out.append(bytes(b))
        prev[n & 1] = fin
    return out


@functools.lru_cache(maxsize=None)
def records():
    """per picture, back and front: (ball, phase, centre column, first line, last line, radius, first j) or None"""
    out = []
    for n in range(NPIC):
        bs, front = scaled(PER * n)
        rec = []
        for bi in (1 - front, front):
            b = bs[bi]
            if b is None:
                rec.append(None)
                continue
            xc, yc, r = b
            cb, ph = (176 + xc) >> 2, ((176 + xc) >> 1) & 1
            top = yc - r
            s, e = max(0, top), min(255, top + 2 * r - 1)
            lo = min(chord(k, ph)[0] for k in set(balls.rows(r)))
            hi = max(chord(k, ph)[0] + len(chord(k, ph)[1]) for k in set(balls.rows(r)))
            if s > e or cb + hi <= WL or cb + lo >= WR:
                rec.append(None)
                continue
            em = max(erl(k, ph) for k in set(balls.rows(r)))
            assert 0 <= cb - em + BIAS and cb + em + BIAS <= 255, (n, cb, em)
            rec.append((bi, ph, cb, s, e, r, s - top))
        out.append(rec)
    return out


def write(out):
    out = pathlib.Path(out)
    rs = set()
    kmax = 0
    recs = records()
    for rec in recs:
        for b in rec:
            if b:
                rs.add(b[5])
                kmax = max(kmax, max(balls.rows(b[5])))
    assert kmax < 128
    used = {}                                       # each page's bytes in use (the rest free: the creature's room, poc/creature/cgen.py)
    # pages 12, 13
    for bi in (0, 1):
        pg = bytearray(0x4000)
        code = CODE
        for ph in (0, 1):
            for k in range(kmax + 1):
                b = cbytes(k, ph, bi)
                e = erl(k, ph)
                i = ph << 7 | k
                pg[CLO - ORG + i], pg[CHI - ORG + i], pg[ERL - ORG + i] = code & 255, code >> 8, e
                c = bytearray()
                for g in range(e):
                    c += bytes((0x01, b[2 * e - 2 - 2 * g], b[2 * e - 1 - 2 * g], 0xC5))
                c += b"\xFD\xE9"
                pg[code - ORG:code - ORG + len(c)] = c
                code += len(c)
        assert code <= 0x10000, hex(code)
        for row in range(32):
            o = row * 88
            a = 0x4000 + o if o < 2048 else 0x8000 + o - 2048
            pg[ROW - ORG + 2 * row:ROW - ORG + 2 * row + 2] = bytes((a & 255, a >> 8))
        used[12 + bi] = code - ORG
        (out / f"balls{12 + bi}.bin").write_bytes(bytes(pg))
    # page 14
    pg = bytearray(0x4000)
    p = ORG + 256
    rowp = {}
    for r in sorted(rs):
        rowp[r] = p
        rw = balls.rows(r)
        pg[p - ORG:p - ORG + len(rw)] = bytes(rw)
        pg[2 * r:2 * r + 2] = bytes((p & 255, p >> 8))
        p += len(rw)
    assert p <= 0x10000
    used[14] = p - ORG
    (out / "balls14.bin").write_bytes(bytes(pg))
    # blocks 0, 1: pages 12 to 16
    pages, sref = [bytearray() for _ in range(10)], []
    sts = streams()
    (out / "bxsizes.txt").write_text("".join(f"{len(st)}\n" for st in sts))   # (each list's bytes: poc/cart/cart.py's fillers)
    place = os.environ.get("BXPLACE")                 # (the single cart: each list where poc/cart/cart.py puts it, a JSON list of
    if place:                                         # [disk 2's block, the cart's page, offset]: blocks 0 to 2, bblk1's)
        place = json.loads(pathlib.Path(place).read_text())
        assert len(place) == len(sts), (len(place), len(sts))
        fill = []
        for k, (st, (db, cp, off)) in enumerate(zip(sts, place)):
            assert off + len(st) <= 0x4000
            sref.append((db, 0x80 + cp, ORG + off))
            (out / f"bxf{k}.bin").write_bytes(bytes(st))
            fill.append(f"{pmap.blk(2, db)} {cp} {off} bxf{k}.bin")
        (out / "bxfill.txt").write_text("\n".join(fill) + "\n")
    else:
        i = 0
        for st in sts:
            while len(pages[i]) + len(st) > 0x4000:
                i += 1
            sref.append((i // 5, 0x80 + pmap.pg(2, i // 5, 12 + i % 5), ORG + len(pages[i])))   # (the block: b0.inc's bblk1 maps it)
            pages[i] += st
    for i, pgb in enumerate(pages):
        (out / f"bx{i // 5}_{12 + i % 5}.bin").write_bytes(bytes(pgb) + bytes(0x4000 - len(pgb)))
    # page 15
    pg = bytearray(0x4000)
    sr = ORG
    for n, (blk, p, a) in enumerate(sref):
        pg[4 * n:4 * n + 4] = bytes((blk, p, a & 255, a >> 8))
    rec0 = ORG + 4 * NPIC
    for n, rec in enumerate(recs):
        for i, b in enumerate(rec):
            e = rec0 - ORG + 16 * n + 8 * i
            if b is None:
                pg[e:e + 8] = bytes((0, 0, 0, 255, 0, 0, 0, 0))     # (no line from 255 to 0)
                continue
            bi, ph, cb, s, e2, r, j0 = b
            src = rowp[r] + j0
            clip = any(cb - erl(k, ph) < WL or cb + erl(k, ph) > WR for k in balls.rows(r)[j0:j0 + e2 - s + 1])
            pg[e:e + 8] = bytes((0x80 + pmap.pg(2, 2, 12 + bi), ph << 7 | clip, cb + BIAS, s, e2, src & 255, src >> 8, e2 - s + 1))
    clr = rec0 + 16 * NPIC                          # CLIP: a picture 8 bytes: back, front: the first and last line past the window;
                                                    # then hidden(n): the back's two parts
    for n, rec in enumerate(recs):
        for i, b in enumerate(rec):
            cs, ce = 255, 0
            if b:
                bi, ph, cb, s0, e2, r, j0 = b
                ls = [s0 + j for j, k in enumerate(balls.rows(r)[j0:j0 + e2 - s0 + 1])
                      if cb + erl(k, ph) > 88]      # (none: past the right edge the slow way; the left edge as any line)
                if ls:
                    cs, ce = min(ls), max(ls)
                    assert ls == list(range(cs, ce + 1))
            pg[clr - ORG + 8 * n + 2 * i:clr - ORG + 8 * n + 2 * i + 2] = bytes((cs, ce))
        pg[clr - ORG + 8 * n + 4:clr - ORG + 8 * n + 8] = bytes(hidden(n))
    due = clr + 8 * NPIC
    for k in range(NK):
        pg[due - ORG + k] = k // PER
    pals = (due + NK + 31) & ~31
    for i in range((NK + 1) // 4 + 1):
        c = colours(min(4 * i - 1, NK - 1) if i else 0)
        e = pals - ORG + 32 * i
        pg[e:e + 28] = b"".join(asic(x) for x in c[1:8] + c[9:16])
        assert e + 32 <= 0x4000
    used[15] = e + 28                               # (its last palettes black: zeros, yet in use)
    (out / "balls15.bin").write_bytes(bytes(pg))
    (out / "bused.txt").write_text("".join(f"{k} {v}\n" for k, v in sorted(used.items())))
    (out / "bgen.inc").write_text(f"""; bgen.py: the balls' data (pages 12 to 15)
TB      equ {TB}
BPER    equ {PER}
BNK     equ {NK}
BNPIC   equ {NPIC}
BCLO    equ 0x{CLO:04X}
BERL    equ 0x{ERL:04X}
BROW    equ 0x{ROW:04X}
        macro BROWTAB                   ; (each row's column 0 in screen A, as ROW)
        defw {",".join(hex(0x4000 + r * 88 if r * 88 < 2048 else 0x8000 + r * 88 - 2048) for r in range(32))}
        endm
BSREF   equ 0x{sr:04X}
BRECS   equ 0x{rec0:04X}
BCLIPS  equ 0x{clr:04X}
BDUE    equ 0x{due:04X}
BPALS   equ 0x{pals:04X}
""")
    return kmax, len(rs), hex(code), "lists:", sum(1 for x in pages if x), "pages"


if __name__ == "__main__":
    print(write(sys.argv[1]))
