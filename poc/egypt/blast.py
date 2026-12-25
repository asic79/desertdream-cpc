#!/usr/bin/env python3
"""The blast behind the black pyramid, tick 9401 to 9833: a still picture in the standard screen, 320 x 200 (ASiC's choice:
its overscan made the OSSC lose its sync twice, HW-123).

    blast.py SHEET.png TICK...      what the model shows at those ticks
    blast.py OUT                    OUT/blast.inc, OUT/blast*.zx for blast.asm
Rings about a point just over the pyramid's tip, measured on the recording (752 pixels wide there, two a
pixel): mode 0, one pen a ring, as neighbours differ by one step of blue.  The pyramid's edges, with their
golden rim, are 16 hardware sprites of mode 1 pixels, eight pairs down the two sides."""
import pathlib
import sys

sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "tools"))
WIDE, HIGH = 320, 200                                   # mode 1 pixels, lines: where the overscan's were seen, less 32 at each side, 40 above
GROUND = 160                                            # black from here on (the original's window ends here too)
MID, TIP, SLOPE = 160, 32, .6823                        # the pyramid: its tip, pixels a line
CENTRE = TIP - 1
RINGS = [88.5, 123.7, 155.6, 186.6, 999]
INKS = [0x000, 0xFFF, 0xFFE, 0xFFD, 0xFFC, 0xFFB]       # pens 0 to 5
# the rim: its mean colour at every half pixel from the edge inwards, from -2 on; before a white ring
RIM = [(14.95, 14.9, 14.7), (14.5, 14.3, 14), (13.2, 12.8, 11.7), (10.4, 9.9, 8.4), (6.5, 6.1, 4.9), (2.9, 2.8, 2.2), (.8, .75, .6), (.1, .1, .1)]
IN, OUT, STEP, STEPOUT = 9401, 9779, 3, 2               # from white, on the tune's note; to black; 15 steps, so many ticks each
NEXT = 9809                                             # it is black: the third block (poc/ending) makes its first picture ready
END = 9833                                              # (the tune's next note: the flash)


def ring(x, y):
    """pen 1 to 5 at that place, in pixels"""
    r = ((x - MID) ** 2 + (y - CENTRE) ** 2) ** .5
    return 1 + next(k for k, q in enumerate(RINGS) if r < q)


def inside(x, y):
    """how far inside the pyramid's edge, in pixels across"""
    return (y + .5 - TIP) * SLOPE - abs(x - MID)


def picture():
    """[line][mode 0 pixel]: pens"""
    return [[0 if y >= GROUND or inside(x + (.5 if x < MID else 1.5), y) >= .8 else ring(x + 1, y + .5) for x in range(0, WIDE, 2)] for y in range(HIGH)]


_made = None


