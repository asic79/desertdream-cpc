"""Disk 2's credits: the model, from the original's code (FS-UAE state dd9/4, `cache/work/credits/s4.chip`, code 0x40344).

The screen: hires, 2 bitplanes, interlaced (BPLCON0 0xA204), DIW 0x1C71 to 0x34D1 (704 x 280), both planes on one bitmap of
88 bytes a row, plane 2 one row below plane 1, modulos 88: display line r shows bitmap rows 2r (plane 1) and 2r + 1
(plane 2).  Colours 0x000, 0xFFF, 0xBBB, 0x777.  Both fields show the same rows (the copper sets the same pointers).

Each long frame (25 a second) is a step: the buffers swap (two of 592 rows), the shown one copied 2 rows up into the
other (588 rows), so the picture rises a line a step.  A counter (0x403A6) counts the steps; at 0 a text line is drawn
into the new buffer at row 560 (just below the 560 shown) after clearing its rows 560 to 587, and the counter is set to 20,
or to 10 for an empty line.  The text (0x4057A): lines ended by 0, 0xFF after the last: back to the first.  A line's glyphs
(26 rows, 196 bytes a font row, `glyph offset` from 0x40488 by the character, width from 0x404FE) are ORed in from
x = 352 - width / 2 (hires pixels; the blitter's word: x // 16, shift x % 16).

The port's addition (extra=True, the default): after the last text and two empty lines, "CONVERSION BY ASiC", "WITH ASSISTANCE FROM" (a lowercase i drawn
in the font's way: a 3-pixel dot over an 8-line stem), then the picture of crpic.py, a line a step (its H lines drawn one a step
where a text line's rows go), then the rest of the empty lines; its orange square in sprites (sprites(): over the display's lines
-3 to 279: the Plus's window from its line 0, 3 black lines above the original's).
"""
import struct, functools, pathlib
try:
    import numpy as np
except ImportError:                     # (the build's tables need only tables(): a font as lists)
    np = None

HERE = pathlib.Path(__file__).parent
W, H = 704, 280          # hires pixels, display lines
ROWS = 592               # a buffer's bitmap rows
PAL = (0x000, 0xFFF, 0xBBB, 0x777)


@functools.lru_cache(None)
def data():
    """(text lines, font rows as uint16 array [26, 98], offsets, widths) from orig.bin."""
    b = (HERE / 'orig.bin').read_bytes()
    return b


def _w(b, a):
    return struct.unpack('>H', b[a:a + 2])[0]


# orig.bin: chip RAM 0x40448..0x4D836 (the tables, the text, the expanded font)
BASE = 0x40448


@functools.lru_cache(None)
def tables():
    b = data()
    at = lambda a: a - BASE
    off = {c: _w(b, at(0x40448 + 2 * c)) for c in range(0x20, 0x5B)}
    wid = {c: _w(b, at(0x40448 + 0x76 + 2 * c)) for c in range(0x20, 0x5B)}
    t = b[at(0x4057A):]
    lines = []
    i = 0
    while True:
        j = t.index(0, i)
        lines.append(t[i:j])
        i = j + 1
        if t[i] & 0x80:
            break
    f = b[at(0x4C44E):at(0x4C44E) + 196 * 26]
    font = [[_w(f, 196 * r + 2 * k) for k in range(98)] for r in range(26)]
    if np is not None:
        font = np.array(font, np.uint32)
    return lines, font, off, wid


I_GLYPH = (1, 1, 1, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1)      # the port's lowercase i: its 13 lines (lit: 3 pixels at the left)
PIC = "PIC"                                             # the text's entry for the picture
ADD_AT = 93                                             # the addition's place: after line 90 and the empty 91, 92


