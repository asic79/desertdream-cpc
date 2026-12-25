#!/usr/bin/env python3
"""The ship far off, tick 7605 to 8201: 19 pixels wide at most, over the sky, in hardware sprites.

    far.py OUT          OUT/far.inc, OUT/far0.bin ...: its pictures, for egypt.asm
    far.py SHEET.png    some of them, large

The recording's ship flickers, as its faces are narrower than a pixel there.  So it is drawn anew:
SHIP has its outlines, taken from the mean of the recording's last 150 pictures, each enlarged by
how far the ship was.  Its way down is not the recording's, where it is still over the horizon at the
cut: it comes down to the ground, its descent flattening out, and from DOWN on runs level.  A picture is those at a moment's place and size, smoothed, half pixels
across; there is a new one whenever the ship has moved a quarter of a line or of a pixel."""
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "cart"))
import pmap  # noqa: E402  (the cart's pages)

sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
T0, T1 = 7605, 8201
DOWN = 8082                                             # on the ground, with the tune's last chord
# in pixels at tick 8199, from the middle of the lowest line: colour, corners
SHIP = None  # ASSET REMOVED: the far ship's outline (Kefrens' Desert Dream; see MISSING.md)
LEFT, RIGHT, TOP, LOW = -10, 10.1, -8, 1
FINE = 8                                                # samples a half pixel, and 2 x that a line
FARPAGE = 7
FBUFLEN = 512                                           # egypt.asm's FBUF: a picture's lines unpacked


def place(t):
    """the middle of its lowest line in the window, x and line, its size: it comes at an even speed"""
    n = 1 / (8510 - max(T0, min(T1, t)))
    ground = lambda n: 84 + 6220 * n                    # (the eye is 101 m over it: 20 lines under the horizon at the end)
    a, b = 1 / (8510 - T0), DOWN - T0
    u = max(0, min(1, (t - T0) / b))
    over, fall = ground(a) - (27229 * a - 13.7), (6220 - 27229) * a * a * b     # at the start: as in the recording
    over = over * (2 * u ** 3 - 3 * u * u + 1) + fall * (u ** 3 - 2 * u * u + u)
    return 198.7 - 8602 * n, ground(n) - over, 311 * n


def moments():
    """the ticks that have a new picture"""
    out, was = [], None
    for t in range(T0, T1):
        x, y, _ = place(t)
        now = round(4 * x), round(4 * y)
        if now != was:
            out.append(t)
        was = now
    return out


def drawn(t):
    """the first half pixel and line it may touch, {(half pixel, line): (r, g, b) or None}; 0 to 15"""
    import flight
    import egypt
    from PIL import Image, ImageDraw
    x, y, s = place(t)
    x0, y0 = int(2 * (x + LEFT * s)), int(y + TOP * s)
    w, h = int(2 * (x + RIGHT * s)) + 1 - x0, int(y + .5 + LOW * s) + 1 - y0
    im = Image.new("P", (w * FINE, h * 2 * FINE), 0)
    d = ImageDraw.Draw(im)
    for k, (_, p) in enumerate(SHIP):
        d.polygon([((2 * (x + a * s) - x0) * FINE, (y + .5 + b * s - y0) * 2 * FINE) for a, b in p], fill=k + 1)
    px, back = im.load(), [0] * 160
    for a, c in egypt.bands(flight.horizon(t), flight.spread(t)):
        back[a:] = [c] * max(0, 160 - a)
    out, rgb = {}, lambda c: [c >> i & 15 for i in (8, 4, 0)]
    for v in range(h):
        for u in range(w):
            on = [px[u * FINE + i, v * 2 * FINE + j] for i in range(FINE) for j in range(2 * FINE)]
            if sum(map(bool, on)) >= .15 * len(on):
                c = [rgb(SHIP[k - 1][0] if k else back[y0 + v]) for k in on]
                out[x0 + u, y0 + v] = tuple(sum(q) / len(on) for q in zip(*c))
    return x0, y0, w, h, out


_made = None


