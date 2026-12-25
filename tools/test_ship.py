#!/usr/bin/env python3
"""[ship]: the opening's ship (poc/intro/ship.asm) in a Z80 emulator against
ship.picture(), the same in floating point: at every second tick the same polygons,
greys and order, the corners' distance on the screen; then the screen itself, the stars
back where the ship was.  The times are T-states / 4: rough, no wait states.

With "fly" the same for its flight past the Earth (fly.py), into the buffer at 0x4000 alone:
the other one lies where the picture of the Earth is read from.

    tools/build_intro.sh && tools/test_ship.py [fly] [PICTURES.png]
"""
import math
import pathlib
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from paths import ROOT, BUILD  # noqa: E402
import z80  # noqa: E402
sys.path.insert(0, str(ROOT / "poc/intro"))
import ship  # noqa: E402
FLY = "fly" in sys.argv[1:]
if FLY:
    sys.argv.remove("fly")
    import fly as ship  # noqa: E402,F811
NAME, PAGE = ("fly", 4) if FLY else ("ship", 1)

syms = lambda f: {k: int(v, 16) for k, v in re.findall(r"^([\w.]+): EQU 0x([0-9A-Fa-f]+)", (BUILD / "intro" / f).read_text(), re.M)}
S = syms(f"{NAME}.sym")
I = syms("intro.sym")
m = z80.Z80Machine()
img = bytearray((BUILD / f"intro/page{PAGE}.bin").read_bytes())
ready = (BUILD / f"intro/page{PAGE + 1}.bin").read_bytes()        # (it fills the RAM and is gone; at 0xC000)
img[S["show"]] = 0xC9
END = 0x0030
SKY = 16
FILLS = S["polyf"], S["polyfc"]
drawn, cut = [], []                                     # the polygons; which of them were cut at the window


def call(a, limit=3_000_000):
    m.sp = 0xBFF0
    m.memory[0xBFF0:0xBFF2] = END.to_bytes(2, "little")
    m.pc = a
    m.set_breakpoint(END)
    for p in FILLS:
        m.set_breakpoint(p)
    left = limit
    while m.pc != END and left > 0:
        m.ticks_to_stop = min(left, 60000)
        n = m.ticks_to_stop
        m.run()
        left -= n - max(0, m.ticks_to_stop)
        if m.pc in FILLS:
            drawn.append(polygon())
            cut.append(m.de == S["cutlist"])
            at = m.pc                                   # (over it)
            m.clear_breakpoint(at)
            m.ticks_to_stop = 1
            m.run()
            m.set_breakpoint(at)
            left -= 7
    if m.pc != END:
        sys.exit(f"[{NAME}] DIVERGED (no return, PC {m.pc:04X})")
    return (limit - left) // 4


def polygon():
    """the one the filler is about to draw"""
    b, f = m.memory, m.de
    at = [S["SC"] + v for v in b[f + 1:f + 1 + b[f]]]
    return b[S["p_grey"]], [(int.from_bytes(b[c + 1:c + 3], "little", signed=True) / 64, b[c] - b[S["line0"]]) for c in (a & 0xFF | S["SC"] for a in at)]


def seen(face):
    """not wholly beyond one of the window's edges (those are left out, or cut to nothing)"""
    q = face[1]
    return not (all(x < 0 for x, _ in q) or all(x >= 320 for x, _ in q) or all(y < .5 for _, y in q) or all(y >= 159.5 for _, y in q))


def pen(v, k):
    """mode 0: pixel k of the byte"""
    return sum((v >> b - k & 1) << n for n, b in enumerate((7, 3, 5, 1)))


def pens(buf):
    b, out = bytes(m.memory[buf << 8:(buf << 8) + 0x4000]), []
    for y in range(SKY, SKY + 160):
        for v in b[(y >> 3) * 80 + (y & 7) * 0x800:][:80]:
            out += [pen(v, k >> 1) for k in range(4)]
    return out


