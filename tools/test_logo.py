#!/usr/bin/env python3
"""[logo]: disk 2's KEFRENS logo (poc/logo) in build/welcome.xpr on konCePCja: every frame from the floor's last to past the logo's
black end as lgen.py's model has them (the original's frames, logo.py, through the Plus's pens and sprites: lgen.screen), each in its
tick (the border's work, the tune and the drums' volumes included, ends in time).  The picture's place is found from the first
frame (its left edge, its first line) and must not move but by the fade-out's shift.  Skipped (still VERIFIED, with a note) without
the emulator or a build.

    tools/build_welcome.sh && tools/test_logo.py        EVERY=N (default 1): every N-th frame's picture; KEEP=FOLDER: the wrong ones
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

sys.path.insert(0, str(ROOT / "poc/logo"))
from PIL import Image  # noqa: E402
import lgen as G  # noqa: E402

XL = 40                                                 # the original's x 0 on the emulator's screen (its 384 x 272, 2 x 2 each)
XR = 16 + 352                                           # the rows' end (R1 44 from char 0 at 16)
YT = 12                                                 # its line 0 (CPC line 8: the screen's first is 308)
LINES, SPR = G.load()
IDX = G.screen(LINES, SPR, G.picture())
FR = G.frames()


def rgb(c):
    return tuple(((c >> s) & 15) * 17 for s in (8, 4, 0))


def picture(k):
    """the model's frame k (None or past the logo: black) as 384 x 272"""
    im = Image.new("RGB", (384, 272))
    if k is None or not 0 <= k < len(FR):
        return im
    pal, sh = FR[k]
    cols = [(0, 0, 0)] + [rgb(c) for c in pal]
    px = im.load()
    for y in range(G.H):
        for x in range(G.W):
            if XL + x + sh < XR:
                px[XL + x + sh, YT + y] = cols[IDX[y][x]]
    return im


def look(shot):
    """the screen as 384 x 272, or None if it is not in 2 x 2 pixels"""
    im = Image.open(shot).convert("RGB")
    if im.size != (768, 544):
        return None
    small = im.resize((384, 272), Image.NEAREST)
    if im.tobytes() != small.resize((768, 544), Image.NEAREST).tobytes():
        return None
    return small


def run(cmd):
    """the kcrun.py probe"""
    s = {k: int(v, 16) for k, v in re.findall(r"^(\w+): EQU 0x([0-9A-F]+)$", (BUILD / "welcome/welcome.sym").read_text(), re.M)}
    word = lambda a: int.from_bytes(bytes.fromhex(cmd(f"mem read 0x{a:04X} 2 --view=ram").split()[1]), "little")
    every = int(os.environ.get("EVERY", "1"))
    t0, t1 = G.LSTART, G.LSTART + len(FR) + 4           # ticks: from the floor's last frame to black after the logo
    bad, shot, good = [], pathlib.Path(tempfile.mkdtemp()) / "s.png", 0
    while ((word(s["tick"]) ^ 0x8000) - 0x8000) < t0 - 40:
        cmd("step frame 10")
    while ((word(s["tick"]) ^ 0x8000) - 0x8000) < t0 - 1:
        cmd("step frame 1")
    last = ((word(s["tick"]) ^ 0x8000) - 0x8000)
    while last < t1 and len(bad) < 30:
        cmd("step frame 1")
        now = ((word(s["tick"]) ^ 0x8000) - 0x8000)
        if now != last + 1:
            bad.append(f"from tick {last} to {now} in a frame")
        last = now
        if (now - t0) % every and now != t0 + 1:
            continue
        k = now - G.LSTART - 1                          # (the frame the border at tick now - 1 made: shown by the step to now)
        cmd(f"screenshot {shot}")
        im = look(shot)
        if im is None:
            bad.append(f"at {now}: not in 2 x 2 pixels")
            continue
        if k < 0:
            continue                                    # (the floor's: tools/test_floor.py)
        want = picture(k)
        if im.tobytes() == want.tobytes():
            good += 1
            continue
        a, b = im.load(), want.load()
        wrong = [(x, y) for y in range(272) for x in range(384) if a[x, y] != b[x, y]]
        ys = sorted({y for _, y in wrong})
        bad.append(f"at {now} (frame {k}): {len(wrong)} pixels on {len(ys)} lines wrong, the first {wrong[:4]}")
        if os.environ.get("KEEP"):
            im.save(f"{os.environ['KEEP']}/logo{now}.png")
            want.save(f"{os.environ['KEEP']}/want{now}.png")
    print(f"  {good} pictures as the model has them, ticks {t0} to {t1}")
    if shot.exists():
        shot.unlink()
    shot.parent.rmdir()
    for b in bad[:30]:
        print("  " + b)
    print("[logo] DIVERGED" if bad else "[logo] VERIFIED")


if __name__ == "__main__":
    kcdir = pathlib.Path(os.environ.get("KCDIR", str(ROOT / "tools/emu/konCePCja")))
    if not (kcdir / "koncepcja").exists() and not os.environ.get("KCBIN") or not (BUILD / "welcome.xpr").exists():
        print("[logo] VERIFIED (skipped: no emulator or no build/welcome.xpr)")
        sys.exit(0)
    r = subprocess.run([sys.executable, str(ROOT / "tools/emuharness/kcrun.py"), str(BUILD / "welcome.xpr"), __file__],
                       timeout=5400, capture_output=True, text=True)
    print(r.stdout + r.stderr, end="")
    sys.exit(0 if "[logo] VERIFIED" in r.stdout else 1)
