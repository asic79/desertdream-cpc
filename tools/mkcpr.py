"""Build a .CPR (up to 512 KB) or .XPR (up to 1.5 MB) cartridge image.

Container, per CPCWiki "Format:CPR CPC Plus cartridge file format": RIFF with
form type "AMS!", one chunk per 16K cartridge block, chunk id "cb00".."cb31".
The RIFF form type is part of the RIFF chunk's data, so the first block chunk
starts at byte 12, not byte 8.

An OUT name ending in .xpr writes the extended container (as RASM does): form
type "CXME", an "NBBK" chunk {0, 32} (32 pages a block), then one chunk a page,
id "CX" + the page number, big-endian.  Pages 0-31 are block 0, 32-63 block 1,
64-95 block 2 (the PicoGX switches blocks: docs/CPC-PLUS-NOTES.md).
"""
from __future__ import annotations

import struct
import sys

BLOCK = 0x4000


def pack(banks: list[bytes]) -> bytes:
    if len(banks) > 32:
        raise ValueError("a cartridge holds at most 32 blocks")
    body = bytearray(b"AMS!")
    for n, data in enumerate(banks):
        if len(data) > BLOCK:
            raise ValueError(f"block {n} is {len(data)} bytes, limit {BLOCK}")
        data = data + bytes(BLOCK - len(data))
        body += b"cb%02d" % n
        body += struct.pack("<I", len(data))
        body += data
        if len(data) & 1:          # RIFF chunks are word aligned
            body += b"\x00"
    out = bytearray(b"RIFF") + struct.pack("<I", len(body)) + bytes(body)
    return bytes(out)


def pack_xpr(banks: list[bytes]) -> bytes:
    if len(banks) > 96:
        raise ValueError("an .xpr holds at most 96 pages (3 blocks of 512 KB)")
    body = bytearray(b"CXME" + b"NBBK" + struct.pack("<I", 2) + bytes((0, 32)))
    for n, data in enumerate(banks):
        if len(data) > BLOCK:
            raise ValueError(f"page {n} is {len(data)} bytes, limit {BLOCK}")
        body += b"CX" + struct.pack(">H", n) + struct.pack("<I", BLOCK)
        body += data + bytes(BLOCK - len(data))
    return b"RIFF" + struct.pack("<I", len(body)) + bytes(body)


def main(argv: list[str]) -> int:
    if len(argv) < 3:
        print("usage: mkcpr.py OUT.cpr BLOCK0.bin [BLOCK1.bin ...]")
        return 2
    # GATE B (2026-11-21): an argument "N:path" places that file at block N
    # (the room pages from 16 up); any gap is an empty block.  Plain paths
    # are positional, as before.
    banks: list[bytes] = []
    for arg in argv[2:]:
        head, sep, tail = arg.partition(":")
        if sep and head.isdigit():
            at = int(head)
            if at < len(banks):
                raise ValueError(f"block {at} is already taken ({arg})")
            banks += [b""] * (at - len(banks))
            banks.append(open(tail, "rb").read())
        else:
            banks.append(open(arg, "rb").read())
    data = pack_xpr(banks) if argv[1].lower().endswith(".xpr") else pack(banks)
    with open(argv[1], "wb") as f:
        f.write(data)
    print(f"{argv[1]}: {len(data)} bytes, {len(banks)} blocks")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
