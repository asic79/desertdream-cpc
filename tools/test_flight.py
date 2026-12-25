#!/usr/bin/env python3
"""[flight]: the flight over the pyramids (poc/egypt/flight.asm) in a Z80 emulator against
flight.pens(), the same in floating point: at ticks all along the path, into both buffers in
turn, the whole window, pixel by pixel.  Only edges may differ, by rounding.  Then the texts that
are code, over those pictures.  Then the same of the melon's views (poc/egypt/melon.py), the page
MELON of flight.asm: its pyramids and the ship, without the melon, which is sprites.  The times are T-states / 4: rough, no wait states.

    tools/build_part1.sh && tools/test_flight.py [PICTURES.png]
"""
import pathlib
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from paths import ROOT, BUILD  # noqa: E402
import z80  # noqa: E402
sys.path.insert(0, str(ROOT / "poc/egypt"))
import flight  # noqa: E402
import melon  # noqa: E402

syms = lambda f: {k: int(v, 16) for k, v in re.findall(r"^([\w.]+): EQU 0x([0-9A-Fa-f]+)", (BUILD / "part1" / f).read_text(), re.M)}
S, E = syms("flight.sym"), syms("egypt.sym")
page = lambda n: (BUILD / f"part1/block1_{n}.bin").read_bytes()
m = z80.Z80Machine()
END, now = 0x0030, 0
SLOTS = [tuple(map(int, l.split()[1:3])) for l in (BUILD / "part1/textslots.txt").read_text().splitlines()]   # each piece: page, start
PAGES = [SLOTS[int(a):int(a) + int(n)] for a, n in re.findall(r"defw \d+,\d+,text\d+\n\s+defb \d+,(\d+),(\d+)", (BUILD / "part1/texts.inc").read_text())]


def call(a=0x100, limit=3_000_000):
    m.sp = 0xBFF0
    m.memory[0xBFF0:0xBFF2] = END.to_bytes(2, "little")
    m.pc = a
    m.set_breakpoint(END)
    left = limit
    while m.pc != END and left > 0:
        m.ticks_to_stop = min(left, 60000)
        n = m.ticks_to_stop
        m.run()
        left -= n - max(0, m.ticks_to_stop)
    if m.pc != END:
        sys.exit(f"[flight] DIVERGED (tick {now}: no return, PC {m.pc:04X})")
    return (limit - left) // 4


def window(buf):
    b, out = bytes(m.memory[buf << 8:(buf << 8) + 0x4000]), []
    for y in range(16, 176):
        r = []
        for v in b[(y >> 3) * 80 + (y & 7) * 0x800:][:80]:
            r += [(v >> 7 - k & 1) | (v >> 3 - k & 1) << 1 for k in range(4)]
        out.append(r)
    return out


def picture(t, buf, style):
    global now
    now = t
    m.memory[E["f_tick"]:E["f_tick"] + 2] = t.to_bytes(2, "little")
    m.memory[E["buf"]] = buf
    m.memory[E["style"]] = style
    return call()


