#!/usr/bin/env python3
"""[welcome]: disk 2's first scene (poc/welcome) in build/welcome.xpr on konCePCja: every pixel of every frame of the scroller as
welcome.py's model has it (the letters, their 5 colours, the star's three sprites and their fades), each with its frame of the tune (frame f
with the tune's WFIRST + f, from 0), and purple from the tune's frame 54.  Skipped (still VERIFIED, with a note) without the emulator or a build.

    tools/build_welcome.sh && tools/test_welcome.py        KEEP=FOLDER: the pictures that are wrong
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

sys.path.insert(0, str(ROOT / "poc/welcome"))
from PIL import Image  # noqa: E402
import welcome as w  # noqa: E402

X0, Y0 = 48, 8                                          # the original's (0, 0) in the emulator's screen: 2 x 2 pixels each
WFIRST, PURPLE = 161, 54
BSETUP = 1211                                           # the bars from here (tools/test_bars.py)


def colour(c):
    return tuple(((c >> s) & 15) * 17 for s in (8, 4, 0))


def picture(fr, f):
    """the model's frame f, 352 x 256, the band in mode 0's pixels (one for two)"""
    band, pens, trail, spr = fr[f]
    h = w.half(band)
    pal = {0: colour(0x306)}
    pal.update({p: colour(v) for p, v in pens.items()})
    im = Image.new("RGB", (352, 256), pal[0])
    px = im.load()
    for y in range(48):
        for x in range(176):
            px[2 * x, w.BAND_TOP + y] = px[2 * x + 1, w.BAND_TOP + y] = pal[h[y][x]]
    img = w.sprite_images()
    for k, (sx, sy) in reversed(list(enumerate(trail))):     # (sprite 0 in front, on both machines)
        for yy in range(8):
            for xx in range(16):
                v = img[k][yy * 16 + xx]
                if v and 0 <= sx + xx < 352 and 0 <= sy + yy < 256:
                    px[sx + xx, sy + yy] = colour(spr[3 * k + v - 1])
    return im


def look(shot, paper):
    """the screen as 352 x 256, or None if anything outside it is not the border's black"""
    im = Image.open(shot).convert("RGB")
    out = im.copy()
    out.paste((0, 0, 0), (X0, Y0, X0 + 704, Y0 + 512))
    if out.getbbox():
        return None
    im = im.crop((X0, Y0, X0 + 704, Y0 + 512))
    small = im.resize((352, 256), Image.NEAREST)
    if im.tobytes() != small.resize((704, 512), Image.NEAREST).tobytes():
        return None                                     # (not 2 x 2)
    return small


def run(cmd):
    """the kcrun.py probe"""
    s = {k: int(v, 16) for k, v in re.findall(r"^(\w+): EQU 0x([0-9A-F]+)$", (BUILD / "welcome/welcome.sym").read_text(), re.M)}
    word = lambda a: int.from_bytes(bytes.fromhex(cmd(f"mem read 0x{a:04X} 2 --view=ram").split()[1]), "little")
    bad, shot = [], pathlib.Path(tempfile.mkdtemp()) / "s.png"
    fr = w.frames()
    good = 0
    cmd("step frame 2")                                 # (it runs until the probe is there: from a frame's end on)
    stick = lambda: (word(s["tick"]) ^ 0x8000) - 0x8000
    for _ in range(400):                                # the kernel clears the RAM first (~14 frames), the clock from then (how far
        if stick() > 0 and (stick() >= PURPLE or "ojoin" not in s):   # (konCePCja's tiers); joined to the opening (OPJOIN):
            break                                       # its ticks from -92 first (tools/test_opening.py's): from PURPLE on
        cmd("step frame 1")
    last = stick()
    seen = [last]
    while last < min(WFIRST + w.FRAMES + 20, BSETUP - 1) and len(bad) < 30:
        cmd("step frame 1")
        now = word(s["tick"])
        seen.append(now)
        if now != last + 1:
            bad.append(f"from tick {last} to {now} in a frame (the ticks before: {seen[-12:-2]})")
        last = now
        tune = now - 2                                  # the tune's frame that sounded with this picture (the interrupt that
        f = tune - WFIRST                               # counts the clock to s plays its frame s - 1; it has run at the step's end)
        if "ojoin" in s and tune < PURPLE:              # (joined: the frames before are the opening's, tools/test_opening.py's)
            continue
        if not (tune in (PURPLE - 1, PURPLE) or 0 <= f < w.FRAMES or now % 25 == 0):
            continue
        cmd(f"screenshot {shot}")
        im = look(shot, now >= PURPLE)
        if im is None:
            bad.append(f"at {now}: something outside the picture, or not in 2 x 2 pixels")
            continue
        if f < 0:
            want = Image.new("RGB", (352, 256), colour(0x306) if tune >= PURPLE else (0, 0, 0))
        else:
            want = picture(fr, min(f, w.FRAMES - 1))
        if im.tobytes() == want.tobytes():
            good += 1
            continue
        a, b = im.load(), want.load()
        q = [(x, y) for y in range(256) for x in range(352) if a[x, y] != b[x, y]]
        bad.append(f"with the tune's frame {tune} (the scroller's {f}): {len(q)} pixels are wrong, the first at {q[0]}")
        if os.environ.get("KEEP"):
            im.save(f"{os.environ['KEEP']}/welcome{now}.png")
    print(f"  {good} pictures as the model has them")
    if shot.exists():
        shot.unlink()
    shot.parent.rmdir()
    for b in bad[:30]:
        print("  " + b)
    print("[welcome] DIVERGED" if bad else "[welcome] VERIFIED")


if __name__ == "__main__":
    kcdir = pathlib.Path(os.environ.get("KCDIR", str(ROOT / "tools/emu/konCePCja")))
    if not (kcdir / "koncepcja").exists() and not os.environ.get("KCBIN") or not (BUILD / "welcome.xpr").exists():
        print("[welcome] VERIFIED (skipped: no emulator or no build/welcome.xpr)")
        sys.exit(0)
    r = subprocess.run([sys.executable, str(ROOT / "tools/emuharness/kcrun.py"), str(BUILD / "welcome.xpr"), __file__],
                       timeout=3000, capture_output=True, text=True)
    print(r.stdout + r.stderr, end="")
    sys.exit(0 if "[welcome] VERIFIED" in r.stdout else 1)
