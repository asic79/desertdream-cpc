#!/usr/bin/env python3
"""Disk 2's bars on the Plus: the model's frames (bars.py) as runs of lines, for bars.asm's display loop.

A line shows one ready-made row (R12 / R13, each line a CRTC frame of its own) in pen 1, its colour from a sequence.  A frame is a list
of runs, top to bottom, covering its 256 lines: each a count (256 as 0), the row's address, where its colours start.  A bar's colours
down its lines depend only on its start in the band and its height, so each such pair has one sequence (in RAM, copied at the start);
a run of a bar partly hidden starts within it.  Lines with no bar: any row, the paper's colour (a sequence of 256 of it).

    runs.py OUT  -> OUT/bars0.bin ... (16 KB pages: the sequences, then the frames' runs) and OUT/bars.inc
A frame: its number of runs, then the runs, 5 bytes each: the count, R13, R12, where its colours start (bars.asm makes them 8 in
RAM).  A length 0: the next
frame is at the next page's start.  The sequences go into the free
holes of bank 2 (the kernel's lists are in the other parts of each 2 KB): HOLES."""
import pathlib
import struct
import sys

sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bars as B  # noqa: E402

PAPER = 0x306
ROWS, PERBANK, WIDE = 88, 22, 45                # rows 1 to 88 (row n: mode 0 pixels 88 - n to 87 + n of 176), 22 in each bank's RA 0 slice
HOLES = [(a, 0x300) for a in range(0x8800, 0xC000, 0x800)] + [(0xBB00, 0x500)]   # bank 2: what the rows and the kernel leave (kernel.inc)
PAGE = 0x4000
RUNS = 31                                       # bars.asm's room in RAM (8 bytes each)


def asic(c):
    """an Amiga 0x0RGB -> the ASIC's word (red << 4 | blue, green)"""
    return (c >> 8 & 15) << 4 | (c & 15) | (c >> 4 & 15) << 8


def ma(n):
    """row n (1..88): its R13 | R12 << 8, the first word under the border"""
    bank, i = divmod(n - 1, PERBANK)
    return bank << 12 | i * WIDE


def row_address(n):
    """row n: the CPU's address of its first byte (its word 0 under the border)"""
    bank, i = divmod(n - 1, PERBANK)
    return bank * 0x4000 + i * 2 * WIDE


def colours(t, h2):
    """a bar's colours down its lines (as the model: pos from the start t, step by the height)"""
    step = (B.divs(0x10000, h2) * 0x18) & B.L32
    pos, out = (t & 0xFFFF) << 16, []
    for _ in range(min(h2, 256)):
        out.append(B.BAND[(pos >> 16) & 0xFFFF])
        pos = (pos + step) & B.L32
    return out


def model():
    """each frame's 256 lines: (n, colour) and who; n 0 = no bar"""
    b, out = B.Bars(), []
    while not b.done:
        rows, cols = b.frame()
        out.append((rows, cols, b.who))
    return out


def runs_of(rows, who):
    """a frame -> [(count, n or 0, (t, h2) or None, k)]"""
    out = []
    for line in range(256):
        n = (rows[line] + 1) // 2
        if n == 0:
            key, k = None, 0
        else:
            t, h2, k = who[line]
            key = (t, h2)
        if out and out[-1][1] == n and out[-1][2] == key and (key is None or out[-1][3] + out[-1][0] == k):
            c, *rest = out[-1]
            out[-1] = (c + 1, *rest)
        else:
            out.append((1, n, key, k))
    return out


def place(seqs):
    """the sequences (and the paper's) into the holes, longest first -> {key: address}, [(address, bytes)]"""
    free = [list(h) for h in HOLES]
    at, blocks = {}, []
    for key in sorted(seqs, key=lambda k: -len(seqs[k])):
        data = b"".join(struct.pack("<H", asic(c)) for c in seqs[key])
        hole = min((h for h in free if h[1] >= len(data)), key=lambda h: h[1], default=None)
        assert hole, f"no hole for {key}: {len(data)} bytes"
        at[key] = hole[0]
        blocks.append((hole[0], data))
        hole[0] += len(data)
        hole[1] -= len(data)
    return at, blocks


