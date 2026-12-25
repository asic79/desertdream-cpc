#!/usr/bin/env python3
"""Disk 2's WELCOME scroller: the model, the original's 68000 code (disk 2 offset 0x1600, loaded at 0x50000) as Python.

`orig.bin`: the file as it is on the disk, 0x50000 to 0x56E55 (code, copper list, tables, text, font sheet, the star's sine table at
0x56C56).  Frame 0 is the first frame of its interrupt (0x500D4): each frame the counter (0x500D2, from 960) goes down, the band moves
2 pixels left (0x50432) and the star and the letters' colours are set (0x502B8).  The main code fades the star's colours in (16 steps,
a step each 6 frames), waits for the counter, fades them out the same way, then the bars begin (poc/bars)."""
import pathlib
import struct
import sys


HERE = pathlib.Path(__file__).resolve().parent
O = (HERE / "orig.bin").read_bytes()
BASE = 0x50000


def w(a):
    return struct.unpack(">H", O[a - BASE:a - BASE + 2])[0]


SINE = O[0x56C56 - BASE:0x56E56 - BASE]
RAMP = [w(0x501F0 + 2 * k) for k in range((0x5022E - 0x501F0) // 2)]       # 0x501F0 to 0x5022C: dark - light - dark
TEXT = O[0x5052C - BASE:O.index(b"\xff", 0x5052C - BASE)]
WIDTH = O[0x5050C - BASE:0x50526 - BASE]                                     # A to Z
FONT = 0x50566
SPRITE_TO = [w(0x50290 + 2 * k) for k in range(9)]                           # the star's 9 colours (3 sprites), faded in to
SPRITE_START = [w(0x501AA + 4 * k) for k in range(9)]                        # and out to these (all paper)
FRAMES = 960 + 96                                                            # then the bars' own start


def ramp(base, off):
    """a word of the ramp at byte offset `off` from `base` (0x501F0, 0x5020E or 0x5022C)"""
    return RAMP[(base - 0x501F0 + off) // 2]


def glyph(c):
    """the 48 x 48 pens of a character's cell, and how many pixels it moves on (0x5046C)"""
    k = c - 0x41
    if k < 0:
        k &= 0xFF
        if k not in (0xED, 0xE0):
            return [bytearray(48) for _ in range(48)], 0x20
        a, width = (0x55822 if k == 0xED else 0x55828), 0x10
    else:
        q, r = divmod(k, 6)
        a, width = FONT + q * 0x14AC + r * 6, WIDTH[k]
    g = [bytearray(48) for _ in range(48)]
    for y in range(48):
        for p in range(3):
            row = O[a - BASE + (3 * y + p) * 36:a - BASE + (3 * y + p) * 36 + 6]
            for x in range(48):
                g[y][x] |= (row[x >> 3] >> (7 - (x & 7)) & 1) << p
    return g, width


def fade(cur, to):
    """0x50230: each nibble one step nearer its target"""
    out = []
    for c, t in zip(cur, to):
        r = [(c >> s) & 15 for s in (8, 4, 0)]
        for i, s in enumerate((8, 4, 0)):
            u = (t >> s) & 15
            r[i] += (r[i] < u) - (r[i] > u)
        out.append(r[0] << 8 | r[1] << 4 | r[2])
    return out


def frames():
    """for each frame: the band (48 x 352 pens, as shown), the pens' colours 1 to 7, the star's three sprites (x, y on the screen
    of 352 x 256: line 0 is the Amiga's 0x29), their 9 colours"""
    band = [bytearray(400) for _ in range(48)]
    pos, wait = 0, 0
    ph = [w(0x503B2), w(0x503B4), w(0x503B6), w(0x503B8)]
    trail = []
    spr = list(SPRITE_START)
    d0 = d1 = 0                                         # 0x502B4, 0x502B6: from the frame before
    out = []
    for f in range(FRAMES):
        # 0x50432: the band 2 pixels left, a new character when the last one has gone by
        for row in band:
            row[:-2] = row[2:]
            row[-2:] = b"\0\0"
        wait -= 2
        if wait <= 0:
            if pos >= len(TEXT):
                pos = 0
            g, wait = glyph(TEXT[pos])
            pos += 1
            for row, gr in zip(band, g):
                row[352:400] = gr
        # 0x502B8: the letters' colours from the star's place in the frame before, then the star
        pens = {}
        k = ((d1 - 0x80) >> 5)
        k += k >> 1
        pens[1] = ramp(0x5020E, 2 * k)
        k = (d1 >> 4) * 2
        pens[2] = ramp(0x501F0, k)
        pens[4] = ramp(0x5020E, -k)
        k = int(d0 / 0x14) * 2
        pens[5] = ramp(0x5020E, k)
        pens[3] = ramp(0x5022C, -k - 4)
        for p in (6, 7):
            pens[p] = w(0x5018E + 4 * (p - 1))
        d0 = SINE[ph[2]] + SINE[ph[3]]
        d1 = SINE[ph[0]] + SINE[ph[1]]
        x = (d0 * 0x16 >> 4)
        y = d1 + 0x24 - 0x29
        trail = [(x, y)] + trail[:2]
        ph = [(ph[0] + 4) & 0x1FF, (ph[1] + 5) & 0x1FF, (ph[2] + 4 + (ph[3] >= 5)) & 0x1FF, (ph[3] - 5) & 0x1FF]   # (one long addition: -5 carries)
        # the main code's fades
        if f < 96 and f % 6 == 5:
            spr = fade(spr, SPRITE_TO)
        if f >= 960 and (f - 960) % 6 == 5:
            spr = fade(spr, SPRITE_START)
        out.append(([bytes(row[:352]) for row in band], pens, list(trail), list(spr)))
    return out


def main():
    import sys
    if len(sys.argv) > 1:
        print("  the scroller:", build(sys.argv[1]), "words of strip")
        return
    fr = frames()
    import collections
    worst = collections.Counter()
    for b, pens, _, _ in fr:
        used = set(b"".join(b)) - {0}
        cols = {pens[p] for p in used}
        worst[len(cols)] += 1
    print(len(fr), "frames; distinct letter colours on the screen per frame:", dict(worst))


# ---- the Plus: what the cartridge holds

BAND_TOP = 0x90 - 0x29                                  # the band's first line on the screen (103: the CRTC's line 7 of a row)
WORDS = 45                                              # R1: the first under the border (the soft scroll's bit 7), 44 seen
COLS = (FRAMES + 3) // 4 + WORDS                        # the strip's words (8 of the original's pixels each) that are ever shown
PERPAGE = 0x4000 // 96                                  # a word of the strip: 48 lines x 2 bytes
SPRX0 = 16                                              # the sprites' X of the original's x 0: the border hides 16 half pixels


def strip():
    """the text as the band shows it: band(f)[y][x] = strip[y][x + 2f] (each character's cell copied over the one before at the
    place 352 + 2 x the frame it is copied in)"""
    t = [bytearray(8 * COLS + 64) for _ in range(48)]
    pos, wait = 0, 0
    for f in range(FRAMES):
        wait -= 2
        if wait <= 0:
            if pos >= len(TEXT):
                pos = 0
            g, wait = glyph(TEXT[pos])
            pos += 1
            x = 352 + 2 * f
            for row, gr in zip(t, g):
                row[x:x + 48] = gr
    return [row[:8 * COLS] for row in t]


def half(t):
    """mode 0: one pixel for two; a thin light line (pen 1) wins, else the left one"""
    return [bytes(1 if b == 1 else a for a, b in zip(row[0::2], row[1::2])) for row in t]


def pack0(pens):
    b = lambda p: (p & 1) << 7 | (p >> 2 & 1) << 5 | (p >> 1 & 1) << 3 | (p >> 3 & 1) << 1
    return bytes(b(int(pens[i])) | b(int(pens[i + 1])) >> 1 for i in range(0, len(pens), 2))


def plus_colour(c):
    """an Amiga colour as the ASIC's two bytes: red << 4 | blue, green"""
    return bytes(((c >> 8 & 15) << 4 | (c & 15), c >> 4 & 15))


def sprite_images():
    """the three sprites' 16 x 8 pixels (0x503BE, 0x503E6, 0x5040E: two planes)"""
    out = []
    for a in (0x503BE, 0x503E6, 0x5040E):
        img = [w(a + 2 * k) for k in range(16)]
        out.append([(img[2 * y] >> (15 - x) & 1) | (img[2 * y + 1] >> (15 - x) & 1) << 1 for y in range(8) for x in range(16)])
    return out


def fades():
    """the star's 9 colours after each step: 0 to 16 in, 17 to 32 out"""
    spr, out = list(SPRITE_START), [list(SPRITE_START)]
    for to in [SPRITE_TO] * 16 + [SPRITE_START] * 16:
        spr = fade(spr, to)
        out.append(spr)
    return out


def build(out):
    """the strip's pages (wstrip0.bin, ...) and wdata.inc: the tables the scroller's code reads"""
    out = pathlib.Path(out)
    h = half(strip())
    cols = [b"".join(pack0(h[y][4 * c:4 * c + 4]) for y in range(48)) for c in range(COLS)]
    # wstrip0.bin: the words packed in groups of 4 (welcome.asm's wcol unpacks one into WBUF), after a table of their offsets
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent.parent / "tools"))
    import zxpack
    groups = [zxpack.encode(b"".join(cols[g:g + 4])) for g in range(0, COLS, 4)]
    tab, at = bytearray(), 2 * len(groups)
    for g in groups:
        tab += struct.pack("<H", at)
        at += len(g)
    assert at <= 0x4000, at
    (out / "wstrip0.bin").write_bytes(bytes(tab) + b"".join(groups))
    for f in out.glob("wstrip*.bin"):                   # (an older build's other pages)
        if f.name != "wstrip0.bin":
            f.unlink()
    by = lambda f: b"".join(f(v) for v in range(256))
    col = lambda base, off: plus_colour(ramp(base, off))

    def p1(d1):
        k = (d1 - 0x80) >> 5
        k += k >> 1
        return col(0x5020E, 2 * k)
    tabs = {                                            # by the star's place, x (d0) or y (d1), 0 to 255
        "wt_pen1": by(p1),
        "wt_pen2": by(lambda d1: col(0x501F0, (d1 >> 4) * 2)),
        "wt_pen3": by(lambda d0: col(0x5022C, -int(d0 / 0x14) * 2 - 4)),
        "wt_pen4": by(lambda d1: col(0x5020E, -(d1 >> 4) * 2)),
        "wt_pen5": by(lambda d0: col(0x5020E, int(d0 / 0x14) * 2)),
        "wt_sprx": by(lambda d0: struct.pack("<H", SPRX0 + 2 * (d0 * 0x16 >> 4))),
        "wt_pen67": b"".join(plus_colour(w(0x5018E + 4 * (p - 1))) for p in (6, 7)),
        "wt_fade": b"".join(b"".join(plus_colour(c) for c in s) for s in fades()),
        "wt_star": bytes(v and v + 3 * k for k, im in enumerate(sprite_images()) for v in im),
        "wt_sine": SINE,
        "wt_phase": b"".join(struct.pack("<H", w(0x503B2 + 2 * k)) for k in range(4)),
        # each line of the band: the high byte of its CRTC line's 2 KB, its row x 45 + 44 (the word that comes in)
        "wt_lines": b"".join(bytes([0xC0 + 8 * ((y + 7) % 8)]) + struct.pack("<H", 45 * ((y + 7) // 8) + 44) for y in range(48)),
    }
    lines = ["; generated by poc/welcome/welcome.py: the scroller's tables", f"WCOLS equ {COLS}", f"WPERPAGE equ {PERPAGE}",
             f"WFRAMES equ {FRAMES}", f"WBAND equ {BAND_TOP}", f"WPAGES equ {(COLS + PERPAGE - 1) // PERPAGE}"]
    for k, v in tabs.items():
        lines.append(f"{k}:")
        lines += [" defb " + ",".join(str(b) for b in v[i:i + 32]) for i in range(0, len(v), 32)]
    (out / "wdata.inc").write_text("\n".join(lines) + "\n")
    return len(cols)


if __name__ == "__main__":
    main()
