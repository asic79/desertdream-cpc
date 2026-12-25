"""floor.py: disk 2's chequered floor (ticks ~10775 to 11525), the model of the original (68000 code at 0x37000, read from the
FS-UAE state dd8/5: cache/work/sinedots/dd8-5.bin).

The picture (fsrc.bin, made once at the start by blitter lines and a fill): 256 lines of 352 pixels, one bitplane; line y is
stripes of one width (100 pixels at line 0, ~4 at 254) about x 177: the columns of a floor in perspective.  The copper
list has 280 lines (DIW 0x1C71 to 0x33D1: 352 x 280); each sets the bitplane's pointer (BPL1PTL) to a line of the picture,
COLOR00 and COLOR01.  The vertical blank interrupt rewrites it every frame (frame()):

    s = T[d5 - 2y] + T[d6 - 4y]   (T: fsine.bin, 1024 words, 0 to 127 times 44; indices masked 0x7FE)
    the line shows picture line s / 44; its shade (s >> 10): 0 to 10 of the row's colour family (fcols.bin, 5 families of 11,
    brightest first, in the order 0 2 4 1 3);
    a counter from 0x13E0 less the two (T x 8 + 64)s each line: below 0, a new row (+ 0x4380, the next family), its parity
    the other: even rows COLOR01 the shade and COLOR00 black, odd the other way round (a chequer with the stripes);
    after the frame the start (d5, d6), a long at 0x3738E, + 0x0012FFF0 (an even number of rows) or + 0x0012FFF2, masked 0x07FE07FE.

Only the first n lines are written (n grows by 3 a frame to 279, the code's immediate); the others stay black.

Time (fitted to cache/work/disk2/disk2.mkv, cache/work/floor/fit.py: 94% of the pixels at the best frames): frame k (state
5's: 0, its start pair (0x1C, 0x28)) shows at tick K0 + k; the first, 3 lines, at KS (10792: the recording's floor grows
from 10793, full at 10884); the last at about 11455 (TEND), then the KEFRENS logo.  The start pairs before state 5's are
found by running the routine backwards (each frame's pair the one whose run leads to the next); the start's line count
(3, the code's start value not read: the file on the disk is packed) is the one that both lets that run go back all the
way and puts the full height where the recording has it.
"""
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
NLINE = 280
K0, KS = 11106, -314                    # state 5's frame's tick; the first frame (relative to state 5's)
TSTART, TEND = K0 + KS, 11455


def _words(b):
    return [int.from_bytes(b[i:i + 2], "big") for i in range(0, len(b), 2)]


T = _words((HERE / "fsine.bin").read_bytes())                 # x 44 (0 to 5588)
COLS = (HERE / "fcols.bin").read_bytes()
FAM = []                                                       # the families in their order
_a = 0x37392
for _ in range(5):
    o = _a - 0x37392
    FAM.append(_words(COLS[o + 4:o + 26]))
    _a = int.from_bytes(COLS[o:o + 4], "big")
SRC = (HERE / "fsrc.bin").read_bytes()


def frame(d5, d6, n=0x117):
    """one run of the interrupt's routine from (d5, d6), n its immediate (n lines; the list's 280th line black): the lines' (BPL1PTL, COLOR00,
    COLOR01) and the next (d5, d6)"""
    out = []
    start = d5 << 16 | d6
    d1 = 0x13E0
    fam = par = 0
    for _ in range(n):
        d5 = (d5 - 2) & 0x7FE
        d6 = (d6 - 4) & 0x7FE
        s = (T[d5 >> 1] + T[d6 >> 1]) & 0xFFFF
        shade = FAM[fam][s >> 10]
        out.append((s, 0, shade) if par == 0 else (s, shade, 0))
        d1 -= (T[d5 >> 1] // 44 * 8 + 64) + (T[d6 >> 1] // 44 * 8 + 64)
        if d1 < 0:
            d1 += 0x4380
            fam = (fam + 1) % 5
            par ^= 1
    v = (start + (0x0012FFF0 if par == 0 else 0x0012FFF2)) & 0x07FE07FE
    return out, (v >> 16, v & 0xFFFF)


def nlines(k):
    """frame k's lines written"""
    return min(0x117, 3 + 3 * (k - KS))


def _pairs():
    out = {0: (0x1C, 0x28)}
    d5, d6 = 0x1C, 0x28
    for k in range(-1, KS - 1, -1):
        for c in (0x10, 0x0E):
            p = ((d5 - 0x12) & 0x7FE, (d6 + c) & 0x7FE)
            if frame(*p, nlines(k))[1] == (d5, d6):
                d5, d6 = out[k] = p
                break
        else:
            raise AssertionError(f"no frame before {k + 1}")
    d5, d6 = 0x1C, 0x28
    for k in range(1, TEND - K0 + 1):
        d5, d6 = out[k] = frame(d5, d6)[1]
    return out


PAIRS = _pairs()


def state(t):
    """what the original shows at tick t: its 280 lines' (picture line, COLOR00, COLOR01); None outside the floor"""
    k = t - K0
    if not KS <= k <= TEND - K0:
        return None
    out, _ = frame(*PAIRS[k], nlines(k))
    return [(s // 44, c0, c1) for s, c0, c1 in out] + [(0, 0, 0)] * (NLINE - len(out))


def main():
    """the model against state 5's copper list"""
    d = (HERE / "../../cache/work/sinedots/dd8-5.bin").read_bytes()
    w = lambda a: int.from_bytes(d[a:a + 2], "big")
    cop = [(w(0x37446 + 16 * i), w(0x3744A + 16 * i), w(0x3744E + 16 * i)) for i in range(279)]
    out, nxt = frame(0x1C, 0x28)
    assert out == cop and nxt == (w(0x3738E), w(0x37390)), "not as state 5"
    print(f"floor: state 5's 279 lines and next pair as the model's; {TEND - TSTART + 1} frames, ticks {TSTART} to {TEND}")


if __name__ == "__main__":
    main()