def reference(polys, stars):
    """the stars with the polygons over them; a line is sampled at its middle"""
    scr = list(stars)
    for g, p in polys:
        pat = ship.GREYS[g]
        for y in range(max(0, int(min(v[1] for v in p))), min(160, int(max(v[1] for v in p)))):
            xs = [a[0] + (b[0] - a[0]) * (y + .5 - a[1]) / (b[1] - a[1]) for a, b in zip(p, p[1:] + p[:1]) if (a[1] <= y) != (b[1] <= y)]
            if len(xs) == 2:
                a, b = (max(0, min(320, math.floor((v + .5 + o) / 2) * 2)) for v, o in zip(sorted(xs), (0, ship.OVER / 64)))
                scr[y * 320 + a:y * 320 + b] = [pen(pat[y & 1], 0)] * max(0, b - a)
    return scr


def main():
    m.set_memory_block(0xC000, bytes(ready))            # (the setup page: from the upper ROM, farup)
    call(0xC100)
    m.set_memory_block(0, bytes(img))
    for b in (0x40, 0xC0):                              # both buffers with the stars alone
        m.memory[I["buf"]] = b
        m.memory[S["b_max"]] = 160
        m.memory[S["box_a"]:S["box_a"] + 8] = bytes([0, 160, 0, 80] * 2)
        if FLY:
            m.set_memory_block(0xC000 if b == 0xC0 else 0x4000, (BUILD / "intro/page6.bin").read_bytes())
        else:
            call(S["clear"]), call(S["stars2"])
    sky, off = pens(0x40), 0
    bad, other, worst, spent, pics = [], [], 0, [], []
    inside = lambda q: -8 < q[0] < 328 and -8 < q[1] < 168
    buf = 0x40
    for t in range(3034, 3666, 2) if FLY else range(1322, 1992, 2):
        m.memory[I["tick"]:I["tick"] + 2] = (t - 2).to_bytes(2, "little")
        m.memory[S["sh_was"]:S["sh_was"] + 2] = (t - 4).to_bytes(2, "little")
        m.memory[I["buf"]] = buf
        drawn.clear(), cut.clear()
        spent.append((t, call(S["ship"])))
        got = list(filter(seen, drawn))
        want = list(filter(seen, ship.picture(t)))
        if any(cut) or [(g, len(q)) for g, q in got] != [(g, len(q)) for g, q in want]:
            a, b = reference(got, sky), reference([(g, [(round(x * 8) / 8, math.floor(y + .5)) for x, y in q]) for g, q in want], sky)
            diff = sum(x != y for x, y in zip(a, b))
            other.append(diff)
            if diff > 500:
                bad.append((t, diff, [(g, len(q)) for g, q in got], [(g, len(q)) for g, q in want]))
        else:
            for (_, a), (_, b) in zip(got, want):
                for p, q in zip(a, b):
                    if inside(q):
                        worst = max(worst, abs(p[0] - q[0]), abs(p[1] - q[1]))
        if t % 10 == 2:
            off = max(off, sum(a != b for a, b in zip(pens(buf), reference(got, sky))))
        if len(sys.argv) > 1 and t % 40 == 2:
            pics.append((t, bytes(m.memory[buf << 8:(buf << 8) + 0x4000])))
        buf ^= 0 if FLY else 0x80
    print(f"  {len(spent)} pictures: {len(other)} compared by their pixels (facets cut at the window, or edge-on: at most {max(other, default=0)} pixels), corners at most {worst:.1f} pixels away")
    print(f"  the screen: at most {off} pixels of 51200 from a reference fill")
    print("  ms a picture:", ", ".join(f"{t}: {n / 1000:.1f}" for t, n in spent[::24]))
    for b in bad[:6]:
        print("  ", *b)
    if pics:
        from PIL import Image
        im = Image.new("RGB", (4 * 324, (len(pics) + 3) // 4 * 164))
        for n, (t, b) in enumerate(pics):
            for y in range(160):
                for x in range(320):
                    v = b[((y + 16) >> 3) * 80 + ((y + 16) & 7) * 0x800 + x // 4]
                    ink = [(0, 17, 51), (0,) * 3, (187, 187, 204), (102, 102, 119)] + [(17 * i,) * 3 for i in (ship.INKS if not FLY else (3, 4, 5, 6, 7, 8, 8, 9, 9, 10, 8, 11))]
                    im.putpixel((n % 4 * 324 + x, n // 4 * 164 + y), ink[pen(v, x % 4 >> 1)])
        im.save(sys.argv[1])
    ok = not bad and worst < 2 and off < 400
    print(f"[{NAME}]", "VERIFIED" if ok else "DIVERGED")
    return not ok


if __name__ == "__main__":
    sys.exit(main())
