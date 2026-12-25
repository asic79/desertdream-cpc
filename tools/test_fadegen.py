#!/usr/bin/env python3
"""[fadegen]: part 2's skull tables made in the RAM (poc/picture/fadegen.inc, single cart) in a Z80 emulator with the upper ROM,
the RAM configurations and the extra banks modelled: each of the 30, read as picture.asm's pictabs says, against picture.py's.

    tools/build_part1.sh && tools/test_fadegen.py
"""
import pathlib
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from paths import ROOT, BUILD  # noqa: E402
import z80  # noqa: E402

sys.path.insert(0, str(ROOT / "poc/picture"))
sys.path.insert(0, str(ROOT / "tools"))
import picture  # noqa: E402

P = BUILD / "part1"
sym = {k: int(v, 16) for k, v in re.findall(r"^([\w.]+): EQU 0x([0-9A-Fa-f]+)", (P / "picture.sym").read_text(), re.M)}
inc = (P / "picgen.inc").read_text()
bpg = int(re.search(r"PICBPG +equ (\d+)", inc)[1]) - 0x80
rom = {bpg: (P / f"block2_{bpg}.bin").read_bytes()}
m = z80.Z80Machine()
m.set_memory_block(0, (P / "block2_7.bin").read_bytes())
base_c, bank = bytearray(0x4000), {k: bytearray(0x4000) for k in range(4, 8)}
st = {"cfg": 0, "up": True, "page": 0}


def view(a):
    """the RAM a CPU address is in: (buffer, offset), or None for the first 64 KB's own"""
    c = st["cfg"]
    if 0xC000 <= a:
        return (bank[7], a - 0xC000) if c in (1, 2, 3) else (base_c, a - 0xC000)
    if 0x8000 <= a and c == 2:
        return bank[6], a - 0x8000
    if 0x4000 <= a < 0x8000 and c >= 4:
        return bank[c], a - 0x4000
    return None


def rd(a):
    if a >= 0xC000 and st["up"]:
        return rom.get(st["page"], bytes(0x4000))[a - 0xC000]
    v = view(a)
    return v[0][v[1]] if v else m.memory[a]


def wr(a, b):
    v = view(a)
    if v:
        v[0][v[1]] = b
    else:
        m.memory[a] = b


def out(port, b):
    if port >> 8 == 0x7F:
        if b >= 0xC0:
            st["cfg"] = b & 7
        elif b & 0xE0 == 0x80:
            st["up"] = not b & 8
    elif port >> 8 == 0xDF:
        st["page"] = b & 0x7F


m.set_read_callback(rd)
m.set_write_callback(wr)
m.mark_addrs(0x4000, 0xC000, m.READ_MARK | m.WRITE_MARK)
m.set_output_callback(out)
END = 0x0030
m.memory[sym["garom"]] = 0x80
m.memory[sym["uppage"]] = 0x80
m.memory[0x8FDF] = 0                                    # (FG_N)
m.sp = 0xBFF0
m.memory[0xBFF0:0xBFF2] = END.to_bytes(2, "little")
m.pc = sym["fgall"]
m.set_breakpoint(END)
left = 40_000_000
while m.pc != END and left > 0:
    m.ticks_to_stop = 100000
    m.run()
    left -= 100000
bad = []
if m.pc != END:
    bad.append(f"no return: PC {m.pc:04X}")
px, first, spr, cells, swaps = picture.load()
word = lambda c: bytes((c >> 8 << 4 | c & 15, c >> 4 & 15))
want = [b"".join(word(picture.faded(c, k)) for c in first + [picture.DARK] + spr + [c for r in swaps for _, c in r]) for k in picture.LEVELS]
tabs = [re.findall(r"defb (\d+)\n\s+defw (\d+),(\d+)", (P / "picture.inc").read_text().split("pictabs:")[1])][0]
for n, (cfg, pop, hdr) in enumerate(tabs):
    cfg, pop, hdr = int(cfg), int(pop), int(hdr)
    st["cfg"], st["up"] = cfg & 7, False
    got = bytes(m.memory[hdr:hdr + 64]) + bytes(rd(pop + i) for i in range(len(want[n]) - 64))
    st["cfg"] = 0
    if got != want[n]:
        i = next(i for i in range(len(got)) if got[i] != want[n][i])
        bad.append(f"table {n} (level {picture.LEVELS[n]}): byte {i} is {got[i]:02X}, not {want[n][i]:02X}")
print(f"  {len(tabs)} tables of {len(want[0])} bytes; made in {(40_000_000 - left) / 4e6:.2f} s at most")
for b in bad[:12]:
    print("  " + b)
print("[fadegen] DIVERGED" if bad else "[fadegen] VERIFIED")
sys.exit(1 if bad else 0)
