#!/usr/bin/env python3
"""Part 2's sixth scene: the dot objects (dots.asm).  All of it is made live from the tick; read from the recording: the object turns
about two axes by 3 and 2 steps of a circle of 1024 a tick, a double cone grows, becomes a ball, all but two fins of the ball
fold onto its axis, it shrinks.  The same arithmetic as the Z80's, to the bit, is in `picture`.

    poc/dots/dots.py OUT        dots.inc
"""
import math
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
BEGIN, END = 4839, 5648                                 # ticks
GROW, MORPH, FOLD, SHRINK = 4847, 5118, 5396, 5599
FLASH = 5600                                            # two ticks of light grey, all over the screen
TYPE, TEXTOFF = 4859, 5049
RINGS, STEPS = 8, 14                                    # pairs of rings; a ring has twice as many dots
WHITE, CYAN, TEXTINK, GREY = 0xFFF, 0x0BA, 0xFEC, 0xBBB
TEXT = None  # ASSET REMOVED: the dots' text (Kefrens' Desert Dream; see MISSING.md)
TEXTY, PITCH = 130, 7
SIN = [round(126 * math.sin(2 * math.pi * n / 1024)) for n in range(1024)]
C88 = [round(256 * math.cos(math.pi * k / STEPS)) for k in range(STEPS // 2)]
COS = [[(a - 256 * (a > 127)) * c + 128 >> 8 for a in range(256)] for c in C88]
# no further than 120 from the middle: the soft scroll takes the window's last 7 pixels
lev = lambda v: max(1, round(v / 2))
CONE = [(lev(93 * t), lev(76 * t)) for t in ((i + .6) / (RINGS - .4) for i in range(RINGS))]      # (radius, height) / 2
BALL = [(lev(120 * math.cos(t)), lev(120 * math.sin(t))) for t in ((i + .5) * math.pi / 2 / RINGS for i in range(RINGS))]


def scaled(p, a):
    """a * 2p / 127, a signed: the table page p"""
    return a * (4 * p + (p >> 5)) + 128 >> 8


def mul(a, b):
    r = abs(a) * abs(b) + 127 >> 7
    return -r if a * b < 0 else r


def size(t):
    return 0 if t < GROW else min(127, (t - GROW) * 15 >> 4) if t < SHRINK else max(0, 127 - ((t - SHRINK) * 26 >> 4))


def rings(t):
    """[(radius page, height page)]: from the cone's to the ball's at a constant speed, each until it is there"""
    f = min(127, t - MORPH) if t >= MORPH else 0
    go = lambda a, b, d: max(b, a - d) if b < a else min(b, a + d)
    return [(go(a, c, f * 3 >> 2), go(b, d, f * 5 >> 4)) for (a, b), (c, d) in zip(CONE, BALL)]


def steps(t):
    """[(x, y)] of the half circle's steps, and the axis (x, y): signed, 126 = 1"""
    a, b = 3 * (t - 5000) + 598, 2 * (t - 5000) + 212
    sa, ca, sb, cb = (SIN[v & 1023] for v in (a, a + 256, b, b + 256))
    v = [ca, mul(sa, sb), cb, sa, mul(-sb, ca)]
    by = lambda g, c: c if g >= 127 else scaled(max(2, g) >> 1, c) + scaled(max(2, g) + 1 >> 1, c) >> 1
    if t >= SHRINK:                                     # the axis: down to nothing in 23 ticks, and out again
        v[3:] = [by(abs(127 - ((t - SHRINK) * 11 >> 1)), c) for c in v[3:]]
    v = [by(size(t), c) for c in v]
    ux, uy, vy, wx, wy = v
    fold = None if t < FOLD else max(3, 62 - (t - FOLD >> 1))
    out, h = [], STEPS // 2
    for j in range(STEPS):
        k, s = (j, 1) if j < h else (STEPS - j, -1)
        x = COS[k][s * ux & 255] if k < h else 0
        y = COS[k][s * uy & 255] if k < h else 0
        y += COS[abs(h - j)][vy & 255] if j else 0
        if fold and 3 < j < STEPS - 3:
            x, y = scaled(fold, x), scaled(fold, y)
        out.append((x, y))
    return out, (wx, wy)


def picture(t):
    """{(x, y): pen} in a window of 256 x 256"""
    st, (wx, wy) = steps(t)
    im = {}
    for pr, pz in rings(t):
        cx, cy = 128 + scaled(pz, wx), 128 + scaled(pz, wy)
        for j, (ax, ay) in enumerate(st):
            for s in (1, -1):
                x, y = cx + s * scaled(pr, ax) & 255, cy + s * scaled(pr, ay) & 255
                for p in ((x, y), (255 - x, 255 - y)):
                    im[p] = im.get(p, 0) | 1 + j % 2
    return im


def inks(t):
    """pens 1, 2, 3"""
    if t < GROW:
        return 0, 0, 0
    if t < SHRINK:
        return WHITE, CYAN, WHITE
    return (0x111 * max(0, 15 - ((t - SHRINK) * 3 >> 3)),) * 3


def font():
    f, name = {}, None
    for r in (HERE / "font.txt").read_text().split("\n"):
        if r[:2] == "# ":
            name = r[2]
            f[name] = []
        elif r:
            f[name].append([int(c == "#") for c in r])
    return f


def letters(n):
    """{(x, y)} of the first n characters in the sprites' 80 x 48 pixels, and the cursor's place"""
    s, x, y, f = set(), 0, 0, font()
    for c in "\n".join(TEXT)[:n]:
        if c == "\n":
            x, y = 0, y + 1
            continue
        if c != " ":
            s |= {(x * PITCH + i, y * 8 + j) for j, r in enumerate(f[c]) for i, b in enumerate(r) if b and y * 8 + j < 48}
        x += 1
    return s, (x * PITCH, y * 8)


def main():
    f, s = font(), "\n".join(TEXT)
    names = sorted(f)
    word = lambda c: c >> 8 << 4 | c & 15 | (c >> 4 & 15) << 8
    rows = lambda d, n=16: ["        defb " + ",".join(str(v & 255) for v in d[k:k + n]) for k in range(0, len(d), n)]
    t = ["; generated by poc/dots/dots.py"] + [f"DT{k} equ {v}" for k, v in (
        ("BEGIN", BEGIN), ("END", END), ("GROW", GROW), ("MORPH", MORPH), ("FOLD", FOLD), ("SHRINK", SHRINK), ("FLASH", FLASH), ("GREY", GREY), ("TYPE", TYPE), ("OFF", TEXTOFF),
        ("RINGS", RINGS), ("STEPS", STEPS), ("WHITE", word(WHITE)), ("CYAN", word(CYAN)), ("TINK", word(TEXTINK)), ("LEN", len(s)), ("TEXTY", TEXTY))]
    pathlib.Path(sys.argv[1], "dots.inc").write_text("\n".join(t) + "\n")
    t = ["; generated by poc/dots/dots.py; a ring of the cone, of the ball: radius, height", "dtcone: defb " + ",".join(map(str, sum(CONE, ()))),
         "dtball: defb " + ",".join(map(str, sum(BALL, ())))]
    x = y = 0
    d = []                                              # a character: where, which
    for c in s:
        d += [x * PITCH, y * 8, 254 if c == "\n" else 255 if c == " " else names.index(c)]
        x, y = (0, y + 1) if c == "\n" else (x + 1, y)
    t += ["dttext:"] + rows(d + [x * PITCH, y * 8, 254], 15)
    t += ["dtfont:"] + rows([sum(b << 7 - i for i, b in enumerate(r)) for n in names for r in f[n]], 10)
    pathlib.Path(sys.argv[1], "dotstab.inc").write_text("\n".join(t) + "\n")
    t = ["; generated by poc/dots/dots.py: 126 * the sine, a quarter; the cosines of a ring's steps, 8.8"] + rows(SIN[:257])
    t += ["dtcos: defw " + ",".join(map(str, C88))]
    pathlib.Path(sys.argv[1], "dotsin.inc").write_text("\n".join(t) + "\n")


if __name__ == "__main__":
    main()
