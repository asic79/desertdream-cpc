#!/usr/bin/env python3
"""The wipe by the raster (2026-12-16): each window line its own CRTC frame (R4 = 0, R9 = 0, as the bars), showing a row of a few
stored ones, placed by its address (R13: 8 pixels) and the ASIC's soft scroll (1 pixel).  50 pictures a second, as the original:
every line worked out as the beam comes, from a few numbers a picture.  This is the model the Z80 kernel follows, checked here
against wipe.py's pictures pixel for pixel by a simulation of what the CRTC shows.

Mode 1, two pens: 0 the paper (its colour the strip's: purple, or the band's colour once swept), 1 the band.  The rows, in the
first 2 KB of bank 0 (all a line with RA 0 can show is the first 2 KB of a bank):
  page 0 (R12 = 0), the common row, MA 0 to 137: paper 46 words, band 46, paper 46.  Every line but the tips shows a part of it:
      none of the band (E): from MA 0;  the band from the left side to R (LT): its band's end at R;  from L to the right side (RT):
      its band's start at L;  (all of it: not in this wipe).
  page 1 (R12 = 1), two working rows for the tips (T: the band between L and R, neither at a side): paper 45 words, a band
      region of 44, paper 46, a second band region of 44, paper 46.  Each holds a band of W = R - L + 1 pixels from its region's
      start; a tip line shows one, the next the other, and the CPU, while the CRTC shows one, moves the other's band end to the
      width of the line after next (a few bytes: "the fix").
A line placed at X (the pixel where a row's band starts, or where it ends + 1) has R13 = anchor - 1 - X // 8 and the scroll X % 8.
The kernel writes the scroll after the line's last pixel (both emulators agree there, tools/test_lineraster.py), R13 any time.

Each edge (X of the left, X of the right + 1) is a counter: 24 bits, X = V >> 14, V += D a line (both found here so that they
give the model's pixels exactly; a run of lines whose edges no single pair fits is cut in two).  A picture is a list of segments:
lines of one kind, its counters' start and step, the fix's direction and size (tips).

    raster.py [OUT]        checks all 100 pictures; OUT: the pictures' records (wrast.inc) and the numbers (wrast.txt)
"""
import importlib.util
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import wipe  # noqa: E402

NPIC = 100
SWEEP = (23, 48, 73)
WIN = 352
FB = 14                                  # the counters' fraction: X = V >> FB
# the rows (words of MA; a word is 2 bytes, 8 pixels)
C_BAND0, C_BAND1, C_END = 46, 92, 138    # the common row: paper 0..45, band 46..91, paper 92..137
T_REG = (256 + 45, 256 + 45 + 44 + 46)   # the tips' band regions (page 1): A 301..344, B 391..434
T_END = T_REG[1] + 44 + 46


def limit(k):
    return 256 - 64 * sum(1 for j in range(3) if k >= SWEEP[j])


