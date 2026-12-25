"""stars.py: the model of disk 2's starfield ("4800 STARS IN 2 BPLS"), as the original computes it (poc/stars/README.md).

stars.bin: the original's 1800 stars, (x, y, depth) words, as its precalculation leaves them (each depth back where it began).
Frame f of the 64-frame loop, the first n pairs drawn: frame(f, n) -> a 352 x 280 array, 0 black, 1 near, 2 far."""
import struct, pathlib

HERE = pathlib.Path(__file__).resolve().parent
W, H = 352, 280
ROW = 88                                          # bytes a line: bitplane 1's 44, bitplane 2's 44 (interleaved)
MIRROR = 0x6013                                   # each star again at MIRROR - its byte, its bit reversed
NEAR, FAR = 0xDEF, 0x79A                          # colours 1, 2; 3 (both) 0xFFF

def recip():
    """0x4BFF2: 0x290400 / (0x12C + k * 1.5) for depth index k (words at even depths 0, 2, ... 0x1FE)"""
    out, d2 = [], 0x12C0000
    for _ in range(256):
        out.append((0x290400 // (d2 >> 16)) & 0xFFFF)
        d2 += 0x18000
    return out

def table():
    """the original's precalculated list: 64 frames of 1800 (byte offset, bit) in its drawing order"""
    s = HERE.joinpath("stars.bin").read_bytes()
    st = [list(struct.unpack(">hhh", s[6 * i:6 * i + 6])) for i in range(1800)]
    rc = recip()
    frames = []
    for f in range(64):
        fr = []
        for x, y, z in st:
            r = rc[z >> 1] if rc[z >> 1] < 0x8000 else rc[z >> 1] - 0x10000
            px = (x * r) >> 16
            py = ((y * r) >> 16) + 0x8C
            if z > 0xC8:
                px += 0x160                       # far: bitplane 2
            bit = (~px) & 7
            col = px >> 3
            if not 0 <= py < 0x118:               # (unsigned compare)
                py = 0x117
            fr.append((0x16 + ROW * py + col, bit))
        for i in range(1800):
            st[i][2] = (st[i][2] - 8) & 0x1FE
        frames.append(fr)
    return frames

def planes(fr, n):
    """the first n pairs of one frame drawn, and their mirror: the 2 bitplanes as bytes"""
    buf = bytearray(MIRROR + 0x100)
    for off, bit in fr[:2 * n]:
        buf[off] |= 1 << bit
        buf[MIRROR - off] |= 1 << (7 - bit)
    return buf

def picture(buf):
    import numpy as np
    a = np.zeros((H, W), np.uint8)
    for y in range(H):
        for p in (0, 1):
            row = np.unpackbits(np.frombuffer(bytes(buf[ROW * y + 44 * p:ROW * y + 44 * p + 44]), np.uint8))
            a[y] |= row[:W] << p
    return a

TOP1, TOP2 = 0x76, 0x76                           # where each band's top stops (0xA2 - its text's height / 2)
START1, START2 = 0xCE, 0xCE                       # each band begins as one line: top START, bottom START + 1

def timeline():
    """the main loop (0x45D64 to 0x45F02), one entry a frame drawn: (pairs drawn, band top, band bottom, which text or 0).
    A pair count c draws c + 1 pairs (DBRA).  Drawn into one of three screens: shown two frames later."""
    out = []
    c, top, bot, txt = 0, START1, START1 + 1, 0
    def draw():
        out.append((min(c, 0x383) + 1, top, bot, txt))
    for _ in range(3):                            # three frames before the bitplanes are switched on
        draw()
    while True:                                   # stars only, one pair more a frame
        draw(); c += 1
        if c == 0x63: break
    txt = 1
    while True:                                   # the first band opens upward, 2 lines a frame
        if top > TOP1: top -= 2
        draw(); c += 1
        if c == 0x15D: break
    while True:                                   # ... and closes
        top += 2; draw()
        if c < 0x382: c += 2
        if not (top + 1) & 0xFF < bot: break
    txt = 0
    while c < 0x382:
        draw(); c += 2
    c = 0x383
    for _ in range(0x65):                         # 101 frames at the most
        draw()
    while True:
        c -= 1
        if c <= 0x2BB: break
        draw()
    top, bot, txt = START2, START2 + 1, 2
    while True:                                   # the second band ("NOW LET'S QUARTER IT ...")
        top -= 2; draw()
        if c > 0xFF: c -= 1
        if not TOP2 < top: break
    while True:
        draw(); c -= 1
        if not c > 0x1D5: break
    while True:
        top += 2; draw()
        if c > 0xFF: c -= 1
        if not bot - 1 > top: break
    txt = 0
    while True:
        draw(); c -= 1
        if not c > 0xFF: break
    return out

if __name__ == "__main__":
    import sys
    tl = timeline()
    print(len(tl), "frames before the cube; the most stars:", 4 * max(n for n, *_ in tl))