def pictures():
    """its 15 colours; [(tick, half pixel, line, sprites, lines, {(half pixel, line): colour 1 to 15})]"""
    global _made
    if _made:
        return _made
    got = [(t, *drawn(t)) for t in moments()]
    many = {}
    for *_, px in got:
        for c in px.values():
            q = tuple(round(v) for v in c)
            many[q] = many.get(q, 0) + 1
    far = lambda a, b: 3 * (a[0] - b[0]) ** 2 + 6 * (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2
    inks = [max(many, key=many.get)]                    # 15 of them, spread, then moved to the middle of theirs
    while len(inks) < 15:
        inks.append(max(many, key=lambda c: many[c] ** .5 * min(far(c, i) for i in inks)))
    for _ in range(20):
        own = [[] for _ in inks]
        for c in many:
            own[min(range(15), key=lambda i: far(c, inks[i]))].append(c)
        inks = [tuple(round(sum(c[k] * many[c] for c in o) / sum(many[c] for c in o)) for k in range(3)) if o else i for o, i in zip(own, inks)]
    out, n, h = [], 1, 1
    for t, x0, y0, w, lines, px in got:                 # (never fewer sprites or lines than before: nothing to wipe)
        n, h = max(n, (w + 15) // 16), max(h, lines)
        out.append((t, x0, y0, n, h, {q: 1 + min(range(15), key=lambda i: far(c, inks[i])) for q, c in px.items()}))
    assert n <= 3 and h <= 16
    _made = [r << 8 | g << 4 | b for r, g, b in inks], out
    return _made


def data(out):
    """a page: pictures, each: how many bytes follow or 0 at the page's end, 255 at the very end; its tick
    word, x word, line of the screen, sprites, lines; the sprites' lines, 8 bytes each, the left pixel low, packed (zxpack)"""
    sys.path.insert(0, str(HERE.parent.parent / "tools"))
    import zxpack
    inks, pics = pictures()
    pages = [bytearray()]
    for t, x, y, n, h, px in pics:
        v = bytearray()
        for s in range(n):
            for b in range(y, y + h):
                v += bytes(px.get((x + 16 * s + a, b), 0) | px.get((x + 16 * s + a + 1, b), 0) << 4 for a in range(0, 16, 2))
        assert len(v) <= FBUFLEN
        v = zxpack.encode(bytes(v))                     # (single cart: packed, egypt.asm's farmake unpacks it into FBUF)
        v = (len(v) + 7).to_bytes(2, "little") + t.to_bytes(2, "little") + x.to_bytes(2, "little") + bytes([y + 16, n, h]) + v
        if len(pages[-1]) + len(v) > 0x3FFE:
            pages[-1] += b"\0\0"
            pages.append(bytearray())
        pages[-1] += v
    pages[-1] += b"\xff\xff"
    for k, p in enumerate(pages):
        (out / f"far{k}.bin").write_bytes(p.ljust(0x4000, b"\0"))
    (out / "far.inc").write_text("\n".join(["; generated by poc/egypt/far.py", f"FARSHIP equ {T0}", f"FARTIME equ {T1 - T0}", f"FARPAGE equ {pmap.pg(1, 1, FARPAGE)}", "farinks:",
        "        defw " + ",".join(str((c >> 8) << 4 | c & 15 | (c >> 4 & 15) << 8) for c in inks)]) + "\n")
    print(f"  the far ship: {len(pics)} pictures, {len(pages)} pages, {sum(map(len, pages))} bytes")


def sheet(name):
    from PIL import Image
    inks, pics = pictures()
    im = Image.new("RGB", (8 * 56, 5 * 20), (51, 153, 255))
    for k in range(40):
        _, x, y, _, _, px = pics[k * (len(pics) - 1) // 39]
        for (a, b), c in px.items():
            im.putpixel((56 * (k % 8) + a - x + 4, 20 * (k // 8) + b - y + 4), tuple((inks[c - 1] >> i & 15) * 17 for i in (8, 4, 0)))
    im.resize((im.width * 3, im.height * 6), 0).save(name)


if __name__ == "__main__":
    sheet(sys.argv[1]) if sys.argv[1].endswith(".png") else data(pathlib.Path(sys.argv[1]))