def sprites():
    """its 15 colours; [(x, line, 16 lines of 16 pens)]: the left one of each pair, the right one"""
    global _made
    if _made:
        return _made
    cells = []
    for n in range(8):
        y0 = TIP + 16 * n
        x0 = int(MID - (16 * n + 16) * SLOPE - 1.6)
        for x in (x0, 2 * MID - 16 - x0):
            px = {}
            for b in range(16):
                for a in range(16):
                    d = inside(x + a + .5, y0 + b)
                    if d < -1.6:
                        continue
                    c = []                              # over the pixel's width
                    for k in range(-4, 5):
                        at = max(0, min(len(RIM) - 1.001, (d + k / 8 + 2) * 2))
                        i = int(at)
                        c.append([u + (v - u) * (at - i) for u, v in zip(RIM[i], RIM[i + 1])])
                    c = [sum(v) / len(c) for v in zip(*c)]
                    c[2] *= (INKS[ring(x + a + .5, y0 + b + .5)] & 15) / 15
                    px[a, b] = tuple(round(v) for v in c)
            cells.append((x, y0, px))
    many = {}
    for *_, px in cells:
        for c in px.values():
            many[c] = many.get(c, 0) + 1
    far = lambda a, b: 3 * (a[0] - b[0]) ** 2 + 6 * (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2
    inks = [(0, 0, 0)]
    while len(inks) < 15:
        inks.append(max(many, key=lambda c: many[c] ** .5 * min(far(c, i) for i in inks)))
    best = lambda c: min(range(15), key=lambda i: far(c, inks[i]))
    _made = [r << 8 | g << 4 | b for r, g, b in inks], [(x, y, [[1 + best(px[a, b]) if (a, b) in px else 0 for a in range(16)] for b in range(16)]) for x, y, px in cells]
    return _made


def level(t):
    """how white (1 to 15), or how dark (-1 to -15), at that tick"""
    if t < OUT:
        return max(0, 15 - max(0, t - IN + STEP) // STEP) if t >= IN else 15
    return -min(15, 1 + (t - OUT) // STEPOUT)


def faded(c, k):
    v = [c >> s & 15 for s in (8, 4, 0)]
    v = [max(u, k) for u in v] if k > 0 else [max(0, u + k) for u in v]
    return v[0] << 8 | v[1] << 4 | v[2]


def screen(t):
    """[line][mode 1 pixel]: colours"""
    inks, cells = sprites()
    pic = [[INKS[r[x // 2]] for x in range(WIDE)] for r in picture()]
    for x, y, rows in cells:
        for b, r in enumerate(rows):
            for a, p in enumerate(r):
                if p:
                    pic[y + b][x + a] = inks[p - 1]
    return [[faded(c, level(t)) for c in r] for r in pic]


def memory():
    """the screen's 16K, at 0xC000: 80 bytes a row"""
    m = bytearray(0x4000)
    for y, r in enumerate(picture()):
        for b in range(WIDE // 4):
            v = 0
            for k, p in enumerate(r[2 * b:2 * b + 2]):
                v |= (p & 1) << 7 - k | (p >> 1 & 1) << 3 - k | (p >> 2 & 1) << 5 - k | (p >> 3 & 1) << 1 - k
            m[y // 8 * 80 + b + (y & 7) * 0x800] = v
    return bytes(m)


def data(out):
    from zxpack import encode
    inks, cells = sprites()
    parts = [memory(), bytes(r[a] | r[a + 1] << 4 for *_, rows in cells for r in rows for a in range(0, 16, 2))]
    sizes = []
    for k, p in enumerate(parts):
        z = bytes(encode(p))
        sizes.append(len(z))
        (out / f"blast{k}.zx").write_bytes(z)
    raw = lambda c: f"{c >> 8},{c >> 4 & 15},{c & 15}"
    t = ["; generated by poc/egypt/blast.py", f"BLASTIN equ {IN}", f"BLASTOUT equ {OUT}", f"BLSTEP  equ {STEP}", f"BLSTEP2 equ {STEPOUT}", f"ENDFROM equ {NEXT}", f"BLPENS  equ {len(INKS)}",
         "blinks:                                 ; the pens', then the sprites' colours: red, green, blue", *("        defb " + raw(c) for c in INKS + inks),
         "blsprs:                                 ; the sprites' places", *(f"        defw {2 * x},{y}" for x, y, _ in cells)]
    t += [f"blast{k}: incbin \"blast{k}.zx\"" for k in range(2)]
    (out / "blast.inc").write_text("\n".join(t) + "\n")
    print(f"  the blast: {sizes} bytes packed")


if __name__ == "__main__":
    if sys.argv[2:]:
        from PIL import Image
        im = Image.new("RGB", (WIDE * len(sys.argv[2:]), HIGH))
        for n, t in enumerate(sys.argv[2:]):
            for y, r in enumerate(screen(int(t))):
                for x, c in enumerate(r):
                    im.putpixel((WIDE * n + x, y), tuple((c >> s & 15) * 17 for s in (8, 4, 0)))
        im.resize((im.width * 2, im.height * 2), 0).save(sys.argv[1])
    else:
        data(pathlib.Path(sys.argv[1]))
