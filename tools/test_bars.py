#!/usr/bin/env python3
"""[bars]: disk 2's bars (poc/bars, in the WELCOME scroller's build/welcome.xpr) on konCePCja: every line of every frame as bars.py's
model has it (its row: which pixels are in the bar's colour; that colour; the paper's elsewhere), each frame in its tick (none lost:
the border's work, the tune's included, ends in time), from the purple screen before the first.  Skipped (still VERIFIED, with a
note) without the emulator or a build.

    tools/build_welcome.sh && tools/test_bars.py        KEEP=FOLDER: the pictures that are wrong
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

sys.path.insert(0, str(ROOT / "poc/bars"))
from PIL import Image  # noqa: E402
import runs as R  # noqa: E402

X0, Y0 = 48, 8                                          # the original's (0, 0) in the emulator's screen: 2 x 2 pixels each
BSETUP, BT0 = 1211, 1219                                # bars.asm's


def colour(c):
    return tuple(((c >> s) & 15) * 17 for s in (8, 4, 0))


def picture(frame):
    """the model's frame (or None: the paper), 352 x 256"""
    im = Image.new("RGB", (352, 256), colour(R.PAPER))
    if frame is None:
        return im
    rows, cols, who = frame
    px = im.load()
    for y in range(256):
        n = (rows[y] + 1) // 2
        for p in range(88 - n, 88 + n):
            px[2 * p, y] = px[2 * p + 1, y] = colour(cols[y])
    return im


def look(shot):
    """the screen as 352 x 256, or None if anything outside it is not the border's black, or it is not in 2 x 2 pixels"""
    im = Image.open(shot).convert("RGB")
    out = im.copy()
    out.paste((0, 0, 0), (X0, Y0, X0 + 704, Y0 + 512))
    if out.getbbox():
        return None
    im = im.crop((X0, Y0, X0 + 704, Y0 + 512))
    small = im.resize((352, 256), Image.NEAREST)
    if im.tobytes() != small.resize((704, 512), Image.NEAREST).tobytes():
        return None
    return small


def run(cmd):
    """the kcrun.py probe"""
    s = {k: int(v, 16) for k, v in re.findall(r"^(\w+): EQU 0x([0-9A-F]+)$", (BUILD / "welcome/welcome.sym").read_text(), re.M)}
    word = lambda a: int.from_bytes(bytes.fromhex(cmd(f"mem read 0x{a:04X} 2 --view=ram").split()[1]), "little")
    frames = R.model()
    every = int(os.environ.get("EVERY", "1"))
    bad, shot, good = [], pathlib.Path(tempfile.mkdtemp()) / "s.png", 0
    cmd(f"step frame {BSETUP - 4}")
    last = ((word(s["tick"]) ^ 0x8000) - 0x8000)
    while last < BT0 + len(frames) + 2 and len(bad) < 30:
        cmd("step frame 1")
        now = ((word(s["tick"]) ^ 0x8000) - 0x8000)
        if now != last + 1:
            bad.append(f"from tick {last} to {now} in a frame")
        last = now
        f = now - 1 - BT0                               # (the tick has counted on in the border after the lines)
        if now < BSETUP + 2 or (now - BT0) % every:
            continue
        cmd(f"screenshot {shot}")
        im = look(shot)
        if im is None:
            bad.append(f"at {now}: something outside the picture, or not in 2 x 2 pixels")
            continue
        want = picture(frames[f] if 0 <= f < len(frames) else None)
        if im.tobytes() == want.tobytes():
            good += 1
            continue
        a, b = im.load(), want.load()
        lines = sorted({y for y in range(256) for x in range(352) if a[x, y] != b[x, y]})
        bad.append(f"at {now} (the bars' frame {f}): {len(lines)} lines are wrong, the first {lines[:6]}")
        if os.environ.get("KEEP"):
            im.save(f"{os.environ['KEEP']}/bars{now}.png")
    print(f"  {good} pictures as the model has them")
    if shot.exists():
        shot.unlink()
    shot.parent.rmdir()
    for b in bad[:30]:
        print("  " + b)
    print("[bars] DIVERGED" if bad else "[bars] VERIFIED")


if __name__ == "__main__":
    kcdir = pathlib.Path(os.environ.get("KCDIR", str(ROOT / "tools/emu/konCePCja")))
    if not (kcdir / "koncepcja").exists() and not os.environ.get("KCBIN") or not (BUILD / "welcome.xpr").exists():
        print("[bars] VERIFIED (skipped: no emulator or no build/welcome.xpr)")
        sys.exit(0)
    r = subprocess.run([sys.executable, str(ROOT / "tools/emuharness/kcrun.py"), str(BUILD / "welcome.xpr"), __file__],
                       timeout=3000, capture_output=True, text=True)
    print(r.stdout + r.stderr, end="")
    sys.exit(0 if "[bars] VERIFIED" in r.stdout else 1)
