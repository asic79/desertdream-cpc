#!/usr/bin/env python3
"""Disk 1's last scene: THE END falls in, OF PART I slides over it, then the picture of the second disk: the model, to the bit, of what
theend.asm does, and its data.

    theend.py OUT PAGE.bin          theend.inc; the packed pictures into that page
    theend.py SHEET.png TICK...     what the model shows

Mode 1.  The window is 72 bytes wide; its left edge is the recording's 44, its top line the recording's 2.  Artwork: art.py.
"""
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "cart"))
import pmap  # noqa: E402  (disk 1 block 2's pages: the cart's)

from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1] / "tools"), str(HERE.parent / "tunnel")]
from tunnel import end_of, put  # noqa: E402

WIDE, LEFT, UP = 288, 44, 2
BEGIN, FALL, FLASH, SLIDE, LAND, FADE, BLACK, DISK = 12180, 12262, 12280, 12398, 12424, 12565, 12580, 12644
BLUE, GREEN, BOTH = 0x469, 0x5A9, 0x599
# the last line of THE END, each 2 ticks from FALL on, until it lies still; then each tick (220, not 219: with its first line over 16 the RAM's end shows)
BOTTOM = [2, 12, 28, 48, 72, 101, 134, 173, 220]
BOUNCE = [239, 234, 231, 229, 229, 230, 234, 237, 239]  # from FALL + 17
# the left edge of PART, each 2 ticks from SLIDE on
EDGE = None  # ASSET REMOVED: PART's slide (Kefrens' Desert Dream; see MISSING.md)
HIGH = 202
REST = 238 - UP - HIGH + 1                              # where its first line lies in the end: 35
DISKAT = 64, 53                                         # the disk's place: pixels, lines
LINES = 224                                             # the disk's screen

im = lambda n: Image.open(HERE / n)


