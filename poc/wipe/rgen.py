#!/usr/bin/env python3
"""The raster wipe's data for the Z80 kernel (rkernel.asm), and a simulation of exactly what the kernel writes and the CRTC
shows, checked against wipe.py's pictures (raster.py has the plan; this is its byte-level form).

The kernel's line loop is a pipeline: the iteration that starts in line L's right border writes line L+1's scroll and R13
(worked out one iteration before) and works out line L+2's, fixing the working row line L+2 will show.  A picture is a list
of segments; a segment's first two lines are set up by two "transition" iterations, so every segment has 2 lines at least.

Segment kinds (each its own loop):
  E    no band: the common row's paper (R12 0, R13 0, scroll 0)
  EB   the same, pen 0 the band's colour from its first line (the strips already swept)
  LT   band from the left side to R: a counter for X = R + 1 (24 bits, X = V >> 13), R13 = 91 - X/8
  RT   band from L to the right side: a counter for X = L, R13 = 45 - X/8
  S0   page 0 lines (E, LT, RT) one by one from a stream: scroll, R13 (2 bytes a line) - for runs too short for a counter
  T    tips, page 1: a stream of 4 bytes a line: scroll, R13, the fix's address (low byte) and its edge byte (bit 0: the fix
       goes up, towards the region's end, writing paper; else down, writing band); the fix writes w bytes (w per picture)
The records go to the cart (rwipe*.bin) with a directory (rwdir.inc).

    rgen.py OUT
"""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import raster  # noqa: E402

WIN = raster.WIN
FIXMAX = 4                               # the most bytes a tip line's slot end can move in its 64 us
SPRW, SPRH = 32, 64                      # the wedges' sprite: 16 x 16 at x4 by x4 (32 pixels by 64 lines), paper

raster.FB = FB = 13
NPIC = 100
PAPER, BAND = 0x036, 0x66E               # the ASIC's palette words (G R B): the Amiga's 0x306 and 0x66E
EBAND = {0: 0x00, 1: 0x80, 2: 0xC0, 3: 0xE0}   # mode 1: the first k pixels pen 1
T_REG = raster.T_REG + (raster.T_END + 1,)  # the tips' slots (words): A 301, B 391 (raster.py), C 481 for a group's first line
REG = [2 * w for w in T_REG]             # in bytes: A 0x25A, B 0x30E, C 0x3C2
WMAX = 10
SEGB = {"RS": 8, "LS": 8, "E": 4, "EB": 4, "LT": 12, "RT": 12, "S0": 4, "T": 6}   # a segment's record: its loop, count, values
KIND = {"E": 0, "EB": 1, "LT": 2, "RT": 3, "S0": 4, "T": 5, "END": 6}


def scroll(x):
    return 0x80 | (x & 7) << 1


