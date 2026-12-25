"""fgen.py: the chequered floor on the Plus (fpart.inc), option A (ASiC's choice, 2026-12-19): each 2 lines a CRTC frame of
their own (R9 1, R4 0) whose row is the floor's picture line at one of 77 widths, its two pens written in the line before; the
Z80 works each pair of lines out as the original works its lines (floor.py), the first line's picture line and shade shown on both.

    python3 poc/floor/fgen.py OUT      ->  OUT/fl21.bin (block 1's page 21's free room: the tables), frb*.bin (the rows), fgen.inc
    python3 poc/floor/fgen.py --choose ->  fkeep.txt (the rows: numpy)

The screen: 280 lines, the original's (its lines 28 to 307), the CPC's lines 299 to 311 and 0 to 266: 140 pairs; then a frame of
32 lines (267 to 298: the VSYNC at 272, as every scene's) for the tune.  Mode 1, R1 45 with the first word under the border (as the
bars): the original's 352 pixels where the bars had theirs.  Pair 139 (the original's lines 278 and 279) is black: the original's
last line (278) is not shown.

The rows: 77 of the picture's 255 lines, chosen (rows()) so that the pixels that differ from the line each stands for, weighed by
how often each is shown, are fewest.  23 rows of 88 bytes in each of banks 0, 1 and 3, 8 in bank 2 (its 0x8800-0x8AFF: the rest is
the tune's), each row in the first 2 KB of its bank (RA 0) and again in the second (RA 1).

The line's values: v = R[k5] + R[k6], R the original's sine (0 to 127) + 8 read backwards (RR, 1584 bytes: no wrap in a frame), k5
one up a line, k6 two; v is the original's s / 44 + 16, 16 to 270: its low byte (16 to 255, 0 to 14: none twice) indexes the
tables of the row (R12, R13) and of each family's shade; the original's row counter, in eighths and negated, gains v a line."""
import functools
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import floor as F  # noqa: E402

