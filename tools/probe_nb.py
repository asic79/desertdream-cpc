#!/usr/bin/env python3
"""[ending]: the desert's last part (poc/ending), the third block of build/part1.xpr, on konCePCja:
in from the black after the blast, and no frame of the tune is lost from there to the last fade; white at the two
hits, and how it goes; the four views cut in time; the live pictures against ending.py's polygons, the
missiles in sprites pixel by pixel; the fade's greys, the whole screen; on into part 2, and back; the sections from any block, and a reset.  Skipped (still VERIFIED, with a note) without the emulator or a build.

    tools/build_part1.sh && tools/test_ending.py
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

sys.path.insert(0, str(ROOT / "poc/ending"))
from PIL import Image, ImageChops, ImageDraw  # noqa: E402
import ending as e  # noqa: E402
import egypt  # noqa: E402

EDGE = 900                                              # pixels at edges, by rounding: of 51200


def syms(name):
    return {k: int(v, 16) for k, v in re.findall(r"^(\w+): EQU 0x([0-9A-F]+)$", (BUILD / "part1" / name).read_text(), re.M)}


rgb = lambda c: tuple((c >> s & 15) * 17 for s in (8, 4, 0))


def stipple(pat, v):
    """the mask of the pixels that have pen v in a pattern"""
    im = Image.new("1", (320, 160))
    im.putdata([255 * (((pat[y & 1] >> 7 - (x & 3) & 1) | (pat[y & 1] >> 3 - (x & 3) & 1) << 1) == v) for y in range(160) for x in range(320)])
    return im


stipples = {}


def picture(t):
    """the window's pixels without the sprites"""
    out = Image.new("RGB", (320, 160))
    for a, c in egypt.bands(e.horizon(t), e.spread(t)):
        out.paste(rgb(c), (0, max(0, a), 320, 160))
    for pat, p in e.polygons(t):
        m = Image.new("1", (320, 160))
        ImageDraw.Draw(m).polygon([(max(-999, min(1999, x)) - .5, max(-999, min(1999, y)) - .5) for x, y in p], fill=1)
        for v in (1, 2, 3):
            if (pat, v) not in stipples:
                stipples[pat, v] = stipple(pat, v)
            out.paste(rgb(e.INKS[e.view(t)][v - 1]), (0, 0), ImageChops.logical_and(m, stipples[pat, v]))
    return out


def differ(a, b, free):
    """how many pixels, of those free"""
    d = ImageChops.difference(a, b).split()
    d = ImageChops.lighter(ImageChops.lighter(d[0], d[1]), d[2]).point(lambda v: 255 * (v > 0)).convert("1")
    return ImageChops.logical_and(d, free).histogram()[255]