@functools.lru_cache(None)
def xtables():
    """tables() with the port's addition: the text's two new entries, the glyph i (0x69) after the font's last word"""
    lines, font, off, wid = tables()
    f = [[int(v) for v in r] + [0xE000 if r_i % 2 == 0 and I_GLYPH[r_i // 2] else 0, 0] for r_i, r in enumerate(font)]
    off, wid = dict(off), dict(wid)
    off[0x69], wid[0x69] = 2 * len(font[0]), 5
    assert not any(lines[ADD_AT - 3 + 1:])                # (91 to the end empty)
    lines = lines[:ADD_AT] + [b"CONVERSION BY ASiC", b"WITH ASSISTANCE FROM", PIC] + lines[ADD_AT:]   # (reworded 2026-12-24)
    return lines, (np.array(f, np.uint32) if np is not None else f), off, wid


def drawline(buf, s, T=None):
    """OR text line s (bytes) into buf (bool [ROWS, W]) at row 560, as the blitter does."""
    lines, font, off, wid = T or tables()
    x = 0x160 - sum(wid[c] for c in s) // 2
    for c in s:
        if c != 0x20:
            o = off[c] // 2               # words
            sh = x & 15
            xw = (x >> 4) * 16             # the blitter's word (the byte address's bit 0 ignored)
            for r in range(26):
                v = ((font[r, o] << 16) | font[r, o + 1]) >> sh
                for k in range(32):
                    if v >> (31 - k) & 1 and xw + k < W:
                        buf[560 + r, xw + k] = True
        x += wid[c]


def steps(n, count0=1, extra=True, pos=None):
    """Yield the shown bitmap (bool [ROWS, W]) at steps 0..n-1.

    Step k shows the buffer made at step k - 1.  count0: the counter's value at the first step.  pos (a list): each step's
    display line of the picture's line 0 (None before it) appended before its yield."""
    T = xtables() if extra else tables()
    lines = T[0]
    if extra:
        import crpic
        pl = crpic.load()[0]
    shown = np.zeros((ROWS, W), bool)
    count, li, pk, ptop = count0, 0, None, None
    for k in range(n):
        if pos is not None:
            pos.append(ptop)
        yield shown
        new = np.zeros((ROWS, W), bool)
        new[0:588] = shown[2:590]
        if ptop is not None:
            ptop = ptop - 1 if ptop > -400 else None
        count -= 1
        if count == 0:
            new[560:588] = False
            s = lines[li]
            li = (li + 1) % len(lines)
            pk = None
            if s == PIC:
                pk, count, ptop = 0, crpic.H, 280
            elif s:
                drawline(new, s, T)
                count = 20
            else:
                count = 10
        if pk is not None:
            bits = np.unpackbits(np.frombuffer(pl[pk], np.uint8)).astype(bool)
            new[560, crpic.PX:crpic.PX + crpic.TW] |= bits
            pk += 1
        shown = new


def sprites(ptop):
    """The square over the display at the picture's place ptop (display line of its line 0): [(line, hires x, 12-bit colour)]"""
    import crpic
    if ptop is None:
        return []
    sq, pal = crpic.load()[1:]
    out = []
    for r in range(crpic.SQH):
        d = ptop + crpic.SQY + r
        if -3 <= d < H:
            for c in range(crpic.SQW):
                x = crpic.PX + crpic.SQX + 2 * c
                out += [(d, x, pal[sq[r][c] - 1]), (d, x + 1, pal[sq[r][c] - 1])]
    return out


def picture(bm):
    """Display lines from a bitmap: colour index [H, W]."""
    return bm[0:2 * H:2].astype(np.uint8) | (bm[1:2 * H:2].astype(np.uint8) << 1)


def rgb(idx):
    p = np.array([[((v >> s) & 15) * 17 for s in (8, 4, 0)] for v in PAL], np.uint8)
    return p[idx]


def cycle(extra=True):
    """Steps in one loop of the text."""
    import crpic
    lines = (xtables() if extra else tables())[0]
    return sum(crpic.H if s == PIC else 20 if s else 10 for s in lines)


if __name__ == '__main__':
    lines = tables()[0]
    print(len(lines), 'lines,', cycle(), 'steps a loop =', cycle() * 2 / 50, 's')
