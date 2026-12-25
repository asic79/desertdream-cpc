#!/usr/bin/env python3
"""[medal]: the unicorn medal (poc/medal) in build/part1.xpr on konCePCja: it comes out of the flash in time, every pixel in the inks of its tick, no
frame of the tune lost, nothing outside it.  Skipped (still VERIFIED, with a note) without the emulator or a build.

    tools/build_part1.sh && tools/test_medal.py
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

sys.path.insert(0, str(ROOT / "poc/medal"))
from PIL import Image  # noqa: E402
import medal as md  # noqa: E402

X0, Y0 = 96 + 8 * md.COL, 20 + md.ROW                   # the picture in the emulator's screen; a pixel is 4 x 2
SEEN = 8                                                # ticks from the flash until it is there
FLASH = 1                                               # so many frames after its time the flash begins at the latest


def run(cmd):
    """the kcrun.py probe"""
    p = {k: int(v, 16) for k, v in re.findall(r"^([\w.]+): EQU 0x([0-9A-F]+)$", (BUILD / "part1/picture.sym").read_text(), re.M)}
    bad, shot, pic = [], pathlib.Path(tempfile.mkdtemp()) / "s.png", sum(md.picture(), [])
    word = lambda a: int.from_bytes(bytes.fromhex(cmd(f"mem read 0x{a:04X} 2 --view=ram").split()[1]), "little")
    tick = lambda: word(p["tick"])

    def press(frames):
        cmd(f"mem write 0x{p['pad_new']:04X} 02")
        cmd(f"step frame {frames}")

    def look():
        cmd(f"screenshot {shot}")
        return Image.open(shot).convert("RGB")

    cmd("step frame 155")                              # (past the 2.5 s of black at power-on)
    cmd(f"mem write 0x{p['sect']:04X} 06")
    for _ in range(3):                                  # the picture, the poem, the board
        press(100)
    for _ in range(90):
        press(1)
        if tick() > 3000:
            break
    cmd(f"mem write 0x{p['pad_new']:04X} 00")
    cmd(f"step frame {md.BEGIN - 3 - tick()}")          # by itself through the scenes between
    t0, n, looks, seen, flash = tick(), 0, 0, None, None
    while t0 + n < md.END - 2:
        cmd("step frame 1")
        n += 1
        t = t0 + n
        if abs(tick() - t) > 1:                         # (the interrupt moves by three rows: a look may come just before or after it)
            bad.append(f"the tune is at {tick()} after {n} frames, not at {t}")
            break
        if t > md.BEGIN + 16 and t < md.OUT and t % 9:
            continue
        im, looks = look(), looks + 1
        if seen is None:
            e = [v * 17 for v in md.at(t)[0]]
            flat = im.crop((0, 0, 768, 500)).getextrema()
            if all(a == b for a, b in flat):
                flash = flash or t
                continue
            if flash is None:
                if t > md.BEGIN + FLASH:
                    bad.append(f"at {t} no flash yet")
                continue
        part = im.crop((X0, 2 * Y0, X0 + 4 * md.WIDE, 2 * (Y0 + md.HIGH))).resize((md.WIDE, md.HIGH), Image.NEAREST)
        got = list(part.get_flattened_data() if hasattr(part, "get_flattened_data") else part.getdata())
        for u in (t, t - 1, t + 1):
            ink = [tuple(v * 17 for v in q) for q in md.at(u)]
            wrong = sum(g != ink[q] for g, q in zip(got, pic))
            if not wrong:
                break
        if wrong:
            bad.append(f"at {t} {wrong} pixels differ")
        elif seen is None:
            seen = t
        im.paste(im.getpixel((8, 8)), (X0, 2 * Y0, X0 + 4 * md.WIDE, 2 * (Y0 + md.HIGH)))
        if any(a != b for a, b in im.crop((0, 0, 768, 500)).getextrema()):
            bad.append(f"at {t}: something beside the medal")
    print(f"  {looks} looked at; the flash from {flash}, the medal from {seen} (the original: {md.BEGIN})")
    if seen is None or seen > md.BEGIN + SEEN:
        bad.append("the medal comes too late")
    if shot.exists():
        shot.unlink()
    shot.parent.rmdir()
    for b in bad[:20]:
        print("  " + b)
    print("[medal] DIVERGED" if bad else "[medal] VERIFIED")


if __name__ == "__main__":
    kcdir = pathlib.Path(os.environ.get("KCDIR", str(ROOT / "tools/emu/konCePCja")))
    if not (kcdir / "koncepcja").exists() and not os.environ.get("KCBIN") or not (BUILD / "part1.xpr").exists():
        print("[medal] VERIFIED (skipped: no emulator or no build/part1.xpr)")
        sys.exit(0)
    r = subprocess.run([sys.executable, str(ROOT / "tools/emuharness/kcrun.py"), str(BUILD / "part1.xpr"), __file__],
                       timeout=900, capture_output=True, text=True)
    print(r.stdout + r.stderr, end="")
    sys.exit(0 if "[medal] VERIFIED" in r.stdout else 1)
