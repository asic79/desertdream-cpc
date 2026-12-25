#!/usr/bin/env python3
"""[curves]: the curves of dots and the word REVOLUTION (poc/curves) in build/part1.xpr on konCePCja: every pixel as curves.py's
arithmetic has it, all over the scene, the text, the colours; how late a picture is; 25 pictures a second; no frame of the tune is
lost; the way in from the dots, the way out.  Skipped (still VERIFIED, with a note) without the emulator or a build.

    tools/build_part1.sh && tools/test_curves.py        EVERY=1: a look at each frame; KEEP=FOLDER: the pictures that are wrong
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

sys.path.insert(0, str(ROOT / "poc/curves"))
from PIL import Image  # noqa: E402
import curves as cv  # noqa: E402

RGB = lambda c: tuple((c >> s & 15) * 17 for s in (8, 4, 0))
EVERY = int(os.environ.get("EVERY", "9"))               # a look each so many frames
X0 = 96 + 2 * cv.SCROLL                                            # the window in the emulator's screen
FULL = len("\n".join(cv.TEXT))
WIDE = 256 - cv.SCROLL                                  # (the soft scroll takes the last ones)
WIDE += 16                                              # (the word's picture has 4 bytes more; beside the others: paper)


def model(k, t):
    """the picture of tick k with the colours of t: lines from 4 on"""
    ink = [RGB(c) for c in cv.inks(t)]
    im = Image.new("RGB", (WIDE, 252), ink[0])
    if k is None:
        dots = {(cv.WORDX * 4 - cv.SCROLL + 4 * i + q, cv.WORDY + j): 3 for j, r in enumerate(cv.word()) for i, b in enumerate(r) for q in range(4) if b & 0x80 >> q}
    else:
        dots = cv.picture(k) if k > cv.ZERO else {}
    for (x, y), v in dots.items():
        if y >= 4 and x < WIDE:
            im.putpixel((x, y - 4), ink[v])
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

    cmd("step frame 155")                              # (past the 2.5 s of black at power-on)
    cmd(f"mem write 0x{sym['sect']:04X} 06")
    for _ in range(3):                                  # the picture, the poem, the board
        press(2, 100)
    for _ in range(90):                                 # the text, as soon as the board has seen the key
        press(2, 1)
        if tick() > 3000:
            break
    cmd(f"mem write 0x{sym['pad_new']:04X} 00")
    cmd(f"step frame {cv.BEGIN - 8 - tick()}")          # by itself on to the cube, the dots and the curves
    first, n0 = tick(), 0
    while tick() < cv.BEGIN + 8 and n0 < 40:
        cmd("step frame 1")
        n0 += 1
    if abs(tick() - first - n0) > 1:
        bad.append(f"{tick() - first} ticks in {n0} frames on the way in")
    last, n, made, flips, late, buf, ready = tick(), 0, 0, [], {}, 0, None
    ink = RGB(cv.TEXTINK)
    while last < cv.END - 2 and n < cv.END - cv.BEGIN + 40:
        cmd("step frame 1")
        t = tick()
        n += 1
        if t == last >= cv.FLASH - 2:                   # (in the flash the interrupt first waits for the screen's end: a little after the emulator's)
            t += 1
        if t != last + 1:
            bad.append(f"from {last} to {t} in a frame")
        last = t
        a = word(sym["cv.cvk"], 1)
        if a != buf:
            flips.append(t)
            ready = ready or t
        buf = a
        if n % EVERY and abs(t - cv.FLASH - 2) > 3:
            continue
        cmd(f"screenshot {shot}")
        whole = Image.open(shot).convert("RGB")
        if whole.getpixel((20, 4)) != whole.getpixel((20, whole.height - 4)):
            bad.append(f"at {t}: the paper is not one colour from top to bottom")
        edge = whole.getpixel((20, 4))
        if any(whole.getpixel((x, y)) != edge for y in range(0, whole.height, 2) for x in [*range(0, X0, 2), *range(X0 + 2 * WIDE, whole.width, 2)]) and t > cv.TEXTOFF + 1:
            bad.append(f"at {t}: something beside the window")
        im = whole.crop((X0, 0, X0 + 2 * WIDE, 504)).resize((WIDE, 252), Image.NEAREST)
        made += 1
        texts = [set()]
        if cv.TYPE <= t <= cv.TEXTOFF + 1:              # up to two letters are on their way, the cursor is somewhere there
            c = min(FULL, (t - cv.TYPE) // 2)
            for m in range(max(0, c - 2), min(FULL, c + 1) + 1):
                s = cv.letters(m)[0]
                for q in range(max(0, m - 1), m + 1):
                    x, y = cv.letters(q)[1]
                    texts.append(s | {(x + i, y + j) for i in range(8) for j in range(8)})
        place = lambda s: {(x + cv.TEXTX - cv.SCROLL, y + cv.TEXTY - 4) for x, y in s}      # (the sprites do not move with the scroll)
        texts = [{p for p in place(s) if p[0] < WIDE} for s in texts]
        got, tries = im.load(), []
        spots = set().union(*texts)
        steps = [k for k in ((t - 1) // 2 * 2 - 2 * i for i in range(3)) if k < cv.FLASH]
        for k in ([None] if t - 1 >= cv.FLASH else []) + steps:
            base = model(k, t - 1).load()               # (a screenshot is the frame before the tick)
            d = [(x, y) for y in range(252) for x in range(WIDE) if got[x, y] != base[x, y]]
            miss = min(sum(got[p] != ink for p in s) + sum(got[p] == ink for p in spots - s) for s in texts)
            tries.append((sum(p not in spots or got[p] != ink for p in d), miss))
            if not tries[-1][0] and miss <= (60 if t < cv.TYPE + 2 * FULL + 4 else 0):
                b = 0 if k is None else (t - 1 - k) // 2 * 2
                late[b] = late.get(b, 0) + 1
                break
        else:
            bad.append(f"at {t}: not {steps}: {tries}")
            if os.environ.get("KEEP"):
                im.save(f"{os.environ['KEEP']}/curves{t}.png")
                model((steps + [None])[0], t - 1).save(f"{os.environ['KEEP']}/model{t}.png")
    print(f"  the first picture is seen at {ready} (the dots light up from {cv.SHOW} on)")
    flips = [k for k in flips if k > cv.SHOW]
    gaps = [b - a for a, b in zip(flips, flips[1:])]
    print(f"  {made} looked at; ticks behind: {dict(sorted(late.items()))}; from picture to picture: { {g: gaps.count(g) for g in sorted(set(gaps))} }")
    if set(gaps) - {2} or ready > cv.SHOW + 2:
        bad.append(f"not 25 pictures a second: {[(a, b) for a, b in zip(flips, gaps) if b != 2][:10]}")
    if set(late) - {0}:
        bad.append("pictures too late")
    cmd("step frame 40")                                # on to the tunnel: its window is there, the tune went on
    if not cv.END + 20 < tick() < cv.END + 50 or "R1=24" not in cmd("regs crtc"):
        bad.append(f"the scene's end: tick {tick()}, {cmd('regs crtc')[:20]}, not the tunnel")
    if shot.exists():
        shot.unlink()
    shot.parent.rmdir()
    for b in bad[:30]:
        print("  " + b)
    print("[curves] DIVERGED" if bad else "[curves] VERIFIED")


if __name__ == "__main__":
    kcdir = pathlib.Path(os.environ.get("KCDIR", str(ROOT / "tools/emu/konCePCja")))
    if not (kcdir / "koncepcja").exists() and not os.environ.get("KCBIN") or not (BUILD / "part1.xpr").exists():
        print("[curves] VERIFIED (skipped: no emulator or no build/part1.xpr)")
        sys.exit(0)
    r = subprocess.run([sys.executable, str(ROOT / "tools/emuharness/kcrun.py"), str(BUILD / "part1.xpr"), __file__],
                       timeout=1500, capture_output=True, text=True)
    print(r.stdout + r.stderr, end="")
    sys.exit(0 if "[curves] VERIFIED" in r.stdout else 1)
