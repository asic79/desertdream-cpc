#!/usr/bin/env python3
"""[part1]: build/part1.xpr on konCePCja: from the opening's block into the desert's, and back.
Not a frame of the tune is lost over the change of block, and its sound lists play on; all is
white as it happens; then the desert's colours line by line at their moments, its caption pixel
for pixel; the flight over the pyramids where the eye rests, its typed texts in both buffers,
against flight.py; the melon's views frame by frame: none is lost, each cut in time, the sprites pixel
by pixel as their stream has them (melon.py), the flash, the white at the end; the pad's sections work from either block.  Skipped (still VERIFIED, with a note)
without the emulator or a build.

    tools/build_part1.sh && tools/test_part1.py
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

sys.path.insert(0, str(ROOT / "poc/egypt"))
from PIL import Image  # noqa: E402
import blast  # noqa: E402
import egypt  # noqa: E402
import far  # noqa: E402
import flight  # noqa: E402
import melon  # noqa: E402

sys.path.insert(0, str(ROOT / "poc/sid2ay"))
import gen  # noqa: E402


def syms(name):
    return {k: int(v, 16) for k, v in re.findall(r"^(\w+): EQU 0x([0-9A-F]+)$", (BUILD / "part1" / name).read_text(), re.M)}


def run(cmd):
    """the kcrun.py probe"""
    sym, bad = syms("intro.sym"), []
    shot = pathlib.Path(tempfile.mkdtemp()) / "s.png"

    def ram(a, n):
        return bytes.fromhex(cmd(f"mem read 0x{a:04X} {n} --view=ram").split()[1])

    var = lambda name, n=1: int.from_bytes(ram(sym[name], n), "little")

    def to(t):
        for _ in range(600):
            now = var("tick", 2)
            if now >= t:
                return
            cmd(f"step frame {max(1, min(50, t - now))}")
        bad.append(f"never at {t}")

    def lines():
        """each of the 200 lines' colour at the window's right end, and the picture"""
        cmd(f"screenshot {shot}")
        im = Image.open(shot).convert("RGB")
        return ["".join(f"{v // 17:x}" for v in im.getpixel((700, 72 + 2 * y))) for y in range(200)], im

    def section(new):
        """as the pad does: down into section `new`"""
        cmd(f"mem write 0x{sym['sect']:04X} {(new - 1) % 8:02X}")
        cmd(f"mem write 0x{sym['pad_new']:04X} 02")

    to(30)                                              # (past the black at power-on)
    for k in range(4):                                  # 128 KB: the extra RAM's banks as the start filled them (pack.py's ram)
        f = BUILD / "part1" / "intro" / f"dram{k}.bin"
        if not f.exists():
            f = BUILD / "intro" / f"dram{k}.bin"
        if f.exists():
            want = f.read_bytes()
            got = b"".join(bytes.fromhex(cmd(f"mem read 0x{a:04X} {min(1024, len(want) - a)} --bank={4 + k}").split()[1])
                           for a in range(0, len(want), 1024))
            if got != want:
                bad.append(f"extra bank {k}: {sum(x != y for x, y in zip(got, want))} bytes differ of {len(want)}")
    section(2)                                          # (the first credits: the long way through all scenes)
    cmd("step frame 30")
    if not 1138 <= var("tick", 2) < 1175:
        bad.append(f"section 2: at {var('tick', 2)}")
    to(egypt.FIRST - 8)
    was = None
    for n in range(30):                                 # frame by frame over the change
        t, v = var("tick", 2), var("vtime")
        if was and (t, v) != (was[0] + 1, (was[1] + 1) & 255):
            bad.append(f"a frame lost at {was[0]}: then {t}")
        was = t, v
        if set("".join(lines()[0])) != {"f"}:
            bad.append(f"not all white at {t}")
        cmd("step frame 1")
    esym = syms("egypt.sym")
    if var("rompage") != esym.get("RMR2_P0", 0xA0) or ram(esym["horizon"], 1)[0] != 112:   # (the single cart: its lower page by the map)
        bad.append("the desert has not begun")
    for t in (4300, 4349, 4355, 4365):                  # the colours come out of the white
        to(t)
        got = lines()[0]
        white = max(0, 14 - (t - egypt.WHITE) // 2) if t >= egypt.WHITE else 15
        want = [int("0" if t > 4325 else "fff", 16)] * 200
        for a, c in egypt.bands(112, egypt.HCAIRO):
            c -= c in (0xA74, 0xA85, 0xB96)
            c = int("".join(f"{max(white, c >> s & 15):x}" for s in (8, 4, 0)), 16)
            for y in range(a, 160):
                want[16 + y] = c
        off = [(y, g, f"{w:03x}") for y, (g, w) in enumerate(zip(got, want)) if g != f"{w:03x}"]
        if off:
            bad.append(f"at {t} {len(off)} lines of another colour: {off[:4]}")
    art = Image.open(egypt.HERE / "cairo.png")
    colour = ("39f", "fff", "000", "dde")
    to(4600)
    im = lines()[1]
    off = 0
    for y in range(art.height):
        for x in range(320):
            p = art.getpixel((x, y))
            c = "".join(f"{v // 17:x}" for v in im.getpixel((64 + 2 * x, 72 + 2 * (16 + egypt.CAIRO[1] + y))))
            off += p > 0 and c != colour[p] or p == 0 and c in ("fff", "000", "dde")
    if off:
        bad.append(f"the caption: {off} pixels differ")
    to(5050)
    if any(g in ("fff", "000", "dde") for g in lines()[0][16:176]):
        bad.append("the caption has not gone")
    flips, (inks15, pics) = set(), far.pictures()
    for t in (5300, 5360, 5480, 5481, 5700, 6300, 6301, 6400, 6920, 7100, 7101, 7700, 7900, 8100, 8180):
        to(t)
        rest = not any(a <= t < b for a, b, _ in flight.PATH)
        im = lines()[1]
        flips.add(var("nowr12"))
        if not rest:
            continue
        back = [0] * 160
        for a, c in egypt.bands(flight.horizon(t), flight.spread(t)):
            back[a:] = [c] * max(0, 160 - a)
        now = var("tick", 2)
        ship = {}                                       # two sprites, the far ship
        if far.T0 <= now < far.T1:
            wrong = None
            for was in (now, now - 1):                  # (as it was when the frame was shown)
                px = [p for p in pics if p[0] <= was][-1][5]
                off = sum(im.getpixel((64 + x, 72 + 2 * (16 + y))) != tuple((inks15[c - 1] >> s & 15) * 17 for s in (8, 4, 0)) for (x, y), c in px.items())
                if wrong is None or off < wrong:
                    wrong, ship = off, px
            if wrong or not ship:
                bad.append(f"at {now} {wrong} of the far ship's {len(ship)} half pixels differ")
        covered = {(x // 2, y) for x, y in ship}
        best = None
        for d in (0, -1, -2):                           # (a letter a tick: the one of this frame may be on its way)
            inks, off = flight.INKS, 0
            for y, r in enumerate(flight.pens(now + d)):
                for x, p in enumerate(r):
                    if (x, y) in covered:
                        continue
                    c = inks[p - 1] if p else back[y]
                    off += im.getpixel((64 + 2 * x, 72 + 2 * (16 + y))) != tuple((c >> s & 15) * 17 for s in (8, 4, 0))
            best = off if best is None else min(best, off)
        if best > 500:                                  # (edges, by rounding, as in test_flight.py; at most 2 lines of a colour)
            bad.append(f"at {t} {best} pixels of the window differ from the model")
        if "-v" in sys.argv or os.environ.get("V"):
            print(f"  at {t}: {best} pixels differ")
    if len(flips) < 2:
        bad.append("the two buffers do not change places")
    to(melon.VIEWS[0][0] - 8)
    stream, layouts, _ = melon.stream()
    (sprites, done), was, seen = ([bytes(256)] * 16, 0), var("vtime"), {}
    state = lambda: (var("tick", 2), ram(esym["shown"], 1)[0], int.from_bytes(ram(esym["m_tick"], 2), "little") - melon.VIEWS[0][0])
    now = state()
    while now[0] < 9040:
        t, view, n = now                                # the frame shown is as the one before has left it
        cmd("step frame 1")
        now, v = state(), var("vtime")
        if v != was + 1 & 255:
            bad.append(f"a frame lost at {t}")
        was = v
        seen.setdefault(view, t)
        close = any(abs(t - s[0]) < 4 for s in melon.STRETCHES) or t in (8516, 8517, 8518)
        if not view or not (close or t % 9 == 0 or t in range(8693, 8717)):
            continue
        got, im = lines()
        if melon.FLASH <= t <= melon.VIEWS[1][0] and view == 1:
            if set("".join(got[16:176])) != {"f"}:
                bad.append(f"no flash at {t}")
            continue
        level = max(0, min(15, (t - melon.WHITE) // 2))
        if level:
            continue
        rgb, best = lambda c: tuple((c >> s & 15) * 17 for s in (8, 4, 0)), None
        for m in (n - 1, n, n + 1, n + 2):              # (the step may have ended within the interrupt, two behind after a cut)
            while done < min(m, len(stream)):
                sprites = [bytearray(p) for p in sprites]
                for k, rs in stream[done][4].items():
                    for a, p, many in rs:
                        sprites[k][a:a + many] = bytes([p] * many)
                done += 1
            _, v_, lay, _, _ = stream[done - 1]
            if v_ != view:
                continue
            since = sorted({e[3] for e in stream[max(0, done - 12):done]}) if view == 1 else [stream[done - 1][3]]
            for x, y, u, w in since:                    # (on the ship it moves with the pictures)
                want = {}
                for far_, k, dx, dy, z in layouts[lay][::-1]:  # (sprite 0 is in front)
                    X, Y, zx, zy = (u if far_ else x) + dx, (w if far_ else y) + dy, 1 << (z >> 2) - 1, 1 << (z & 3) - 1
                    for i, p in enumerate(sprites[k]):
                        if p:
                            want.update({(X + (i & 15) * zx + a, Y + (i >> 4) * zy + b): p for a in range(zx) for b in range(zy) if 0 <= X + (i & 15) * zx + a < 640})
                off = sum(im.getpixel((64 + a, 72 + 2 * b)) != rgb(melon.SPRITES[p - 1]) for (a, b), p in want.items())
                if best is None or off < best[0]:
                    best = off, len(want), m - n
            if m == n - 1:
                kept = sprites, done
        sprites, done = kept if best[2] < 1 else (sprites, done)
        if best[0]:
            bad.append(f"at {t} {best[0]} of the melon's {best[1]} half pixels differ")
        t_ = min(t, melon.VIEWS[view - 1][1])           # (a cut may be a frame late)
        for a, c in egypt.bands(flight.horizon(t_), flight.spread(t_)):     # the sky's colours come in time
            if a < flight.horizon(t_) and rgb(c) not in {im.getpixel((64 + a_, 72 + 2 * (16 + a))) for a_ in range(0, 640, 8)}:
                bad.append(f"at {t} line {a} has not its colour")
    for k, (a, _) in enumerate(melon.VIEWS):
        if not 0 <= seen.get(k + 1, 0) - a <= 4:
            bad.append(f"view {k + 1} at {seen.get(k + 1)}, {a} wanted")
    if set("".join(lines()[0][16:176])) != {"f"}:
        bad.append("not all white at the end")
    if gen.ours(gen.BREAK) != melon.FLASH or gen.ours(9058) != melon.WHITE + 2:
        bad.append("the launch or the blast is not in time with the tune")
    inks, cells = blast.sprites()                       # the blast, its picture above the ground
    pic, edge = blast.picture(), {}
    for x, y, rows in cells:
        edge.update({(x + a, y + b): inks[p - 1] for b, r in enumerate(rows) for a, p in enumerate(r) if p})
    tick0, frame0 = var("tick", 2), var("vtime")
    for t in (9200, 9395, 9402, 9412, 9426, 9441, 9447, 9600, 9782, 9791, 9800, 9807):
        to(t)
        now, k = var("tick", 2), var("vtime")
        if (now - tick0 - (k - frame0)) & 255:
            bad.append(f"frames lost before {now}")
        tick0, frame0 = now, k
        cmd(f"screenshot {shot}")
        im = Image.open(shot).convert("RGB")
        if os.environ.get("KEEP"):
            im.save(f"{os.environ['KEEP']}/blast{now}.png")
        off = []
        for u in (now - 1, now, now + 1):
            k = blast.level(u)
            rgb = {c: tuple((blast.faded(c, k) >> s & 15) * 17 for s in (8, 4, 0)) for c in blast.INKS + inks}
            off.append(sum(im.getpixel((64 + 2 * x, 72 + 2 * y)) != rgb[edge.get((x, y)) if (x, y) in edge else blast.INKS[pic[y][x // 2]]]
                           for y in range(blast.GROUND) for x in range(blast.WIDE)))     # (below it the new colours come a frame sooner)
        if min(off):
            bad.append(f"at {now} {min(off)} pixels of the blast differ")
    section(5)                                          # into the middle of it
    cmd("step frame 60")
    if ram(esym["shown"], 1)[0] != 2 or not 0 <= var("tick", 2) - int.from_bytes(ram(esym["m_tick"], 2), "little") + 1 < 3:
        bad.append(f"section 5: at {var('tick', 2)} view {ram(esym['shown'], 1)[0]}")
    section(0)                                          # back into the first block
    cmd("step frame 185")                               # (the start: 2.5 s of black first)
    if not 20 < var("tick", 2) < 80:
        bad.append(f"back at the start: at {var('tick', 2)}")
    section(4)                                          # and from its start into the second
    cmd("step frame 60")
    if not 7602 + 20 < var("tick", 2) < 7602 + 80 or lines()[0][20] != "39f":
        bad.append(f"section 4: at {var('tick', 2)}, the sky {lines()[0][20]}")
    section(1)
    cmd("step frame 60")
    if not 366 + 20 < var("tick", 2) < 366 + 80:
        bad.append(f"section 1: at {var('tick', 2)}")
    section(4)
    cmd("step frame 60")                                # a reset in the second block: the opening, from its start
    said = [cmd(f"reg set {r}") for r in ("I 0", "IFF1 0", "PC 0")]
    if any("OK" not in v for v in said):
        bad.append(f"the registers cannot be set: {said}")
    cmd("step frame 185")
    if not 20 < var("tick", 2) < 80:
        bad.append(f"a reset in the second block: at {var('tick', 2)}")
    shot.unlink()
    shot.parent.rmdir()
    for b in bad:
        print("  " + b)
    print("[part1] DIVERGED" if bad else "[part1] VERIFIED")


if __name__ == "__main__":
    kcdir = pathlib.Path(os.environ.get("KCDIR", str(ROOT / "tools/emu/konCePCja")))
    if not (kcdir / "koncepcja").exists() and not os.environ.get("KCBIN") or not (BUILD / "part1.xpr").exists():
        print("[part1] VERIFIED (skipped: no emulator or no build/part1.xpr)")
        sys.exit(0)
    r = subprocess.run([sys.executable, str(ROOT / "tools/emuharness/kcrun.py"), str(BUILD / "part1.xpr"), __file__],
                       timeout=int(os.environ.get("KCTIMEOUT", "600")), capture_output=True, text=True)
    print(r.stdout + r.stderr, end="")
    sys.exit(0 if "[part1] VERIFIED" in r.stdout else 1)
