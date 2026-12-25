#!/usr/bin/env python3
"""FINDINGS K6: the ASIC's vertical soft scroll, with and without a split (tools/emutests/vscroll_test.asm).

One screenshot in konCePCja (headless, faithful tier) and one in AceDL (private display :78): each screen line's colours give
the row and raster line (RA) it shows.  Printed as runs: screen lines a-b show row r from RA x on, and where the two
emulators differ.

    TIER=fast KCBIN=... tools/test_vscroll.py [SPL,V2[,V1L,V1] ...]     (default 127,5 130,5 130,7 130,5,67,5; V1L, V1 63, 3)     work files in cache/work/vscroll
"""
import importlib.util
import os
import pathlib
import subprocess
import sys

from PIL import Image

TOP = pathlib.Path(__file__).resolve().parents[1]
W = TOP / "cache/work/vscroll"
spec = importlib.util.spec_from_file_location("lr", TOP / "tools/test_lineraster.py")
lr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lr)
lr.W = W
PENS = [((15 - i) * 17, i * 17, ((7 * i) & 15) * 17) for i in range(16)]       # R, G, B as 8 bits


def pen(c):
    return min(range(16), key=lambda i: sum((a - b) ** 2 for a, b in zip(c, PENS[i])))


def lines(png):
    """the screen lines (from the screen's first non-black line): (row, ra), from the 3rd byte's two pixels"""
    im = Image.open(png).convert("RGB")
    w, h = im.size
    px = im.load()
    ys = [y for y in range(h) if max(px[w // 2, y]) > 24]
    x0 = next(x for x in range(w) if max(px[x, ys[0]]) > 24)
    out = []
    for n, y in enumerate(ys[::2]):                         # 2 image rows a line
        lp, rp = pen(px[x0 + 8 * 4 + 2, y]), pen(px[x0 + 8 * 4 + 6, y])   # mode 0: a pixel is 4 image pixels wide
        out.append((rp + (lp & 8) * 2, lp & 7))
    return out


def kc(cart, png):
    """konCePCja on the tier TIER names (default faithful)"""
    probe = W / "kcprobe.py"
    probe.write_text(f"def run(cmd):\n    cmd('step frame 60')\n    cmd('screenshot {png}')\n")
    env = dict(os.environ, KONCPC_TIER=os.environ.get("TIER", "faithful"))
    subprocess.run([lr.PY, str(TOP / "tools/emuharness/kcrun.py"), str(cart), str(probe)], check=True, env=env,
                   stdout=subprocess.DEVNULL, timeout=300)


def runs(ls):
    out, a = [], 0
    for s in range(1, len(ls) + 1):
        if s == len(ls) or ls[s][0] != ls[a][0] or ls[s][1] != (ls[s - 1][1] + 1) % 8 or ls[s][1] == 0 and ls[s - 1][1] == 7:
            out.append(f"{a}-{s - 1}: row {ls[a][0]} RA {ls[a][1]}..{ls[s - 1][1]}")
            a = s
    return out


if __name__ == "__main__":
    W.mkdir(parents=True, exist_ok=True)
    for case in sys.argv[1:] or ["127,5", "130,5", "130,7", "130,5,67,5"]:
        spl, v2, v1l, v1 = (list(map(int, case.split(","))) + [63, 3])[:4]
        raw, cpr = W / f"vs{spl}_{v2}_{v1l}_{v1}.bin", W / f"vs{spl}_{v2}_{v1l}_{v1}.cpr"
        subprocess.run([str(TOP / "tools/sjasmplus"), "--nologo", f"-DSPL={spl}", f"-DV2={v2}", f"-DV1L={v1l}", f"-DV1={v1}",
                        f"--raw={raw}",
                        str(TOP / "tools/emutests/vscroll_test.asm")], check=True, stdout=subprocess.DEVNULL)
        subprocess.run([lr.PY, str(TOP / "tools/mkcpr.py"), str(cpr), str(raw)], check=True, stdout=subprocess.DEVNULL)
        print(f"== the scroll {v1} from line {v1l + 1} (raster line {(v1l + 1) & 7}, no split); the split after line {spl} (its "
              f"first line {spl + 1}: raster line {(spl + 1) & 7}), the scroll {v2}")
        res = {}
        for name, f in (("konCePCja", kc), ("AceDL", lr.ace)):
            png = W / f"{name}{spl}_{v2}_{v1l}_{v1}.png"
            f(cpr, png)
            res[name] = lines(png)
        k, a = res["konCePCja"], res["AceDL"]
        for name in res:
            print(f"  {name}, lines {v1l - 2} to {v1l + 14}:", " ".join(f"{r}.{ra}" for r, ra in res[name][v1l - 2:v1l + 15]))
            print(f"  {name}, lines {spl - 4} to {spl + 14}:", " ".join(f"{r}.{ra}" for r, ra in res[name][spl - 4:spl + 15]))
        diff = [s for s in range(min(len(k), len(a))) if k[s] != a[s]]
        print(f"  lines that differ: {len(diff)}" + (f", from {diff[0]} to {diff[-1]}" if diff else ""))
