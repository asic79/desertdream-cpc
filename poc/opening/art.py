#!/usr/bin/env python3
"""Disk 2's opening: the disk with its new label ("LOCATED IN DF1:") and its shutter open, once: disk.png, disk.txt (numpy; not part
of the build).

    art.py DISK2.MKV        cache/work/disk2/disk2.mkv

The recording's disk is disk 1's last picture (poc/theend/disk.png, disk.txt) 2.085 x 2.09 times as big, its top left at (230, 115.5);
there it matches the recording in 90% of its points, the rest being the recording's blur.  So the new picture is disk 1's, with the
points that change in the recording between 6.1-6.6 s (before) and 6.7-7.5 s (after: the median of each) taken from the recording;
then the same pens and sprites as poc/theend/art.py's fit, keeping disk 1's sprites that lie wholly above the change (FIRST): at
the change only the others are written."""
import pathlib
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "theend"))
import art as theend  # noqa: E402

AT, SCALE = (230, 115.5), (2.085, 2.09)
FIRST = 83                                            # the first row that changes (the label's lower line, the shutter)


def shown1():
    """disk 1's last picture, as it is shown: indices of theend.TRUE"""
    base = np.asarray(Image.open(HERE.parent / "theend" / "disk.png"))
    txt = (HERE.parent / "theend" / "disk.txt").read_text().split("\n")
    k = txt.index("# each line's pens 1 to 3")
    pens = [[0] + [theend.TRUE.index(int(h, 16)) for h in r.split()] for r in txt[k + 1:k + 1 + base.shape[0]]]
    out = np.array([[pens[j][v] for v in r] for j, r in enumerate(base)])
    for r in txt[3:k]:
        x, y, z, p = r.split()
        x, y, z = int(x), int(y), int(z)
        big = np.repeat(np.array([int(c, 16) for c in p]).reshape(16, 16), z, 0)[:base.shape[0] - y]
        part = out[y:y + big.shape[0], x:x + 16]
        part[big > 0] = big[big > 0] - 1
    return out


def sample(a, h, w):
    xs = (AT[0] + (np.arange(w) + .5) * SCALE[0]).astype(int)
    ys = (AT[1] + (np.arange(h) + .5) * SCALE[1]).astype(int)
    return theend.nearest(a[ys][:, xs], theend.TRUE)


def main():
    s1 = shown1()
    with tempfile.TemporaryDirectory(dir=HERE.parents[1] / "cache" / "work") as d:
        subprocess.run(["ffmpeg", "-v", "error", "-ss", "6.0", "-i", sys.argv[1], "-t", "1.5", "-vsync", "0", f"{d}/g%04d.png"], check=True)
        a = [np.asarray(Image.open(f).convert("RGB")).astype(float) for f in sorted(pathlib.Path(d).glob("g*.png"))]
    before, after = (sample(np.median(np.stack(a[i:j]), 0), *s1.shape) for i, j in ((2, 16), (18, 37)))
    print("disk 1's picture against the recording before the change:", f"{(before == s1).mean():.1%}")
    t = s1.copy()
    t[before != after] = after[before != after]
    print("points that change:", int((before != after).sum()), "from row", int(np.where((before != after).any(1))[0][0]))
    txt = (HERE.parent / "theend" / "disk.txt").read_text().split("\n")
    k = txt.index("# each line's pens 1 to 3")
    old = [(int(x), int(y), int(z), np.array([int(c, 16) for c in p]).reshape(16, 16)) for x, y, z, p in (r.split() for r in txt[3:k])]
    keep = {i: v for i, v in enumerate(old) if v[1] + 16 * v[2] <= FIRST}      # disk 1's sprites above the change: kept as they are
    print("disk 1's sprites kept:", len(keep))
    base, pens, spr, shown = theend.fit(t, keep)
    theend.write(base, pens, spr, HERE / "disk.png", HERE / "disk.txt")
    print("wrong points left:", int((shown != t).sum()), "of", t.size, "; rows 0-82 unlike disk 1's:", int((shown[:83] != s1[:83]).sum()))


main()
