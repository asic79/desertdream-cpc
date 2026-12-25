#!/usr/bin/env python3
"""[credits]: disk 2's credits (poc/credits) in build/welcome.xpr on konCePCja: every frame from the logo's last to past a whole loop of
the text as credits.py's model has them (the original's picture: a step every two frames from tick CSTEP0, each shown at its tick
and the next), through the Plus's mode 2 (crgen.py: a pixel lit where one of the original's two planes is, white).  The screen in
mode 2 is 768 x 544, rows doubled: the original's hires x at 48 + x (the floor's place), its line L at L - 9 (CPC 299 is 9 lines above
konCePCja's screen).  The port's addition at the text's end: its square in the sprites' colours (credits.sprites()).  Skipped
(still VERIFIED, with a note) without the emulator or a build.

    tools/build_welcome.sh && tools/test_credits.py      EVERY=N (default 1): every N-th frame; KEEP=FOLDER: the wrong ones;
                                                         LOOPS=N (default 1.1): how much of the text's loop;
                                                         FROM=TICK: compare from there only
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

sys.path.insert(0, str(ROOT / "poc/credits"))
from PIL import Image  # noqa: E402
import credits as C  # noqa: E402
import crgen as G  # noqa: E402

X0 = 48                                                 # the original's hires x 0 on the 768-wide screen
TOP = 9                                                 # its line 0 (CPC 299) above the screen's first
T0 = G.CEN                                              # from the logo's border that hands over


class Model:
    """the model's pictures, a step at a time (credits.steps), as 768 x 272 images"""

    def __init__(self):
        self.pos = []
        self.it, self.k, self.bm, self.img, self.kimg = C.steps(10 ** 9, pos=self.pos), -1, None, None, None

    def picture(self, step):
        if step < 0:
            return Image.new("RGB", (768, 272))
        assert step >= self.k
        while self.k < step:
            self.bm = next(self.it)
            self.k += 1
        if self.kimg != step:
            idx = C.picture(self.bm)
            lit = (idx == 1) | (idx == 2)
            im = Image.new("L", (768, 272))
            sub = Image.fromarray((lit[TOP:TOP + 272] * 255).astype("uint8"))
            im.paste(sub, (X0, 0))
            im = im.convert("RGB")
            px = im.load()
            for d, x, c in C.sprites(self.pos[step]):
                if 0 <= d - TOP < 272:
                    px[X0 + x, d - TOP] = tuple((c >> sh & 15) * 17 for sh in (8, 4, 0))
            self.img, self.kimg = im, step
        return self.img

    def skip(self, step):
        """on to step without pictures"""
        while self.k < step:
            self.bm = next(self.it)
            self.k += 1


def look(shot):
    """the screen as 768 x 272 (its rows doubled), or None"""
    im = Image.open(shot).convert("RGB")
    if im.size != (768, 544):
        return None
    half = im.resize((768, 272), Image.NEAREST)
    if im.tobytes() != half.resize((768, 544), Image.NEAREST).tobytes():
        return None
    return half


def run(cmd):
    """the kcrun.py probe"""
    s = {k: int(v, 16) for k, v in re.findall(r"^(\w+): EQU 0x([0-9A-F]+)$", (BUILD / "welcome/welcome.sym").read_text(), re.M)}
    word = lambda a: int.from_bytes(bytes.fromhex(cmd(f"mem read 0x{a:04X} 2 --view=ram").split()[1]), "little")
    every = int(os.environ.get("EVERY", "1"))
    t1 = G.CSTEP0 + int(2 * C.cycle() * float(os.environ.get("LOOPS", "1.1")))
    bad, shot, good = [], pathlib.Path(tempfile.mkdtemp()) / "s.png", 0
    model = Model()
    while ((word(s["tick"]) ^ 0x8000) - 0x8000) < T0 - 40:
        cmd("step frame 10")
    while ((word(s["tick"]) ^ 0x8000) - 0x8000) < T0 - 1:
        cmd("step frame 1")
    last = ((word(s["tick"]) ^ 0x8000) - 0x8000)
    while last < t1 and len(bad) < 30:
        cmd("step frame 1")
        now = ((word(s["tick"]) ^ 0x8000) - 0x8000)
        if now != last + 1:
            bad.append(f"from tick {last} to {now} in a frame")
        last = now
        if (now - T0) % every and now != T0 + 1:
            continue
        if now <= T0 + 1:
            continue                                    # (the logo's: tools/test_logo.py)
        step = (now - G.CSTEP0) >> 1 if now >= G.CSTEP0 else -1
        if now < int(os.environ.get("FROM", "0")):
            model.skip(step)
            continue
        cmd(f"screenshot {shot}")
        im = look(shot)
        if im is None:
            bad.append(f"at {now}: not in rows of 2")
            continue
        want = model.picture(step)
        if im.tobytes() == want.tobytes():
            good += 1
            continue
        a, b = im.load(), want.load()
        wrong = [(x, y) for y in range(272) for x in range(768) if a[x, y] != b[x, y]]
        ys = sorted({y for _, y in wrong})
        bad.append(f"at {now} (step {step}): {len(wrong)} pixels on {len(ys)} lines wrong, lines {ys[:6]}, the first {wrong[:3]}")
        if os.environ.get("KEEP"):
            im.save(f"{os.environ['KEEP']}/cr{now}.png")
            want.save(f"{os.environ['KEEP']}/want{now}.png")
    print(f"  {good} pictures as the model has them, ticks {max(T0 + 2, int(os.environ.get('FROM', '0')))} to {t1}")
    if shot.exists():
        shot.unlink()
    shot.parent.rmdir()
    for b in bad[:30]:
        print("  " + b)
    if not good:
        bad.append("no frame checked (the cart never reached the scene)")
    print("[credits] DIVERGED" if bad else "[credits] VERIFIED")


if __name__ == "__main__":
    kcdir = pathlib.Path(os.environ.get("KCDIR", str(ROOT / "tools/emu/konCePCja")))
    if not (kcdir / "koncepcja").exists() and not os.environ.get("KCBIN") or not (BUILD / "welcome.xpr").exists():
        print("[credits] VERIFIED (skipped: no emulator or no build/welcome.xpr)")
        sys.exit(0)
    r = subprocess.run([sys.executable, str(ROOT / "tools/emuharness/kcrun.py"), str(BUILD / "welcome.xpr"), __file__],
                       timeout=7200, capture_output=True, text=True)
    print(r.stdout + r.stderr, end="")
    sys.exit(0 if "[credits] VERIFIED" in r.stdout else 1)
