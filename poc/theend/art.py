#!/usr/bin/env python3
"""The artwork of disk 1's last scene, once: theend.png, disk.png, disk.txt (wants numpy; not part of the build).

    art.py END.npy DISK.npy THE.npy     the medians of the recorded frames from 523.5 s to 525.6 s, from 528 s to 532.6 s, from 520.8 s to 522.3 s, 574 x 752 x 3
"""
import itertools
import pathlib
import sys

import numpy as np
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
rgb = lambda c: np.array([(c >> s & 15) * 17. for s in (8, 4, 0)])
INKS = [0x000, 0x469, 0x5A9, 0x599]
TRUE = [0x000, 0x57A, 0xDFF, 0x8CF, 0x469, 0xAEF, 0x7AE, 0x347, 0xFFF]      # the disk's own colours; the others in the recording are blur
W = np.array([.55, .8, .4])


def nearest(im, cols):
    p = np.array([rgb(c) for c in cols])
    return (((im[..., None, :] - p) * W) ** 2).sum(-1).argmin(-1)


def main():
    a, d, b = (np.load(f)[1::2, ::2] for f in sys.argv[1:4])
    m = nearest(a, INKS)
    blue, green = nearest(b, INKS[:2]) == 1, m >= 2
    y, x = np.where(blue | green)
    print("the end:", x.min(), x.max(), y.min(), y.max())
    m = blue + 2 * green
    im = Image.fromarray(m[y.min():y.max() + 1, 44:332].astype(np.uint8), "P")
    im.putpalette([0, 0, 0, 68, 102, 153, 85, 170, 153, 85, 153, 153] + [0] * 756)
    im.save(HERE / "theend.png")
    y, x = np.where(d.sum(2) > 80)
    x0, y0, x1, y1 = x.min(), y.min(), x.max() + 1, y.max() + 1
    print("the disk:", x0, y0, x1, y1)
    x1 = x0 + (x1 - x0 + 3 & ~3)
    s = d[y0:y1, x0:x1]
    t = nearest(s, TRUE)
    base, pens, spr, shown = fit(t)
    write(base, pens, spr, HERE / "disk.png", HERE / "disk.txt")
    P = np.array([rgb(c) for c in TRUE])
    out = P[shown].astype(np.uint8)
    Image.fromarray(np.concatenate([s.astype(np.uint8), P[t].astype(np.uint8), out], 1)).resize((out.shape[1] * 9, out.shape[0] * 3), 0).save("sheet2.png")
    print("wrong pixels left:", int((shown != t).sum()), "sprites", [v[:3] for v in spr])


def fit(t, fixed=None):
    """the disk's colours (indices of TRUE, a line each row) as each line's three pens and 16 sprites: pens per pixel, the pens, the
    sprites, the colours shown; fixed: {place in the list: (x, y, z, 16 x 16 pens)}, sprites taken as they are"""
    P = np.array([rgb(c) for c in TRUE])
    D = (((P[:, None] - P[None]) * W) ** 2).sum(2)
    base, pens = np.zeros_like(t), []
    for j, r in enumerate(t):
        n = np.bincount(r, minlength=len(TRUE))
        best = min(itertools.combinations(range(1, len(TRUE)), 3), key=lambda c: (n * D[:, (0, *c)].min(1)).sum() + sum(5000 * (q not in (pens[-1] if pens else c)) for q in c))
        best = [0, *best]
        if pens:                                        # a colour stays with its pen
            keep, new = [q if q in best else None for q in pens[-1]], [q for q in best if q not in pens[-1]]
            best = [new.pop(0) if q is None else q for q in keep]
        pens.append(best)
        base[j] = D[r][:, best].argmin(1)
    shown = np.array([[pens[j][v] for v in r] for j, r in enumerate(base)])
    spr, (hi, wi) = [], t.shape
    for i in range(16):                                 # where it helps most; each row of a sprite 1, 2 or 4 lines high, its pens or nothing
        best = (0,)
        if fixed and i in fixed:
            best = (0,) + tuple(fixed[i])
            sx, sy, z, q = fixed[i]
            spr.append((sx, sy, z, q))
            big = np.repeat(q, z, 0)[:hi - sy]
            part = shown[sy:sy + 16 * z, sx:sx + 16]
            part[big[:part.shape[0]] > 0] = big[:part.shape[0]][big[:part.shape[0]] > 0] - 1
            continue
        e = np.stack([D[t, shown]] + [D[t, c] for c in range(len(TRUE))])
        for z in (1, 2, 4):
            c = np.pad(e, ((0, 0), (0, 16 * z), (0, 16))).cumsum(1)
            c = np.concatenate([c[:, z - 1:z], c[:, z:] - c[:, :-z]], 1)            # z lines from each line on
            pen, gain = c.argmin(0), c[0] - c.min(0)
            acc = sum(np.roll(gain, -z * k, 0) for k in range(16))[:hi]
            box = np.stack([acc[:, x:x + 16].sum(1) for x in range(wi - 15)], 1)
            sy, sx = np.unravel_index(box.argmax(), box.shape)
            if box[sy, sx] > best[0]:
                best = (box[sy, sx], int(sx), int(sy), z, pen[sy:sy + 16 * z:z, sx:sx + 16].copy())
        _, sx, sy, z, q = best
        spr.append((sx, sy, z, q))
        big = np.repeat(q, z, 0)[:hi - sy]
        part = shown[sy:sy + 16 * z, sx:sx + 16]
        part[big > 0] = big[big > 0] - 1
    return base, pens, spr, shown


def write(base, pens, spr, png, txt):
    im = Image.fromarray(base.astype(np.uint8), "P")
    im.putpalette([0, 0, 0, 85, 119, 170, 221, 255, 255, 136, 204, 255] + [0] * 756)
    im.save(png)
    hexa = lambda c: "%03X" % TRUE[c]
    txt.write_text("\n".join(
        ["# made by art.py: the sprites' inks, from pen 1", " ".join("%03X" % c for c in TRUE), "# each sprite's place, how many lines a row of it is high, its pens; a sprite is under the ones after it"]
        + [f"{x} {y} {z} " + "".join("%X" % v for v in p.ravel()) for x, y, z, p in spr]
        + ["# each line's pens 1 to 3"] + [" ".join(map(hexa, p[1:])) for p in pens]) + "\n")


if __name__ == "__main__":
    main()
