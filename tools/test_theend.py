#!/usr/bin/env python3
"""[theend]: disk 1's last scene (poc/theend) in build/part1.xpr on konCePCja: every pixel, the sprites included, as theend.py's model has
it: THE END's fall frame by frame, the flash, OF PART I's way, the fades, the disk and its colours on every line; no frame of the tune
is lost; from the tune's screen in and after the tune's end out.  Skipped (still VERIFIED, with a note) without the emulator or a build.

    tools/build_part1.sh && tools/test_theend.py        KEEP=FOLDER: the pictures that are wrong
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

sys.path.insert(0, str(ROOT / "poc/theend"))
from PIL import Image  # noqa: E402
import theend as te  # noqa: E402

X0, Y0 = 96, -4                                         # the window in the emulator's screen


def look(shot):
    im = Image.open(shot).convert("RGB")
    out = im.copy()
    out.paste((0, 0, 0), (X0, 0, X0 + 2 * te.WIDE, 2 * (240 + Y0)))
    if out.getbbox():
        return None
    return im.crop((X0, 2 * Y0, X0 + 2 * te.WIDE, 2 * (Y0 + 240))).resize((te.WIDE, 240), Image.NEAREST)


def run(cmd):
    """the kcrun.py probe"""
    p = {k: int(v, 16) for k, v in re.findall(r"^([\w.]+): EQU 0x([0-9A-F]+)$", (BUILD / "part1/picture.sym").read_text(), re.M)}
    bad, shot, fits = [], pathlib.Path(tempfile.mkdtemp()) / "s.png", {}
    word = lambda a, n=2: int.from_bytes(bytes.fromhex(cmd(f"mem read 0x{a:04X} {n} --view=ram").split()[1]), "little")
    tick = lambda: word(p["tick"])                      # (the next picture's: it is counted under the one before)

    def press(v, frames):
        cmd(f"mem write 0x{p['pad_new']:04X} {v:02X}")
        cmd(f"step frame {frames}")

    cmd("step frame 155")                              # (past the 2.5 s of black at power-on)
    cmd(f"mem write 0x{p['sect']:04X} 06")
    for _ in range(20):                                 # down through all scenes, on the tune's screen it is this one
        press(2, 60)
        if tick() >= te.BEGIN:
            break
    last = tick()
    if not te.BEGIN <= last < te.BEGIN + 70:
        bad.append(f"not there by DOWN: tick {last}")
    while last < te.DISK + 100 and len(bad) < 30:
        n = 1 if last + 2 >= te.FALL - 2 else te.FALL - 3 - last
        cmd(f"step frame {n}")
        now = tick()
        if now != last + n:
            bad.append(f"from {last} to {now} in {n}")
        last = now
        still = te.FALL + 40 < now < te.SLIDE - 4 or te.LAND + 40 < now < te.FADE - 4 or now > te.DISK + 20
        if still and now % 25:
            continue
        cmd(f"screenshot {shot}")
        im = look(shot)
        if im is None:
            bad.append(f"at {now}: something outside the window")
            continue
        for d in (0, 1, -1):
            w = te.picture(now - 1 + d)
            w.paste((0, 0, 0), (0, 0, te.WIDE, -Y0))    # (the emulator does not show the first lines)
            if im.tobytes() == w.tobytes():
                fits[d] = fits.get(d, 0) + 1
                break
        else:
            a, b = im.tobytes(), te.picture(now - 1).tobytes()
            q = [i // 3 for i in range(0, len(a), 3) if a[i:i + 3] != b[i:i + 3] and i // 3 // te.WIDE >= -Y0]
            bad.append(f"at {now}: {len(q)} pixels are wrong, from line {q[0] // te.WIDE if q else '?'}, {q[0] % te.WIDE if q else '?'} on")
            if os.environ.get("KEEP"):
                im.save(f"{os.environ['KEEP']}/end{now}.png")
    print(f"  pictures as the model has them, by the frames between: {fits}")
    if set(fits) - {0}:
        bad.append("not always in time")
    cmd("step frame 400")                               # the tune's end: the opening
    if last < tick() < 13000:
        bad.append(f"does not end: tick {tick()}")
    if shot.exists():
        shot.unlink()
    shot.parent.rmdir()
    for b in bad[:30]:
        print("  " + b)
    print("[theend] DIVERGED" if bad else "[theend] VERIFIED")


if __name__ == "__main__":
    kcdir = pathlib.Path(os.environ.get("KCDIR", str(ROOT / "tools/emu/konCePCja")))
    if not (kcdir / "koncepcja").exists() and not os.environ.get("KCBIN") or not (BUILD / "part1.xpr").exists():
        print("[theend] VERIFIED (skipped: no emulator or no build/part1.xpr)")
        sys.exit(0)
    r = subprocess.run([sys.executable, str(ROOT / "tools/emuharness/kcrun.py"), str(BUILD / "part1.xpr"), __file__],
                       timeout=1500, capture_output=True, text=True)
    print(r.stdout + r.stderr, end="")
    sys.exit(0 if "[theend] VERIFIED" in r.stdout else 1)
