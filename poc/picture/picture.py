#!/usr/bin/env python3
"""Part 2's first scene, the still picture (a skull in the desert), over the whole screen.

    picture.py --art SOURCE.png     the artwork, once: skull.png, skull.txt (wants numpy)
    picture.py SHEET.png TICK...    what the model shows at those ticks of part 2's tune
    picture.py OUT PAGE,PAGE...     OUT/picture.inc, OUT/piclines.inc, OUT/pic0.bin ... for those cart pages, for picture.asm
296 x 272 mode 1 pixels of the recording.  Here: mode 0, sixteen pens of which three are changed before every
line, so every place has colours of its own; and over the eyes, the teeth and the lizard 16 hardware sprites
in mode 1's pixels.  SOURCE.png: 296 x 272, the median of some recorded frames (README.md)."""
import pathlib
import sys

sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "tools"))
sys.path.insert(0, str(HERE.parent / "cart"))
import pmap  # noqa: E402
WIDE, HIGH, SWAPS = 148, 272, 3                         # mode 0 pixels, lines, pens changed a line
DARK = 0x210                                            # pen 0 and the border: never changed
# part 2's tune, ticks: out of grey (but the darkest at once), a step each 2; to black, a step each 3
IN, STEPIN, OUT, STEPOUT = 6, 2, 540, 3
FACE = (60, 8, 176, 196)                                # the sprites' place, in mode 1 pixels
EYES = [(85, 136), (134, 147)]                          # two of them


