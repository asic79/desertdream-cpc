#!/usr/bin/env python3
"""[floor]: disk 2's chequered floor (poc/floor) in build/welcome.xpr on konCePCja: every frame from before the floor's first to past
its last, all of its 272 lines on screen as fgen.py's model has them (each pair of lines: its row's pixels in the pair's two pens, or
black), each frame in its tick (the tick on by one a frame: the border's work, the tune's included, ends in time), and the drums'
lists never started (d_go 0) (the floor does not copy their volumes: fpart.inc).  Skipped (still VERIFIED, with a note) without the
emulator or a build.

    tools/build_welcome.sh && tools/test_floor.py        EVERY=N (default 1): every N-th frame's picture; KEEP=FOLDER: the wrong ones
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

sys.path.insert(0, str(ROOT / "poc/floor"))
from PIL import Image  # noqa: E402
import fgen as G  # noqa: E402

F = G.F
X0 = 24                                                 # the original's x 0 on the emulator's screen (its 384 x 272, 2 x 2 each)
TOP = 9                                                 # the floor's first line (CPC 299) is so many lines above the screen's


def rgb(c):
    return tuple(((c >> s) & 15) * 17 for s in (8, 4, 0))


def picture(k):
    """the model's frame k (None: black) as 384 x 272"""
    im = Image.new("RGB", (384, 272))
    if k is None:
        return im
    px = im.load()
    for j, (p, c0, c1) in enumerate(G.pair_lines(k)):
        if p is None:
            continue
        b = G.bits(G.KEEP[G.OF[p]])
        cols = [rgb(c1 if b >> (351 - x) & 1 else c0) for x in range(352)]
        for y in (2 * j - TOP, 2 * j + 1 - TOP):
            if 0 <= y < 272:
                for x in range(352):
                    px[X0 + x, y] = cols[x]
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
    t0, t1 = F.K0 + F.KS - 2, F.TEND + 1                # ticks: from black before the floor to its last frame (then the logo)
    bad, shot, good, drums = [], pathlib.Path(tempfile.mkdtemp()) / "s.png", 0, 0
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
        if word(s["d_go"]):                         # (channel 0 is the floor's sync: a drum would be a list from the tune)
            drums += 1
        if (now - t0) % every:
            continue
        k = now - F.K0 - 1                              # (the frame the border at tick now - 1 made: shown by the step to now)
        cmd(f"screenshot {shot}")
        im = look(shot)
        if im is None:
            bad.append(f"at {now}: not in 2 x 2 pixels")
            continue
        want = picture(k if F.KS <= k <= F.TEND - F.K0 else None)
        if im.tobytes() == want.tobytes():
            good += 1
            continue
        a, b = im.load(), want.load()
        lines = sorted({y for y in range(272) for x in range(384) if a[x, y] != b[x, y]})
        bad.append(f"at {now} (frame {k}): {len(lines)} lines are wrong, the first {lines[:6]}")
        if os.environ.get("KEEP"):
            im.save(f"{os.environ['KEEP']}/floor{now}.png")
    if drums:
        bad.append(f"the drums' DMA channel on in {drums} frames")
    print(f"  {good} pictures as the model has them, ticks {t0} to {t1}")
    if shot.exists():
        shot.unlink()
    shot.parent.rmdir()
    for b in bad[:30]:
        print("  " + b)
    print("[floor] DIVERGED" if bad else "[floor] VERIFIED")


if __name__ == "__main__":
    kcdir = pathlib.Path(os.environ.get("KCDIR", str(ROOT / "tools/emu/konCePCja")))
    if not (kcdir / "koncepcja").exists() and not os.environ.get("KCBIN") or not (BUILD / "welcome.xpr").exists():
        print("[floor] VERIFIED (skipped: no emulator or no build/welcome.xpr)")
        sys.exit(0)
    r = subprocess.run([sys.executable, str(ROOT / "tools/emuharness/kcrun.py"), str(BUILD / "welcome.xpr"), __file__],
                       timeout=5400, capture_output=True, text=True)
    print(r.stdout + r.stderr, end="")
    sys.exit(0 if "[floor] VERIFIED" in r.stdout else 1)
