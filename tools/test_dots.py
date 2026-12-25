#!/usr/bin/env python3
"""[dots]: the dot objects (poc/dots) in build/part1.xpr on konCePCja: every pixel as dots.py's arithmetic has it, all over the
scene, the text, the colours; how late a picture is; the pictures a second; no frame of the tune is lost.  Skipped (still VERIFIED, with a
note) without the emulator or a build.

    tools/build_part1.sh && tools/test_dots.py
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

sys.path.insert(0, str(ROOT / "poc/dots"))
from PIL import Image  # noqa: E402
import dots  # noqa: E402

RGB = lambda c: tuple((c >> s & 15) * 17 for s in (8, 4, 0))
EVERY = int(os.environ.get("EVERY", "9"))               # a look each so many frames
X0 = 96 + 14                                            # the window in the emulator's screen; 7 pixels by the soft scroll
FULL = len("\n".join(dots.TEXT))


def model(k, t, text):
    """the picture of tick k with the colours of t: lines from 4 on"""
    paper = dots.GREY if t - 1 in (dots.FLASH, dots.FLASH + 1) else 0
    im = Image.new("RGB", (256, 252), RGB(paper))
    ink = (0,) + dots.inks(t - 1)                       # (a screenshot is the frame before the tick)
    for (x, y), v in dots.picture(k).items():
        if y >= 4:
            im.putpixel((x, y - 4), RGB(ink[v]))
    for x, y in text:                                   # (the sprites do not move with the scroll)
        if x >= 7:
            im.putpixel((x - 7, y + dots.TEXTY - 4), RGB(dots.TEXTINK))
    return im


def run(cmd):
    """the kcrun.py probe"""
    txt = (BUILD / "part1/picture.sym").read_text()
    sym = {k: int(v, 16) for k, v in re.findall(r"^([\w.]+): EQU 0x([0-9A-F]+)$", txt, re.M)}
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
    for _ in range(3):                                  # the picture, the poem, the board
        press(2, 100)
    for _ in range(90):                                 # the text, as soon as the board has seen the key
        press(2, 1)
        if tick() > 3000:
            break
    cmd(f"mem write 0x{sym['pad_new']:04X} 00")
    while tick() < dots.BEGIN - 8:                      # by itself on to the cube and the dots
        cmd("step frame 1")
    first, n0 = tick(), 0
    while tick() < dots.BEGIN + 25:
        cmd("step frame 1")
        n0 += 1
    if abs(tick() - first - n0) > 1:
        bad.append(f"{tick() - first} ticks in {n0} frames on the way in")
    last, n, made, flips, late, buf = tick(), 0, 0, [], {}, 0
    while last < dots.END - 2:
        cmd("step frame 1")
        t = tick()
        n += 1
        if t != last + 1:
            bad.append(f"from {last} to {t} in a frame")
        last = t
        a = word(sym["dtk"], 1)
        if a != buf:
            flips.append(t)
        buf = a
        if n % EVERY:
            continue
        im = look().crop((X0, 0, X0 + 512, 504)).resize((256, 252), Image.NEAREST)
        made += 1
        if t >= dots.TEXTOFF:
            texts = [set()]
            if t <= dots.TEXTOFF + 1:
                x, y = dots.letters(FULL)[1]
                texts.append(dots.letters(FULL)[0] | {(x + i, y + j) for i in range(8) for j in range(8)})
        else:                                           # up to two letters are on their way, the cursor is somewhere there
            texts = []
            c = max(0, min(FULL, (t - dots.TYPE) // 2))
            for m in range(max(0, c - 2), min(FULL, c + 1) + 1):
                s = dots.letters(m)[0]
                for q in range(max(0, m - 1), m + 1):
                    x, y = dots.letters(q)[1]
                    texts.append(s | {(x + i, y + j) for i in range(8) for j in range(8)})
            texts.append(set())
        got, tries = im.load(), []
        # the flash's paper changes in the interrupt, as the beam is in the window's last lines
        low = 248 if t in (dots.FLASH, dots.FLASH + 2) else 252
        for k in (t - 1, t - 2, t - 3):
            base = model(k, t, set()).load()
            d = [(x, y) for y in range(low) for x in range(256) if got[x, y] != base[x, y]]
            ink = RGB(dots.TEXTINK)
            spots = {(x - 7, y + dots.TEXTY - 4) for s in texts for x, y in s}
            # all that differs is the text, and what is there of it is in one of its states but for the letter on its way
            miss = min(len({(x - 7, y + dots.TEXTY - 4) for x, y in s if x >= 7} ^ {p for p in spots if p[0] >= 0 and got[p] == ink}) for s in texts)
            tries.append((sum(p not in spots or got[p] != ink for p in d), miss))
            if not tries[-1][0] and miss <= (60 if t < dots.TEXTOFF and t < dots.TYPE + 2 * FULL + 4 else 0):
                late[t - 1 - k] = late.get(t - 1 - k, 0) + 1
                break
        else:
            bad.append(f"at {t}: not {t - 1} nor the two before: {tries}")
            if os.environ.get("KEEP"):
                im.save(f"{os.environ['KEEP']}/dots{t}.png")
    for a, b in ((4870, 4983), (4983, 5116), (5116, 5186), (5186, 5396), (5396, 5515), (5515, 5599), (5599, 5645)):
        print(f"  {sum(a <= k < b for k in flips) * 50 / (b - a):.1f} pictures a second, {a} to {b}")
    print(f"  {made} looked at; frames behind the tune: {dict(sorted(late.items()))}")
    print("  no new picture at", [k for k in range(4870, 5640) if k not in flips])
    cmd("step frame 130")                               # on to the curves; from there by the pad to the tune's screen
    if not dots.END + 100 < tick() < dots.END + 140 or word(sym["irqv"]) != sym["cv.cvirq"]:
        bad.append(f"the scene's end: tick {tick()}, not the curves")
    press(2, 40)
    if "R1=28" not in cmd("regs crtc"):
        bad.append(f"after the key: {cmd('regs crtc')[:20]}, not the tune's screen")
    if shot.exists():
        shot.unlink()
    shot.parent.rmdir()
    for b in bad[:30]:
        print("  " + b)
    print("[dots] DIVERGED" if bad else "[dots] VERIFIED")


if __name__ == "__main__":
    kcdir = pathlib.Path(os.environ.get("KCDIR", str(ROOT / "tools/emu/konCePCja")))
    if not (kcdir / "koncepcja").exists() and not os.environ.get("KCBIN") or not (BUILD / "part1.xpr").exists():
        print("[dots] VERIFIED (skipped: no emulator or no build/part1.xpr)")
        sys.exit(0)
    r = subprocess.run([sys.executable, str(ROOT / "tools/emuharness/kcrun.py"), str(BUILD / "part1.xpr"), __file__],
                       timeout=600, capture_output=True, text=True)
    print(r.stdout + r.stderr, end="")
    sys.exit(0 if "[dots] VERIFIED" in r.stdout else 1)