def spans(k):
    t, a, y, m, _ = wipe.timeline()[k]
    p = wipe.picture(a, y, m)
    out = []
    for s in range(256):
        r = wipe.TOP + s
        xs = [x for x in range(WIN) if p[r * 44 + x // 8] >> (7 - x % 8) & 1]
        if not xs:
            out.append(None)
            continue
        assert xs == list(range(xs[0], xs[-1] + 1)), (k, s)
        out.append((xs[0], xs[-1]))
    return out


def kind(sp):
    if sp is None:
        return "E", None, None
    L, R = sp
    if L == 0 and R == WIN - 1:
        raise SystemExit("a full line: not in this wipe")
    if L == 0:
        return "LT", None, R + 1
    if R == WIN - 1:
        return "RT", L, None
    return "T", L, R + 1


def fit(xs):
    """(V0, D): floor((V0 + i D) / 2^FB) = xs[i] for all i, or None"""
    n = len(xs)
    if n == 1:
        return xs[0] << FB, 0
    one = 1 << FB
    lo, hi = -(1 << 30), 1 << 30                       # D's bounds from every pair with the first and with each other's ends
    for i in range(n):
        for j in (0, n - 1):
            if i == j:
                continue
            a, b = (i, j) if i < j else (j, i)
            d = b - a
            lo = max(lo, -(-((xs[b] - xs[a] - 1) * one + 1) // d))
            hi = min(hi, ((xs[b] - xs[a] + 1) * one - 1) // d)
    for D in range(lo, hi + 1):
        v0lo = max(xs[i] * one - i * D for i in range(n))
        v0hi = min((xs[i] + 1) * one - 1 - i * D for i in range(n))
        if v0lo <= v0hi:
            return v0lo, D
    return None


def segments(k):
    """picture k's lines as segments: (kind, first line, count, left counter, right counter, slot of its first line)"""
    sp, lim = spans(k), limit(k)
    lines = [kind(sp[s]) if s < lim else ("E", None, None) for s in range(256)]
    segs, s, slot = [], 0, 0
    while s < 256:
        kd = lines[s][0]
        if kd != "T":
            slot = 0                                       # (a group of tips starts with slot A)
        e = s
        best = None
        while e < 256 and lines[e][0] == kd:
            fl = fit([lines[i][1] for i in range(s, e + 1)]) if lines[s][1] is not None else 0
            fr = fit([lines[i][2] for i in range(s, e + 1)]) if lines[s][2] is not None else 0
            if fl is None or fr is None:
                break
            best = (e, fl, fr)
            e += 1
        e, fl, fr = best
        n = e - s + 1
        segs.append((kd, s, n, fl, fr, slot))
        if kd == "T":
            slot ^= n & 1
        s = e + 1
    return segs, lines


def show(k):
    """what the CRTC shows from the segments: each line's 352 pixels (1 band), and the fixes' sizes (bytes) per tip segment"""
    segs, lines = segments(k)
    mem = {}                                               # MA word -> 8 pixels
    for w in range(C_END):
        mem[w] = [1 if C_BAND0 <= w < C_BAND1 else 0] * 8
    slots = [0, 0]                                         # each region's band width (pixels); set before the frame
    for w in range(256, T_END):
        mem[w] = [0] * 8

    def setw(j, W):
        for i in range(44):
            mem[T_REG[j] + i] = [1 if 8 * i + q < W else 0 for q in range(8)]
        slots[j] = W

    out, fixes = [], []
    prepared = {}
    for kd, s, n, fl, fr, slot in segs:                    # the first two lines of each group of tips: set before the frame
        if kd == "T" and (s == 0 or lines[s - 1][0] != "T"):
            for i in range(min(2, n)):
                L, R1 = lines[s + i][1], lines[s + i][2]
                prepared[s + i] = R1 - L
    tipi = {}
    for kd, s, n, fl, fr, slot in segs:
        big = 0
        for i in range(n):
            ln = s + i
            XL = (fl[0] + i * fl[1]) >> FB if kd in ("RT", "T") else None
            XR = (fr[0] + i * fr[1]) >> FB if kd in ("LT", "T") else None
            if kd == "E":
                M, x, page = 0, 0, 0
            elif kd == "LT":
                M, x = C_BAND1 - 1 - XR // 8, XR % 8
            elif kd == "RT":
                M, x = C_BAND0 - 1 - XL // 8, XL % 8
            else:
                j = (slot + i) & 1
                W = XR - XL
                if ln in prepared:
                    setw(j, W)
                else:
                    old = slots[j]
                    big = max(big, abs((W - 1) // 4 - (old - 1) // 4) + 1)
                    setw(j, W)
                M, x = T_REG[j] - 1 - XL // 8, XL % 8
            # the CRTC: words M .. M + 44 (word M is under the extended border), shifted right by x pixels
            row = [p for w in range(M, M + 46) for p in mem[w]]
            out.append(row[8 - x:8 - x + WIN])
        if kd == "T":
            fixes.append((s, n, big))
    return out, fixes, segs


def main():
    tot_segs, worst_segs, worst_fix, groups = 0, (0, 0), (0, 0), 0
    bad = 0
    for k in range(NPIC):
        pic, fixes, segs = show(k)
        sp, lim = spans(k), limit(k)
        for s in range(256):
            want = [0] * WIN
            if s < lim and sp[s]:
                for x in range(sp[s][0], sp[s][1] + 1):
                    want[x] = 1
            if pic[s] != want:
                bad += 1
                if bad < 5:
                    print("  picture", k, "line", s, "differs")
        tot_segs += len(segs)
        worst_segs = max(worst_segs, (len(segs), k))
        for s, n, big in fixes:
            worst_fix = max(worst_fix, (big, k))
        groups = max(groups, sum(1 for kd, s, n, *_ in segs if kd == "T" and (s == 0 or segs[[x[1] for x in segs].index(s) - 1][0] != "T")))
    print(f"  {NPIC} pictures: {'all equal the model' if not bad else f'{bad} lines differ'}; segments {tot_segs} in all, the most "
          f"in a picture {worst_segs[0]} (picture {worst_segs[1]}); the largest fix {worst_fix[0]} bytes (picture {worst_fix[1]}); "
          f"groups of tips in a picture at most {groups}")
    if bad:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