def tops():
    """the first line of THE END at each tick from FALL on"""
    b = []
    for p, q in zip(BOTTOM, BOTTOM[1:]):
        b += [p, (p + q) // 2]
    b += [BOTTOM[-1]] + BOUNCE
    return [v - 239 + REST for v in b]


def edges():
    e = []
    for p, q in zip(EDGE, EDGE[1:]):
        e += [p - LEFT, (p + q) // 2 - LEFT]
    return e + [EDGE[-1] - LEFT] * (LAND - SLIDE - len(e))


def level(c, k):
    """k > 0: no part of a colour is less, but black stays; k < 0: each part so much less"""
    v = [c >> s & 15 for s in (8, 4, 0)]
    v = [max(0, u + k) for u in v] if k < 0 else [max(u, k) for u in v] if c else v
    return v[0] << 8 | v[1] << 4 | v[2]


def inks(t):
    """the four pens, the sprites' one, until the disk"""
    if t < FALL or t >= BLACK:
        return [0] * 5
    blue = 0xFFF if FLASH <= t < FLASH + 2 else BLUE
    if t < LAND:
        return [0, blue, 0, blue, GREEN]
    k = 15 - (t - LAND >> 1) if t < FADE else FADE - t
    if k == 0 or t < FADE and k < 1:
        return [0, BLUE, GREEN, BOTH, 0]
    return [0, level(BLUE, min(k, 0)), level(GREEN, k), level(BOTH, k), 0]


def letters():
    """the 15 sprites of OF PART I: x, y (from PART's left edge, from the window's first line when it lies still), zoom across, down, 16 x 16 dots"""
    m = im("theend.png")
    px = [[v >> 1 for v in m.tobytes()[y * WIDE:(y + 1) * WIDE]] for y in range(m.height)]
    x0 = EDGE[-1] - LEFT + 1
    ys = [y for y, r in enumerate(px) if any(r)]
    y0, part, one = ys[0], next(b for a, b in zip(ys, ys[1:]) if b > a + 1), [b for a, b in zip(ys, ys[1:]) if b > a + 1][1]
    places = [(x, part, 2) for x in range(0, 192, 32)] + [(x, part + 32, 2) for x in (0, 46, 75, 120, 148)] + [(x, y0, 4) for x in (46, 78, 110)] + [(76, one, 4)]
    out, covered = [], set()
    for x, y, z in places:
        rows = []
        for j in range(16):
            row = []
            for i in range(16):
                cell = [(y + z * j + b, x0 + x + 2 * i + a) for b in range(z) for a in (0, 1)]
                row.append(int(2 * sum(v < m.height and u < WIDE and px[v][u] for v, u in cell) >= len(cell)))
            rows.append(row)
        if y == part:                                   # (OF and I do not reach into it)
            rows = rows
        out.append((x, y + REST, 2, z, rows))
    return out


def disk():
    """-> the rows of pens, [x, y, lines a row, 256 pens], the sprites' inks, each line's three"""
    m, t = im("disk.png"), [r for r in (HERE / "disk.txt").read_text().split("\n") if r and r[0] != "#"]
    d = list(m.tobytes())
    spr = [(int(x), int(y), int(z), [int(v, 16) for v in p]) for x, y, z, p in (r.split() for r in t[1:17])]
    return [d[y * m.width:(y + 1) * m.width] for y in range(m.height)], spr[::-1], [int(v, 16) for v in t[0].split()], [[int(v, 16) for v in r.split()] for r in t[17:]]


def disklevel(t):
    return None if t < DISK else max(3, 13 - (t - DISK))


def screen(t):
    """lines x WIDE colours, 240 lines"""
    out = [[0] * WIDE for _ in range(240)]
    if t >= DISK:
        px, spr, ink, pens = disk()
        k, (x0, y0) = disklevel(t), DISKAT
        for y, r in enumerate(px):
            p = [0] + [level(c, k) for c in pens[y]]
            out[y0 + y][x0:x0 + len(r)] = [p[v] for v in r]
        for x, y, z, p in spr[::-1]:                    # (sprite 0 is in front)
            for i, v in enumerate(p):
                for j in range(z):
                    if v and y0 + y + (i >> 4) * z + j < LINES:
                        out[y0 + y + (i >> 4) * z + j][x0 + x + (i & 15)] = level(ink[v - 1], k)
        return out
    p, m, n = inks(t), im("theend.png"), t - FALL
    if n < 0 or t >= BLACK:
        return out
    top = (tops() + [REST] * 999)[n]
    d = m.tobytes()
    for y in range(m.height):
        if 0 <= top + y < 240:
            out[top + y] = [p[v] for v in d[y * WIDE:(y + 1) * WIDE]]
    if SLIDE <= t < LAND:
        at = edges()[t - SLIDE] + 1
        for x, y, zx, zy, rows in letters():
            for j, r in enumerate(rows):
                for i, v in enumerate(r):
                    for b in range(zy if v else 0):
                        for a in range(zx):
                            if 0 <= at + x + i * zx + a < WIDE and y + j * zy + b < 240:
                                out[y + j * zy + b][at + x + i * zx + a] = p[4]
    return out


def pack1(rows, lines, at):
    """mode 1, 72 bytes a line, from a row's 8th part on -> 16 K"""
    m = bytearray(0x4000)
    for y, r in enumerate(rows):
        for x, v in enumerate(r):
            l = y + at[1]
            m[(l >> 3) * 72 + (l & 7) * 0x800 + (x + at[0] >> 2)] |= ((v & 1) << 7 | (v >> 1) << 3) >> (x + at[0] & 3)
    return bytes(m)


def main():
    if sys.argv[1].endswith(".png"):
        o = Image.new("RGB", (WIDE * len(sys.argv[2:]), 240))
        for n, t in enumerate(sys.argv[2:]):
            o.paste(picture(int(t)), (n * WIDE, 0))
        o.save(sys.argv[1])
        return
    from zxpack import encode
    out, page = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    m, word = im("theend.png"), lambda c: (c >> 8) << 4 | c & 15 | (c >> 4 & 15) << 8
    d = m.tobytes()
    px, spr, ink, pens = disk()
    L = letters()
    two = lambda p: bytes(p[i] | p[i + 1] << 4 for i in range(0, 256, 2))
    parts = dict(TEXT=pack1([d[y * WIDE:(y + 1) * WIDE] for y in range(m.height)], 0, (0, 8)), DISK=pack1(px, 0, DISKAT),
                 SPR=b"".join(two([v for r in q[4] for v in r]) for q in L) + bytes(128) + b"".join(two(q[3]) for q in spr),
                 INK=b"".join(word(c).to_bytes(2, "little") for c in ink + [c for r in pens for c in r]))
    inc = ["; by poc/theend/theend.py"]
    for n, p in parts.items():
        z, at = bytes(encode(p)), end_of(page)
        put(page, at, z)
        inc += [f"EN{n} equ {0xC000 + at}"]
        print(f"  the end, {n}: {len(p)} bytes, {len(z)} packed")
    e = dict(PG=0x80 + pmap.pg(1, 2, int(page.stem.split("_")[-1])), BEGIN=BEGIN, FALL=FALL, FLASH=FLASH, SLIDE=SLIDE, LAND=LAND, FADE=FADE, BLACK=BLACK, DISKT=DISK, REST=REST, HIGH=HIGH,
             DISKX=DISKAT[0], DISKY=DISKAT[1], DISKH=len(px), SPRS=len(L), INKS=len(ink), TOPS=len(tops()), BLUE=word(BLUE), GREEN=word(GREEN), BOTH=word(BOTH))
    inc += [f"EN{k} equ {v}" for k, v in e.items()]
    mag = {1: 1, 2: 2, 4: 3}
    db = lambda n, v: f"{n}: defb " + ",".join(map(str, v))
    inc += [db("entops", [v + HIGH for v in tops()]), "enedges: defw " + ",".join(str(2 * v + 2) for v in edges()),
            "enplaces:                               ; across x 2, down, zoom"] + [f"        defw {2 * x},{y}\n        defb {mag[2 * a] << 2 | mag[b]}" for x, y, a, b, _ in L]
    inc += ["endisk:"] + [f"        defw {2 * (x + DISKAT[0])},{y + DISKAT[1]}\n        defb {mag[2] << 2 | mag[z]}" for x, y, z, _ in spr]
    (out / "theend.inc").write_text("\n".join(inc) + "\n")


def picture(t):
    o = Image.new("RGB", (WIDE, 240))
    o.putdata([tuple((c >> s & 15) * 17 for s in (8, 4, 0)) for r in screen(t) for c in r])
    return o


if __name__ == "__main__":
    main()
