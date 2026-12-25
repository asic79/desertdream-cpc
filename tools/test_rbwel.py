#!/usr/bin/env python3
"""[rbwel]: the rainbow cube's part in build/welcome.xpr on konCePCja: each frame from FROM (default the cube's first tick, TP0)
to TO (default the stars' end) as the models have it: the stars (poc/stars/gen.py) with the cube's sprites over them
(poc/rainbow/port.py: picture m at ticks TP0 + PER m to + PER - 1, the last staying), every pixel.  The tick must go up one a
frame, the stars' shown picture be the tick's and the cube's (rshowm) too.  A wrong frame that is a cube picture's first, and
wrong only on the cube, is marked "(first frame)".
Skipped (still VERIFIED, with a note) without the emulator or a build.

    tools/build_welcome.sh && tools/test_rbwel.py        EVERY=N: every Nth tick only   FROM=, TO=: ticks   KEEP=FOLDER: wrong ones   MAXBAD=N (30)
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
sys.path.insert(0, str(ROOT / "poc/rainbow"))
import test_stars as TS  # noqa: E402
import gen as G  # noqa: E402


def cube_over(im, pic):
    """the cube's picture drawn over the stars' (352 x 256 of our pixels)"""
    import port
    px = im.load()
    col = port.colours(pic)
    for j, row in enumerate(pic["grid"]):
        for i, s in enumerate(row):
            if s:
                c = TS.colour(col[s][j])
                for dy in (0, 1):
                    for dx in (0, 1):
                        px[port.X0 + 2 * i + dx, port.Y0 + 2 * j + dy] = c
    return im


def run(cmd):
    """the kcrun.py probe"""
    import port
    s = {k: int(v, 16) for k, v in re.findall(r"^(\w+): EQU 0x([0-9A-F]+)$", (BUILD / "welcome/welcome.sym").read_text(), re.M)}
    word = lambda a: int.from_bytes(bytes.fromhex(cmd(f"mem read 0x{a:04X} 2 --view=ram").split()[1]), "little")
    spics, tk = G.pictures(), G.ticks()
    cpics = port.pictures()
    per = s["RPERM"]
    assert per == port.PER, "build and model differ: RPICT"
    pick = lambda t: min((t - port.TP0) // per, len(cpics) - 1)
    every = int(os.environ.get("EVERY", "1"))
    first = int(os.environ.get("FROM", str(port.TP0)))
    end = int(os.environ.get("TO", str(G.TEND - 1)))   # (frame TEND - 1 ends in the next part's white: poc/balls)
    keep = os.environ.get("KEEP")
    bad, shot, good, firsts = [], pathlib.Path(tempfile.mkdtemp()) / "s.png", 0, 0
    while ((word(s["tick"]) ^ 0x8000) - 0x8000) < first - 60:
        cmd("step frame 50")
    last = ((word(s["tick"]) ^ 0x8000) - 0x8000)
    while last < first - 1:
        cmd("step frame 1")
        last = ((word(s["tick"]) ^ 0x8000) - 0x8000)
    maxbad = int(os.environ.get("MAXBAD", "30"))
    while last < end and len(bad) < maxbad:
        cmd("step frame 1")
        now = ((word(s["tick"]) ^ 0x8000) - 0x8000)
        if now != last + 1:
            bad.append(f"from tick {last} to {now} in a frame")
        last = now
        t = now - 1                                     # the frame shown
        m = (t - G.T0) // 2
        if word(s["s_shown"]) < m:
            bad.append(f"at {t}: the stars' picture {word(s['s_shown'])}, not {m}")
        if t >= port.TP0 and word(s["rshowm"]) != pick(now):
            bad.append(f"at {t}: the cube's picture {word(s['rshowm'])} ready, not {pick(now)}")
        if (t - first) % every:
            continue
        cmd(f"screenshot {shot}")
        im = TS.look(shot)
        w = TS.want(t, spics, tk)
        if t >= port.TP0:
            w = cube_over(w, cpics[pick(t)])
        if im is None:
            bad.append(f"at {t}: something outside the picture, or not in 2 x 2 pixels")
            continue
        if im.tobytes() == w.tobytes():
            good += 1
            continue
        a, b = im.load(), w.load()
        diff = [(x, y) for y in range(256) for x in range(352) if a[x, y] != b[x, y]]
        rows = sorted({(y - port.Y0) // 2 for _, y in diff})
        oncube = all(port.X0 <= x < port.X0 + 128 and port.Y0 <= y < port.Y0 + 128 for x, y in diff)
        isfirst = t >= port.TP0 and (t - port.TP0) % per == 0 and oncube
        firsts += isfirst
        bad.append(f"at {t}: {len(diff)} pixels wrong, cube rows {rows[:8]}{'...' if len(rows) > 8 else ''}"
                   f"{' (first frame)' if isfirst else ''}")
        if keep:
            im.save(f"{keep}/rbw{t}.png")
            w.save(f"{keep}/rbw{t}-want.png")
    print(f"  {good} frames as the models have them; {firsts} wrong only on a cube picture's first frame")
    if shot.exists():
        shot.unlink()
    shot.parent.rmdir()
    for b in bad[:maxbad]:
        print("  " + b)
    if not good:
        bad.append("no frame checked (the cart never reached the scene)")
    print("[rbwel] DIVERGED" if bad else "[rbwel] VERIFIED")


if __name__ == "__main__":
    xpr = BUILD / "welcome.xpr"
    kcdir = pathlib.Path(os.environ.get("KCDIR", str(ROOT / "tools/emu/konCePCja")))
    if not (kcdir / "koncepcja").exists() and not os.environ.get("KCBIN") or not xpr.exists():
        print(f"[rbwel] VERIFIED (skipped: no emulator or no {xpr.relative_to(ROOT)})")
        sys.exit(0)
    os.environ.setdefault("KONCPC_TIER", "wake")     # (the fast tier's batched lines: FINDINGS.md K4)
    r = subprocess.run([sys.executable, str(ROOT / "tools/emuharness/kcrun.py"), str(xpr), __file__],
                       timeout=6000, capture_output=True, text=True)
    print(r.stdout + r.stderr, end="")
    sys.exit(0 if "[rbwel] VERIFIED" in r.stdout else 1)
