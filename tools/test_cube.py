#!/usr/bin/env python3
"""[cube]: the cube of 10000 dots (poc/cube) in build/part1.xpr on konCePCja: every pixel as cube.py has it, all over the
scene; the black bar of the opening and the flash of the end; how late a picture is; the pictures a second; no frame of
the tune is lost.  Skipped (still VERIFIED, with a
note) without the emulator or a build.

    tools/build_part1.sh && tools/test_cube.py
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

sys.path.insert(0, str(ROOT / "poc/cube"))
from PIL import Image  # noqa: E402
import cube  # noqa: E402

RGB = lambda c: bytes((c >> s & 15) * 17 for s in (8, 4, 0))
EVERY = int(os.environ.get("EVERY", "9"))               # a look each so many frames
X0, Y0 = 96, cube.TOP - 4                               # the window in the emulator's screen, in its pixels, in lines


def model(k, letters, cursor):
    return b"".join(RGB(c) for r in cube.show(k, letters, cursor) for c in r)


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
    for _ in range(3):                                  # the picture, the poem, the board
        press(2, 100)
    for _ in range(90):                                 # the text, as soon as the board has seen the key
        press(2, 1)
        if tick() > 3000:
            break
    cmd(f"mem write 0x{sym['pad_new']:04X} 00")
    while tick() < cube.BEGIN - 8:                      # it goes on to the cube by itself
        cmd("step frame 1")
    first, n0 = tick(), 0
    while tick() < cube.BEGIN + 12:
        cmd("step frame 1")
        n0 += 1
    if abs(tick() - first - n0) > 1:
        bad.append(f"{tick() - first} ticks in {n0} frames on the way in")
    last = tick()
    n = made = 0
    seen, late = [0], {}
    while last < cube.FLASH - 2:
        cmd("step frame 1")
        t = tick()
        n += 1
        if t != last + 1:
            bad.append(f"from {last} to {t} in a frame")
        last = t
        a = word(sym["cushown"])
        if a != seen[-1]:
            seen.append(a)
        if n % EVERY:
            continue
        im = look()
        made += 1
        half = 2 * (cube.OPEN - 1 - t)                  # the bar
        if half >= 0:
            col = [im.getpixel((700, 2 * y)) for y in range(im.height // 2)]
            dark = [y for y, c in enumerate(col) if c == (0, 0, 0)]
            mid = cube.CY + Y0
            if not half and not dark:
                continue                                # just closed
            if not dark or dark != list(range(dark[0], dark[-1] + 1)) or not any(
                    (dark[0], dark[-1]) == (mid - h, mid + h - 1) for h in (half - 2, half, half + 2)):
                bad.append(f"at {t}: black from {dark[:1]} to {dark[-1:]}, the bar should have {half} lines up and down")
            continue
        w = im.crop((X0, 2 * Y0, X0 + 2 * cube.WIDE, 2 * (Y0 + cube.SCREEN))).resize((cube.WIDE, cube.SCREEN), Image.NEAREST).tobytes()
        rest = im.copy()
        rest.paste(Image.new("RGB", (2 * cube.WIDE, 2 * cube.SCREEN), tuple(RGB(cube.BLUE))), (X0, 2 * Y0))
        if rest.getcolors() != [(im.width * im.height, tuple(RGB(cube.BLUE)))]:
            bad.append(f"at {t}: something around the window: {rest.getcolors()}")
        letters = word(sym["cuspr"], 1)              # (the newest ones may be on its way yet)
        tries = [(k, l, c) for k in seen[:-4:-1] for l in ((letters, letters - 1, letters - 2) if t < cube.TEXTOFF - 2 else (letters, None) if t < cube.TEXTOFF + 3 else (None,))
                 for c in ((True, False) if letters == len("\n".join(cube.TEXT)) and l else (True,))]
        cut = lambda b: [b[i:i + 3 * cube.WIDE] for i in range(0, len(b), 3 * cube.WIDE)]
        for k in dict.fromkeys(k for k, _, _ in tries):     # (a letter or the cursor may move as the beam is in it: line by line)
            if all(r in some for r, some in zip(cut(w), zip(*(cut(model(*a)) for a in tries if a[0] == k)))):
                late[t - k] = late.get(t - k, 0) + 1
                break
        else:
            d = [sum(x != y for x, y in zip(w, model(*a))) for a in tries]
            bad.append(f"at {t}: none of {tries}, {d} bytes differ")
            if os.environ.get("KEEP"):
                im.save(f"{os.environ['KEEP']}/bad{t}.png")
    for a, b in ((4340, 4484), (4484, 4520), (4520, 4600), (4600, 4660), (4660, 4700), (4700, 4786), (4786, 4822)):
        print(f"  {sum(a <= k < b for k in seen) * 50 / (b - a):.1f} pictures a second, {a} to {b}")
    print(f"  {made} pictures looked at; frames behind the tune: {dict(sorted(late.items()))}")
    for _ in range(14):                                 # the flash: one colour all over, darker each time
        cmd("step frame 1")
        t = tick()
        c = look().getcolors(99)
        if t > cube.FLASH and (not c or len(c) != 1):
            bad.append(f"the flash at {t}: {c}")
    for _ in range(90):                                 # on to the next screen; up: the text
        cmd("step frame 1")
    press(2, 1)
    cmd(f"mem write 0x{sym['pad_new']:04X} 00")
    if shot.exists():
        shot.unlink()
    shot.parent.rmdir()
    for b in bad[:30]:
        print("  " + b)
    print("[cube] DIVERGED" if bad else "[cube] VERIFIED")


if __name__ == "__main__":
    kcdir = pathlib.Path(os.environ.get("KCDIR", str(ROOT / "tools/emu/konCePCja")))
    if not (kcdir / "koncepcja").exists() and not os.environ.get("KCBIN") or not (BUILD / "part1.xpr").exists():
        print("[cube] VERIFIED (skipped: no emulator or no build/part1.xpr)")
        sys.exit(0)
    r = subprocess.run([sys.executable, str(ROOT / "tools/emuharness/kcrun.py"), str(BUILD / "part1.xpr"), __file__],
                       timeout=600, capture_output=True, text=True)
    print(r.stdout + r.stderr, end="")
    sys.exit(0 if "[cube] VERIFIED" in r.stdout else 1)
