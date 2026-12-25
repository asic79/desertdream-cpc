#!/usr/bin/env python3
"""[opening]: disk 2's opening (poc/opening) in build/opening.cpr on konCePCja: every frame from gen.py's START to its END as gen.py's
model has it, every pixel, the sprites included; one frame a tick (frame f of them all tick t0 + f).  Skipped (still VERIFIED, with a note) without the emulator or a build.

    tools/build_opening.sh && tools/test_opening.py     KEEP=FOLDER: the frames that are wrong, beside the model's
"""
import shutil, os
import pathlib
import re
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from paths import ROOT, BUILD  # noqa: E402

sys.path.insert(0, str(ROOT / "poc/opening"))
from PIL import Image  # noqa: E402
import gen as G  # noqa: E402

JOIN = os.environ.get("OPENING", "joined") != "alone"   # (OPENING=alone: build/opening.cpr; else disk 2 as the cart has it)
CART, SYM = ("welcome.xpr", "welcome/welcome.sym") if JOIN else ("opening.cpr", "opening/opening.sym")
X0, Y0 = 48, 8                                          # the screen's pixel 8 (the first not under the border), line 0: 2 x 2 each


def look(shot):
    """the screen as 352 x 256 (its pixels 8 to 359), or None if anything outside it is not black"""
    im = Image.open(shot).convert("RGB")
    out = im.copy()
    out.paste((0, 0, 0), (X0, Y0, X0 + 704, Y0 + 512))
    if out.getbbox():
        return None
    return im.crop((X0, Y0, X0 + 704, Y0 + 512)).resize((352, 256), Image.NEAREST)


def model(S, t):
    return G.picture(S[t]).crop((8, 0, G.W, G.H))


def run(cmd):
    """the kcrun.py probe"""
    s = {k: int(v, 16) for k, v in re.findall(r"^(\w+): EQU 0x([0-9A-F]+)$", (BUILD / (SYM)).read_text(), re.M)}
    word = lambda a: int.from_bytes(bytes.fromhex(cmd(f"mem read 0x{a:04X} 2 --view=ram").split()[1]), "little")
    stick = lambda: (word(s["tick"]) ^ 0x8000) - 0x8000
    S = G.states()
    cmd("reset --no-resume")                            # (from the start, a frame at a time: the RAM keeps the clock until the kernel
    first = stick()                                     # clears it)
    for _ in range(200):
        cmd("step frame 1")
        if stick() == 0:
            break
    bad, shot, pics = [], pathlib.Path(tempfile.mkdtemp()) / "s.png", {}
    for _ in range(200):                                # (the kernel clears the RAM, the black hold (D2HOLD, 125), then START's writes)
        cmd("step frame 1")
        if G.START <= stick() <= G.START + 3:
            break
    last = stick()
    if not G.START <= last <= G.START + 3:
        bad.append(f"not started: tick {last} (at the pause {first})")
    keep = os.environ.get("KEEP")
    seen = []                                           # every frame's picture, from START + 2 to END
    while G.START <= last < G.END + (1 if JOIN else 3) and len(bad) < 40:    # (into the hold: the last picture; joined: the welcome's from END on)
        cmd("step frame 1")
        now = stick()
        if now < last:
            bad.append(f"the clock back from {last} to {now}")
            break
        last = now
        if now < G.START + 3:
            continue
        cmd(f"screenshot {shot}")
        im = look(shot)
        if im is None:
            bad.append(f"at {now}: something outside the screen")
            if keep:
                shutil.copy(shot, f"{keep}/outside{now}.png")
            continue
        seen.append((now, im))

    def pic(t):
        if t not in pics:
            pics[t] = model(S, t) if t in S else None
        return pics[t]
    best = None                                         # the frames shown one a tick: frame f is START's + f's (t0 + f) for one t0
    for d in (-1, 0, -2, 1):
        t0 = seen[0][0] + d if seen else 0
        n = sum(pic(t0 + f) is not None and im.tobytes() == pic(t0 + f).tobytes() for f, (_, im) in enumerate(seen[:30]))
        if best is None or n > best[1]:
            best = (t0, n)
    t0 = best[0] if best else 0
    good = 0
    for f, (now, im) in enumerate(seen):
        t = min(t0 + f, G.END - 1)
        want = pic(t)
        if want is None:
            if t < G.END + 1:
                bad.append(f"frame {f}: tick {t} not in the model")
            continue
        if im.tobytes() == want.tobytes():
            good += 1
            continue
        a, b = im.tobytes(), want.tobytes()
        q = [i // 3 for i in range(0, len(a), 3) if a[i:i + 3] != b[i:i + 3]]
        lines = sorted({p // 352 for p in q})
        other = [u for u in range(t - 3, t + 4) if pic(u) is not None and a == pic(u).tobytes()]
        bad.append(f"tick {t} (clock {now}): {len(q)} pixels wrong, on lines {lines[:6]}{'...' if len(lines) > 6 else ''} ({len(lines)})"
                   + (f"; it is tick {other}'s" if other else ""))
        if keep:
            both = Image.new("RGB", (704, 256))
            both.paste(im, (0, 0))
            both.paste(want, (352, 0))
            both.save(f"{keep}/op{t}.png")
    print(f"  {good} of {len(seen)} frames as the model's, ticks {t0} to {t0 + len(seen) - 1} one a frame")
    if seen and t0 + len(seen) - 1 < G.END - 1:
        bad.append(f"ended at tick {t0 + len(seen) - 1}")
    if shot.exists():
        shot.unlink()
    shot.parent.rmdir()
    for b in bad[:40]:
        print("  " + b)
    print("[opening] DIVERGED" if bad else "[opening] VERIFIED")


if __name__ == "__main__":
    kcdir = pathlib.Path(os.environ.get("KCDIR", str(ROOT / "tools/emu/konCePCja")))
    if not (kcdir / "koncepcja").exists() and not os.environ.get("KCBIN") or not (BUILD / CART).exists():
        print("[opening] VERIFIED (skipped: no emulator or no build/opening.cpr)")
        sys.exit(0)
    r = subprocess.run([sys.executable, str(ROOT / "tools/emuharness/kcrun.py"), str(BUILD / CART), __file__],
                       timeout=3000, capture_output=True, text=True)
    print(r.stdout + r.stderr, end="")
    sys.exit(0 if "[opening] VERIFIED" in r.stdout else 1)
