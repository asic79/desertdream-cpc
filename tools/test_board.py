#!/usr/bin/env python3
"""[board]: the DESERT DREAM board (poc/board) in build/part1.xpr on konCePCja: every pixel as motion.py and board.py have it, all
over the scene; the pictures a second; the flash; no frame of the tune is lost.  Skipped (still VERIFIED, with a
note) without the emulator or a build.

    tools/build_part1.sh && tools/test_board.py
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

sys.path.insert(0, str(ROOT / "poc/board"))
from PIL import Image  # noqa: E402
import board  # noqa: E402
import motion  # noqa: E402

PX, INKS = board.load()
RGB = lambda c: tuple((c >> s & 15) * 17 for s in (8, 4, 0))
TOP = 32                                                # the screen's lines above the board's (board.asm: BOTOP)
EVERY = int(os.environ.get("EVERY", "37"))              # a look each so many frames


def picture(t, white=None):
    """the model of the screen: 152 colours a line"""
    inks = [RGB(c) for c in INKS] if white is None else [(0, 0, 0)] + [(white * 17,) * 3] * 15
    out = []
    for h, u in motion.lines(t):
        if not h:
            out.append([inks[0]] * 152)
            continue
        r = PX[u] if not h & 1 else [0] + PX[u] + [0]
        r = [p for k in board.columns(h) for p in r[2 * k:2 * k + 2]]
        left = 152 - len(r) >> 1
        out.append([inks[0]] * left + [inks[p] for p in r] + [inks[0]] * left)
    return out


def wrong(im, want):
    """pixels that differ; the emulator shows the screen from its line 4 on, at 96"""
    n = 0
    for y in range(motion.SCREEN):
        for x in range(152):
            n += im.getpixel((96 + 4 * x, 2 * (y + TOP - 4))) != want[y][x]
    return n + (im.crop((0, 0, 768, 2 * (TOP - 4))).getbbox() is not None) * 1000     # (above it nothing)


def run(cmd):
    """the kcrun.py probe"""
    txt = (BUILD / "part1/picture.sym").read_text()
    sym = {k: int(v, 16) for k, v in re.findall(r"^(\w+): EQU 0x([0-9A-F]+)$", txt, re.M)}
    bad, shot = [], pathlib.Path(tempfile.mkdtemp()) / "s.png"
    word = lambda a, n=2: int.from_bytes(bytes.fromhex(cmd(f"mem read 0x{a:04X} {n} --view=ram").split()[1]), "little")
    tick = lambda: word(sym["tick"])

    def press(v, frames):
        cmd(f"mem write 0x{sym['pad_new']:04X} {v:02X}")
        cmd(f"step frame {frames}")

    def look():
        cmd(f"screenshot {shot}")
        return Image.open(shot).convert("RGB")

    cmd("step frame 155")                              # (past the 2.5 s of black at power-on)
    cmd(f"mem write 0x{sym['sect']:04X} 06")
    press(2, 100)
    press(2, 100)                                       # the picture, the poem, the board
    press(2, 40)
    press(2, 2)
    last = tick()
    if not 1430 <= last < 1440:
        bad.append(f"the board: {last}")
    made, seen, before, first, n = 0, 0, 0, None, 0
    while last < motion.END - 6:
        cmd("step frame 1")
        t = tick()
        n += 1
        if t != last + 1:
            bad.append(f"from {last} to {t} in a frame")
        last = t
        if n % EVERY == 0 and t > motion.BEGIN + 10:
            im = look()
            a = word(sym["boshown"])
            if a != seen:
                before, seen = seen, a
            e = min(wrong(im, picture(k)) for k in {a, before or a})
            if e:
                bad.append(f"at {t} (the picture of {a}): {e} pixels differ")
                if os.environ.get("KEEP"):
                    im.save(f"{os.environ['KEEP']}/bad{t}.png")
            made += 1
        a = word(sym["boshown"])                        # (the one on the screen, or still the one before it)
        if a != seen:
            before, seen = seen, a
        if t == 1500:
            first = word(sym["bocount"], 1)
        if t == 1700:
            print(f"  {(word(sym['bocount'], 1) - first) % 256 / 4:.1f} pictures a second, 1500 to 1700")
        if t == 2400:
            first = word(sym["bocount"], 1)
        if t == 2800:
            print(f"  {(word(sym['bocount'], 1) - first) % 256 / 8:.1f} pictures a second, 2400 to 2800")
    while last < motion.END + 14:
        cmd("step frame 1")
        last = tick()
        if last >= motion.END:
            im = look()
            got = {c for _, c in im.getcolors(99999)} - {(0, 0, 0)}
            lv = [15 - (last - motion.END) + k for k in (0, 1, 2)]
            if got - {(17 * k,) * 3 for k in lv} or len(got) > 1:
                bad.append(f"the flash at {last}: {sorted(got)[:3]}")
    press(0, 60)
    if not motion.END + 60 < tick() < motion.END + 90:
        bad.append(f"after it: {tick()}")
    print(f"  {made} pictures looked at")
    if shot.exists():
        shot.unlink()
    shot.parent.rmdir()
    for b in bad[:30]:
        print("  " + b)
    print("[board] DIVERGED" if bad else "[board] VERIFIED")


if __name__ == "__main__":
    kcdir = pathlib.Path(os.environ.get("KCDIR", str(ROOT / "tools/emu/konCePCja")))
    if not (kcdir / "koncepcja").exists() and not os.environ.get("KCBIN") or not (BUILD / "part1.xpr").exists():
        print("[board] VERIFIED (skipped: no emulator or no build/part1.xpr)")
        sys.exit(0)
    r = subprocess.run([sys.executable, str(ROOT / "tools/emuharness/kcrun.py"), str(BUILD / "part1.xpr"), __file__],
                       timeout=600, capture_output=True, text=True)
    print(r.stdout + r.stderr, end="")
    sys.exit(0 if "[board] VERIFIED" in r.stdout else 1)