def main():
    out = pathlib.Path(sys.argv[1])
    frames = model()
    allruns = [runs_of(rows, who) for rows, cols, who in frames]
    seqs = {None: [PAPER] * 256}
    for runs in allruns:
        for c, n, key, k in runs:
            if key is not None:
                seqs.setdefault(key, colours(*key))
    at, blocks = place(seqs)
    # the check: the runs give back the model's lines
    for (rows, cols, who), runs in zip(frames, allruns):
        line = 0
        for c, n, key, k in runs:
            for j in range(c):
                want_n = (rows[line] + 1) // 2
                assert n == want_n
                if n:
                    assert seqs[key][k + j] == cols[line], (line, key, k + j)
                line += 1
        assert line == 256
    # 128 KB (2026-12-22): the first frames' runs in the extra RAM's 4 banks (0xC4 to 0xC7 at 0x4000, a 0 after a bank's last frame),
    # packed in the pages after the sequences' image (welcome.asm's zfill unpacks them while the scroller runs); the frames after them
    # as before, raw, from page BRAW on (a 0 after a page's last).  bzjobs.inc: each bank's packed stream (page index, address).
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent.parent / "tools"))
    import zxpack
    image = b"".join(struct.pack("<HH", a, len(d)) + d for a, d in blocks) + b"\0\0"
    recs = [bytes([len(r)]) + b"".join(struct.pack("<BHH", c & 255, ma(n if n else 1), at[key] + 2 * k) for c, n, key, k in r)
            for r in allruns]
    assert max(map(len, allruns)) <= RUNS
    def fill(recs, i, size):
        cur = bytearray()
        while i < len(recs) and len(cur) + len(recs[i]) + 1 <= size:
            cur += recs[i]
            i += 1
        return bytes(cur + b"\0"), i
    banks, i = [], 0
    for _ in range(4):
        bk, i = fill(recs, i, 0x4000)
        banks.append(bk)
    streams = [zxpack.encode(bk) for bk in banks]
    pages, cur, jobs = [], bytearray(image), []
    for st in streams:
        if len(cur) + len(st) > PAGE:
            pages.append(bytes(cur))
            cur = bytearray()
        jobs.append((len(pages), 0xC000 + len(cur)))
        cur += st
    braw, brawa = len(pages), 0xC000 + len(cur)               # the raw frames from here (the last stream's page), then page by page
    pg, i = fill(recs, i, PAGE - len(cur))
    pages.append(bytes(cur + pg))
    while i < len(recs):
        pg, i = fill(recs, i, PAGE)
        pages.append(pg)
    for f in out.glob("bars*.bin"):
        f.unlink()
    for i, p in enumerate(pages):
        (out / f"bars{i}.bin").write_bytes(p.ljust(PAGE, b"\0"))
    (out / "bzjobs.inc").write_text("; by poc/bars/runs.py: each extra bank's packed runs: its page (0x80 + BPG0 - 0x81 + n), address, RAM config\n"
                                    "bzjobs:\n" + "".join(f"        defb BPG0+{pg}\n        defw 0x{ad:04X}\n        defb 0x{0xC4 + k:02X}\n"
                                                         for k, (pg, ad) in enumerate(jobs)))
    first = 0
    nruns = sum(map(len, allruns))
    (out / "bars.inc").write_text(f"; by poc/bars/runs.py\nBFRAMES equ {len(frames)}\nBPAGES  equ {len(pages)}\n"
                                  f"BFIRST  equ 0x4000                ; the first frame's runs (bank 0xC4)\nBRAW    equ {braw}                    ; the first raw frame: page BPG0 + it, address BRAWA\nBRAWA   equ 0x{brawa:04X}\n"
                                  f"BPAPER  equ 0x{at[None]:04X}                  ; the paper's colours\nBPAPC   equ 0x{asic(PAPER):04X}\nBROW1   equ 0x{ma(1):04X}\n")
    print(f"{len(frames)} frames, {nruns} runs ({max(map(len, allruns))} at most), {len(seqs)} sequences, {len(image)} bytes of them,"
          f" {len(pages)} pages; packed for the extra banks {[len(x) for x in streams]}")


if __name__ == "__main__":
    main()
