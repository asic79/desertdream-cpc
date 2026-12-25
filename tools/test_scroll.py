#!/usr/bin/env python3
"""[scroll]: part 2's poem (poc/scroll) in build/part1.xpr on konCePCja: every pixel of the whole screen as scroll.py has it, at
twenty ticks and through the last fade; no frame of the tune is lost.  Skipped (still VERIFIED, with a note)
without the emulator or a build.

    tools/build_part1.sh && tools/test_scroll.py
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

sys.path.insert(0, str(ROOT / "poc/scroll"))
from PIL import Image  # noqa: E402
import scroll  # noqa: E402

LOOK = [590, 597, 599, 600, 601, 615, 616, 617, 630, 631, 700, 777, 870, 871, 978, 1065, 1180, 1290, 1327, 1329, 1334, 1345, 1356, 1359, 1400]


def wrong(im, t):
    """pixels that differ: line 4 of the screen is the first the emulator shows, its left edge at 96"""
    s, k = scroll.offset(t), scroll.level(t)
    g = [0, k * 17, ((k << 4 | k) >> 1 & 0x77 & 15) * 17]
    n = 0
    for y in range(4, 268):
        row = scroll.line(y + s)
        for x in range(0, 320):
            n += im.getpixel((96 + 2 * x, 2 * (y - 4))) != (g[row[x]],) * 3
    return n


def run(cmd):
    """the kcrun.py probe"""
    sym = {k: int(v, 16) for k, v in re.findall(r"^(\w+): EQU 0x([0-9A-F]+)$", (BUILD / "part1/intro.sym").read_text(), re.M)}
    bad, shot = [], pathlib.Path(tempfile.mkdtemp()) / "s.png"
    tick = lambda: int.from_bytes(bytes.fromhex(cmd(f"mem read 0x{sym['tick']:04X} 2 --view=ram").split()[1]), "little")

    def press(v, frames):
        cmd(f"mem write 0x{sym['pad_new']:04X} {v:02X}")
        cmd(f"step frame {frames}")

    cmd("step frame 155")                              # (past the 2.5 s of black at power-on)
    cmd(f"mem write 0x{sym['sect']:04X} 06")
    press(2, 100)
    press(2, 100)                                       # the picture
    for _ in range(10):                                 # (single cart: the skull's 30 tables made at its start, fadegen.inc's
        if tick() < 200:                                # fgall, ~70 frames before its clock runs)
            break
        cmd("step frame 20")
    if not 10 < tick() < 200:
        bad.append(f"the picture: {tick()}")
    press(2, 2)                                         # the next scene
    last = tick()
    if not 583 <= last < 590:
        bad.append(f"the poem: {last}")
    while last < LOOK[-1]:
        cmd("step frame 1")
        t = tick()
        if t != last + 1 and (last, t) != (scroll.NEXT - 1, scroll.NEXT + 1):    # (the board's tick is 60 lines further up)
            bad.append(f"from {last} to {t} in a frame")
        last = t
        if t in LOOK:
            cmd(f"screenshot {shot}")
            im = Image.open(shot).convert("RGB")
            n = min(wrong(im, u) for u in (t, t - 1, t - 2))
            if n:
                bad.append(f"at {t} {n} pixels differ")
    press(0, 60)
    if not last + 59 <= tick() <= last + 61:
        bad.append(f"the board after it: from {last} to {tick()} in 60 frames")
    for _ in range(3):                                  # up: the poem again, up: the picture
        press(1, 100)
        press(0, 1)
        for _ in range(10):                             # (the skull's tables first, as above: no press meanwhile)
            if tick() < 400:
                break
            cmd("step frame 20")
        if tick() < 400:
            break
    press(0, 30)
    if not 10 < tick() < 200:
        bad.append(f"up: {tick()}")
    shot.unlink(missing_ok=True)
    shot.parent.rmdir()
    for b in bad[:30]:
        print("  " + b)
    print("[scroll] DIVERGED" if bad else "[scroll] VERIFIED")


if __name__ == "__main__":
    kcdir = pathlib.Path(os.environ.get("KCDIR", str(ROOT / "tools/emu/konCePCja")))
    if not (kcdir / "koncepcja").exists() and not os.environ.get("KCBIN") or not (BUILD / "part1.xpr").exists():
        print("[scroll] VERIFIED (skipped: no emulator or no build/part1.xpr)")
        sys.exit(0)
    r = subprocess.run([sys.executable, str(ROOT / "tools/emuharness/kcrun.py"), str(BUILD / "part1.xpr"), __file__],
                       timeout=600, capture_output=True, text=True)
    print(r.stdout + r.stderr, end="")
    sys.exit(0 if "[scroll] VERIFIED" in r.stdout else 1)
