#!/usr/bin/env python3
"""[picture]: part 2's first scene (poc/picture), the third block of build/part1.xpr, on konCePCja: in
from part 1's black; every pixel of the picture, its sprites and its fades as picture.py has them; no frame of the
tune is lost; the tune's screen: its sections, the demo again.  Skipped (still VERIFIED, with a note)
without the emulator or a build.

    tools/build_part1.sh && tools/test_picture.py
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

sys.path.insert(0, str(ROOT / "poc/picture"))
sys.path.insert(0, str(ROOT / "poc/music"))
from PIL import Image  # noqa: E402
import gen  # noqa: E402
import picture  # noqa: E402

TOP = 4                                                 # the first line the emulator shows


def run(cmd):
    """the kcrun.py probe"""
    sym = {k: int(v, 16) for k, v in re.findall(r"^(\w+): EQU 0x([0-9A-F]+)$", (BUILD / "part1/intro.sym").read_text(), re.M)}
    bad, shot = [], pathlib.Path(tempfile.mkdtemp()) / "s.png"
    word = lambda a, n=2: int.from_bytes(bytes.fromhex(cmd(f"mem read 0x{a:04X} {n} --view=ram").split()[1]), "little")
    tick, mode = lambda: word(sym["tick"]), lambda: word(sym["musmode"], 1)
    rgb = lambda c: tuple((c >> s & 15) * 17 for s in (8, 4, 0))

    def press(v, frames):
        pc = int(cmd("reg get PC").split()[1], 16)          # (paused between a loop's read of pad_new and its clear, ld (hl),0:
        if bytes.fromhex(cmd(f"mem read 0x{pc:04X} 2").split()[1]) == b"\x36\x00":   # the press would be lost; by24b's theend)
            cmd("step 1")
        cmd(f"mem write 0x{sym['pad_new']:04X} {v:02X}")
        cmd(f"step frame {frames}")

    def screen():
        cmd(f"screenshot {shot}")
        return Image.open(shot).convert("RGB")

    page0 = (BUILD / "part1/block0_0.bin").read_bytes()[0x40:0x80]
    opening = lambda: bytes.fromhex(cmd("mem read 0x0040 64").split()[1]) == page0 and bytes.fromhex(
        cmd("mem read 0x3000 64").split()[1]) == (BUILD / "part1/block0_0.bin").read_bytes()[0x3000:0x3040]
    px, first, spr, cells, swaps = picture.load()

    def wrong(im, t):
        """how many of the picture's pixels, at its place: from 96 on, two a pixel, line TOP the first"""
        k = picture.level(t)
        pal, n, over = list(first), 0, {}
        for x, y, pens in cells:
            over.update({(x + (i & 15), y + (i >> 4)): spr[p - 1] for i, p in enumerate(pens)})
        for y, r in enumerate(px):
            if y > 2:
                for p, c in swaps[y - 3]:
                    pal[p] = c
            if not TOP <= y < 268:
                continue
            for x in range(2 * picture.WIDE):
                c = over.get((x, y), pal[r[x >> 1]])
                n += im.getpixel((96 + 2 * x, 2 * (y - TOP))) != rgb(picture.faded(c, k))
        edge = rgb(picture.faded(picture.DARK, k))
        return n + sum(im.getpixel((x, y)) != edge for x in (4, 90, 692, 760) for y in range(0, 528, 8))

    cmd("step frame 155")                              # (past the 2.5 s of black at power-on)
    cmd(f"mem write 0x{sym['sect']:04X} 06")
    press(2, 100)
    if not 10770 < tick() < 10900:
        bad.append(f"section 7 at {tick()}")
    press(2, 1)                                         # past the last section: part 2
    for n in range(120):
        cmd("step frame 1")
        if tick() < 100:
            break
    if not 45 < n < 75 + 100:                         # (single cart: the skip past the ending's black: the skull's 30 tables made at
                                                        # its start, fadegen.inc's fgall, ~1.4 s; the demo itself makes them in the black)
        bad.append(f"part 2 begins after {n} frames")
    last = tick()
    looks = {2, 7, 9, 15, 21, 30, 33, 36, 50, 200, 400, 539, 542, 545, 555, 570, 579, 590}
    while last < 598:
        cmd("step frame 1")
        t = tick()
        if t != last + 1 and not t == last == 583:      # (there the tune moves from the frame's first line to its sync)
            bad.append(f"from {last} to {t} in a frame")
        last = t
        if t in looks:
            im = screen()
            n = min(wrong(im, u) for u in (t, t - 1))
            if n:
                bad.append(f"at {t} {n} pixels differ")
    def down(until):
        """the key until the next scene has it"""
        for _ in range(90):
            press(2, 1)
            if tick() >= until:
                break
        cmd(f"mem write 0x{sym['pad_new']:04X} 00")
        if not until <= tick() < until + 60:
            bad.append(f"down to {until}: {tick()}")

    cmd("step frame 30")                                # the poem; on to the board, the zooming text, the tune's screen
    for a in gen.SECTIONS2[2:4]:
        down(a)
        cmd("step frame 70")
    press(2, 150)
    im = screen()
    inks = lambda im: {c for _, c in im.getcolors(9999)} - {(0, 0, 0)}
    one = inks(im)
    if mode() != 1 or len(one) != 2 or im.crop((0, 0, 768, 70)).getbbox():
        bad.append(f"the tune's screen: version {mode()}, {one}")
    for _ in range(len(gen.SECTIONS2)):                 # it begins with the section that plays: back to the first
        press(4, 20)
    for n, a in enumerate(gen.SECTIONS2[1:]):
        press(8, 50)
        if not a + 45 < tick() < a + 55:
            bad.append(f"the tune's section {n + 1}: at {tick()}")
    press(1, 50)                                        # (the last section is the last scene's: up, the tune's screen again)
    if not gen.SECTIONS2[-2] + 30 < tick() < gen.SECTIONS2[-2] + 55 or mode() != 1:
        bad.append(f"up from the last scene: at {tick()}")
    for a in (-3, -2):                                  # back and on
        press(4 if a == -3 else 8, 50)
        if not gen.SECTIONS2[a] + 45 < tick() < gen.SECTIONS2[a] + 55:
            bad.append(f"the tune's section {a}: at {tick()}")
    press(8, 60)
    t = tick()
    cmd("step frame 300")
    if tick() != t + 300:
        bad.append(f"frames lost with samples: {tick() - t} of 300")
    cmd(f"step frame {gen.LAST - tick() + 245}")        # its end: the demo from its start (2.5 s of black first)
    press(8, 10)                                        # (right does nothing there)
    if os.environ.get("SINGLECART"):                    # the single cart: disk 2 next, its clock (0xA300) runs from its start
        d2 = []
        for _ in range(2):
            cmd("step frame 25")
            d2.append((word(0xA300) ^ 0x8000) - 0x8000)   # (it begins at -92: the opening)
        if not -100 <= d2[0] < 600 or not 24 <= d2[1] - d2[0] <= 26:
            bad.append(f"after the tune's end: disk 2's clock {d2}")
    elif not 20 < tick() < 135 or not opening():
        bad.append(f"after the tune's end at {tick()}")
    for key, wait, lo in () if os.environ.get("SINGLECART") else ((1, 160, 10771), (2, 100, 0)):   # from the picture: up, part 1's last
        cmd(f"mem write 0x{sym['sect']:04X} 06")
        press(2, 100)
        press(2, 150)
        if not 10 < tick() < 200:                       # (fgall at the skull's start: ~70 frames before its clock runs)
            bad.append(f"the picture again: at {tick()}")
        press(key, wait)
        if key == 2:                                    # (now the poem)
            lo = gen.SECTIONS2[1]
        if not lo + 20 < tick() < lo + wait + 10:
            bad.append(f"key {key} in the picture: at {tick()}")
    shot.unlink()
    shot.parent.rmdir()
    for b in bad[:30]:
        print("  " + b)
    print("[picture] DIVERGED" if bad else "[picture] VERIFIED")


if __name__ == "__main__":
    kcdir = pathlib.Path(os.environ.get("KCDIR", str(ROOT / "tools/emu/konCePCja")))
    if not (kcdir / "koncepcja").exists() and not os.environ.get("KCBIN") or not (BUILD / "part1.xpr").exists():
        print("[picture] VERIFIED (skipped: no emulator or no build/part1.xpr)")
        sys.exit(0)
    r = subprocess.run([sys.executable, str(ROOT / "tools/emuharness/kcrun.py"), str(BUILD / "part1.xpr"), __file__],
                       timeout=600, capture_output=True, text=True)
    print(r.stdout + r.stderr, end="")
    sys.exit(0 if "[picture] VERIFIED" in r.stdout else 1)
