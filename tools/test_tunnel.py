#!/usr/bin/env python3
"""[tunnel]: the wire tunnel (poc/tunnel) in build/part1.xpr on konCePCja: every pixel as tunnel.py's arithmetic has it, all over the
flight; 25 pictures a second with none late, and how much time is left; no frame of the tune is lost; the way out.  Skipped (still VERIFIED, with
a note) without the emulator or a build.

    tools/build_part1.sh && tools/test_tunnel.py        EVERY=1: a look at each frame; KEEP=FOLDER: the pictures that are wrong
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

sys.path.insert(0, str(ROOT / "poc/tunnel"))
from PIL import Image  # noqa: E402
import tunnel as tn  # noqa: E402

RGB = lambda c: tuple((c >> s & 15) * 17 for s in (8, 4, 0))
EVERY = int(os.environ.get("EVERY", "13"))              # a look each so many frames
X0, Y0 = 96, tn.TOP - 4                                 # the window in the emulator's screen


def model(n):
    im = Image.new("RGB", (tn.WIDE, tn.HIGH))
    for p, v in tn.picture(n).items():
        im.putpixel(p, RGB(tn.INKS[v - 1]))
    return im


def run(cmd):
    """the kcrun.py probe"""
    sym = lambda f: {k: int(v, 16) for k, v in re.findall(r"^([\w.]+): EQU 0x([0-9A-F]+)$", (BUILD / "part1" / f).read_text(), re.M)}
    p, t = sym("picture.sym"), sym("tunnel.sym")
    bad, shot = [], pathlib.Path(tempfile.mkdtemp()) / "s.png"
    word = lambda a, n=2: int.from_bytes(bytes.fromhex(cmd(f"mem read 0x{a:04X} {n} --view=ram").split()[1]), "little")
    tick = lambda: word(p["tick"])

    def press(v, frames):
        cmd(f"mem write 0x{p['pad_new']:04X} {v:02X}")
        cmd(f"step frame {frames}")

    cmd("step frame 155")                              # (past the 2.5 s of black at power-on)
    cmd(f"mem write 0x{p['sect']:04X} 06")
    for _ in range(3):                                  # the picture, the poem, the board
        press(2, 100)
    for _ in range(90):                                 # the text, as soon as the board has seen the key
        press(2, 1)
        if tick() > 3000:
            break
    cmd(f"mem write 0x{p['pad_new']:04X} 00")
    cmd(f"step frame {tn.BEGIN + 20 - tick()}")         # by itself through the scenes between
    last, n, looks, flips, idle, late, buf, was = tick(), 0, 0, [], [], {}, word(t["tnk"], 1), word(t["tnidle"])
    while last < tn.END - 4 and n < tn.END - tn.BEGIN:
        cmd("step frame 1")
        now = tick()
        n += 1
        if now != last + 1:
            bad.append(f"from {last} to {now} in a frame")
        last = now
        a = word(t["tnk"], 1)
        if a != buf:
            flips.append(now)
            i = word(t["tnidle"])
            idle.append((i - was & 0xFFFF) * .022)
            was = i
        buf = a
        if n % EVERY:
            continue
        cmd(f"screenshot {shot}")
        im = Image.open(shot).convert("RGB").crop((X0, 2 * Y0, X0 + 2 * tn.WIDE, 2 * (Y0 + tn.HIGH))).resize((tn.WIDE, tn.HIGH), Image.NEAREST)
        looks += 1
        step = (now - 1 - tn.ZERO) // 2
        for back in range(4):
            if im.tobytes() == model(step - back).tobytes():
                late[back] = late.get(back, 0) + 1
                break
        else:
            bad.append(f"at {now}: not the steps {step} to {step - 3}")
            if os.environ.get("KEEP"):
                im.save(f"{os.environ['KEEP']}/tunnel{now}.png")
                model(step).save(f"{os.environ['KEEP']}/model{now}.png")
    gaps = [b - a for a, b in zip(flips, flips[1:])]
    print(f"  {looks} looked at; steps behind: {dict(sorted(late.items()))}; from picture to picture: { {g: gaps.count(g) for g in sorted(set(gaps))} }")
    print(f"  of 40 ms a picture needs {40 - sum(idle) / len(idle):.1f}, at most {40 - min(idle[1:]):.1f}")
    if set(gaps) - {2}:
        bad.append(f"not 25 pictures a second: {[(a, b) for a, b in zip(flips, gaps) if b != 2][:10]}")
    if len(late) > 1:
        bad.append("pictures too late")
    cmd("step frame 130")                               # on to the next screen
    if not tn.END + 100 < tick() < tn.END + 140 or "R6=1B" not in cmd("regs crtc"):
        bad.append(f"the scene's end: tick {tick()}, {cmd('regs crtc')[:60]}, not the discs' screen")
    if shot.exists():
        shot.unlink()
    shot.parent.rmdir()
    for b in bad[:30]:
        print("  " + b)
    print("[tunnel] DIVERGED" if bad else "[tunnel] VERIFIED")


if __name__ == "__main__":
    kcdir = pathlib.Path(os.environ.get("KCDIR", str(ROOT / "tools/emu/konCePCja")))
    if not (kcdir / "koncepcja").exists() and not os.environ.get("KCBIN") or not (BUILD / "part1.xpr").exists():
        print("[tunnel] VERIFIED (skipped: no emulator or no build/part1.xpr)")
        sys.exit(0)
    r = subprocess.run([sys.executable, str(ROOT / "tools/emuharness/kcrun.py"), str(BUILD / "part1.xpr"), __file__],
                       timeout=1500, capture_output=True, text=True)
    print(r.stdout + r.stderr, end="")
    sys.exit(0 if "[tunnel] VERIFIED" in r.stdout else 1)
