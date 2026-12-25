#!/usr/bin/env python3
"""[boot]: the example cart's boot run in a Z80 emulator (the python z80
module) - the pattern for testing cart code without an emulator: the cart
pages laid into a 64 KB memory image, PC = 0, run instruction by instruction
until a known label, then the memory checked.

The module has a flat 64 KB and ignores OUT, so the banking the cart does
by port writes is modelled by placing things where they would appear: cart
page 0 at 0x0000, page 1 at 0xC000 (where the upper-ROM read finds it), the
ASIC register page as plain RAM at 0x4000.  IN returns 0xFF (no key held).
Symbols come from sjasmplus --sym (build/main.sym).

Checks: the boot reaches the main loop; inks 1-3, the border and sprite
pens 1-3 hold page 1's table; sprite 0's 256 pixels hold the ring (pens
0-3 only, the centre pen 3, a corner transparent); sprite 0 is enabled and
placed; the raster interrupt is armed (PRI = line 1).

    tools/test_boot.py          (after ./build.sh)
"""
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from paths import BUILD  # noqa: E402
import z80  # noqa: E402

syms = {}
for line in open(BUILD / "main.sym"):
    m = re.match(r"(\w+): EQU 0x([0-9A-Fa-f]+)", line)
    if m:
        syms[m.group(1)] = int(m.group(2), 16)
mem = bytearray(0x10000)
p0 = (BUILD / "page0.bin").read_bytes()
p1 = (BUILD / "page1.bin").read_bytes()
mem[0:len(p0)] = p0
mem[0xC000:0xC000 + len(p1)] = p1

m = z80.Z80Machine()
m.set_memory_block(0, bytes(mem))
m.pc = 0
for _ in range(2_000_000):
    if m.pc == syms["main"]:
        break
    m.ticks_to_stop = 1
    m.run()
bad = []


def check(what, ok):
    print("  %-60s %s" % (what, "ok" if ok else "WRONG"))
    if not ok:
        bad.append(what)


def rd(a, n=1):
    return bytes(m.memory[a:a + n])


check("the boot reaches the main loop (PC %04X)" % m.pc, m.pc == syms["main"])
check("inks 1-3 from page 1", rd(0x6402, 6) == p1[2:8])
check("the border from page 1", rd(0x6420, 2) == p1[8:10])
check("sprite pens 1-3 from page 1", rd(0x6422, 6) == p1[10:16])
spr = rd(0x4000, 256)
check("sprite 0: pens 0-3 only", max(spr) <= 3)
check("sprite 0: the centre pen 3, the corner transparent", spr[8 * 16 + 8] == 3 and spr[0] == 0)
check("sprite 0 enabled (magnification set) and placed",
      rd(0x6004)[0] != 0 and rd(0x6000, 2) != b"\0\0")
check("the raster interrupt armed at line 1", rd(0x6800)[0] == 1)
print("[boot] VERIFIED" if not bad else "[boot] DIVERGED")
sys.exit(1 if bad else 0)