NPAIR = 140                             # the pairs (the CRTC's frames of 2 lines)
NSHOW = 139                             # the most shown: pair 139 black
SLOTS = (23, 23, 23, 8)                 # rows a bank: banks 0, 1, 3, 2
BANKS = (0x0000, 0x4000, 0xC000, 0x8000)
NROW = sum(SLOTS)
RRLEN = 1024 + 560
ND0 = -(0x13E0 // 8) - 1                # the counter's start: negated, less 1 (a new row when it is 0 or more)
NDROW = 0x4380 // 8                     # and what a new row takes off
assert 0x13E0 % 8 == 0 and 0x4380 % 8 == 0


def t(i):
    return F.T[i % 1024] // 44


def bits(p):
    r = F.SRC[44 * p:44 * p + 44]
    return int.from_bytes(r, "big")


def freq():
    import numpy as np
    """how often each picture line is shown on the Plus (the first line of a pair)"""
    c = np.zeros(255)
    for k in range(F.KS, F.TEND - F.K0 + 1):
        for j, (p, _, _) in enumerate(pair_lines(k)):
            if p is not None:
                c[p] += 1
    return c


def choose():
    """the 77 picture lines kept (ascending) and each line's row (its index in them): fewest pixels wrong, each line weighed by how
    often it is shown (numpy; fgen.py --choose writes fkeep.txt, which the build reads)"""
    import numpy as np
    w = freq() + 1
    b = [bits(p) for p in range(255)]
    ham = np.array([[bin(b[p] ^ b[r]).count("1") for r in range(255)] for p in range(255)], dtype=float)
    cost = ham * w[:, None]                                         # line p shown as row r
    pre = np.vstack([np.zeros(255), np.cumsum(cost, axis=0)])      # pre[j][r]: lines 0 to j - 1
    n = 255
    best = np.full((n, n), np.inf)                                  # best[i][j]: lines i to j one row
    arg = np.zeros((n, n), dtype=int)
    for i in range(n):
        for j in range(i, n):
            s = pre[j + 1, i:j + 1] - pre[i, i:j + 1]
            a = int(np.argmin(s))
            best[i, j], arg[i, j] = s[a], i + a
    D = np.full((NROW + 1, n + 1), np.inf)
    P = np.zeros((NROW + 1, n + 1), dtype=int)
    D[0, 0] = 0
    for k in range(1, NROW + 1):
        for j in range(1, n + 1):
            c = D[k - 1, :j] + best[np.arange(j), j - 1]
            i = int(np.argmin(c))
            D[k, j], P[k, j] = c[i], i
    seg, j = [], n
    for k in range(NROW, 0, -1):
        i = P[k, j]
        seg.append((i, j - 1))
        j = i
    seg.reverse()
    return [int(arg[i, j]) for i, j in seg], [i for i, _ in seg]


def rows():
    """fkeep.txt: the rows kept, then where each one's lines start"""
    keep, start = [[int(x) for x in ln.split()] for ln in (HERE / "fkeep.txt").read_text().split("\n")[:2]]
    of = [sum(1 for s in start if s <= p) - 1 for p in range(255)]
    assert len(keep) == NROW and all(start[of[p]] <= p for p in range(255))
    return keep, of


@functools.cache
def lastuse():
    """each row's last tick on screen"""
    last = {}
    for k in range(F.KS, F.TEND - F.K0 + 1):
        for p, _, _ in pair_lines(k):
            if p is not None:
                last[OF[p]] = F.K0 + k
    return last


LOGO0, LOGO3 = 22, 8                    # the KEFRENS logo's rows (poc/logo): bank 0's slots 0 to 21, bank 3's 0 to 7


@functools.cache
def slotrows():
    """the row in each slot (SLOTS' order): the 30 rows the floor leaves first in the logo's slots (it copies its lines 0
    and 1 there in the floor's last frames, lgen.py), each bank's in the order they are left; the rest as before"""
    last = lastuse()
    early = sorted(range(NROW), key=lambda r: (last[r], r))[:LOGO0 + LOGO3]
    rest = [r for r in range(NROW) if r not in early]
    out = early[:LOGO0] + rest[:SLOTS[0] - LOGO0]
    rest = rest[SLOTS[0] - LOGO0:]
    out += rest[:SLOTS[1]]
    rest = rest[SLOTS[1]:]
    out += early[LOGO0:] + rest[:SLOTS[2] - LOGO3]
    out += rest[SLOTS[2] - LOGO3:]
    assert sorted(out) == list(range(NROW))
    return out


@functools.cache
def slotof():
    return {r: i for i, r in enumerate(slotrows())}


def slot(r):
    """row r's bank's base and its place: its first byte (the word under the border) and R12, R13"""
    r = slotof()[r]
    for b, n in enumerate(SLOTS):
        if r < n:
            a = BANKS[b] + 88 * r
            w = (a & 0x3FFF) >> 1
            return a, 0x0C | (BANKS[b] >> 14) << 4 | w >> 8, w & 0xFF
        r -= n
    raise IndexError


def asic(c):
    """the original's 0x0RGB as the ASIC's word: (red << 4 | blue, green)"""
    return ((c >> 8 & 15) << 4 | (c & 15)) | (c >> 4 & 15) << 8


def np_(k):
    """frame k's pairs shown"""
    return min(NSHOW, (F.nlines(k) + 1) // 2)


def pair_lines(k):
    """frame k's pairs as the Plus shows them: (picture line or None, pen 0, pen 1) as the original's line 2j"""
    st = F.state(F.K0 + k)
    m = np_(k)
    return [st[2 * j] if j < m else (None, 0, 0) for j in range(NPAIR)]


KEEP, OF = rows()


def cpc(k):
    """what the Plus shows in frame k: for each pair (its row's R12, R13; pen 0, pen 1 as the ASIC's words)"""
    out = []
    for p, c0, c1 in pair_lines(k):
        if p is None:
            out.append((None, 0, 0))
        else:
            _, r12, r13 = slot(OF[p])
            out.append(((r12, r13), asic(c0), asic(c1)))
    return out


def walk(k):
    """the Z80's way, to check the tables: frame k's pairs from its (i5, i6)"""
    d5, d6 = F.PAIRS[k]
    i5, i6 = d5 >> 1, d6 >> 1
    RR = rr()
    p5, p6 = (1 - i5) % 1024, (2 - i6) % 1024
    nd, v = ND0, 0
    out = []
    lo, hi = rowtab()
    sh = shade()
    for j in range(np_(k)):
        a = RR[p5] + RR[p6]
        x = a & 255
        fam, par = v % 5, v % 2
        col = asic(F.FAM[fam][sh[x]])
        out.append(((hi[x], lo[x]), 0 if par == 0 else col, col if par == 0 else 0))
        b = RR[p5 + 1] + RR[p6 + 2]
        nd += a + b
        if nd >= 0:
            nd -= NDROW
            v = (v + 1) % 10
        p5 += 2
        p6 += 4
    return out + [(None, 0, 0)] * (NPAIR - len(out))


NPN = 92                                # the frames before all pairs show: their counts in a table


def rr():
    return bytes(t(-k) + 8 for k in range(RRLEN))


def rowtab():
    """by v's low byte: R13 (the first page), R12 (the second)"""
    lo, hi = [0] * 256, [0] * 256
    for v in range(16, 271):
        _, r12, r13 = slot(OF[v - 16])
        lo[v & 255], hi[v & 255] = r13, r12
    return lo, hi


def shade():
    """by v's low byte: the shade (0 to 10)"""
    s = [0] * 256
    for v in range(16, 271):
        s[v & 255] = (44 * (v - 16)) >> 10
    return s


def parity():
    """for each frame after the first: 1 if the next start's d6 steps by 0xFFF2 (the frame ended on an odd row), as bits"""
    ks = range(F.KS, F.TEND - F.K0)
    out = bytearray((len(ks) + 7) // 8)
    for n, k in enumerate(ks):
        (a5, a6), (b5, b6) = F.PAIRS[k], F.PAIRS[k + 1]
        assert (b5 - a5) & 0x7FE == 0x12
        d = (b6 - a6) & 0x7FE
        assert d in (0x7F0, 0x7F2), (k, d)
        if d == 0x7F2:
            out[n >> 3] |= 0x80 >> (n & 7)
    return bytes(out)


def rows1bpp():
    return b"".join(F.SRC[44 * p:44 * p + 44] for p in KEEP)


def banks():
    """each bank's 2 KB as the Plus shows it (RA 0's; RA 1's the same): the first word 0, then its rows at 88 bytes, mode 1, the
    picture's lit pixels pen 1; padded to 16 bytes (the setup copies 16 at a time)"""
    src, out, i = rows1bpp(), [], 0
    for n in SLOTS:
        img = bytearray(2)
        for _ in range(n):
            r = slotrows()[i]
            i += 1
            for b in src[44 * r:44 * r + 44]:
                img += bytes((b & 0xF0, (b << 4) & 0xF0))
        img += bytes(-len(img) % 16)
        assert len(img) <= 0x800
        out.append(bytes(img))
    return out


def main():
    if sys.argv[1] == "--choose":
        keep, start = choose()
        (HERE / "fkeep.txt").write_text(" ".join(map(str, keep)) + "\n" + " ".join(map(str, start)) + "\n")
        return
    out = pathlib.Path(sys.argv[1])
    for k in (F.KS, F.KS + 1, F.KS + 50, 0, 200, F.TEND - F.K0):
        assert walk(k) == cpc(k), k
    fam = b"".join(asic(c).to_bytes(2, "little") for f in F.FAM for c in f)
    lo, hi = rowtab()
    nps = bytes(min(NSHOW, (4 + 3 * n) // 2) for n in range(NPN))
    assert (4 + 3 * NPN) // 2 >= NSHOW
    data = bytes(lo) + bytes(hi) + bytes(shade()) + rr() + fam + nps + parity()
    assert len(rr()) == RRLEN and len(fam) == 110
    (out / "fl21.bin").write_bytes(data)
    b0, b1, b3, b2 = banks()                            # (SLOTS' order: the banks at 0x0000, 0x4000, 0xC000, 0x8000)
    assert len(b3) == 2032 and len(b1) <= 2560
    (out / "frb0.bin").write_bytes(b0)                  # page 11's (fpart.inc)
    (out / "frb2.bin").write_bytes(b2)
    (out / "frb3a.bin").write_bytes(b3[:1008])
    (out / "frb1.bin").write_bytes(b1)                  # page 19's free room (build_welcome.sh)
    (out / "frb3b.bin").write_bytes(b3[1008:])          # page 17's
    d5, d6 = F.PAIRS[F.KS]
    (out / "fgen.inc").write_text(f"""; made by poc/floor/fgen.py
FK0     equ {F.K0}
FKS     equ {F.KS}
FKEND   equ {F.TEND - F.K0}
FI5     equ {d5 >> 1}
FI6     equ {d6 >> 1}
FND0    equ {ND0 & 0xFFFF}
FNDROW  equ {NDROW}
FNSHOW  equ {NSHOW}
FNROW   equ {NROW}
FRRLEN  equ {RRLEN}
FD_RLO  equ 0
FD_RHI  equ 256
FD_SH   equ 512
FD_RR   equ 768
FD_FAM  equ 768+{RRLEN}
FD_NP   equ 768+{RRLEN}+110
FNPN    equ {NPN}
FD_PAR  equ 768+{RRLEN}+110+{NPN}
FD_LEN  equ {len(data)}
FRB0LEN equ {len(b0)}
FRB1LEN equ {len(b1)}
FRB2LEN equ {len(b2)}
""")
    sizes = [(r, bin(bits(KEEP[r])).count("1")) for r in range(NROW)]
    print(f"fgen: {NROW} rows of 255 lines, tables {len(data)} bytes, rows {len(rows1bpp())}; {len(sizes)} ok")


if __name__ == "__main__":
    main()
