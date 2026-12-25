#!/usr/bin/env python3
"""Disk 2's opening, measured once from the recording (not part of the build): rects.txt.

    measure.py DISK2.MKV        cache/work/disk2/disk2.mkv: FS-UAE, 800 x 600, 24.8 frames a second (every other frame of the Amiga's)

Each frame from 6.0 s to 9.0 s that differs from the one before: its time, its tick (54 + (seconds - 8.6) x 50: "WELCOME"'s purple
is tick 54 of disk 2's tune), the rectangle's edges in the recording's pixels (left, right, top, bottom, inclusive) and its colour.
Up to the white flash the rectangle is what differs from the disk with its new label; after it, what is not black."""
import subprocess
import sys
import tempfile
import pathlib

import numpy as np
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
T0, DUR, FPS = 6.0, 3.0, 149 / 6


def main():
    with tempfile.TemporaryDirectory(dir=HERE.parents[1] / "cache" / "work") as d:
        subprocess.run(["ffmpeg", "-v", "error", "-ss", str(T0), "-i", sys.argv[1], "-t", str(DUR), "-vsync", "0", f"{d}/g%04d.png"], check=True)
        fs = sorted(pathlib.Path(d).glob("g*.png"))
        a = [np.asarray(Image.open(f).convert("RGB")).astype(int) for f in fs]
    t = lambda i: T0 + i / FPS
    tick = lambda i: 54 + (t(i) - 8.6) * 50
    first = next(i for i in range(1, len(a)) if np.abs(a[i] - a[i - 1]).sum(2).max() > 60 and tick(i) > -45)
    after = np.median(np.stack(a[first + 1:first + 5]), 0)          # the disk with its new label, before the rectangle
    rows, prev, flash = [f"# measure.py: {T0} s on; first change (the label) at {t(first):.3f} s, tick {tick(first):.1f}",
                         "# seconds tick left right top bottom colour"], None, False
    for i in range(first + 1, len(a)):
        if prev is not None and (a[i] == prev).all():
            continue
        prev = a[i]
        flash = flash or (a[i] > 240).all(2).mean() > .5
        m = (a[i].max(2) > 24) if flash else (np.abs(a[i] - after).sum(2) > 30)
        r, c = np.where(m.sum(1) > 4)[0], np.where(m.sum(0) > 4)[0]
        if not len(r):
            rows.append(f"{t(i):.3f} {tick(i):6.1f} none")
            continue
        y, x = (r[0] + r[-1]) // 2, (c[0] + c[-1]) // 2
        col = "".join("%X" % round(v / 17) for v in a[i][y - 2:y + 3, x - 2:x + 3].reshape(-1, 3).mean(0))
        rows.append(f"{t(i):.3f} {tick(i):6.1f} {c[0]} {c[-1]} {r[0]} {r[-1]} {col}")
    (HERE / "rects.txt").write_text("\n".join(rows) + "\n")
    print("\n".join(rows))


main()