def art(source):
    import numpy as np
    from PIL import Image
    src = np.array(Image.open(source).convert("RGB")).astype(float)
    w = np.array([.55, .8, .4])
    snap = lambda c: np.round(np.clip(c, 0, 255) / 17) * 17
    dist = lambda a, b: (((a[:, None] - b[None]) * w) ** 2).sum(2)
    half = src.reshape(HIGH, WIDE, 2, 3).mean(2)
    dark = np.array([DARK >> 8, DARK >> 4 & 15, DARK & 15]) * 17.

    def means(p, k, fixed=None, seed=0):
        r = np.random.default_rng(seed)
        c = p[r.choice(len(p), k, replace=False)].copy()
        for _ in range(30):
            if fixed is not None:
                c[0] = fixed
            a = dist(p, c).argmin(1)
            for i in range(k):
                if (a == i).any():
                    c[i] = p[a == i].mean(0)
        if fixed is not None:
            c[0] = fixed
        return snap(c)
    pal = means(half[:40].reshape(-1, 3), 16, dark)
    first, pals, swaps = pal.copy(), [], []
    for y in range(HIGH):
        now = []
        if y > 2:                                       # (the first three lines: the loop is not in step yet)
            win = half[max(0, y - 1):y + 7].reshape(-1, 3)
            r = np.random.default_rng(y)
            for _ in range(SWAPS):
                d = dist(win, pal)
                near, a = np.sort(d, 1), d.argmin(1)
                loss = np.array([(near[a == i, 1] - near[a == i, 0]).sum() if i and i not in [p for p, _ in now] else 1e18 for i in range(16)])
                drop = int(loss.argmin())
                cand = snap(win[r.choice(len(win), 96, replace=False)])
                gain = np.maximum(0, np.where(a == drop, near[:, 1], near[:, 0])[:, None] - dist(win, cand)).sum(0)
                g = int(gain.argmax())
                if gain[g] > loss[drop] * 1.02:
                    pal = pal.copy()
                    pal[drop] = cand[g]
                now.append((drop, pal[drop]))
        pals.append(pal)
        swaps.append(now)
    e, out = np.zeros((HIGH + 1, WIDE + 2, 3)), np.zeros((HIGH, WIDE), np.uint8)
    for y in range(HIGH):
        for x in range(WIDE):
            v = half[y, x] + e[y, x + 1] * .7
            i = int((((pals[y] - v) * w) ** 2).sum(1).argmin())
            out[y, x] = i
            q = np.clip(v - pals[y][i], -50, 50)
            e[y, x + 2] += q * 7 / 16
            e[y + 1, x] += q * 3 / 16
            e[y + 1, x + 1] += q * 5 / 16
            e[y + 1, x + 2] += q / 16
    shown = np.repeat(np.array([pals[y][out[y]] for y in range(HIGH)]), 2, 1)
    # the sprites: where the picture's error is largest, none over another; then their colours, and once more with those
    wrong, spr = ((shown - src) ** 2 * w ** 2).sum(2), None
    x0, y0, x1, y1 = FACE
    for _ in range(4):
        gain = wrong if spr is None else np.maximum(0, wrong - dist(src.reshape(-1, 3), spr).min(1).reshape(HIGH, -1))
        s = np.pad(gain.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
        box = s[16:, 16:] - s[:-16, 16:] - s[16:, :-16] + s[:-16, :-16]
        cells, free = [], np.full(box.shape, -1.)
        free[y0:y1 - 15, x0:x1 - 15] = box[y0:y1 - 15, x0:x1 - 15]
        for n in range(16):
            x, y = EYES[n] if n < 2 else np.unravel_index(free.argmax(), free.shape)[::-1]
            cells.append((int(x), int(y)))
            free[max(0, y - 15):y + 16, max(0, x - 15):x + 16] = -1
        p = np.concatenate([src[y:y + 16, x:x + 16].reshape(-1, 3) for x, y in cells + EYES * 3])      # (the eyes' colours count more)
        spr = min((means(p, 15, None, k) for k in range(6)), key=lambda c: dist(p, c).min(1).sum())
    im = Image.fromarray(out, "P")
    im.putpalette([int(v) for c in first for v in c] + [0] * 720)
    im.save(HERE / "skull.png")
    hexa = lambda c: "%X%X%X" % tuple(int(v) // 17 for v in c)
    t = ["# made by picture.py --art: the sixteen pens at the first line", " ".join(map(hexa, first)), "# the sprites' fifteen", " ".join(map(hexa, spr)),
         "# each sprite's place and its lines of pens"]
    for x, y in sorted(cells, key=lambda c: c[::-1]):
        a = dist(src[y:y + 16, x:x + 16].reshape(-1, 3), spr).argmin(1) + 1
        t.append(f"{x} {y} " + "".join("%X" % v for v in a))
        shown[y:y + 16, x:x + 16] = spr[a - 1].reshape(16, 16, 3)
    t += ["# from line 3 on: pen and colour of each change"] + [" ".join("%X%s" % (p, hexa(c)) for p, c in r) for r in swaps[3:]]
    (HERE / "skull.txt").write_text("\n".join(t) + "\n")
    print("error, root mean square:", float(((shown - src) ** 2).mean() ** .5))


def load():
    """the lines' pens, the first line's colours, the sprites' colours, [(x, y, 256 pens)], a line's [(pen, colour)] from line 3 on"""
    from PIL import Image
    im = Image.open(HERE / "skull.png")
    assert im.size == (WIDE, HIGH)
    px, t = list(im.tobytes()), [v for v in (HERE / "skull.txt").read_text().split("\n") if v and v[0] != "#"]
    col = lambda s: [int(v, 16) for v in s.split()]
    cells = [(int(a), int(b), [int(v, 16) for v in c]) for a, b, c in (v.split() for v in t[2:18])]
    swaps = [[(int(v[0], 16), int(v[1:], 16)) for v in r.split()] for r in t[18:]]
    assert len(cells) == 16 and len(swaps) == HIGH - 3 and {len(r) for r in swaps} == {SWAPS}
    return [px[y * WIDE:(y + 1) * WIDE] for y in range(HIGH)], col(t[0]), col(t[1]), cells, swaps


def level(t):
    """14 to 0: no colour but the darkest is darker; -1 to -14: so much darker; None: black"""
    if t < IN or t >= OUT + 14 * STEPOUT:
        return None
    return max(0, 14 - (t - IN) // STEPIN) if t < OUT else -1 - (t - OUT) // STEPOUT


LEVELS = [None, *range(14, -15, -1)]


def faded(c, k):
    if k is None:
        return 0
    v = [c >> s & 15 for s in (8, 4, 0)]
    if k < 0:
        v = [max(0, u + k) for u in v]
    elif max(v) > 2:
        v = [max(u, k) for u in v]
    return v[0] << 8 | v[1] << 4 | v[2]


def screen(t):
    """[line][mode 1 pixel]: colours"""
    px, first, spr, cells, swaps = load()
    k, pal, out = level(t), list(first), []
    for y, r in enumerate(px):
        if y > 2:
            for p, c in swaps[y - 3]:
                pal[p] = c
        out.append([faded(pal[p], k) for p in r for _ in (0, 1)])
    for x, y, pens in cells:
        for i, p in enumerate(pens):
            out[y + (i >> 4)][x + (i & 15)] = faded(spr[p - 1], k)
    return out


def memory():
    """the screen's two 16K, at 0 and at 0x4000"""
    m = bytearray(0x8000)
    for y, r in enumerate(load()[0]):
        for b in range(WIDE // 2):
            v = 0
            for k, p in enumerate(r[2 * b:2 * b + 2]):
                v |= (p & 1) << 7 - k | (p >> 1 & 1) << 3 - k | (p >> 2 & 1) << 5 - k | (p >> 3 & 1) << 1 - k
            c = y // 8 * (WIDE // 4) + b // 2
            m[c // 1024 * 0x4000 + c % 1024 * 2 + (b & 1) + (y & 7) * 0x800] = v
    return bytes(m[:0x4000]), bytes(m[0x4000:])


TEXT = [(2, 3, "PART 2'S TUNE"), (6, 1, "THE AY, IN THE MODULE'S ORDER AND TIME"), (8, 1, "WITH HUMANOID AND REVOLUTION"),
        (16, 3, "LEFT, RIGHT   BACK, ON IN THE TUNE"), (18, 3, "UP            PART 1'S END"), (20, 3, "DOWN          THE END")]


def choice():
    """the screen to listen to the tune on, until the next scenes are there: (row, pen, text), mode 1"""
    from PIL import Image, ImageDraw, ImageFont
    m = bytearray(0x4000)
    for row, pen, text in TEXT:
        im = Image.new("1", (300, 12))
        ImageDraw.Draw(im).text((0, 0), text, fill=1, font=ImageFont.load_default_imagefont())
        for y in range(11):
            for x in range(300):
                if im.getpixel((x, y)):
                    a, l = x + 40, row * 8 + y
                    m[(l >> 3) * 80 + (l & 7) * 0x800 + a // 4] |= ((pen & 1) << 7 | (pen >> 1) << 3) >> (a & 3)
    return bytes(m)


def data(out, pages):
    from zxpack import encode
    sys.path.insert(0, str(HERE.parent / "music"))
    from gen import LAST, SECTIONS2
    px, first, spr, cells, swaps = load()
    word = lambda c: bytes((c >> 8 << 4 | c & 15, c >> 4 & 15))
    # a level's colours: the pens at the top, border, sprites; then each line's
    tables = [b"".join(word(faded(c, k)) for c in first + [DARK] + spr + [c for r in swaps for _, c in r]) for k in LEVELS]
    # single cart: the tables made in the RAM (fadegen.inc, from part 1's black or the scene's start), from the full colours'
    # one in the cart: each a 64 bytes' head in the RAM at PICHDR, the rest (POP) in slot n: 10 in the RAM at 0xC000, 10 in bank 6
    # (C2: at 0x8000), 10 in bank 7 (C2: at 0xC000); written at 0xC000 or by way of 0x4000 (C6, C7)
    size, head = len(tables[0]), 2 * len(first + [DARK] + spr)
    assert head == 64 and len(tables) == 30 and 10 * (size - head) <= 0x4000, (head, len(tables), size)
    plen = size - head
    last, sizes, at = 3, [], []
    for f in out.glob("pic[0-2].bin"):
        f.unlink()
    parts = [*memory(), bytes(p[i] | p[i + 1] << 4 for _, _, p in cells for i in range(0, 256, 2)), choice()]
    files = [b"", tables[LEVELS.index(0)]]                 # the first half a page; the full colours' table, then the others
    for k, p in enumerate(parts):
        z, n = bytes(encode(p)), k > 0
        sizes.append(len(z))
        at.append((pages[last + 1 - n], 0xC000 + len(files[n])))
        files[n] += z
    assert max(map(len, files)) <= 0x4000, sizes
    (out / f"pic{last}.bin").write_bytes(files[1])
    (out / f"pic{last + 1}.bin").write_bytes(files[0])
    hdr = lambda n: 0x9000 + 64 * n
    pop = lambda n: (0xC0, 0xC000 + n * plen) if n < 10 else (0xC2, 0x8000 + (n - 10) * plen) if n < 20 else (0xC2, 0xC000 + (n - 20) * plen)
    wr = lambda n: (0xC0, 0xC000 + n * plen) if n < 10 else (0xC6, 0x4000 + (n - 10) * plen) if n < 20 else (0xC7, 0x4000 + (n - 20) * plen)
    mode = lambda k: (0, 0) if k is None else (1, k) if k > 0 else (3, 0) if k == 0 else (2, -k)
    g = ["; generated by poc/picture/picture.py: part 2's skull tables, made in the RAM (fadegen.inc)", f"PICBPG  equ {0x80 + pages[last]}",
         "PICBAT  equ 0xC000", f"PICN    equ {len(tables)}", f"PICWORDS equ {size // 2}", "picgen:                                 ; each: mode (0 black, 1 none darker than k, 2 k darker, 3 as it is), k, "
         "its RAM's configuration and address to write, its head's address"]
    g += [f"        defb {mode(k)[0]},{mode(k)[1]},{wr(n)[0]}\n        defw {wr(n)[1]},{hdr(n)}" for n, k in enumerate(LEVELS)]
    (out / "picgen.inc").write_text("\n".join(g) + "\n")
    t = ["; generated by poc/picture/picture.py", f"PICIN   equ {IN}", f"PICOUT  equ {OUT}", f"PICSTEP equ {STEPIN}", f"PICSTEP2 equ {STEPOUT}",
         f"PICEND  equ {OUT + 14 * STEPOUT}", f"TUNEEND equ {LAST}", "sect2at: defw " + ",".join(map(str, SECTIONS2)), *(f"SKULL{k}  equ {a}\nSKULLPG{k} equ {0x80 + p}" for k, (p, a) in enumerate(at)),
         "pictabs:                                ; each level's colours: the RAM's configuration, the POP part's address, the head's: black, from grey to all, to dark"]
    t += [f"        defb {pop(n)[0]}\n        defw {pop(n)[1]},{hdr(n)}" for n in range(len(tables))]
    t += ["picspr:                                 ; the sprites' places", *(f"        defw {2 * x},{y}" for x, y, _ in cells)]
    (out / "picture.inc").write_text("\n".join(t) + "\n")
    t = ["; generated by poc/picture/picture.py", "        macro PICLINES                  ; from line 3 on, 64 us each: three pens, then a wait"]
    for r in swaps:
        t += ["        LINE " + ",".join(str(2 * p) for p, _ in r)]
    t += ["        endm"]
    (out / "piclines.inc").write_text("\n".join(t) + "\n")
    print(f"  the picture: {sizes} bytes packed, {len(tables)} tables of {size} bytes made in the RAM; 2 pages")


if __name__ == "__main__":
    if sys.argv[1] == "--art":
        art(sys.argv[2])
    elif sys.argv[1].endswith(".png"):
        from PIL import Image
        im = Image.new("RGB", (2 * WIDE * len(sys.argv[2:]), HIGH))
        for n, t in enumerate(sys.argv[2:]):
            for y, r in enumerate(screen(int(t))):
                for x, c in enumerate(r):
                    im.putpixel((2 * WIDE * n + x, y), tuple((c >> s & 15) * 17 for s in (8, 4, 0)))
        im.save(sys.argv[1])
    else:
        data(pathlib.Path(sys.argv[1]), [pmap.pg(1, 2, int(v)) for v in sys.argv[2].split(",")])   # (the cart's pages)
