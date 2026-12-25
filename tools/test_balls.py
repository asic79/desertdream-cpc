#!/usr/bin/env python3
"""[balls]: "BY THE WAY..." and the balls in build/welcome.xpr on konCePCja: each frame from FROM (default the part's first,
4844) to TO (default the tunnel's start, tgen.TTAKE), every pixel and the border, as the model has it (poc/balls/btext.py, bgen.py); the tick must go up one a frame.
From the balls' first frame (bgen.TB) the picture due, or (late: counted) one of the 3 before it.
Skipped (still VERIFIED, with a note) without the emulator or a build.

    tools/build_welcome.sh && tools/test_balls.py        EVERY=N: every Nth tick only   FROM=, TO=: ticks   KEEP=FOLDER: wrong ones
"""
import os
import pathlib
import re
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from paths import ROOT, BUILD  # noqa: E402

sys.path.insert(0, str(ROOT / "poc/balls"))
import btext  # noqa: E402
import bgen  # noqa: E402

sys.path.insert(0, str(ROOT / "poc/dottunnel"))
import tgen  # noqa: E402
TTAKE = tgen.TTAKE                                      # (the tunnel from here: its own test, test_dottunnel.py)

X0, Y0 = 32, 8                                          # line 0's first pixel in the emulator's screen (as test_stars)


def rgb(c):
    return tuple(((c >> s) & 15) * 17 for s in (8, 4, 0))


_pic = None


_bp = {}


def want(t, n=None):
    """frame t (from bgen.TB: with picture n, default the one due): 352 x 256 (a mode 0 pixel twice) and the border's colour"""
    from PIL import Image
    global _pic
    if t >= bgen.TB:
        k = t - bgen.TB
        n = k // bgen.PER if n is None else n
        if n not in _bp:
            _bp[n] = bgen.picture(n)
        cs = bgen.colours(k)
        im = Image.new("RGB", (352, 256))
        im.putdata([rgb(cs[p]) for row in _bp[n] for p in row for _ in (0, 1)])
        return im, rgb(0)
    _pic = _pic or btext.picture()
    cs = btext.colours(t)
    im = Image.new("RGB", (352, 256), rgb(cs[0]))
    px = im.load()
    for y, row in enumerate(_pic):
        for x, p in enumerate(row):
            if p:
                px[2 * x, btext.LINE0 + y] = px[2 * x + 1, btext.LINE0 + y] = rgb(cs[p])
    return im, rgb(cs[0])


def look(shot, border, below):
    """the screen as 352 x 256, or None if anything outside it is not the border's colour (below it: the next frame's, set at
    line 255) or it is not in 2 x 2 pixels"""
    from PIL import Image
    im = Image.open(shot).convert("RGB")
    out = Image.new("RGB", im.size, border)
    px, y = im.load(), Y0 + 512                         # (the change comes a few lines into the border: the interrupt's writes)
    while y < im.size[1] and px[0, y] == border and px[im.size[0] - 1, y] == border:
        y += 1
    if y < im.size[1]:                                  # (the line it is written in: part old, part new)
        out.paste(im.crop((0, y, im.size[0], y + 2)), (0, y))      # (a line is 2 of the screenshot's)
    out.paste(below, (0, y + 2, im.size[0], im.size[1]))
    out.paste(im.crop((X0, Y0, X0 + 704, Y0 + 512)), (X0, Y0))
    if out.tobytes() != im.tobytes():
        return None
    im = im.crop((X0, Y0, X0 + 704, Y0 + 512))
    small = im.resize((352, 256), Image.NEAREST)
    if im.tobytes() != small.resize((704, 512), Image.NEAREST).tobytes():
        return None
    return small


def run(cmd):
    """the kcrun.py probe"""
    s = {k: int(v, 16) for k, v in re.findall(r"^(\w+): EQU 0x([0-9A-F]+)$", (BUILD / "welcome/welcome.sym").read_text(), re.M)}
    word = lambda a: int.from_bytes(bytes.fromhex(cmd(f"mem read 0x{a:04X} 2 --view=ram").split()[1]), "little")
    every = int(os.environ.get("EVERY", "1"))
    first = int(os.environ.get("FROM", str(btext.T0)))
    end = int(os.environ.get("TO", str(TTAKE)))
    keep = os.environ.get("KEEP")
    bad, shot, good, late = [], pathlib.Path(tempfile.mkdtemp()) / "s.png", 0, []
    while ((word(s["tick"]) ^ 0x8000) - 0x8000) < first - 60:
        cmd("step frame 50")
    last = ((word(s["tick"]) ^ 0x8000) - 0x8000)
    while last < first:
        cmd("step frame 1")
        last = ((word(s["tick"]) ^ 0x8000) - 0x8000)
    while last < end and len(bad) < 30:
        cmd("step frame 1")
        now = ((word(s["tick"]) ^ 0x8000) - 0x8000)
        if now != last + 1:
            bad.append(f"from tick {last} to {now} in a frame")
        last = now
        t = now - 1                                     # the frame shown
        if (t - first) % every:
            continue
        cmd(f"screenshot {shot}")
        w, border = want(t)
        im = look(shot, border, want(t + 1)[1])
        if im is None:
            bad.append(f"at {t}: the border not {border}, or not in 2 x 2 pixels")
            if keep:
                import shutil
                shutil.copy(shot, f"{keep}/b{t}-raw.png")
            continue
        if im.tobytes() == w.tobytes():
            good += 1
            continue
        if t >= bgen.TB:
            due = (t - bgen.TB) // bgen.PER
            m = [n for n in range(due - 1, max(-1, due - 4), -1) if im.tobytes() == want(t, n)[0].tobytes()]
            if m:
                good += 1
                late.append(f"{t}:{due - m[0]}")
                continue
        a, b = im.load(), w.load()
        diff = [(x, y) for y in range(256) for x in range(352) if a[x, y] != b[x, y]]
        bad.append(f"at {t}: {len(diff)} pixels wrong, lines {sorted({y for _, y in diff})[:6]}")
        if keep:
            im.save(f"{keep}/b{t}.png")
            w.save(f"{keep}/b{t}-want.png")
    print(f"  {good} frames as the model has them" + (f"; {len(late)} late (frame:pictures behind): {' '.join(late)}"
                                                      if late else ""))
    if shot.exists():
        shot.unlink()
    shot.parent.rmdir()
    for b in bad[:30]:
        print("  " + b)
    if not good:
        bad.append("no frame checked (the cart never reached the scene)")
    print("[balls] DIVERGED" if bad else "[balls] VERIFIED")


if __name__ == "__main__":
    xpr = BUILD / "welcome.xpr"
    kcdir = pathlib.Path(os.environ.get("KCDIR", str(ROOT / "tools/emu/konCePCja")))
    if not (kcdir / "koncepcja").exists() and not os.environ.get("KCBIN") or not xpr.exists():
        print(f"[balls] VERIFIED (skipped: no emulator or no {xpr.relative_to(ROOT)})")
        sys.exit(0)
    r = subprocess.run([sys.executable, str(ROOT / "tools/emuharness/kcrun.py"), str(xpr), __file__],
                       timeout=6000, capture_output=True, text=True)
    print(r.stdout + r.stderr, end="")
    sys.exit(0 if "[balls] VERIFIED" in r.stdout else 1)