def line_values(kd, XL, XR, slot):
    """(R12, R13, SSCR) of a line"""
    if kd in ("E", "EB"):
        return 0, 0, scroll(0)
    if kd == "LT":
        return 0, (raster.C_BAND1 - 1 - XR // 8) & 255, scroll(XR)
    if kd == "RT":
        return 0, (raster.C_BAND0 - 1 - XL // 8) & 255, scroll(XL)
    return 1, (T_REG[slot] - 1 - XL // 8) & 255, scroll(XL)


def plan(k):
    """the picture's segments: (kind, first line, count, data) - lines as raster.kind(); short runs into S0"""
    sp, lim = raster.spans(k), raster.limit(k)
    lines = []
    for s in range(256):
        if s >= lim:
            lines.append(("EB", None, None))
        else:
            lines.append(raster.kind(sp[s]))
    # runs of one kind (LT/RT split where one counter cannot fit)
    runs, s = [], 0
    while s < 256:
        kd = lines[s][0]
        e = s
        while e + 1 < 256 and lines[e + 1][0] == kd:
            e += 1
        if kd in ("LT", "RT"):
            i = s
            idx = 2 if kd == "LT" else 1
            while i <= e:
                j = i
                while j + 1 <= e and raster.fit([lines[q][idx] for q in range(i, j + 2)]) is not None:
                    j += 1
                runs.append([kd, i, j - i + 1])
                i = j + 1
        else:
            runs.append([kd, s, e - s + 1])
        s = e + 1
    # EB starts with its pen change: keep it, but an E run of 1 before it etc. go to S0
    for r in runs:
        if r[2] < 2 and r[0] in ("E", "LT", "RT"):
            r[0] = "S0"
    out = []
    for r in runs:                                     # S0 runs together
        if out and out[-1][0] == "S0" and r[0] == "S0":
            out[-1][2] += r[2]
        else:
            out.append(list(r))
    for i, r in enumerate(out):                        # a lone page-0 line next to the tips: a tip line itself (a band from
        if r[2] == 1 and r[0] == "S0":                 # a side, or none, is a tip with L = 0, R = 351 or W = 0)
            for j in (i - 1, i + 1):
                if 0 <= j < len(out) and out[j][0] == "T":
                    s0 = r[1]
                    k0, XL, XR = lines[s0]
                    lines[s0] = ("T", 0 if XL is None else XL, (WIN if XR is None else XR) if k0 != "E" else 0)
                    if j < i:
                        out[j][2] += 1
                    else:
                        out[j][1] -= 1
                        out[j][2] += 1
                    r[2] = 0
                    break
    out = [r for r in out if r[2]]
    changed = True
    while changed:                                     # an S0 of 1 line: a line from a page-0 neighbour of 3 or more,
        changed = False                                # else a neighbour of 2 (or an S0) whole; never from EB (its pens)
        for i, r in enumerate(out):
            if r[2] >= 2 or r[0] != "S0":
                continue
            nb = [j for j in (i - 1, i + 1) if 0 <= j < len(out) and out[j][0] in ("E", "LT", "RT", "S0")]
            big = [j for j in nb if out[j][2] >= 3 and out[j][0] != "S0"]
            if big:
                j = big[0]
                if j < i:
                    out[j][2] -= 1
                    r[1] -= 1
                else:
                    out[j][1] += 1
                    out[j][2] -= 1
                r[2] += 1
            elif nb:
                j = nb[0]
                lo, hi = min(i, j), max(i, j)
                out[lo:hi + 1] = [["S0", out[lo][1], out[lo][2] + out[hi][2]]]
            else:
                continue
            changed = True
            break
    for r in out:                                      # a tip group whose slot ends move more than FIXMAX bytes (the
        if r[0] != "T":                                # opening wedges): RS, if its right ends stay within the sprite
            continue
        a, n = r[1], r[2]
        e = [(lines[a + q][2] - lines[a + q][1]) >> 2 for q in range(n)]
        if max([abs(e[q] - e[q - 2]) for q in range(3, n)] + [0]) > FIXMAX:
            if n > SPRH:
                raise SystemExit(f"picture {k}: a fast tip group at {a} longer than the sprite")
            if all(lines[a + q][2] >= WIN - SPRW for q in range(n)):
                r[0] = "RS"                            # the right ends near the right side: the sprite there
            elif all(lines[a + q][1] <= SPRW for q in range(n)):
                r[0] = "LS"                            # the left ends near the left side: the sprite ending at XL
            else:
                raise SystemExit(f"picture {k}: a fast tip group at {a} that the sprite cannot cover")
    for r in out:
        if r[2] < 2:
            raise SystemExit(f"picture {k}: a {r[0]} segment of {r[2]} line at {r[1]}")
    return out, lines


class Sim:
    """the CRTC's rows and what each line shows, as the kernel leaves them"""

    def __init__(self):
        self.mem = bytearray(0x800)                    # bank 0's first 2 KB
        for w in range(raster.C_BAND0, raster.C_BAND1):
            self.mem[2 * w] = self.mem[2 * w + 1] = 0xF0

    def show(self, r12, r13, ssc):
        ma = (r12 & 3) << 8 | r13
        px = []
        for w in range(ma, ma + 46):
            for b in (self.mem[(2 * w) & 0x7FF], self.mem[(2 * w + 1) & 0x7FF]):
                px += [(b >> (7 - q)) & 1 for q in range(4)]
        x = (ssc & 15) >> 1
        return px[8 - x:8 - x + raster.WIN]


def fitfb(xs, fb):
    old, raster.FB = raster.FB, fb
    try:
        return raster.fit(xs)
    finally:
        raster.FB = old


def tseg_ok(XL, Wd, i, j):
    """lines i..j of a tip group as one counter segment: (XL's counter, W's, (slot A up, slot B up), fix size) or None"""
    cl = fitfb(XL[i:j + 1], 13)
    if cl is None:
        return None
    cw = fitfb(Wd[i:j + 1], 14)
    if cw is None:
        return None
    ups, w = [], 1
    for par in (0, 1):                                 # A's lines (even), B's (odd): each slot one way
        ds = [(Wd[q] >> 2) - (Wd[q - 2] >> 2) for q in range(max(i, 3), j + 1) if q % 2 == par]
        if any(d > 0 for d in ds) and any(d < 0 for d in ds):
            return None
        ups.append(any(d < 0 for d in ds))
        w = max([w] + [abs(d) + 1 for d in ds])
    for q in range(max(i, 3), j + 1):
        if not ups[q % 2] and (Wd[q] >> 2) < w - 1:
            return None                                # a fix down past the slot's start
    return cl, cw, tuple(ups), w


def tsegs(XL, Wd):
    """a tip group's segments: (first, count, XL counter, W counter, ups, fix size), each of 2 lines or more, as few as can be"""
    n = len(XL)
    reach = []
    for i in range(n):                                 # the longest from i (a segment's part is one too)
        lo, hi = i, n - 1
        if i + 1 >= n or tseg_ok(XL, Wd, i, i + 1) is None:
            reach.append(i)
            continue
        lo = i + 1
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if tseg_ok(XL, Wd, i, mid) is not None:
                lo = mid
            else:
                hi = mid - 1
        reach.append(lo)
    best = [None] * (n + 1)
    best[n] = (0, None)
    for i in range(n - 1, -1, -1):
        for j in range(reach[i], i, -1):
            if best[j + 1] is not None and (best[i] is None or best[j + 1][0] + 1 < best[i][0]):
                best[i] = (best[j + 1][0] + 1, j)
    if best[0] is None:
        bad = [i for i in range(n) if reach[i] == i]
        raise SystemExit(f"a tip group of {n} lines no segments of 2 lines can cover: alone {bad[:10]}")
    out, i = [], 0
    while i < n:
        j = best[i][1]
        out.append((i, j - i + 1) + tseg_ok(XL, Wd, i, j))
        i = j + 1
    return out


def build(k):
    """picture k's record (bytes, from its start), the kernel's simulated picture (256 lines of 352), the fix size"""
    runs, lines = plan(k)
    sim = Sim()
    entries, stream = [], []
    pic = [None] * 256
    vals = {}
    fixes = {}
    spr = {}                                           # line -> the sprite's left end (XR)
    prep = [None, None, None]                          # the slots' contents before the frame
    w_need = 1
    for kd, a, n in runs:
        if kd in ("LT", "RT"):
            idx = 2 if kd == "LT" else 1
            V0, D = raster.fit([lines[q][idx] for q in range(a, a + n)])
            for i in range(n):
                X = (V0 + i * D) >> FB
                vals[a + i] = line_values(kd, X if kd == "RT" else None, X if kd == "LT" else None, 0)
            V0 &= 0xFFFFFF
            D &= 0xFFFFFF
            entries.append((kd, a, n, [vals[a][2], vals[a][1], V0 >> 8 & 255, V0 >> 16, D >> 8 & 255, D >> 16,
                                       V0 & 255, D & 255, n - 1, 0]))
        elif kd in ("E", "EB"):
            for i in range(n):
                vals[a + i] = line_values(kd, None, None, 0)
            entries.append((kd, a, n, [vals[a][2], vals[a][1], n - 1, 0]))
        elif kd == "S0":
            for i in range(n):
                k0, XL, XR = lines[a + i]
                vals[a + i] = line_values(k0, XL, XR, 0)
            entries.append((kd, a, n, [vals[a][2], vals[a][1], None, n - 1, 0]))
            stream.append((a, [b for i in range(1, n) for b in (vals[a + i][2], vals[a + i][1])]))
        elif kd == "RS":                               # the band to the right side (RT's row) from XL; the sprite from XR
            XL = [lines[a + i][1] for i in range(n)]
            XR = [lines[a + i][2] for i in range(n)]
            for i in range(n):
                vals[a + i] = line_values("RT", XL[i], None, 0)
                spr[a + i] = XR[i]
            acts = [((XL[q] >> 3) - (XL[q - 1] >> 3), XL[q] & 7, XR[q] - XR[q - 1]) for q in range(1, n)]
            entries.append(("RS", a, n, acts))
        elif kd == "LS":                               # the band from the left side (LT's row) to XR; the sprite to XL
            XL = [lines[a + i][1] for i in range(n)]
            XR = [lines[a + i][2] for i in range(n)]
            for i in range(n):
                vals[a + i] = line_values("LT", None, XR[i], 0)
                spr[a + i] = -XL[i]
            acts = [((XR[q] >> 3) - (XR[q - 1] >> 3), XR[q] & 7, XL[q] - XL[q - 1]) for q in range(1, n)]
            entries.append(("LS", a, n, acts))
        else:                                          # T: counter segments (tsegs)
            XL = [lines[a + i][1] for i in range(n)]
            Wd = [lines[a + i][2] - lines[a + i][1] for i in range(n)]
            for i in range(n):                         # line 0 slot C, then B, A, B, A...: the first fix (line 3)
                j = 2 if i == 0 else (0 if i % 2 == 0 else 1)  # comes when the band is wider than the fix
                vals[a + i] = line_values("T", XL[i], XL[i] + Wd[i], j)
                if i < 3:
                    prep[j] = (Wd[i] >> 2, EBAND[Wd[i] & 3])
            acts = []                                  # line q's routine (q 1 on; line 0 is the group's setup):
            for q in range(1, n):                      # (slot, XL // 8's change, XL % 8, the fix: (slot end's move, W % 4))
                j = 0 if q % 2 == 0 else 1
                fix = None
                if q >= 3:                             # (lines 1 and 2: their slots prepared, no fix)
                    de = (Wd[q] >> 2) - (Wd[q - 2] >> 2)
                    fix = (de, Wd[q] & 3)
                    fixes[a + q] = (REG[j] + (Wd[q] >> 2), EBAND[Wd[q] & 3], de)
                acts.append((j, (XL[q] >> 3) - (XL[q - 1] >> 3), XL[q] & 7, fix))
            entries.append(("T", a, n, acts))
            w_need = max([w_need] + [abs(f[3][0]) + 1 for f in acts if f[3]])
    if w_need > WMAX:
        raise SystemExit(f"picture {k}: a fix of {w_need} bytes")
    # the simulation: the slots as prepared, then line by line the fix for line L+2 during line L (after line L shows)
    for j in (0, 1, 2):
        if prep[j]:
            e, edge = prep[j]
            for i in range(88):
                sim.mem[REG[j] + i] = 0xF0 if i < e else (edge if i == e else 0)
    for L in range(256):
        r12, r13, ssc = vals[L]
        pic[L] = sim.show(r12, r13, ssc)
        if L in spr and spr[L] > 0:                    # the sprite: paper from XR (clipped at the window's edge)
            pic[L] = pic[L][:spr[L]] + [0] * (WIN - spr[L])
        elif L in spr:                                 # (LS: paper to XL, from 32 pixels left of it)
            pic[L] = [0] * -spr[L] + pic[L][-spr[L]:]
        if L + 2 in fixes:                             # the kernel: during line L, after it showed
            p, edge, de = fixes[L + 2]               # the new end's byte, then the bytes it moved over: band below
            sim.mem[p] = edge                          # (grown), paper above (shrunk)
            for i in range(1, abs(de) + 1):
                sim.mem[p - i if de > 0 else p + i] = 0xF0 if de > 0 else 0
    return runs, entries, stream, prep, pic, w_need



def check(k, pic):
    sp, lim = raster.spans(k), raster.limit(k)
    bad = []
    for s in range(256):
        want = [0] * raster.WIN
        if s < lim and sp[s]:
            for x in range(sp[s][0], sp[s][1] + 1):
                want[x] = 1
        if pic[s] != want:
            bad.append(s)
    return bad


ACTS = (set(), set(), set())


def main():
    worst, nseg, sbytes = 0, 0, 0
    allbad = 0
    for k in range(NPIC):
        runs, entries, stream, prep, pic, w = build(k)
        bad = check(k, pic)
        if bad:
            allbad += 1
            print(f"  picture {k}: lines {bad[:8]} differ ({len(bad)})")
        worst = max(worst, w)
        nseg = max(nseg, len(entries))
        sbytes += sum(len(b) for _, b in stream) + sum(SEGB[e[0]] + (e[2] if e[0] in ("T", "RS", "LS") else 0) for e in entries) + 4
        for e in entries:
            if e[0] == "T":
                for act in e[3]:
                    ACTS[act[0]].add(act[1:])
            if e[0] in ("RS", "LS"):
                ACTS[2].update((e[0],) + act for act in e[3])
    print(f"  {NPIC} pictures: {'all equal the model' if not allbad else f'{allbad} differ'}; the largest fix {worst} "
          f"bytes, at most {nseg} segments; about {sbytes} bytes of data; tip routines: A {len(ACTS[0])}, B {len(ACTS[1])}; wedges (RS, LS) {len(ACTS[2])}")
    if allbad:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
