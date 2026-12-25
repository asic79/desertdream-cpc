#!/usr/bin/env python3
"""Single cart: the typed texts' two whole pieces (flight.py's RAM0, RAM1: block1_128.bin, block1_129.bin, letters.asm's pages)
packed (tools/zxpack.py, unpacked by egypt.asm's rtstep a step at a time into the RAM at 0), each after what is in a page of
block 1; egypt.asm's ramtx (in block1_0.bin) says where.

    ramtext.py OUT TUNEPAGES PAGE0 PAGE1 [SETPAGE]     (a page that is not built yet: the tune's page of that number, TUNEPAGES/pageN.bin)"""
import pathlib
import re
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "cart"))
import pmap  # noqa: E402  (the cart's pages)

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "tools"))
import zxpack  # noqa: E402

out, tune, pages = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), [int(a) for a in sys.argv[3:5]]
sym = {k: int(v, 16) for k, v in re.findall(r"^(\w+): EQU 0x([0-9A-F]+)$", (out / "egypt.sym").read_text(), re.M)}
fsym = {k: int(v, 16) for k, v in re.findall(r"^(\w+): EQU 0x([0-9A-F]+)$", (out / "flight.sym").read_text(), re.M)}
setpg = int(sys.argv[5]) if len(sys.argv) > 5 else -1  # the setup's page (build_part1.sh's FLYSETPG): its image ends at s_b + e_b - FILL
setend = fsym["s_b"] + fsym["e_b"] - fsym["FILL"] - 0xC000
table = bytearray()
for k, pg in enumerate(pages):
    code = (out / f"block1_{128 + k}.bin").read_bytes().rstrip(b"\0")
    z = zxpack.encode(code)
    assert zxpack.decode(z) == code
    f = out / f"block1_{pg}.bin"
    b = bytearray(f.read_bytes() if f.exists() else (tune / f"page{pg}.bin").read_bytes())
    b += bytes(16384 - len(b))
    at = len(b.rstrip(b"\0")) + 7 & ~7
    if pg == setpg:                                     # (the flight's setup there: its image up to e_b, whose last bytes, the right
        at = max(at, setend + 7 & ~7)                   # masks' end, are zeros that the fill reads: not free)
    assert at + len(z) <= 16384, (pg, at, len(z))
    b[at:at + len(z)] = z
    f.write_bytes(b)
    table += bytes([0x80 + pmap.pg(1, 1, pg)]) + (0xC000 + at).to_bytes(2, "little") + b"\0"
    print(f"  the texts' piece RAM{k}: {len(code)} bytes, packed {len(z)}, in page {pg} at {at}")
f = out / "block1_0.bin"
b = bytearray(f.read_bytes())
o = sym["ramtx"]
assert not any(b[o:o + 8])
b[o:o + 8] = table
f.write_bytes(b)
