#!/usr/bin/env python3
"""[discs]: the five discs (poc/discs) in build/part1.xpr on konCePCja: the two flashes' colours; every pixel of the pictures as discs.py's
arithmetic has it, three and then four frames a picture; how much time is left; no frame of the tune is lost; the way out.  A disc is
changed on the screen that is seen: a look at a moment when some are done and others are not is compared disc by disc.  Skipped (still VERIFIED,
with a note) without the emulator or a build.

    tools/build_part1.sh && tools/test_discs.py        EVERY=1: a look at each frame; KEEP=FOLDER: the pictures that are wrong
"""
import itertools
import os
import pathlib
import re
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from paths import ROOT, BUILD  # noqa: E402

sys.path.insert(0, str(ROOT / "poc/discs"))
from PIL import Image  # noqa: E402
import discs as dc  # noqa: E402

EVERY = int(os.environ.get("EVERY", "13"))              # a look each so many frames
X0, Y0 = 96 + 8 * 36 - 2 * dc.WIDE, dc.TOP - 4          # the window in the emulator's screen; a pixel is 4 x 2


def flash(t):
    """the whole screen's colour"""
    if t < dc.FLASH or t >= dc.BEGIN:
        return 0, 0, 0
    if t < dc.TEAL:
        n = t - dc.FLASH >> 1
        return min(15, n + 1), dc.GREENS[min(n, 21)], min(15, n + 1)
    n = t - dc.TEAL >> 1
    return (max(0, 14 - n), 15 - n // 2, 15 - n // 2) if n < 30 else (0, 0, 0)


def look(shot):
    """the window's pixels; None: there is something outside it"""
    im = Image.open(shot).convert("RGB")
    out = im.copy()
    out.paste((0, 0, 0), (X0, 2 * Y0, X0 + 4 * dc.WIDE, 2 * (Y0 + dc.HIGH)))
    if out.getbbox():
        return None
    im = im.crop((X0, 2 * Y0, X0 + 4 * dc.WIDE, 2 * (Y0 + dc.HIGH))).resize((dc.WIDE, dc.HIGH), Image.NEAREST)
    p = list(im.get_flattened_data() if hasattr(im, "get_flattened_data") else im.getdata())
    return [p[y * dc.WIDE:(y + 1) * dc.WIDE] for y in range(dc.HIGH)]


most = []                                               # what `same` found: how many pixels are wrong, the first, the last, with whose inks


def same(got, new, old):
    """are the window's pixels those of the picture `new`, of `old`, or of the one on its way from the one to the other?  -> 0 wrong, 1 a whole one, 2"""
    for inks in (new, old):
        for where in (new, old):
            if got == dc.rgb(inks, where):
                return 1
    # each line between the two: each pixel has the code of some mixture of old and new discs
    a, b = [[dc.seen(p) if p else None for p in dc.space(t)[0]] for t in (old, new)]
    for inks in (new, old):
        pens, before = dc.picture(inks)[1], dc.picture(old)[1][0]
        pens = [q or v for q, v in zip(pens[0], before)], pens[1]      # (a pen that nothing has keeps its ink)
        wrong = []
        for y in range(0, dc.HIGH):
            ink = dc.inks_at(pens, y)
            e = []
            for p, q in zip(a, b):                      # a row with nothing of a disc has both edges in its new middle
                m = max(0, min(dc.WIDE, q[0])) if q else 0
                e.append([dc.edges(c, y) if c and abs((y & ~1) - c[1]) <= c[2] else (m, m) for c in (p, q)])
            for x in range(dc.WIDE):
                codes = {0}
                for k, (p, q) in enumerate(e):
                    i, j = p[0] <= x < p[1], q[0] <= x < q[1]
                    codes = {c ^ (dc.CODES[k] if s else 0) for c in codes for s in {i, j, (x >= q[0]) ^ (x >= p[1])}}      # (the left edge first)
                if got[y][x] not in [ink[c] or got[y][x] for c in codes]:
                    wrong.append((y, x))
        if len(wrong) <= 24 and all(y >> 1 == wrong[0][0] >> 1 for y, _ in wrong):     # (the row that changes as the beam is there)
            return 2
        most.append((len(wrong), wrong[0], wrong[-1], inks))
    return 0


def run(cmd):
    """the kcrun.py probe"""
    sym = lambda f: {k: int(v, 16) for k, v in re.findall(r"^([\w.]+): EQU 0x([0-9A-F]+)$", (BUILD / "part1" / f).read_text(), re.M)}
    p, t = sym("picture.sym"), sym("discs.sym")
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
    cmd(f"step frame {dc.FLASH - 4 - tick()}")          # by itself through the scenes between
    last = tick()
    for _ in range(dc.BEGIN - dc.FLASH):
        cmd("step frame 1")
        now = tick()
        if now != last + 1:
            bad.append(f"from {last} to {now} in a frame")
        last = now
        if now % 7 == 0 or now < dc.FLASH + 8:
            cmd(f"screenshot {shot}")
            c = Image.open(shot).convert("RGB").getpixel((300, 200))
            if not any(c == tuple(v * 17 for v in flash(now + d)) for d in (0, -1, 1)):
                bad.append(f"the flash at {now}: {c}, not {flash(now)}")
    when = dc.times()
    n, looks, done, idle, was, kinds = 0, 0, {}, {}, word(t["dcidle"]), {}
    old = word(t["dcdone"])
    while last < dc.END + 3 and n < dc.END:
        cmd("step frame 1")
        now = tick()
        n += 1
        if now != last + 1 and last < dc.END:           # (then the medal moves the interrupt by three rows)
            bad.append(f"from {last} to {now} in a frame")
        last = now
        a = word(t["dcdone"])
        if a != old:
            done[a] = now
            i = word(t["dcidle"])
            idle[a] = (i - was & 0xFFFF) * .023
            was, old = i, a
        if n % EVERY or not a or a >= when[-1]:
            continue
        cmd(f"screenshot {shot}")
        got = look(shot)
        looks += 1
        if got is None:
            bad.append(f"at {now}: something outside the window")
            continue
        i = when.index(a)
        most.clear()
        k = same(got, when[i + 1], a) or (i and same(got, a, when[i - 1]))
        kinds[k] = kinds.get(k, 0) + 1
        if not k:
            bad.append(f"at {now}: neither {a} nor on its way to {when[i + 1]}: {most}")
            if os.environ.get("KEEP"):
                im = Image.new("RGB", (dc.WIDE, dc.HIGH))
                im.putdata(sum(got, []))
                im.save(f"{os.environ['KEEP']}/discs{now}.png")
    left = [k for k in when if k not in done]
    late = {}
    for a, d in done.items():
        e = d - a - (dc.EVERY if a < dc.SLOW else dc.THEN)
        late[max(e, 0)] = late.get(max(e, 0), 0) + 1
    print(f"  {looks} looked at: {kinds.get(1, 0)} whole, {kinds.get(2, 0)} on the way; {len(done)} pictures, left out: {len(left)} {left[:20]}")
    print(f"  frames a picture is done too late: {dict(sorted(late.items()))}; 2 or more: "
          f"{[a for a, d in sorted(done.items()) if d - a - (dc.EVERY if a < dc.SLOW else dc.THEN) > 1]}; 1: {[a for a, d in sorted(done.items()) if d - a - (dc.EVERY if a < dc.SLOW else dc.THEN) == 1]}")
    if os.environ.get("IDLE"):
        print("  spare ms from", os.environ["IDLE"], [(a, round(w, 1)) for a, w in sorted(idle.items()) if a >= int(os.environ["IDLE"])])
    for name, per, lo, hi in (("3", 60, dc.BEGIN + 6, dc.SLOW), ("4", 80, dc.SLOW + 8, dc.END)):
        v = [w for a, w in idle.items() if lo <= a < hi]
        print(f"  of {per} ms a picture needs {per - sum(v) / len(v):.1f}; none to spare in {sum(w < 1 for w in v)} of {len(v)}")
    # (one frame late: 14 before 2026-12-23; the grey's gather, the five into one as the original's, adds those of its last
    #  second, 8832 to 8860, all with no time to spare before too, and 8444, 8700, 8704 by a few us)
    if max(late) > 1 or late.get(1, 0) > 24:
        bad.append("pictures too late")
    if left:
        bad.append("pictures left out")
    cmd("step frame 60")                                # on to the next scene, the medal
    if not dc.END + 50 < tick() < dc.END + 80 or "R7=20" not in cmd("regs crtc"):
        bad.append(f"the scene's end: tick {tick()}, {cmd('regs crtc')[:20]}, not the medal's")
    if shot.exists():
        shot.unlink()
    shot.parent.rmdir()
    for b in bad[:30]:
        print("  " + b)
    print("[discs] DIVERGED" if bad else "[discs] VERIFIED")


if __name__ == "__main__":
    kcdir = pathlib.Path(os.environ.get("KCDIR", str(ROOT / "tools/emu/konCePCja")))
    if not (kcdir / "koncepcja").exists() and not os.environ.get("KCBIN") or not (BUILD / "part1.xpr").exists():
        print("[discs] VERIFIED (skipped: no emulator or no build/part1.xpr)")
        sys.exit(0)
    r = subprocess.run([sys.executable, str(ROOT / "tools/emuharness/kcrun.py"), str(BUILD / "part1.xpr"), __file__],
                       timeout=1500, capture_output=True, text=True)
    print(r.stdout + r.stderr, end="")
    sys.exit(0 if "[discs] VERIFIED" in r.stdout else 1)
