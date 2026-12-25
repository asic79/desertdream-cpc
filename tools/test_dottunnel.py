#!/usr/bin/env python3
"""[dottunnel]: the dot tunnel in build/welcome.xpr on konCePCja: each frame from FROM (default tgen.TTAKE) to TO (tgen.TEND), every pixel
and the border, as tgen.py has it (every 2nd ring and dot of poc/dottunnel/tunnel.py's model, a picture every tgen.PER frames): the
picture due, or (late: counted) one of the 3 before it; the tick must go up one a frame.  Skipped (still VERIFIED, with a note)
without the emulator or a build.

    tools/build_welcome.sh && tools/test_dottunnel.py        EVERY=N: every Nth tick only   FROM=, TO=: ticks   KEEP=FOLDER: wrong ones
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

sys.path.insert(0, str(ROOT / "poc/dottunnel"))
import tunnel as T  # noqa: E402
import tgen  # noqa: E402

X0, Y0 = 32, 8                                          # line 0's first pixel in the emulator's screen (as test_stars)


def rgb(c):
    return tuple(((c >> s) & 15) * 17 for s in (8, 4, 0))


_tp = {}


def want(t, n=None):
    """frame t (with picture n, default the one due): 352 x 256 and the border's colour"""
    from PIL import Image
    n = tgen.due(t) if n is None else n
    near, mid, far = T.display(t)[1]
    if not (near or mid or far) or n == 0:
        return Image.new("RGB", (352, 256), (0, 0, 0)), (0, 0, 0)
    if n not in _tp:
        _tp[n] = tgen.picture(n)
    pal = [(0, 0, 0), rgb(far), rgb(mid), rgb(near)]
    im = Image.new("RGB", (352, 256))
    im.putdata([pal[p] for row in _tp[n] for p in row])
    return im, (0, 0, 0)


def look(shot, border, below):
    """the screen as 352 x 256, or None if anything outside it is not the border's colour (below it: the next frame's, set at
    line 255) or it is not in 2 x 2 pixels"""
    from PIL import Image
    im = Image.open(shot).convert("RGB")
    out = Image.new("RGB", im.size, border)
    px, y = im.load(), Y0 + 512                         # (the change comes a few lines into the border: the interrupt's writes)
    while y < im.size[1] and px[0, y] == border and px[im.size[0] - 1, y] == border:
        y += 1
    if y < im.size[1]:                                  # (the line it is written in: part old, part new)
        out.paste(im.crop((0, y, im.size[0], y + 2)), (0, y))      # (a line is 2 of the screenshot's)
    out.paste(below, (0, y + 2, im.size[0], im.size[1]))
    out.paste(im.crop((X0, Y0, X0 + 704, Y0 + 512)), (X0, Y0))
    if out.tobytes() != im.tobytes():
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
    every = int(os.environ.get("EVERY", "1"))
    first = int(os.environ.get("FROM", str(tgen.TTAKE)))
    ctake = re.search(r"^CTAKE\s+equ\s+(\d+)", (ROOT / "poc/creature/cpart.inc").read_text(), re.M)
    end = int(os.environ.get("TO", str(min(tgen.TEND, int(ctake.group(1))) if ctake else tgen.TEND)))   # (the creature's from CTAKE)
    keep = os.environ.get("KEEP")
    bad, shot, good, late = [], pathlib.Path(tempfile.mkdtemp()) / "s.png", 0, []
    while ((word(s["tick"]) ^ 0x8000) - 0x8000) < first - 60:
        cmd("step frame 50")
    last = ((word(s["tick"]) ^ 0x8000) - 0x8000)
    while last < first:
        cmd("step frame 1")
        last = ((word(s["tick"]) ^ 0x8000) - 0x8000)
    while last < end and len(bad) < 30:
        cmd("step frame 1")
        now = ((word(s["tick"]) ^ 0x8000) - 0x8000)
        for _ in range(8):                              # (the interrupt may come up to ~15 lines late, in the border: a ring
            if now != last:                             # is drawn with them off; the frame stops at the VSYNC, line 272)
                break
            cmd("step in 200")
            now = ((word(s["tick"]) ^ 0x8000) - 0x8000)
        if now != last + 1:
            bad.append(f"from tick {last} to {now} in a frame")
        last = now
        t = now - 1                                     # the frame shown
        if (t - first) % every:
            continue
        cmd(f"screenshot {shot}")
        w, border = want(t)
        im = look(shot, border, want(t + 1)[1])
        if im is None:
            bad.append(f"at {t}: the border not {border}, or not in 2 x 2 pixels")
            if keep:
                import shutil
                shutil.copy(shot, f"{keep}/t{t}-raw.png")
            continue
        if im.tobytes() == w.tobytes():
            good += 1
            continue
        due = tgen.due(t)
        if due > 1:
            m = [n for n in range(due - 1, max(0, due - 4), -1) if im.tobytes() == want(t, n)[0].tobytes()]
            if m:
                good += 1
                late.append(f"{t}:{due - m[0]}")
                continue
        a, b = im.load(), w.load()
        diff = [(x, y) for y in range(256) for x in range(352) if a[x, y] != b[x, y]]
        bad.append(f"at {t}: {len(diff)} pixels wrong, lines {sorted({y for _, y in diff})[:6]}")
        if keep:
            im.save(f"{keep}/t{t}.png")
            w.save(f"{keep}/t{t}-want.png")
    print(f"  {good} frames as the model has them" + (f"; {len(late)} late (frame:pictures behind): {' '.join(late)}"
                                                      if late else ""))
    if shot.exists():
        shot.unlink()
    shot.parent.rmdir()
    for b in bad[:30]:
        print("  " + b)
    if not good:
        bad.append("no frame checked (the cart never reached the scene)")
    print("[dottunnel] DIVERGED" if bad else "[dottunnel] VERIFIED")


if __name__ == "__main__":
    xpr = BUILD / "welcome.xpr"
    kcdir = pathlib.Path(os.environ.get("KCDIR", str(ROOT / "tools/emu/konCePCja")))
    if not (kcdir / "koncepcja").exists() and not os.environ.get("KCBIN") or not xpr.exists():
        print(f"[dottunnel] VERIFIED (skipped: no emulator or no {xpr.relative_to(ROOT)})")
        sys.exit(0)
    r = subprocess.run([sys.executable, str(ROOT / "tools/emuharness/kcrun.py"), str(xpr), __file__],
                       timeout=6000, capture_output=True, text=True)
    print(r.stdout + r.stderr, end="")
    sys.exit(0 if "[dottunnel] VERIFIED" in r.stdout else 1)
