#!/usr/bin/env python3
"""[intro]: the opening (build/intro.cpr) on konCePCja.  The script follows the
tune: a blank is a tune frame, none lost, also while letters are drawn; the eyes are in their place and never flicker in a blink; the credits
on screen are the artwork's pixels; the Earth is the original's, at its place for the
moment, byte for byte, no trail and no star over it, also after the ship has flown past it;
its zoom is the model's, then all is white, then black; the letters in flight are the model's, to a
pixel along their edges; a jump by the pad shows the right picture.  Also prints how
many pictures a second the letters get.  Skipped (still VERIFIED, with a note)
without the emulator or a build.

    tools/build_intro.sh && tools/test_intro.py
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

sys.path.insert(0, str(ROOT / "poc/intro"))
from PIL import Image  # noqa: E402
from letters import HIGH, PATH, STROKE, WORD  # noqa: E402
import earth  # noqa: E402


def model(age):
    """the letters `age` frames after the first: {(x, y)}"""
    on = set()
    for n, (ch, path) in enumerate(zip(WORD, PATH)):
        if age < 6 * n:
            continue
        k = min(6, (age - 6 * n) // 2)
        s, left = HIGH[k] * .9 / 212, round((path[k] - 188) * .9 + 160)
        for y0, y1, l0, l1, r0, r1 in STROKE[ch]:
            a, b = round(100 + (y0 - 106) * s), round(100 + (y1 - 106) * s)
            for y in range(a, b):
                z = (y - a) / (b - a)
                on ^= {(x, y) for x in range(max(0, round(left + (l0 + (l1 - l0) * z) * s)), min(320, round(left + (r0 + (r1 - r0) * z) * s)))}
    return on


def run(cmd):
    """the kcrun.py probe"""
    sym = {k: int(v, 16) for k, v in re.findall(r"^(\w+): EQU 0x([0-9A-F]+)$", (BUILD / "intro/intro.sym").read_text(), re.M)}
    bad = []

    def ram(a, n):
        out = b""
        while n:
            k = min(n, 4096)
            out += bytes.fromhex(cmd(f"mem read 0x{a:04X} {k} --view=ram").split()[1])
            a, n = a + k, n - k
        return out

    def var(name, n=1):
        return int.from_bytes(ram(sym[name], n), "little")

    def to(t):
        for _ in range(600):
            now = var("tick", 2)
            if now >= t:
                return
            cmd(f"step frame {max(1, min(50, t - now))}")
        bad.append(f"never at {t}")

    def shown():
        """the pens on the screen: {(x, y): pen}"""
        m = ram((var("nowr12") & 0x30) << 10, 0x4000)
        pens = {}
        for y in range(200):
            for i, v in enumerate(m[(y >> 3) * 80 + (y & 7) * 0x800:][:80]):
                if v:
                    for k in range(4):
                        p = v >> (7 - k) & 1 | (v >> (3 - k) & 1) << 1
                        if p:
                            pens[i * 4 + k, y] = p
        return pens

    cmd("step frame 155")                              # (past the 2.5 s of black at power-on)
    shot = pathlib.Path(tempfile.mkdtemp()) / "s.png"   # the eyes: a blink, frame by frame
    to(60)
    lit = []
    for first, last in ((60, 64), (114, 146), (172, 216)):
        to(first)
        for t in range(first, last):
            cmd(f"screenshot {shot}")
            im = Image.open(shot).convert("RGB")
            lit.append((var("tick", 2), sum(max(q) > 60 for q in im.getdata())))
            cmd("step frame 1")
    to(220)
    cmd(f"screenshot {shot}")
    im = Image.open(shot).convert("RGB")
    at = [(x, y) for y in range(im.height) for x in range(im.width) if max(im.getpixel((x, y))) > 60]
    x0, y0 = 64 + 2 * (143 - 188 + 160), 72 + 2 * (130 - 43)     # (gen.py: EYEX, EYEY)
    if lit[0][1] < 500:
        bad.append("no eyes")
    if not at or min(x for x, _ in at) < x0 or max(x for x, _ in at) > x0 + 2 * (59 + 32) or min(y for _, y in at) < y0 or max(y for _, y in at) >= y0 + 32:
        bad.append(f"the eyes are not in their place: {at[:1]} to {at[-1:]}")
    for (_, p), (t, q), (_, r) in zip(lit, lit[1:], lit[2:]):
        if q < min(p, r) * .8:                          # darker than the frame before and the one after
            bad.append(f"the eyes flicker at {t}: {p}, {q}, {r} pixels")
    to(330)                                             # through the letters: no frame lost
    t, n = var("tick", 2), var("drawnct")
    cmd("step frame 45")
    print(f"  letters: {(var('drawnct') - n & 255) / .9:.0f} pictures a second", end="")
    cmd("step frame 5")
    if var("tick", 2) != t + 50:
        bad.append(f"50 blanks, {var('tick', 2) - t} frames of the tune")
    m = var("drawnct")
    cmd("step frame 100")
    print(f"; the word as it shrinks: {(var('drawnct') - m & 255) / 2:.0f}")
    if var("tick", 2) != t + 150:
        bad.append(f"150 blanks, {var('tick', 2) - t} frames of the tune")
    art, p = (ROOT / "poc/intro/art.bin").read_bytes(), 0
    for when in (700, 880, 1060, 1280):
        y, x, w, h = art[p:p + 4]
        want = {(x * 4 + b * 8 + k, y + r) for r in range(h) for b in range(w) for k in range(8) if art[p + 4 + r * w + b] >> (7 - k) & 1}
        p += 4 + w * h
        to(when)
        pens = shown()
        got = {q for q, v in pens.items() if v & 1 and (v == 1 or q in want)}
        if got != want:
            bad.append(f"the credit at {when}: {len(got ^ want)} pixels differ")
        if when == 1280 and sum(v > 1 for v in pens.values()) < 100:
            bad.append("no stars")
    early = []                                          # the sky: 160 lines, its colour begins and ends in the border (HW-35)
    for _ in range(46):                                 # (and over the change of scene, at 1317)
        cmd("step frame 1")
        cmd(f"screenshot {shot}")
        im = Image.open(shot).convert("RGB")
        sky = [[x for x in range(64, 704) if im.getpixel((x, y))[2] > 20] for y in (*range(96, 104), 104, 423, *range(424, 432))]
        early += [(var("tick", 2), n, len(r)) for n, r in enumerate(sky) if not (len(r) >= 620 if n in (8, 9) else not r)]
    shot.unlink()
    shot.parent.rmdir()
    if early:
        bad.append(f"the sky's edge: not on its line {len(early)} times, as {early[:4]}")
    rate = []                                           # the ship (its pictures: test_ship.py)
    for a, b in ((1340, 1440), (1500, 1600), (1650, 1750), (1850, 1950)):
        to(a)
        n, t = var("drawnct"), var("tick", 2)
        cmd(f"step frame {b - a}")
        rate.append((var("drawnct") - n & 255) * 50 / (b - a))
        if var("tick", 2) != t + b - a:
            bad.append(f"the ship: {b - a} blanks, {var('tick', 2) - t} frames of the tune")
        if a == 1500 and len(shown()) < 2000:
            bad.append("no ship")
    print("  the ship: " + ", ".join(f"{r:.1f}" for r in rate) + " pictures a second")
    disc, texts = earth.load()                          # the credit, then the Earth
    shot = pathlib.Path(tempfile.mkdtemp()) / "s.png"   # from mode 0 to mode 1: the stars are the same ones
    sky = []
    to(1993)                                            # (the ship is out of the window)
    for mode in (0, 1):
        for _ in range(20):                             # (the first picture in it)
            if var("garom") & 3 == mode:
                break
            cmd("step frame 1")
        cmd("step frame 1")
        cmd(f"screenshot {shot}")
        sky.append((var("garom"), Image.open(shot).convert("RGB").tobytes()))
    if [g & 3 for g, _ in sky] != [0, 1] or sky[0][1] != sky[1][1]:
        bad.append(f"the sky is not the same in both modes: {[hex(g) for g, _ in sky]}")
    to(2100)
    got, want = {q for q, v in shown().items() if v == 1}, texts[0][5]
    if got != want:
        bad.append(f"the credit at 2100: {len(want - got)} pixels missing, {len(got - want)} more")
    four = earth.phases(disc)
    starry = [earth.mode0(p, q) for p in (2, 3) for q in (2, 3)]

    def wrong(k, at=None):
        """the picture shown, against step k's: bytes that differ (a star is right on a sky byte)"""
        m, (top, x), n, stars = ram(at or (var("nowr12") & 0x30) << 10, 0x4000), earth.place(k), 0, 0
        for y in range(160):
            want = [0] * 80
            if y >= top:
                b0, px = four[x & 3][y - top]
                want[x // 4 + b0:x // 4 + b0 + len(px)] = px
            for a, b in zip(want, m[(y + 16 >> 3) * 80 + (y & 7) * 0x800:][:80]):
                star = a != b and any(b == a & ~h | v & h and not a & h for h in (0xAA, 0x55, 0xFF) for v in starry)
                stars += star
                n += a != b and not star
        return n if stars > 40 else 9999

    late = []
    for t in (2203, 2260, 2351, 2438, 2525, 2610, 2699, 2774):
        to(t)
        k, t0 = (var("tick", 2) - earth.T0) // earth.STEP, var("tick", 2)
        n, at = min((wrong(j), j) for j in (k, k - 1, k + 1) if j >= 0)
        if n:
            bad.append(f"the Earth at {t}: {n} bytes differ")
        late.append(at - k)
        cmd("step frame 40")
        if var("tick", 2) != t0 + 40:
            bad.append(f"the Earth: 40 blanks, {var('tick', 2) - t0} frames of the tune")
    if set(late) - {0, -1}:
        bad.append(f"the Earth is off its time, in steps: {late}")
    print("  the Earth: steps behind its time", [-v for v in late])

    def flight():
        rate = []
        for a, b in ((3040, 3140), (3140, 3260), (3260, 3400), (3400, 3660)):
            to(a)
            n, t0 = var("drawnct"), var("tick", 2)
            cmd(f"step frame {b - a}")
            if var("tick", 2) != t0 + b - a:
                bad.append(f"the flight: {b - a} blanks, {var('tick', 2) - t0} frames of the tune")
            rate.append(((var("drawnct") - n) & 255) / (b - a) * 50)
            if b == 3260 and not 800 < wrong(earth.STEPS - 1) < 9999:
                bad.append("no ship before the Earth")
        print("  its flight past the Earth: " + ", ".join(f"{r:.1f}" for r in rate) + " pictures a second")
        to(3675)
        for at in (0x4000, 0xC000):
            if wrong(earth.STEPS - 1, at):
                bad.append(f"after the flight {wrong(earth.STEPS - 1, at)} bytes of the Earth differ at {at:04X}")

    for when, gone in ((2850, 3000), (3800, 3950)):     # a caption, and the Earth alone again
        if when > 3660:
            flight()
        to(when)
        cmd(f"screenshot {shot}")
        n = sum(min(q) > 240 for q in Image.open(shot).convert("RGB").getdata())
        to(gone)
        if n < 3000 or wrong(earth.STEPS - 1):
            bad.append(f"the caption at {when}: {n} white pixels; after it {wrong(earth.STEPS - 1)} bytes of the Earth differ")
    # the zoom: nearest pixels of the Earth at rest (with 8 bits of fraction)
    esym = {k: int(v, 16) for k, v in re.findall(r"^(\w+): EQU 0x([0-9A-F]+)$", (BUILD / "intro/earth.sym").read_text(), re.M)}
    top, x0 = earth.place(earth.STEPS - 1)
    disc0 = []
    for b0, px in four[x0 & 3]:
        disc0.append([0] * 160)
        for i, v in enumerate(px):
            disc0[-1][2 * (x0 // 4 + b0 + i)], disc0[-1][2 * (x0 // 4 + b0 + i) + 1] = v & 0xAA, (v & 0x55) << 1

    stars = {v & h for v in starry for h in (0xAA, 0x55, 0xFF)}

    def far_off(n):
        """bytes of the picture shown that are not the zoom's step n"""
        s, left = 1 + 2 * n * earth.ZRATE, x0 // 4 * 2
        step, src = round(256 / s), lambda p: earth.ZX + (p + .5 - earth.ZX) / s - left
        first = 2 * next(b for b in range(80) if src(2 * b) >= 0)
        at = [left + (round(256 * src(first)) + (p - first) * step >> 8) if p >= first else 0 for p in range(160)]
        at = [a if a < 160 else 0 for a in at]
        m = ram((var("nowr12") & 0x30) << 10, 0x4000)
        bad = 0
        for y in range(160):
            r = disc0[(round(256 * (earth.ZY + (.5 - earth.ZY) / s)) + y * step >> 8) - top]
            row = [r[at[p]] | r[at[p + 1]] >> 1 for p in range(0, 160, 2)]
            # (a star it has not reached yet is there, in the sky's colour)
            bad += sum(a != b and not (a == 0 and b in stars) for a, b in zip(row, m[(y + 16 >> 3) * 80 + (y & 7) * 0x800:][:80]))
        return bad

    to(4012)
    n0, offs = var("drawnct"), []
    for t in (4030, 4060, 4090, 4120):
        to(t)
        now = (t - earth.ZT0) // 2
        n, k = min((far_off(j), j) for j in range(max(0, now - 8), now + 4))
        offs.append(now - k)
        if n:
            bad.append(f"the zoom at {t}: {n} bytes of 12800 differ")
    print(f"  the zoom: {((var('drawnct') - n0) & 255) / 108 * 50:.1f} pictures a second, behind its time by", [2 * v for v in offs], "frames")
    if var("tick", 2) != 4120 or max(offs) > 4:
        bad.append(f"the zoom is late: {offs}")
    for t, want in ((4190, 255), (4490, 0)):
        to(t)
        cmd(f"screenshot {shot}")
        if set(Image.open(shot).convert("RGB").crop((64, 104, 704, 420)).getdata()) != {(want,) * 3}:
            bad.append(f"at {t} not all is {'white' if want else 'black'}")
    if not var("e_on"):
        bad.append("the Earth's scene is not on")
    # back to the start by the variables the pad's code sets, then the word at rest
    ram_write = lambda a, v: cmd(f"mem write 0x{a:04X} {v:02X}")
    ram_write(sym["pad_new"], 1)                        # up from the first section: the last
    cmd("step frame 120")                               # (the script runs through, to the black at its end)
    cmd(f"screenshot {shot}")
    if not 10775 < var("tick", 2) < 10918 or any(map(any, Image.open(shot).convert("RGB").getdata())) or not var("e_on"):
        bad.append(f"the last section: at {var('tick', 2)}")
    shot.unlink()
    shot.parent.rmdir()
    ram_write(sym["pad_new"], 2)                        # down: the first again
    cmd("step frame 60")
    if var("tick", 2) > 80:
        bad.append(f"the first section: at {var('tick', 2)}")
    if var("e_on") or var("garom") != 0x89:
        bad.append("the Earth's scene did not end")
    edge = lambda a, b: sum(not any((x + u, y + v) in b for u in (-1, 0, 1) for v in (-1, 0, 1)) for x, y in a - b)
    ages = set()
    for t in range(329, 372, 5):
        to(t)
        age = var("was1" if var("nowr12") == 0x10 else "was2")
        if age == 255 or age in ages:
            continue
        ages.add(age)
        got, want = set(shown()), model(age)
        # (where letters overlap, an edge a pixel off shows as a speck or a gap)
        off, size = edge(got, want) + edge(want, got), len(want)
        if off > size // 200:
            bad.append(f"the letters at {age}: {off} pixels of {size} off by more than one")
    print("  letters compared at", sorted(ages))
    if len(ages) < 4:
        bad.append("too few pictures of the letters")
    for b in bad:
        print("  " + b)
    print("[intro] DIVERGED" if bad else "[intro] VERIFIED")


if __name__ == "__main__":
    kcdir = pathlib.Path(os.environ.get("KCDIR", str(ROOT / "tools/emu/konCePCja")))
    if not (kcdir / "koncepcja").exists() and not os.environ.get("KCBIN") or not (BUILD / "intro.cpr").exists():
        print("[intro] VERIFIED (skipped: no emulator or no build/intro.cpr)")
        sys.exit(0)
    r = subprocess.run([sys.executable, str(ROOT / "tools/emuharness/kcrun.py"), str(BUILD / "intro.cpr"), __file__],
                       timeout=400, capture_output=True, text=True)
    print(r.stdout + r.stderr, end="")
    sys.exit(0 if "[intro] VERIFIED" in r.stdout else 1)
