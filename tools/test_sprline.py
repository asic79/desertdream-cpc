#!/usr/bin/env python3
"""The wipe's opening wedges: can a sprite be moved line by line?  (tools/emutests/sprline_test.asm)

For each D, the cart writes sprite 0's X D us into each of 56 lines' 64 us, along a sawtooth (line n: X0 + 8 (n mod 16), mode
2 pixels); a screenshot in konCePCja (headless, faithful tier) and in AceDL (private display :78) gives each screen line's
sprite edge.  Per D and emulator: the screen line write n = 0 shows on (counted from the sprite's top), how many lines show their
write whole, how many cut part-way (the previous X on the left, the new on the right), how many neither.

    tools/test_sprline.py [D ...]        (default 0 4 ... 44 46)        work files in cache/work/sprline
"""
import pathlib, subprocess, sys
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import test_lineraster as LR  # noqa: E402

TOP = LR.TOP
W = TOP / "cache/work/sprline"
NL = 56


def build(d):
    raw, cpr = W / f"sp{d}.bin", W / f"sp{d}.cpr"
    subprocess.run([str(TOP / "tools/sjasmplus"), "--nologo", f"-DSWEEP={d}", f"--raw={raw}",
                    str(TOP / "tools/emutests/sprline_test.asm")], check=True, stdout=subprocess.DEVNULL)
    subprocess.run([LR.PY, str(TOP / "tools/mkcpr.py"), str(cpr), str(raw)], check=True, stdout=subprocess.DEVNULL)
    return cpr


def read(png):
    """each screen line with red: (left edge, width), in the screenshot's pixels (one a mode 2 pixel), from the top"""
    im = Image.open(png).convert("RGB")
    w, h = im.size
    px = im.load()
    red = lambda c: c[0] > 150 and c[1] < 110 and c[2] < 110          # noqa: E731
    out = []
    for y in range(0, h, 2):
        xs = [x for x in range(w) if red(px[x, y])]
        if xs:
            out.append((xs[0], xs[-1] - xs[0] + 1, len(xs)))
    return out


def judge(rows):
    """(the line write 0 shows whole or partly on, lines with write n whole, lines cut from write n - 1 to n, other lines)"""
    base = rows[0][0] + 64                                              # X0 - 64 before the loop: the sawtooth's 0 is 64 on
    lr = [(x - base, x + wd - 64 - base) for x, wd, n in rows]          # each line's left part's X, its right part's
    want = [-64] + [8 * (n & 15) for n in range(NL)]                    # want[n + 1]: write n's X
    best = None
    for o in range(len(lr) - NL):
        whole = cut = 0
        for n in range(NL):
            l, r = lr[o + n]
            if l == r == want[n + 1]:
                whole += 1
            elif l == want[n] and r == want[n + 1]:
                cut += 1
        if best is None or whole + cut > best[1] + best[2]:
            best = (o, whole, cut, NL - whole - cut)
    return best


def main():
    W.mkdir(parents=True, exist_ok=True)
    ds = [int(a) for a in sys.argv[1:]] or list(range(0, 45, 4)) + [46]
    print(" D us | konCePCja: write 0's line, whole, cut, wrong | AceDL: the same")
    for d in ds:
        cart = build(d)
        res = []
        for name, run in (("kc", LR.kc), ("ace", LR.ace)):
            png = W / f"sp{d}-{name}.png"
            if not png.exists() or png.stat().st_mtime < cart.stat().st_mtime:
                run(cart, png)
            res.append(judge(read(png)))
        f = lambda r: f"{r[0]:3d} {r[1]:4d} {r[2]:4d} {r[3]:4d}"        # noqa: E731
        print(f"{d:5d} | {f(res[0])} | {f(res[1])}", flush=True)


if __name__ == "__main__":
    main()
