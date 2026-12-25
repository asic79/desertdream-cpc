#!/usr/bin/env python3
"""[wipe]: the raster wipe alone (poc/wipe, build/wipe.xpr) on konCePCja: 100 frames in a row (every picture, from where the
cart is when the test starts, round), each line as the model has it (kgen.py's want(): wipe.py's pictures, the swept strips
all band); nothing outside the window but the border's black (so no sprite shows over the border); one picture a frame.
[wipe-demo] (`demo`): the same in the demo (build/welcome.xpr, welcome.asm's WIPE): the purple to the tick before WSTART, picture
k in the frame after tick WSTART + k, the band to frame 124, white at 125, 0x111 darker a frame, black at 140 (the starfield's
SBLACK); the purple setup done before WSTART; the tick one a frame throughout.
Skipped (still VERIFIED, with a note) without the emulator or a build.

    tools/build_wipe.sh && tools/test_wipe.py        KEEP=FOLDER: the pictures that are wrong
    tools/build_welcome.sh && tools/test_wipe.py demo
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

sys.path.insert(0, str(ROOT / "poc/wipe"))
from PIL import Image  # noqa: E402

X0, Y0 = 48, 8                                          # the window's (0, 0) in the emulator's screen: 2 x 2 pixels each
PAPER, BAND = (0x33, 0x00, 0x66), (0x66, 0x66, 0xEE)    # the Amiga's 0x306 and 0x66E


def models():
    import kgen
    out = []
    for k in range(kgen.NPIC):
        im = Image.new("RGB", (352, 256))
        im.putdata([BAND if p else PAPER for row in kgen.want(k) for p in row])
        out.append(im)
    return out


def look(shot):
    """the window as 352 x 256, or None if anything outside it is not the border's black, or it is not in 2 x 2 pixels"""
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


def judge(im, want, k):
    """'' if the picture is the model's k, else what is wrong"""
    if im is None:
        return "something outside the window, or not in 2 x 2 pixels"
    if im.tobytes() == want[k].tobytes():
        return ""
    a, b = im.load(), want[k].load()
    lines = sorted({y for y in range(256) for x in range(352) if a[x, y] != b[x, y]})
    return f"{len(lines)} lines are wrong, the first {lines[:6]}"


def flat(shot):
    """the window's one colour (nothing else on the screen but black), or None"""
    im = Image.open(shot).convert("RGB")
    out = im.copy()
    out.paste((0, 0, 0), (X0, Y0, X0 + 704, Y0 + 512))
    if out.getbbox():
        return None
    cols = im.crop((X0, Y0, X0 + 704, Y0 + 512)).getcolors()
    return cols[0][1] if cols and len(cols) == 1 else None


def run_demo(cmd):
    """the kcrun.py probe: the demo"""
    s = {k: int(v, 16) for k, v in re.findall(r"^(\w+): EQU 0x([0-9A-F]+)$", (BUILD / "welcome/welcome.sym").read_text(), re.M)}
    word = lambda a: int.from_bytes(bytes.fromhex(cmd(f"mem read 0x{a:04X} 2 --view=ram").split()[1]), "little")
    ws, sb = s["WSTART"], s["SBLACK"]
    want = models()
    bad, shot, good = [], pathlib.Path(tempfile.mkdtemp()) / "s.png", 0
    while word(s["tick"]) < ws - 30:
        cmd("step frame 20")
    last = word(s["tick"])
    while last < ws - 6:
        cmd("step frame 1")
        last = word(s["tick"])
    if word(s["wpdone"]) >= ws - 1:
        bad.append(f"the purple's setup done at tick {word(s['wpdone'])}, not before {ws - 1}")
    while last < sb + 3:
        cmd("step frame 1")
        now = word(s["tick"])
        if now != last + 1:
            bad.append(f"from tick {last} to {now} in a frame")
        last = now
        t = now - 1                                     # the frame shown: set up when the tick became now - 1
        k = t - ws
        cmd(f"screenshot {shot}")
        if 0 <= k < len(want):
            why = judge(look(shot), want, k)
        else:
            m = k - len(want) - 25
            exp = PAPER if k < 0 else BAND if m < 0 else (0, 0, 0) if m >= 15 else (0x11 * (15 - m),) * 3
            got = flat(shot) if t < sb else (0, 0, 0) if not Image.open(shot).convert("RGB").getbbox() else None
            why = "" if got == exp else f"the window {got}, not {exp}"
        if why:
            bad.append(f"at tick {t} (frame {k}): {why}")
        else:
            good += 1
    print(f"  {good} frames as they should be, from tick {ws - 5} to {sb + 2}")
    if shot.exists():
        shot.unlink()
    shot.parent.rmdir()
    for b in bad[:30]:
        print("  " + b)
    print("[wipe-demo] DIVERGED" if bad else "[wipe-demo] VERIFIED")


def run(cmd):
    """the kcrun.py probe"""
    if os.environ.get("WIPE_DEMO"):
        return run_demo(cmd)
    s = {k: int(v, 16) for k, v in re.findall(r"^(\w+): EQU 0x([0-9A-F]+)$", (BUILD / "wipe/wpoc.sym").read_text(), re.M)}
    word = lambda a: int.from_bytes(bytes.fromhex(cmd(f"mem read 0x{a:04X} 2 --view=ram").split()[1]), "little")
    want = models()
    bad, shot, good = [], pathlib.Path(tempfile.mkdtemp()) / "s.png", 0
    cmd("step frame 8")
    last = word(s["wtick"])
    for _ in range(len(want)):
        cmd("step frame 1")
        now = word(s["wtick"])
        if now != last + 1:
            bad.append(f"from tick {last} to {now} in a frame")
        last = now
        k = (word(s["wpic"]) - 1) % len(want)           # (the next picture is made ready in the border after the lines)
        cmd(f"screenshot {shot}")
        im = look(shot)
        why = judge(im, want, k)
        if not why:
            good += 1
            continue
        bad.append(f"picture {k}: {why}")
        if os.environ.get("KEEP") and im is not None:
            im.save(f"{os.environ['KEEP']}/wipe{k}.png")
    print(f"  {good} pictures as the model has them")
    if shot.exists():
        shot.unlink()
    shot.parent.rmdir()
    for b in bad[:30]:
        print("  " + b)
    print("[wipe] DIVERGED" if bad else "[wipe] VERIFIED")


if __name__ == "__main__":
    demo = sys.argv[1:] == ["demo"]
    tag, xpr = ("[wipe-demo]", BUILD / "welcome.xpr") if demo else ("[wipe]", BUILD / "wipe.xpr")
    kcdir = pathlib.Path(os.environ.get("KCDIR", str(ROOT / "tools/emu/konCePCja")))
    if not (kcdir / "koncepcja").exists() and not os.environ.get("KCBIN") or not xpr.exists():
        print(f"{tag} VERIFIED (skipped: no emulator or no {xpr.relative_to(ROOT)})")
        sys.exit(0)
    env = dict(os.environ, WIPE_DEMO="1") if demo else None
    r = subprocess.run([sys.executable, str(ROOT / "tools/emuharness/kcrun.py"), str(xpr), __file__],
                       timeout=3000, capture_output=True, text=True, env=env)
    print(r.stdout + r.stderr, end="")
    sys.exit(0 if f"{tag} VERIFIED" in r.stdout else 1)
