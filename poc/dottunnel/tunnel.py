"""tunnel.py: the model of disk 2's tunnel of violet dots, as the original computes it, frame by frame.

The program at 0x37000 (disk 2, sector 0x113; loaded and started by the balls' program while their colours fade): read from its
code in FS-UAE states (cache/work/disk2/home/Save States/dd6, saved from cube1.uss).  At its start it writes 510 routines into
the slow RAM (0xC00000 on), one a ring of 64 dots: each the scale of the ring's up-and-down wave (a MULS immediate) and its
dots as BSETs at fixed offsets from the ring's centre (rings.bin: per ring the scale, then 64 x (bit, offset)).  Ring 0 is the
nearest (radius 160), each next one further (to radius 20); rings 0-169 set bitplane 0, 170-339 plane 1, 340-509 plane 2.

A frame (0x3724A): three screens of 320 x 280, 3 bitplanes interleaved (120 bytes a line; 0x60960, 0x69600, 0x72C00): the
blitter clears one, the copper shows one, the CPU draws the third.  It calls 83 rings: entries OFF/4 + 6i of the table, so
every 6th ring, the nearest first.  Each ring's centre: x the middle, line 140 + (W[a] + W[b]) * scale >> 16, W the wave
(wave.bin: 256 words at 0x375C0, amplitude 200), a and b two phases that step 4 and 6 (byte offsets, mod 512) a ring.  After
the frame both start phases step 2; OFF steps down 4 (the tunnel comes one ring nearer) and every 6th frame goes back to
0x14 with the phases stepped one ring's worth more (4 and 6).

Colours (0x37516, after each frame from the loop's start): 1, 3, 5, 7 the near plane's (0xD7F), 2 and 6 the middle's
(0x84A), 4 the far one's (0x536), each component one step a frame towards that from where it is (all 0 at the start);
a counter (0x21 at the start, then 0x30 round) sets the far colour white at 0x20, the middle at 0x10, the near at 0.  So
what shows is the nearest plane's colour over the middle's over the far's.

The end: from the tune's position 17, row 46, one ring call a frame is NOPed from the first (a1 not stepped, so the far
rings go first), 83 frames; then 0x38000 (the next part).

When (ticks of subtune 3, as the balls'): the program waits for the tune's position 15 row 60 (tick 5972; it ends the balls'
interrupt, their colours black by then), then draw j runs in the frame of tick 5973 + j.  The copper and the bitplanes come
on in 5976: tick t shows draw t - 5975 (from 5977; the copper list a draw writes shows the frame after), the colours' call c
(after draw c + 4) from 5978 + c.  The NOPs from draw 685 (the check passes after draw 683: tick 6656), the last ring in draw
766, the display off from 6742.  Checked: the three states' drawn and shown screens equal the model's draws 146 to 148, 446 to
447 and 743 to 744 (dd6 2 to 4), and the tune's counters there agree to the row.
"""
import pathlib
import struct

HERE = pathlib.Path(__file__).resolve().parent
W, H = 320, 280                                 # the picture
CX, CY = 160, 140                               # the rings' centre (0x41B4 from the screen: line 140, byte 20)
NRING, NDOT, STEP, NCALL = 510, 64, 6, 83
INC = (4, 6)                                    # the phases' steps a ring
TARGET = {0: 0xD7F, 1: 0x84A, 2: 0x536}         # the planes' colours
FLASH0, FLASHN = 0x21, 0x30
T0 = 5973                                       # draw 0's frame
TON, TOFF = 5977, 6742                          # the display on, off
NOPFROM = 685                                   # the first draw with a ring fewer
NDRAW = 769                                     # draws to the end (767 and 768 empty)

_rings = None
_wave = None


def s16(v):
    v &= 0xFFFF
    return v - 0x10000 if v & 0x8000 else v


