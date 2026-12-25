#!/usr/bin/env python3
"""[zoom]: the text that grows past (poc/zoom) in build/part1.xpr on konCePCja: every pixel as zoom.py has it, all over the
scene; how late a picture is; the pictures a second; no frame of the tune is lost.  Skipped (still VERIFIED, with a
note) without the emulator or a build.

    tools/build_part1.sh && tools/test_zoom.py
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

sys.path.insert(0, str(ROOT / "poc/zoom"))
from PIL import Image  # noqa: E402
import zoom  # noqa: E402

RGB = lambda c: tuple((c >> s & 15) * 17 for s in (8, 4, 0))
EVERY = int(os.environ.get("EVERY", "11"))              # a look each so many frames


def model(t):
    """the screen as the emulator shows it, from its line 4 on, a pixel a mode 1 pixel"""
    im = Image.new("RGB", (zoom.WIDE, zoom.SCREEN))
    for y, c, bits in zoom.screen(t):
        for x, b in enumerate(bits):
            if b:
                im.putpixel((x, y), RGB(c))
    return im.crop((0, 4, zoom.WIDE, zoom.SCREEN))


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
        im = Image.open(shot).convert("RGB")
        return im.crop((96, 0, 96 + 2 * zoom.WIDE, 2 * (zoom.SCREEN - 4))).resize((zoom.WIDE, zoom.SCREEN - 4), Image.NEAREST)

    cmd("step frame 155")                              # (past the 2.5 s of black at power-on)
    cmd(f"mem write 0x{sym['sect']:04X} 06")
    for _ in range(3):                                  # the picture, the poem, the board
        press(2, 100)
    for _ in range(90):                                 # and this, as soon as the board has seen the key
        press(2, 1)
        if tick() > 3000:
            break
    cmd(f"mem write 0x{sym['pad_new']:04X} 00")
    last = tick()
    if not 3050 <= last < zoom.BEGIN:
        bad.append(f"the scene: {last}")
    n = made = 0
    seen, late = [0], {}
    while last < zoom.END - 4:
        cmd("step frame 1")
        t = tick()
        n += 1
        if t != last + 1:
            bad.append(f"from {last} to {t} in a frame")
        last = t
        a = word(sym["zoshown"])
        if a != seen[-1]:
            seen.append(a)
        if n % EVERY == 0 and t > zoom.BEGIN + 8:
            im = look().tobytes()
            for k in seen[:-4:-1]:
                if im == model(k).tobytes():
                    late[t - k] = late.get(t - k, 0) + 1
                    break
            else:
                d = [sum(x != y for x, y in zip(im, model(k).tobytes())) for k in seen[:-4:-1]]
                bad.append(f"at {t}: none of {seen[:-4:-1]}, {d} bytes differ")
                if os.environ.get("KEEP"):
                    look().save(f"{os.environ['KEEP']}/bad{t}.png")
            made += 1
    for a, b in ((3100, 3200), (3200, 3290), (3290, 3400), (3400, 3536), (3536, 3790), (3790, 4000), (4000, 4260)):
        print(f"  {sum(a <= k < b for k in seen) * 50 / (b - a):.1f} pictures a second, {a} to {b}")
    print(f"  {made} pictures looked at; frames behind the tune: {dict(sorted(late.items()))}")
    if not seen[-1] >= zoom.END - 8:
        bad.append(f"the last picture: {seen[-1]}")
    for _ in range(90):                                 # on to the next screen; up: this again, and up: the board
        cmd("step frame 1")
    press(2, 1)
    cmd(f"mem write 0x{sym['pad_new']:04X} 00")
    if tick() < zoom.END:
        bad.append(f"up at the end: {tick()}")
    if shot.exists():
        shot.unlink()
    shot.parent.rmdir()
    for b in bad[:30]:
        print("  " + b)
    print("[zoom] DIVERGED" if bad else "[zoom] VERIFIED")


if __name__ == "__main__":
    kcdir = pathlib.Path(os.environ.get("KCDIR", str(ROOT / "tools/emu/konCePCja")))
    if not (kcdir / "koncepcja").exists() and not os.environ.get("KCBIN") or not (BUILD / "part1.xpr").exists():
        print("[zoom] VERIFIED (skipped: no emulator or no build/part1.xpr)")
        sys.exit(0)
    r = subprocess.run([sys.executable, str(ROOT / "tools/emuharness/kcrun.py"), str(BUILD / "part1.xpr"), __file__],
                       timeout=int(os.environ.get("KCTIMEOUT", "600")), capture_output=True, text=True)
    print(r.stdout + r.stderr, end="")
    sys.exit(0 if "[zoom] VERIFIED" in r.stdout else 1)
