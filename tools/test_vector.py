#!/usr/bin/env python3
"""[vector]: the vector engine's routines (poc/vector) in a Z80 emulator.
 1. world: the Z80's own 3D against a floating point model, every 1/25 s of
    the flight: the same polygons, how far the vertices are out;
 2. polys + erase: the filler against a plain reference fill, pixel by pixel,
    both buffers in turn, so a leftover of the last frame shows too.
T-states are printed as microseconds at 4 T each - rough: no wait states.

    tools/build_vector.sh && tools/test_vector.py
"""
import math
import pathlib
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from paths import ROOT, BUILD  # noqa: E402
import z80  # noqa: E402
sys.path.insert(0, str(ROOT / "poc/vector"))
import gen  # noqa: E402

S = {k: int(v, 16) for k, v in re.findall(r"^([\w.]+): EQU 0x([0-9A-Fa-f]+)", (BUILD / "vector/vector.sym").read_text(), re.M)}
PAGE = (BUILD / "vector/page0.bin").read_bytes()
m = z80.Z80Machine()
img = bytearray(0x10000)
img[:0x4000] = PAGE
img[S["LOOPS"]:S["loopend"]] = PAGE[S["loopsrc"]:S["loopsrc"] + S["loopend"] - S["LOOPS"]]
for e in (S["EXT"], S["EXT"] + 2):
    img[e * 256:e * 256 + 256] = b"\xff" * 256
m.set_memory_block(0, bytes(img))
END = 0x0030                                        # the return address: never code of ours


def call(a, hl=0, limit=3_000_000):
    m.sp = 0xBFF0
    m.memory[0xBFF0:0xBFF2] = END.to_bytes(2, "little")
    m.hl = hl
    m.pc = S[a]
    m.set_breakpoint(END)
    left = limit
    while m.pc != END and left > 0:
        m.ticks_to_stop = min(left, 60000)
        n = m.ticks_to_stop
        m.run()
        left -= n - max(0, m.ticks_to_stop)
    if m.pc != END:
        sys.exit(f"[vector] DIVERGED ({a}: no return, PC {m.pc:04X})")
    return (limit - left) // 4


def polylist():
    a, out = S["PL"], []
    s16 = lambda p: int.from_bytes(m.memory[p:p + 2], "little", signed=True)
    while m.memory[a] != 0xFF:
        pat, n = m.memory[a], m.memory[a + 1]
        out.append((pat, [(s16(a + 2 + 4 * i), s16(a + 4 + 4 * i)) for i in range(n)]))
        a += 2 + 4 * n
        assert len(out) < 40
    return out


def reference(pl):
    scr = [[0] * 320 for _ in range(160)]
    for pat, p in pl:
        n = len(p)
        for y in range(max(0, min(v[1] for v in p)), min(160, max(v[1] for v in p))):
            xs = []
            for i in range(n):
                (x0, y0), (x1, y1) = p[i], p[(i + 1) % n]
                if (y0 <= y) != (y1 <= y):
                    xs.append((x0 + (x1 - x0) * (y + 0.5 - y0) / (y1 - y0)) / 8)
            if len(xs) == 2:
                a, b = (max(0, min(320, math.floor(v))) for v in sorted(xs))
                v = gen.PAT[pat][y & 1]
                for x in range(a, b):
                    i = x & 3
                    scr[y][x] = (v >> (7 - i) & 1) | (v >> (3 - i) & 1) << 1
    return scr


def screen(base):
    out = []
    for y in range(160):
        r = bytes(m.memory[base + (y >> 3) * 80 + (y & 7) * 0x800 + i] for i in range(80))
        out.append([(v >> (7 - i) & 1) | (v >> (3 - i) & 1) << 1 for v in r for i in range(4)])
    return out


def main():
    step = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    bad, worst, tw, td, off, worstpix, grazing = [], 0, [], [], 0, 0, 0
    for k, f in enumerate(range(0, S["TEND"] // 2, step)):
        tw.append(call("world", f * 2))
        got = polylist()
        hor, want = gen.polylist(f / 25)
        edge = min(abs(q - (s - cam[2] * s / h)) for cam in [gen.scene.camera(gen.PATH, f / 25)]
                   for x, z, s, h in gen.scene.PYR for q in (z - cam[1], cam[1] - z, x - cam[0], cam[0] - x))
        if [(p, len(v)) for p, v in got] != [(p, len(v)) for p, v in want] and abs(len(got) - len(want)) == 1 and edge < 0.125:
            grazing += 1            # the eye in a face's plane, nearer than the 1/8 m unit: either answer
        elif [(p, len(v)) for p, v in got] != [(p, len(v)) for p, v in want]:
            bad.append(f"frame {f}: polygons {[(p, len(v)) for p, v in got]} for {[(p, len(v)) for p, v in want]}")
        else:
            for (_, a), (_, b) in zip(got, want):
                for (x, y), (u, v) in zip(a, b):
                    if abs(u) < 2560 and abs(v) < 320:
                        worst = max(worst, abs(x - u) / 8, abs(y - v))
        hi = 0x80 if k & 1 else 0
        for n, v in (("pl_lt0", "LTLO"), ("pl_lt1", "LTLO"), ("er_lt", "LTLO"), ("pl_ext0", "EXT"), ("pl_ext1", "EXT"), ("er_ext", "EXT")):
            m.memory[S[n] + 1] = (S[v] >> 8 if v == "LTLO" else S[v]) + (2 if hi else 0)
        td.append(call("erase") + call("polys"))
        ref, scr = reference(got), screen(0x4000 + hi * 256)
        d = [(x, y) for y in range(160) for x in range(320) if ref[y][x] != scr[y][x]]
        off += len(d)
        worstpix = max(worstpix, len(d))
        if len(d) > 400:
            bad.append(f"frame {f}: {len(d)} pixels differ, first {d[:3]}")
    for b in bad[:12]:
        print("  " + b)
    n = len(tw)
    print(f"  {n} frames ({grazing} with a face exactly edge-on, either way accepted); vertices at most {worst:.2f} pixels out; pixels off the reference: {off / n:.0f} a frame, worst {worstpix}")
    print(f"  about: 3D {sum(tw) // n} us (worst {max(tw)}), erase + fill {sum(td) // n} us (worst {max(td)})")
    print("[vector] VERIFIED" if not bad and worst <= 2 else "[vector] DIVERGED")


if __name__ == "__main__":
    main()