def rings():
    """per ring: (scale, plane, [(dx, dy) x 64]) - dx, dy from the centre"""
    global _rings
    if _rings is None:
        b = (HERE / "rings.bin").read_bytes()
        _rings = []
        for r in range(NRING):
            o = b[194 * r:194 * r + 194]
            k = struct.unpack(">H", o[:2])[0]
            pts, planes = [], set()
            for i in range(NDOT):
                bit, off = o[2 + 3 * i], struct.unpack(">h", o[3 + 3 * i:5 + 3 * i])[0]
                a = off + CY * 120 + CX // 8           # (the ring's centre as 0x41B4)
                line, rem = a // 120, a % 120
                planes.add(rem // 40)
                pts.append(((rem % 40) * 8 + 7 - bit - CX, line - CY))
            assert len(planes) == 1
            _rings.append((k, planes.pop(), pts))
    return _rings


def wave():
    global _wave
    if _wave is None:
        _wave = struct.unpack(">256h", (HERE / "wave.bin").read_bytes())
    return _wave


def frames(n=NDRAW, nop_from=NOPFROM):
    """the first n draws (0x3724A calls): each a dict: off (the table's first entry), pa, pb (the start phases), calls
    (how many rings: 83, fewer once the NOPs start at draw nop_from)"""
    out = []
    off, pa, pb = 0, 0, 0
    for j in range(n):
        calls = NCALL if nop_from is None or j < nop_from else max(0, NCALL - (j - nop_from + 1))
        out.append(dict(off=off // 4, pa=pa, pb=pb, calls=calls))
        pa, pb = (pa + 2) & 0x1FE, (pb + 2) & 0x1FE
        off -= 4
        if off < 0:
            off = 0x14
            pa, pb = (pa + 4) & 0x1FE, (pb + 6) & 0x1FE
    return out


def dots(fr):
    """a draw's dots: (x, y, plane) on the 320 x 280 picture; the ones outside it (the screens' gaps) left out"""
    wv, rs = wave(), rings()
    pa, pb = fr["pa"], fr["pb"]
    out = []
    for i in range(fr["calls"]):
        k, pl, pts = rs[fr["off"] + STEP * i]
        y0 = s16(((wv[pa >> 1] + wv[pb >> 1]) * s16(k)) >> 16)   # MULS, SWAP
        pa, pb = (pa + INC[0]) & 0x1FE, (pb + INC[1]) & 0x1FE
        for dx, dy in pts:
            x, y = CX + dx, CY + y0 + dy
            assert 0 <= x < W and -20 <= y < H + 20, (x, y)
            if y < H:
                if y >= 0:
                    out.append((x, y, pl))
    return out


def picture(fr):
    """a draw's picture: 280 rows of 320 plane masks (bit p: plane p set)"""
    pic = [[0] * W for _ in range(H)]
    for x, y, pl in dots(fr):
        pic[y][x] |= 1 << pl
    return pic


def colours(n):
    """the colours after each of n calls of 0x37516: (near, middle, far) as 12-bit values; the first from black"""
    cur = {0: 0, 1: 0, 2: 0}
    cnt = FLASH0
    out = []

    def step(c, t):
        r = [(c >> s) & 15 for s in (8, 4, 0)]
        q = [(t >> s) & 15 for s in (8, 4, 0)]
        r = [a + (b > a) - (b < a) for a, b in zip(r, q)]
        return r[0] << 8 | r[1] << 4 | r[2]
    for _ in range(n):
        for p in cur:
            cur[p] = step(cur[p], TARGET[p])
        if cnt == 0x20:
            cur[2] = 0xFFF
        if cnt == 0x10:
            cur[1] = 0xFFF
        cnt -= 1
        if cnt == 0:
            cur[0] = 0xFFF
            cnt = FLASHN
        out.append((cur[0], cur[1], cur[2]))
    return out


WELCOME = None    # the disk 2 build folder whose tune the tunnel flashes on: tgen.py sets it to the folder it writes


def hits():
    """the ticks the tune's drums start in (heard from tick f + 1 for the tune's frame f: tools/test_d2music.py), from the build's
    expect.pickle (poc/sid2ay/gen.py, built before the tunnel): the build being made (WELCOME), else the build under test
    ($CPCDEV_BUILD/welcome, tools/paths.py), else build/welcome"""
    import os
    import pickle
    if WELCOME is not None:
        path = pathlib.Path(WELCOME) / "expect.pickle"
    elif os.environ.get("CPCDEV_BUILD"):
        path = pathlib.Path(os.environ["CPCDEV_BUILD"]) / "welcome/expect.pickle"
    else:
        path = pathlib.Path(__file__).resolve().parents[2] / "build/welcome/expect.pickle"
    modes = pickle.loads(path.read_bytes())[0]
    return sorted(f + 1 for f in modes[0][2])


def colours_hits(n, hs):
    """as colours, but the white runs from far to near from each drum hit (our choice, 2026-12-20: the original's 48-frame
    counter drifts across the tune's 52/34-frame drums): far white at the hit's tick, middle 16 ticks later, near 31 (the
    original's spacing); a hit before the run's end starts it again.  Tick 5978 + i for i < n"""
    cur = {0: 0, 1: 0, 2: 0}
    hs = set(hs)
    out, since = [], None

    def step(c, t):
        r = [(c >> s) & 15 for s in (8, 4, 0)]
        q = [(t >> s) & 15 for s in (8, 4, 0)]
        r = [a + (b > a) - (b < a) for a, b in zip(r, q)]
        return r[0] << 8 | r[1] << 4 | r[2]
    for i in range(n):
        for p in cur:
            cur[p] = step(cur[p], TARGET[p])
        if 5978 + i in hs:
            since = 0
        if since == 0:
            cur[2] = 0xFFF
        if since == 16:
            cur[1] = 0xFFF
        if since == 31:
            cur[0] = 0xFFF
        if since is not None:
            since += 1
        out.append((cur[0], cur[1], cur[2]))
    return out


_COL = []


def display(t):
    """what tick t shows: (draw index or None, (near, middle, far) colours); the flashes on the drums (colours_hits; the
    original's: colours)"""
    if t < TON or t >= TOFF:
        return None, (0, 0, 0)
    c = t - 5978
    if not _COL:
        _COL.extend(colours_hits(TOFF - 5978, hits()))
    return t - 5975, (_COL[c] if c >= 0 else (0, 0, 0))
