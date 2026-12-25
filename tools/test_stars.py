#!/usr/bin/env python3
"""[stars]: disk 2's starfield (poc/stars, after the bars in build/welcome.xpr) on konCePCja: each frame from the black screen
(SBLACK) to the stars' last as gen.py's model has it, every pixel, in its tick.  Skipped (still VERIFIED, with a note) without the
emulator or a build.

    tools/build_welcome.sh && tools/test_stars.py        EVERY=N: every Nth tick only   FROM=, TO=: ticks   KEEP=FOLDER: wrong ones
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

sys.path.insert(0, str(ROOT / "poc/stars"))
from PIL import Image  # noqa: E402
import gen as G  # noqa: E402

X0, Y0 = 32, 8                                          # line 0's first pixel in the emulator's screen: 2 x 2 pixels each
SBLACK = 2365                                           # (stars.asm's without the wipe; the build's from its symbols)


def colour(c):
    return tuple(((c >> s) & 15) * 17 for s in (8, 4, 0))


def want(tick, pics, tk):
    im = Image.new("RGB", (352, 256))
    if tick in tk:
        f = G.frame(tick, pics, tk)
        im.putdata([colour(c) for row in f for c in row])
    return im


def look(shot):
    """the screen as 352 x 256, or None if anything outside it is not black, or it is not in 2 x 2 pixels"""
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
    pics, tk = G.pictures(), G.ticks()
    every = int(os.environ.get("EVERY", "1"))
    first = int(os.environ.get("FROM", s.get("SBLACK", SBLACK) + 2))
    sys.path.insert(0, str(ROOT / "poc/rainbow"))
    import port                                     # (from the cube's first picture on: tools/test_rbwel.py)
    end = int(os.environ.get("TO", min(G.T0 + len(tk), port.TP0)))
    bad, shot, good = [], pathlib.Path(tempfile.mkdtemp()) / "s.png", 0
    while ((word(s["tick"]) ^ 0x8000) - 0x8000) < first - 60:
        cmd("step frame 50")
        if ((word(s["tick"]) ^ 0x8000) - 0x8000) % 500 < 50:
            print(f"  (tick {((word(s['tick']) ^ 0x8000) - 0x8000)})", flush=True)
    last = ((word(s["tick"]) ^ 0x8000) - 0x8000)
    while last < first - 1:
        cmd("step frame 1")
        last = ((word(s["tick"]) ^ 0x8000) - 0x8000)
    late, lag = 0, {}
    while last < end and len(bad) < 30:
        cmd("step frame 1")
        now = ((word(s["tick"]) ^ 0x8000) - 0x8000)
        if now != last + 1:
            bad.append(f"from tick {last} to {now} in a frame")
        last = now
        t = now - 1                                     # the frame shown: set up when the tick became now - 1
        if t >= G.T0:
            m = (t - G.T0) // 2
            if m >= 2 and word(s["s_shown"]) < m:
                late += 1
                lag[m - word(s["s_shown"])] = lag.get(m - word(s["s_shown"]), 0) + 1
        if (t - first) % every:
            continue
        cmd(f"screenshot {shot}")
        im = look(shot)
        if im is None:
            bad.append(f"at {t}: something outside the picture, or not in 2 x 2 pixels")
            continue
        w = want(t, pics, tk)
        if im.tobytes() == w.tobytes():
            good += 1
            continue
        a, b = im.load(), w.load()
        lines = sorted({y for y in range(256) for x in range(352) if a[x, y] != b[x, y]})
        bad.append(f"at {t}: {len(lines)} lines are wrong, the first {lines[:6]}")
        if os.environ.get("KEEP"):
            im.save(f"{os.environ['KEEP']}/stars{t}.png")
            w.save(f"{os.environ['KEEP']}/want{t}.png")
    print(f"  {good} pictures as the model has them; {late} frames with the picture late {sorted(lag.items())}")
    if late:
        bad.append(f"{late} frames showed an older picture than their tick's")
    if shot.exists():
        shot.unlink()
    shot.parent.rmdir()
    for b in bad[:30]:
        print("  " + b)
    if not good:
        bad.append("no frame checked (the cart never reached the scene)")
    print("[stars] DIVERGED" if bad else "[stars] VERIFIED")


if __name__ == "__main__":
    kcdir = pathlib.Path(os.environ.get("KCDIR", str(ROOT / "tools/emu/konCePCja")))
    if not (kcdir / "koncepcja").exists() and not os.environ.get("KCBIN") or not (BUILD / "welcome.xpr").exists():
        print("[stars] VERIFIED (skipped: no emulator or no build/welcome.xpr)")
        sys.exit(0)
    os.environ.setdefault("KONCPC_TIER", "wake")     # (the fast tier's batched lines: FINDINGS.md K4)
    r = subprocess.Popen([sys.executable, "-u", str(ROOT / "tools/emuharness/kcrun.py"), str(BUILD / "welcome.xpr"), __file__],
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    import threading
    threading.Timer(6000, r.kill).start()               # (the whole run's limit, whatever it waits on)
    out = []
    for line in r.stdout:                               # (as it comes: its progress shows)
        print(line, end="", flush=True)
        out.append(line)
    r.wait()
    os._exit(0 if any("[stars] VERIFIED" in l for l in out) else 1)   # (the timer's thread need not end)