def main():
    e = syms("egypt.sym")                               # (the setup: in the far ship's page, from the upper ROM)
    m.set_memory_block(0xC000, page(e["fly_setpg"]))
    call(e["fly_setorg"])
    m.memory[0x4000:0x8000] = bytes(0x4000)
    m.set_memory_block(0xC000, bytes(0x4000))
    m.set_memory_block(0, page(1))
    bad, times, worst, buf, shots = [], [], 0, 0x40, []
    for t in [*range(5035, 5410, 14), *range(5883, 6204, 12), 6131, *range(6599, 6832, 12), *range(7291, 7606, 14)]:
        style = flight.texted(t) is not None
        us = picture(t, buf, style)
        times.append((us, t))
        if m.memory[E["horizon"]] != flight.horizon(t) or m.memory[E["spread"]] != flight.spread(t):
            bad.append(f"{t}: the horizon at {m.memory[E['horizon']]}, {flight.horizon(t)} wanted")
        want, over = flight.pens(t, False), {}
        n = [k for k, (a, b, _) in enumerate(flight.TEXTS) if a <= t < b]
        if n and PAGES[n[0]]:                           # (the whole text: rows the picture did not touch stay)
            over = flight._letters(flight.TEXTS[n[0]][2], 999)
            for k, at in PAGES[n[0]]:
                m.set_memory_block(0, page(k))
                times[-1] = times[-1][0] + call(at), t
            m.set_memory_block(0, page(1))
            for (x, y), v in over.items():
                want[y][x] = v
        got = window(buf)
        b = bytes(m.memory[buf << 8:(buf << 8) + 0x4000])
        stray = [y for y in (*range(16), *range(176, 200)) if any(b[(y >> 3) * 80 + (y & 7) * 0x800:][:80])]
        if stray:
            bad.append(f"{t}: something on the screen's lines {stray}, outside the window")
        off = sum(a != b for g, w in zip(got, want) for a, b in zip(g, w))
        wrong = sum(got[y][x] != v for (x, y), v in over.items())
        edge = sum(len(p) for _, p in flight.polygons(t)) * 25 + 10
        worst = max(worst, off)
        if off > edge:
            bad.append(f"{t}: {off} pixels differ")
        if wrong:
            bad.append(f"{t}: the letters, {wrong} pixels differ")
        shots.append((t, got, want))
        buf ^= 0x80
    m.memory[E["buf"]] = buf                            # at rest: one more for the other buffer, then nothing to do
    picture(6831, buf, 1), picture(6833, buf ^ 0x80, 1)
    if m.memory[E["drew"]] != 1:
        bad.append("at rest the other buffer is not drawn")
    picture(6835, buf, 1)
    if m.memory[E["drew"]]:
        bad.append("at rest it still draws")
    m.set_memory_block(0, page(melon.CODE))             # the other page goes on with the same RAM
    slow, most = [], 0
    for t in [*range(8201, 8517, 12), *range(8519, 8552, 4), *range(8600, 8676, 8), *range(8677, 8800, 8), *range(8801, 8998, 8)]:
        slow.append((picture(t, buf, 0), t))
        polys = melon.polygons(t)
        want, got = flight.pens(t, False, polys or [(0, [])], melon.PATTERNS), window(buf)
        off = sum(a != b for g, w in zip(got, want) for a, b in zip(g, w))
        most = max(most, off)
        if off > sum(len(p) for _, p in polys) * 40 + 10:   # (the eye's place, to 1/8 m, is up to a pixel of a near one's long edges)
            bad.append(f"{t}: {off} pixels differ")
        if (m.memory[E["horizon"]], m.memory[E["spread"]]) != (flight.horizon(t), flight.spread(t)):
            bad.append(f"{t}: the horizon")
        shots.append((t, got, want))
        buf ^= 0x80
    if len(sys.argv) > 1 and sys.argv[1] != "-v":
        from PIL import Image
        im = Image.new("P", (660, 170 * len(shots)))
        im.putpalette([51, 153, 255, 255, 221, 153, 85, 85, 85, 204, 170, 100])
        for n, (_, g, w) in enumerate(shots):
            for k, s in enumerate((g, w)):
                part = Image.new("P", (320, 160))
                part.putdata([v for r in s for v in r])
                im.paste(part, (330 * k, 170 * n))
        im.save(sys.argv[1])
    for b in bad[:12]:
        print("  " + b)
    print(f"  a picture: {min(times)[0] / 1000:.1f} to {max(times)[0] / 1000:.1f} ms (tick {max(times)[1]}), {sum(v for v, _ in times) / len(times) / 1000:.1f} on average; "
          f"at most {worst} of 51200 pixels differ")
    print(f"  with the ship: {min(slow)[0] / 1000:.1f} to {max(slow)[0] / 1000:.1f} ms (tick {max(slow)[1]}), {sum(v for v, _ in slow) / len(slow) / 1000:.1f} on average; "
          f"at most {most} pixels differ")
    if "-v" in sys.argv:
        print(times, slow)
    print("[flight] DIVERGED" if bad else "[flight] VERIFIED")
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