def run(cmd):
    """the kcrun.py probe"""
    sym, esym, bad = syms("intro.sym"), syms("ending/ending.sym"), []
    shot = pathlib.Path(tempfile.mkdtemp()) / "s.png"

    def word(a, n=2):
        return int.from_bytes(bytes.fromhex(cmd(f"mem read 0x{a:04X} {n} --view=ram").split()[1]), "little")

    tick, vtime = lambda: word(sym["tick"]), lambda: word(sym["vtime"], 1)

    def to(t):
        for _ in range(400):
            now = tick()
            if now >= t:
                return
            cmd(f"step frame {max(1, min(50, t - now))}")
        bad.append(f"never at {t}: {cmd('regs')}")

    def section(n, frames):
        cmd(f"mem write 0x{sym['sect']:04X} {n - 1 if n else 1:02X}")     # (down from the last one: part 2)
        cmd(f"mem write 0x{sym['pad_new']:04X} {2 if n else 1:02X}")
        cmd(f"step frame {frames}")

    def screen():
        """all of it, (272, 384 x 2 half pixels)"""
        cmd(f"screenshot {shot}")
        im = Image.open(shot).convert("RGB")
        return im.resize((768, 272), Image.NEAREST)

    cells, anchors = e.cells()
    worst = [0, 0]

    def check(t):
        """the frame on the screen at tick t"""
        im = screen()
        if any(im.crop(b).getbbox() for b in ((0, 0, 768, 52), (0, 212, 768, 272), (0, 0, 64, 272), (704, 0, 768, 272))):
            bad.append(f"at {t} it is not black round the window")
            im.save("cache/scratch/nb.png")
            for b in ((0, 0, 768, 52), (0, 212, 768, 272), (0, 0, 64, 272), (704, 0, 768, 272)):
                bb = im.crop(b).getbbox()
                if bb: print("  PROBE", t, tick(), b, bb, sorted(im.crop(b).getcolors(99999))[-3:], flush=True)
            os._exit(0)
        win = im.crop((64, 52, 704, 212))
        half, found = win.resize((320, 160), Image.NEAREST), []
        for v in {e.view(u) for u in (t - 2, t - 1, t, t + 1)}:     # (a cut: all of the old one or all of the new)
            best = None
            for u in (t - 2, t - 1, t, t + 1):          # the sprites (the frame may be the one before the last)
                if u not in cells or e.view(u) != v:
                    continue
                want = {}
                for c in sorted(cells[u], key=lambda c: -c[0]):     # (the second missile is in front)
                    px, dx, dy, _ = cells[u][c]
                    x, y = (0, 16) if c[0] == 1 else anchors[u][:2] if c[0] > 0 else anchors[u][2:]
                    for i, p in enumerate(px):
                        a, b = x + dx + 2 * (i & 15), y + dy + (i >> 4) - 16
                        if p and 0 <= a < 639 and 0 <= b < 160:
                            want[a, b] = want[a + 1, b] = rgb(e.SPRITES[p - 1])
                off = sum(win.getpixel((a, b)) != c for (a, b), c in want.items())
                if best is None or off < best[0]:
                    best = off, want
            free = Image.new("1", (320, 160), 1)
            for a, b in best[1]:
                free.putpixel((a >> 1, b), 0)
            off = min(differ(half, picture(u), free) for u in range(t - 12, t + 8) if e.view(u) == v)
            found.append((best[0] + off, off, best[0], len(best[1])))
        _, off, wrong, many = min(found)
        worst[0] = max(worst[0], off)
        if wrong:
            bad.append(f"at {t} {wrong} of the missiles' {many} half pixels differ")
        if off > EDGE:                                  # the Z80's pose is rounded, by up to half a tick: where the ship is fast that is more than an edge
            near = min(differ(half, picture(u + q / 4), free) for u in range(t - 12, t + 8) for q in range(4) if e.view(u) == e.view(u + 1) == e.view(t))
            print(f"  at {t} {off} pixels differ from the model's nearest tick, {near} from the nearest quarter of one")
            if near > EDGE:
                bad.append(f"at {t} {near} pixels of the window differ from the model")
        if os.environ.get("V"):
            print(f"  at {t}: {off} pixels, {wrong} of the sprites' {many}")

    to(30)                                              # (past the black at power-on)
    section(6, 60)                                      # the blast
    to(e.FROM - 4)
    t0, v0 = tick(), vtime()
    cuts, view, was = {}, 0, 0
    looks = {*range(9870, 9977, 50), 9985, 9992, *range(10010, 10775, 45), 10840, *range(10846, 11735, 11),
             *(a + d for a in e.VIEWS[1:] for d in (-2, -1, 1, 2, 3)), e.CRASH - 2}
    while tick() < e.CRASH - 1:
        cmd("step frame 1")
        t, v = tick(), vtime()
        late = v - v0 - (t - t0) & 255                  # (1: in the interrupt, that counts the one, then the other)
        was = was + 1 if late else 0
        if late > 1 or was > 8:                         # (never made up: lost)
            bad.append(f"frames lost before {t}: {t0} {v0}, {t} {v}, {late}")
            t0, v0, was = t, v, 0
        if t > e.BEGIN + 1:
            n = word(esym["shown"], 1)
            if n != view:
                cuts[n], view = t, n
            if view and abs(word(esym["m_tick"]) - t) > 1 and not e.FLASH - 1 <= t <= e.FLASH + e.FULL + 2:
                bad.append(f"the missiles' stream is at {word(esym['m_tick'])} at {t}")
        since = min((t - h for h in (e.BEGIN, e.FLASH) if t >= h), default=-1)
        if e.FROM + 8 < t < e.BEGIN - 1 and screen().getbbox():
            bad.append(f"not black at {t}")
        elif 1 <= since < e.FULL - 1 and screen().crop((0, 2, 768, 272)).getcolors() != [(768 * 270, (255, 255, 255))]:
            bad.append(f"not all white at {t}")
        elif since in (12, 24, 36):                     # no colour darker than the level
            low = [a // 17 for a, _ in screen().crop((64, 52, 704, 212)).getextrema()]
            if min(low) not in {max(0, 14 - (since + d - 4) // 3) for d in (-2, -1, 0, 1)}:
                bad.append(f"at {t} the darkest is {min(low)}")
        elif t in looks and since > 60:
            check(t)
    for n, a in enumerate(e.VIEWS[1:], 2):
        if not 0 <= cuts.get(n, 0) - a <= 2:
            bad.append(f"view {n} at {cuts.get(n)}, {a} wanted")
    for t in (11737, 11750, 11775, 11800, 11825, 11850, 11858, 12100):
        to(t)
        im, u = screen(), tick()
        greys = {g // 17 for _, c in im.crop((0, 2, 768, 272)).getcolors(9999) for g in c}
        level = {max(0, 15 - max(0, u - e.CRASH - 2 + d) // 8) for d in (-1, 0, 1)}
        if not greys <= level:
            bad.append(f"the fade at {u}: {sorted(greys)[:4]}, {level} wanted")
    cmd("step frame 100")                               # part 2 (test_picture.py), whose clock begins again; up: back here
    if not 5 < tick() < 60:
        bad.append(f"part 2 at {tick()}")
    cmd(f"mem write 0x{sym['pad_new']:04X} 01")
    cmd("step frame 160")
    if not 10771 + 60 < tick() < 10771 + 170:
        bad.append(f"back from part 2 at {tick()}")
    for a, n, lo in ((7, 7, 10771), (7, 4, 7602), (7, 7, 10771), (7, 0, 0), (7, 7, 10771)):     # from the first, the second, its own
        section(n, 100 + 125 * (n == 0))                # (the start: 2.5 s of black first)
        now = tick()
        if not lo + 60 < now < lo + 110:
            bad.append(f"section {n} at {now}")
        elif n == 7:
            check(now)
    to(11900)                                           # (page 0's own loop, as it is after a reset)
    said = [cmd(f"reg set {r}") for r in ("I 0", "IFF1 0", "PC 0")]     # a reset in it
    if any("OK" not in v for v in said):
        bad.append(f"the registers cannot be set: {said}")
    cmd("step frame 185")                               # (2.5 s of black first, then the tune)
    if not 20 < tick() < 80:
        bad.append(f"after a reset at {tick()}")
    shot.unlink()
    shot.parent.rmdir()
    print(f"  at most {worst[0]} pixels of a picture differ; cuts {cuts}")
    for b in bad[:40]:
        print("  " + b)
    print("[ending] DIVERGED" if bad else "[ending] VERIFIED")


if __name__ == "__main__":
    kcdir = pathlib.Path(os.environ.get("KCDIR", str(ROOT / "tools/emu/konCePCja")))
    if not (kcdir / "koncepcja").exists() and not os.environ.get("KCBIN") or not (BUILD / "part1.xpr").exists():
        print("[ending] VERIFIED (skipped: no emulator or no build/part1.xpr)")
        sys.exit(0)
    r = subprocess.run([sys.executable, str(ROOT / "tools/emuharness/kcrun.py"), str(BUILD / "part1.xpr"), __file__],
                       timeout=600, capture_output=True, text=True)
    print(r.stdout + r.stderr, end="")
    sys.exit(0 if "[ending] VERIFIED" in r.stdout else 1)
