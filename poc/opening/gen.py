#!/usr/bin/env python3
"""Disk 2's opening: the model, to the bit, of what opening.asm shows, and its data.

    gen.py OUT                  OUT/opening.inc, OUT/op*.bin (the data's pages)
    gen.py SHEET.png TICK...    what the model shows
    gen.py --report             each tick: what is written, how long it takes

The recording (cache/work/disk2/disk2.mkv; rects.txt by measure.py; ticks: disk 2's tune's, "WELCOME"'s purple is 54):
- to LABEL: disk 1's last picture, the disk asking for disk 2 (poc/theend's disk.png, disk.txt);
- LABEL: its label becomes "LOCATED IN DF1:" and the shutter opens (disk.png, disk.txt: art.py, with disk 1's sprites above it);
- from RECT: a grey rectangle grows out of the shutter's window, lighter every few frames; it covers the disk by tick 20 and the
  screen by 22; white, greys, then purple, smaller and bigger, still from 50 on.
The recording has every other frame: a tick it lacks takes the edges halfway between its neighbours, the colour of the one before.

On the Plus: mode 1, the welcome screen's shape (45 words a line, 32 rows, the first 8 pixels under the border: nothing changes the
sync).  The disk at (DX, DY): its bitmap a ring from MA 0x1000 (disk 1's, bank 1) or 0x3000 (disk 2's, bank 3), each line's three
pens from a table (TABLE1, TABLE2) set in step with the beam (as poc/theend), its 16 sprites over it.
- to WIDE - 1 the rectangle is in disk 2's bitmap: on each of its lines one pen is its grey (the one the rest of the line needs
  least; what had it outside takes the nearest of the others); a sprite's points under it are cleared;
- from WIDE it is as wide as the disk: on its lines all three pens are its colour; the sprites on them are hidden, and made black;
- from FULL the screen is bank 1 (empty by then): pen 0 the rectangle's colour on its lines (set after a raster interrupt at its
  first and its last), black elsewhere; the bands beside it are those black sprites, 32 x 64.  Disk 2's bitmap, the tables and the
  sprites' RAM are cleared again meanwhile, for "WELCOME" (poc/welcome) from END.
What changes from one tick to the next is written during the frame before it: in the loop over the disk, 5 bytes a line to what the
beam has passed (stream()'s records), then after it (its ops); while the rectangle is the screen, after its first and its last line.
"""
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]

W, H = 360, 256                                       # the screen: mode 1 pixels, lines
BYTES = 90
DX, DY = 104, 43                                      # the disk's place
DW, DH = 160, 169
START, LABEL, RECT, WIDE, FULL, END = -92, -42, -30, 17, 20, 54
AMIGA = (230, 115.5, 2.085, 2.09)                     # the disk's top left and size in the recording (art.py)
TABLE1, TABLE2, SCRATCH = 0x8000, 0x8400, 0x87F8      # the lines' pens; where the loop's spare writes go
BANK = {1: 0x4000, 3: 0xC000}
W8 = (.55, .8, .4)
MAG = {1: 1, 2: 2, 4: 3}
SOLIDV = bytes([1]) * 256                             # a black sprite (pen 1: ink 0x000)


def rgb(c):
    return [(c >> s & 15) * 17 for s in (8, 4, 0)]


def word(c):
    """the ASIC's colour: red << 4 | blue, green"""
    return (c >> 8) << 4 | c & 15 | (c >> 4 & 15) << 8


def unword(w):
    return (w >> 4 & 15) << 8 | (w >> 8 & 15) << 4 | w & 15


def dist(a, b):
    return sum(((u - v) * w) ** 2 for u, v, w in zip(rgb(a), rgb(b), W8))


# ---- the artwork
def art(folder):
    """-> rows of pens (0-3) DH x DW, sprites [(x, y, z, 256 pens)] in the ASIC's order (sprite 0 first: in front), inks, line pens"""
    from PIL import Image
    m = Image.open(folder / "disk.png")
    t = [r for r in (folder / "disk.txt").read_text().split("\n") if r and r[0] != "#"]
    d = list(m.tobytes())
    spr = [(int(x), int(y), int(z), [int(v, 16) for v in p]) for x, y, z, p in (r.split() for r in t[1:17])]
    return ([d[y * m.width:(y + 1) * m.width] for y in range(m.height)], spr[::-1], [int(v, 16) for v in t[0].split()],
            [[int(v, 16) for v in r.split()] for r in t[17:]])


DISK1 = art(HERE.parent / "theend")
DISK2 = art(HERE)
assert DISK1[2] == DISK2[2]


# ---- the rectangle, from the recording
def rects():
    """tick -> ((left, right, top, bottom) on the screen, right and bottom the first outside; colour), ticks RECT to END - 1"""
    ax, ay, sx, sy = AMIGA
    got = {}
    for r in (HERE / "rects.txt").read_text().split("\n"):
        if not r or r[0] == "#" or "none" in r:
            continue
        v = r.split()
        t = int(float(v[1]) // 1)
        x0, x1, y0, y1 = map(int, v[2:6])
        box = (round(DX + (x0 - ax) / sx), round(DX + (x1 + 1 - ax) / sx), round(DY + (y0 - ay) / sy), round(DY + (y1 + 1 - ay) / sy))
        got[t] = (max(0, box[0]), min(W, box[1]), max(0, box[2]), min(H, box[3])), int(v[6], 16)
    assert min(got) == RECT, min(got)
    out = {}
    for t in range(RECT, END):
        if t in got:
            out[t] = got[t]
        elif t - 1 in got and t + 1 in got:
            out[t] = tuple((p + q) // 2 for p, q in zip(got[t - 1][0], got[t + 1][0])), got[t - 1][1]
        else:
            out[t] = out[t - 1]
    full = None                                         # once the whole screen, the whole screen: the capture's boxes then jump in
    for t in range(RECT, END):                          # and out a few pixels every other tick (24.8 frames a second of FS-UAE's);
        box, colour = out[t]                            # at 25 pictures a second the sides flickered, bands left and right (the
        if full:                                        # ASiC's report, 2026-12-23).  The colours as they were
            out[t] = full, colour
        elif box[0] <= 1 and box[1] == W and box[2] == 0 and box[3] == H:
            full = box
    return out


RECTS = rects()


# ---- the Plus's state at each tick
class State:
    """what the Plus has at a tick: the RAM's parts, the ASIC's, and how the frame is shown"""
    PARTS = ("bank1", "bank3", "table1", "table2", "spram")

    def __init__(self):
        self.bank1, self.bank3, self.spram = bytearray(0x4000), bytearray(0x4000), bytearray(0x1000)
        self.table1, self.table2 = bytearray(6 * DH), bytearray(6 * DH)
        self.spregs = [(0, 0, 0)] * 16                    # x (mode 2 pixels), y, magnification (the ASIC's byte)
        self.inks = [0] * 15
        self.show = 1                                     # 1, 3: the disk in that bank; 0: the rectangle on bank 1 (empty)
        self.lines, self.colour = (0, 0), 0               # show 0: pen 0 the colour on these lines

    def copy(self):
        s = State()
        for k in self.PARTS:
            setattr(s, k, bytearray(getattr(self, k)))
        s.spregs, s.inks, s.show, s.lines, s.colour = list(self.spregs), list(self.inks), self.show, self.lines, self.colour
        return s

    def table(self):
        return self.table1 if self.show == 1 else self.table2


def d_addr(line, byte):
    """a disk's screen: 45 words a row, a ring of 1024 words in each 2 KB (from the bank's start)"""
    w = (line >> 3) * 45 + (byte >> 1)
    return (line & 7) * 0x800 + (2 * w + (byte & 1)) % 0x800


D_LINE = {d_addr(DY + y, b): y for y in range(DH) for b in range(BYTES)}       # a disk's byte -> its line (0 to DH - 1)


def m1(pens4):
    b = 0
    for i, v in enumerate(pens4):
        b |= ((v & 1) << 7 | (v >> 1) << 3) >> i
    return b


def unm1(b):
    return [(b << i >> 7 & 1) | (b << i >> 3 & 1) << 1 for i in range(4)]


def bitmap(mem, rows, lines=range(DH)):
    for y in lines:
        for x in range(0, DW, 4):
            mem[d_addr(DY + y, (DX + x) // 4)] = m1(rows[y][x:x + 4])


def pentable(tab, pens, lines=range(DH)):
    for y in lines:
        tab[6 * y:6 * y + 6] = b"".join(word(c).to_bytes(2, "little") for c in pens[y])


def sprites(s, spr, which=range(16)):
    for k in which:
        x, y, z, p = spr[k]
        s.spram[256 * k:256 * k + 256] = bytes(p)
        s.spregs[k] = (2 * (x + DX), y + DY, MAG[2] << 2 | MAG[z])


def states():
    """tick -> State, START - 1 (all empty) to END - 1"""
    s, keep = State(), {}
    out = {START - 1: s}
    changed = [k for k in range(16) if DISK1[1][k] != DISK2[1][k]]
    for t in range(START, END):
        s = s.copy()
        if t == START:
            bitmap(s.bank1, DISK1[0])
            pentable(s.table1, DISK1[3])
            sprites(s, DISK1[1])
            s.inks = DISK1[2] + [0] * (15 - len(DISK1[2]))    # (a sprite's pen v: ink v - 1; pen 1 black)
        elif t < LABEL:                                   # disk 2's bitmap and table, a part each tick (not shown yet)
            n = -(-DH // (LABEL - START - 2))
            k = t - START - 1
            bitmap(s.bank3, DISK2[0], range(k * n, min(DH, k * n + n)))
            pentable(s.table2, DISK2[3], range(k * n, min(DH, k * n + n)))
        elif t == LABEL:
            s.show = 3
            sprites(s, DISK2[1], changed)
        elif t < LABEL + 23:                              # disk 1's bitmap and table cleared, a part each tick
            k = t - LABEL - 1
            bitmap(s.bank1, [[0] * DW] * DH, range(8 * k, min(DH, 8 * k + 8)))
            if k == 21:
                s.table1[:] = bytes(len(s.table1))
        rect = RECTS.get(t)
        if rect and t < FULL:
            put_rect(s, t, *rect, keep)
        if t >= FULL:
            second(s, t, *rect)
        out[t] = s
    assert not any(out[FULL].bank1), "bank 1 is the second screen"
    assert not any(out[END - 1].bank3) and not any(out[END - 1].spram) and not any(out[END - 1].table2)
    return out


def put_rect(s, t, box, colour, keep):
    """the rectangle on disk 2: in the bitmap to WIDE - 1, by the pens from WIDE; keep: each line's pen for it the tick before"""
    l, r, top, bot = box
    px, spr, ink, pens = DISK2
    for y in range(DH):
        line = DY + y
        inside = top <= line < bot
        if t >= WIDE:
            pentable(s.table2, {y: [colour] * 3 if inside else pens[y]}, [y])
            continue
        if not inside:                                    # (what was the rectangle's comes back)
            bitmap(s.bank3, px, [y])
            pentable(s.table2, pens, [y])
            continue
        a, b = max(0, l - DX), min(DW, r - DX)
        outside = px[y][:a] + px[y][b:]
        use = [sum(1 for v in outside if v == k) for k in (1, 2, 3)]
        g = min((1, 2, 3), key=lambda k: (use[k - 1], -k))
        if y in keep and use[keep[y] - 1] <= use[g - 1] + 2:    # (the same pen as before: fewer writes)
            g = keep[y]
        keep[y] = g
        cols = [0] + pens[y]
        to = min((k for k in (0, 1, 2, 3) if k != g), key=lambda k: dist(cols[g], cols[k]))
        row = [g if a <= x < b else (to if v == g else v) for x, v in enumerate(px[y])]
        bitmap(s.bank3, {y: row}, [y])
        lp = list(pens[y])
        lp[g - 1] = colour
        pentable(s.table2, {y: lp}, [y])
    for k, (x, y, z, p) in enumerate(spr):
        if t >= WIDE:                                     # hidden if on its lines (its RAM then does not matter)
            hit = any(v and top <= DY + y + (i >> 4) * z + j < bot for i, v in enumerate(p) for j in range(z))
            if hit or not s.spregs[k][2]:
                s.spregs[k] = (s.spregs[k][0], s.spregs[k][1], 0)
            continue
        q = bytearray(p)                                  # its points under it cleared (a row z lines high: if half of it is)
        for i, v in enumerate(p):
            col, ys = DX + x + (i & 15), [DY + y + (i >> 4) * z + j for j in range(z)]
            if v and l <= col < r and 2 * sum(1 for u in ys if top <= u < bot) >= z:
                q[i] = 0
        s.spram[256 * k:256 * k + 256] = q
    if t >= WIDE + 1:                                     # the hidden ones black, 6 a tick (12 needed at FULL)
        solid(s, 6)


def solid(s, n):
    for k in range(16):
        if n and not s.spregs[k][2] and s.spram[256 * k:256 * k + 256] != SOLIDV:
            s.spram[256 * k:256 * k + 256] = SOLIDV
            n -= 1


def bands(box):
    """the black sprites beside the rectangle: [(x mode 2 pixels, y)], 32 pixels x 64 lines each; 4 rows, or 3 over its lines if
    there are 3 or 4 columns"""
    l, r, top, bot = box
    cols = []
    if l > 8:                                             # (the first 8 are under the border)
        cols += [max(0, l - 32)] + ([max(0, l - 64)] if l > 40 else [])
        assert l <= 72
    if r < W:
        cols += [r] + ([r + 32] if W - r > 32 else [])
        assert W - r <= 64
    rows = [0, 64, 128, 192] if len(cols) <= 2 else [top, (top + bot - 64) // 2, bot - 64]
    assert len(cols) * len(rows) <= 16 and (len(rows) == 4 or bot - top <= 192), box
    return [(2 * x, y) for x in cols for y in rows]


def second(s, t, box, colour):
    l, r, top, bot = box
    s.show, s.lines, s.colour = 0, (top, bot), colour
    if t < FULL + 2:
        solid(s, 16)
    black = [k for k in range(16) if s.spram[256 * k:256 * k + 256] == SOLIDV]
    b = bands(box)
    assert len(b) <= len(black), (t, len(b), len(black))
    s.spregs = [(0, 0, 0)] * 16
    for (x, y), k in zip(b, black):
        s.spregs[k] = (x, y, 3 << 2 | 3)
    k = t - FULL                                          # (cleared again for WELCOME, a part each tick: they are not shown now)
    bitmap(s.bank3, [[0] * DW] * DH, range(8 * k, min(DH, 8 * k + 8)))
    if k == 22:
        s.table2[:] = bytes(len(s.table2))
    if t >= END - 4:                                      # (full: no bands)
        assert not b, t
        q = t - (END - 4)
        s.spram[0x400 * q:0x400 * q + 0x400] = bytes(0x400)


# ---- what it shows
def screen(s):
    """H lines x W colours"""
    if s.show == 0:
        top, bot = s.lines
        out = [[s.colour if top <= line < bot else 0] * W for line in range(H)]
    else:
        out, mem, tab = [], s.bank1 if s.show == 1 else s.bank3, s.table()
        for line in range(H):
            y = line - DY
            if 0 <= y < DH:
                p = [0] + [unword(int.from_bytes(tab[6 * y + 2 * k:6 * y + 2 * k + 2], "little")) for k in range(3)]
                out.append([p[v] for b in range(BYTES) for v in unm1(mem[d_addr(line, b)])])
            else:
                out.append([0] * W)
    for k in range(15, -1, -1):                           # (sprite 0 in front)
        x, y, mag = s.spregs[k]
        if not mag:
            continue
        mx, my = {1: 1, 2: 2, 3: 4}[mag >> 2], {1: 1, 2: 2, 3: 4}[mag & 3]
        for i in range(256):
            v = s.spram[256 * k + i] & 15
            if not v:
                continue
            for j in range(my):
                line = y + (i >> 4) * my + j
                for a in range(mx):
                    hx = x + (i & 15) * mx + a                # mode 2 pixels
                    if 0 <= line < H and 0 <= hx < 2 * W:
                        out[line][hx // 2] = s.inks[v - 1]
    for r in out:                                         # (the first 8 under the border)
        r[:8] = [0] * 8
    return out


def picture(s):
    from PIL import Image
    o = Image.new("RGB", (W, H))
    o.putdata([tuple(rgb(c)) for r in screen(s) for c in r])
    return o


# ---- what each tick writes
OP_RAM, OP_PUSH = 0xFD, 0xFE                          # (the ops start with the ASIC's page in)
REC = 5                                               # bytes a loop's line writes


def asic_image(s):
    m = bytearray(0x2500)                                 # 0x4000 to 0x6500: the sprites' RAM, their places, the inks
    m[:0x1000] = s.spram
    for k, (x, y, mag) in enumerate(s.spregs):
        m[0x2000 + 8 * k:0x2000 + 8 * k + 5] = bytes([x & 255, x >> 8, y & 255, y >> 8 & 255, mag])
    for i, c in enumerate(s.inks):
        m[0x2422 + 2 * i:0x2424 + 2 * i] = word(c).to_bytes(2, "little")
    return m


def ram_parts(s):
    return [(BANK[1], s.bank1), (BANK[3], s.bank3), (TABLE1, s.table1), (TABLE2, s.table2)]


def ram_byte(s, x):
    for base, part in ram_parts(s):
        if base <= x < base + len(part):
            return part[x - base]
    if TABLE1 <= x < TABLE1 + 0x800:
        return 0                                          # (the rest of 0x8000-0x87FF: nothing; the loop's spare writes)
    return None


def changes(a, b):
    """-> {address: byte} of the RAM, {address: byte} of the ASIC's page"""
    ram = {base + i: v for (base, o), (_, n) in zip(ram_parts(a), ram_parts(b)) for i, (u, v) in enumerate(zip(o, n)) if u != v}
    oa, na = asic_image(a), asic_image(b)
    return ram, {0x4000 + i: v for i, (u, v) in enumerate(zip(oa, na)) if u != v}


def free_from(a, addr, asic):
    """the first line of the loop (0 to DH) from which `addr` may be written while State a is shown; None: not in the loop"""
    if not asic:
        if BANK[1] <= addr < BANK[1] + 0x4000:
            return None                                   # (the ASIC's page is in during the loop)
        if addr >= BANK[3] and a.show == 3:
            y = D_LINE.get(addr - BANK[3])
            return 0 if y is None else y + 1
        for tab, show in ((TABLE1, 1), (TABLE2, 3)):
            if tab <= addr < tab + 6 * DH and a.show == show:
                return (addr - tab) // 6 + 1
        return 0
    if addr >= 0x5000:
        return None                                       # (their places and inks: after the loop)
    x, y, mag = a.spregs[(addr - 0x4000) >> 8]
    if not mag:
        return 0
    return max(0, min(DH, y + 16 * {1: 1, 2: 2, 3: 4}[mag & 3] - DY))


def ops_for(chg):
    """{address: byte} -> the writes: fills (4 alike or more) and copies of neighbours"""
    out, keys = [], sorted(chg)
    i = 0
    while i < len(keys):
        a = keys[i]
        j = i
        while j + 1 < len(keys) and keys[j + 1] - a < 124 and keys[j + 1] - keys[j] == 1:
            j += 1
        part = bytes(chg[k] for k in keys[i:j + 1])
        if len(part) >= 4 and len(set(part)) == 1:
            out.append(bytes([0x80 | len(part), a & 255, a >> 8, part[0]]))
        else:
            out.append(bytes([len(part), a & 255, a >> 8]) + part)
        i = j + 1
    return out


def push_ops(asic):
    """whole sprites made alike (black, or cleared): a push each 2 bytes -> (ops, what is left)"""
    out, left = [], dict(asic)
    for k in range(16):
        r = range(0x4000 + 256 * k, 0x4000 + 256 * k + 256)
        if all(x in left for x in r) and len({left[x] for x in r}) == 1:
            v = left[r[0]]
            out.append(bytes([OP_PUSH, (r[-1] + 1) & 255, (r[-1] + 1) >> 8, 128, v, v]))
            for x in r:
                del left[x]
    return out, left


def stream(a, b, loop=True):
    """the writes from State a to State b while a is shown: (the loop's records [(address | 0x10000 if the ASIC's, 5 bytes)], the ops
    after it)"""
    ram, asic = changes(a, b)
    recs = []
    if loop and a.show:
        bimg = asic_image(b)
        cand, done = [], set()
        for isa, mem in ((False, ram), (True, asic)):
            for x in sorted(mem):
                if (x, isa) in done or free_from(a, x, isa) is None:
                    continue
                chunk = [x + i for i in range(REC) if x + i in mem]
                fr = [free_from(a, c, isa) for c in chunk]
                if None in fr:
                    continue
                if not isa and any(ram_byte(b, x + i) is None for i in range(REC)):
                    continue
                cand.append((max(fr), x, isa))
                done.update((c, isa) for c in range(x, x + REC))
        cand.sort()
        n = min(len(cand), DH - 1)                         # on the last n lines of the loop
        while n and any(fr > DH - n + i for i, (fr, _, _) in enumerate(cand[:n])):
            n -= 1
        for fr, x, isa in cand[:n]:
            if isa:
                vals = bytes(bimg[x - 0x4000 + i] for i in range(REC))
            else:
                vals = bytes(ram_byte(b, x + i) for i in range(REC))
            recs.append((x | (0x10000 if isa else 0), vals))
            for i in range(REC):
                (asic if isa else ram).pop(x + i, None)
    late = {x: v for x, v in asic.items() if x >= 0x6000}  # the sprites' places, the inks: (B) where the beam allows
    pushes, early = push_ops({x: v for x, v in asic.items() if x < 0x6000})
    a_ops = pushes + ops_for(early) + ([bytes([OP_RAM])] if ram else []) + ops_for(ram)
    return recs, b"".join(a_ops) + b"\0", b"".join(ops_for(late)) + b"\0"


def decode(ops):
    """the ops as ("copy", address, bytes), ("fill", address, n, value), ("push", end address, words, value), ("ram",)"""
    out, i = [], 0
    while ops[i]:
        op = ops[i]
        if op == OP_RAM:
            out.append(("ram",))
            i += 1
        elif op == OP_PUSH:
            out.append(("push", ops[i + 1] | ops[i + 2] << 8, ops[i + 3], ops[i + 4]))
            i += 6
        elif op & 0x80:
            out.append(("fill", ops[i + 1] | ops[i + 2] << 8, op & 0x7F, ops[i + 3]))
            i += 4
        else:
            out.append(("copy", ops[i + 1] | ops[i + 2] << 8, ops[i + 3:i + 3 + op]))
            i += 3 + op
    return out


LONG = 16                                             # copies and fills longer than this by LDIR


B255 = 3611                                           # us from the start of the B code after line 255's interrupt to the end of a pen
                                                      # write at the right border of the next frame's line 1 (opening.asm's os255)


def compile_ops(ops, at, pen=None):
    """the ops as Z80 code at address at, its long copies' bytes after it, then ret -> (bytes, us).  The ASIC's page in at the start
    (its "ram" pages the RAM in).  pen (us, colour): then wait, pen 0 that colour by that time from the start"""
    code, us, data, fix = bytearray(), 0, bytearray(), []
    w = lambda x: [x & 255, x >> 8 & 255]

    def put(n, *b):
        nonlocal us
        code.extend(b)
        us += n

    def short(x, v):                                  # bytes v at x: a word at a time, ld hl,nn / ld (nn),hl
        k = 0
        while k + 1 < len(v):
            put(3, 0x21, v[k], v[k + 1])
            put(5, 0x22, *w(x + k))
            k += 2
        if k < len(v):
            put(2, 0x3E, v[k])
            put(4, 0x32, *w(x + k))
    for op in decode(ops):
        if op[0] == "ram":
            put(3, 0x01, RMR2_P0_LO, 0x7F)            # ld bc,0x7F00+RMR2_P0 / out (c),c
            put(4, 0xED, 0x49)
        elif op[0] == "push":
            _, end, words, v = op
            put(6, 0xED, 0x73, *w(SCRATCH))           # ld (SCRATCH),sp
            put(3, 0x31, *w(end))                     # ld sp,end
            put(3, 0x21, v, v)
            for _ in range(words):
                put(4, 0xE5)
            put(6, 0xED, 0x7B, *w(SCRATCH))           # ld sp,(SCRATCH)
        elif op[0] == "fill":
            _, x, n, v = op
            if n <= LONG:
                short(x, bytes([v]) * n)
            elif x + n > BANK[3]:                     # (under the upper ROM: an ldir would read the ROM, so pushes from the end)
                assert x >= BANK[3], x
                if n & 1:
                    short(x, bytes([v]))
                    x, n = x + 1, n - 1
                put(6, 0xED, 0x73, *w(SCRATCH))       # ld (SCRATCH),sp
                put(3, 0x31, *w(x + n))               # ld sp,its end
                put(3, 0x21, v, v)                    # ld hl,vv
                words = n // 2
                while words >= 8:                     # ld b,q / 8 x push hl / djnz
                    q = min(255, words // 8)
                    put(2, 0x06, q)
                    for _ in range(8):
                        put(0, 0xE5)
                    put(0, 0x10, 0xF6)                # (djnz back over the 8 pushes and itself: -10)
                    nonlocal_us = 32 * q + 4 * (q - 1) + 3
                    put(nonlocal_us, *())
                    words -= 8 * q
                for _ in range(words):
                    put(4, 0xE5)
                put(6, 0xED, 0x7B, *w(SCRATCH))       # ld sp,(SCRATCH)
            else:
                put(3, 0x21, *w(x))
                put(3, 0x36, v)                       # ld (hl),v
                put(3, 0x11, *w(x + 1))
                put(3, 0x01, *w(n - 1))
                put(6 * (n - 1) - 1, 0xED, 0xB0)
        else:
            _, x, v = op
            if len(v) <= LONG:
                short(x, v)
            else:
                fix.append((len(code) + 1, len(data)))
                put(3, 0x21, 0, 0)                    # ld hl,(its bytes)
                put(3, 0x11, *w(x))
                put(3, 0x01, *w(len(v)))
                put(6 * len(v) - 1, 0xED, 0xB0)
                data += v
    if pen is not None:
        until, colour = pen
        left = until - us - 8
        assert left >= 10, left
        k, r = divmod(left - 3 + 1, 7)                # ld bc,k / dec bc / ld a,b / or c / jr nz: 3 + 7k - 1 us
        if k:
            put(3 + 7 * k - 1, 0x01, *w(k), 0x0B, 0x78, 0xB1, 0x20, 0xFB)
        else:
            r = left
        for _ in range(r):
            put(1, 0x00)
        assert us + 8 == until, (us, until)
        put(3, 0x21, *w(word(colour)))
        put(5, 0x22, *w(0x6400))
    put(3, 0xC9)                                      # (oscene.inc's oplayb/oplaya put the tune's block back, from the RAM)
    for k, d in fix:
        code[k:k + 2] = bytes(w(at + len(code) + d))
    return bytes(code + data), us


def report():
    S = states()
    for t in range(START, END):
        recs, a, b = stream(S[t - 1], S[t], t > START)
        (ca, ua), (cb, ub) = compile_ops(a, 0xC000), compile_ops(b, 0xC000)
        print(f"{t:4d} {'D' + str(S[t].show) if S[t].show else 'S '} loop {len(recs):3d}  A {len(ca):6d} bytes {ua / 1000:5.1f} ms"
              f"  B {len(cb):4d} bytes {ub / 1000:4.1f} ms")


CTRL = 17                                             # (+ the block byte: poc/cart's single cart)
REC2 = 2 + REC                                        # a loop record: the address, the bytes
RMR2_P0_LO = 0xA0                                     # (plus.inc's RMR2_P0: the RAM at 0x4000)
PAGE0 = int(__import__("os").environ.get("OPPAGE0", 1))                                             # the data's first cart page


def cartpg(n):
    """the data's page n -> the cart's (joined, OPPAGE0 set: disk 2's block 0, poc/cart/pmap.py; alone: the opening's own cart)"""
    if "OPPAGE0" not in __import__("os").environ:
        return n
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "cart"))
    import pmap
    return pmap.pg(2, 0, n)


def place():
    """each tick's block (and the END's ret) -> (the cart's block, page, offset): $OPPLACE's (a JSON list, poc/cart/cart.py's:
    the opening fills the cart's holes, any block: its scene reads them by its records' block byte) or None (the pages in turn)"""
    f = __import__("os").environ.get("OPPLACE")
    return json.loads(pathlib.Path(f).read_text()) if f else None


def homeblk():
    """the data's block when in pages of their own (joined: disk 2's block 0's cart block; alone: 0)"""
    if "OPPAGE0" not in __import__("os").environ:
        return 0
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "cart"))
    import pmap
    return pmap.blk(2, 0)


def main(out):
    """opening.inc: the constants, octrl (a record each tick from START, CTRL bytes: 0 shown by the rectangle, R12, the table, the page,
    its writes B, A, the loop's records, how many, the rectangle's first line (0: from the top), the line after it (0: to the
    bottom), its colour, its block); op1.bin... the pages (or with $OPPLACE: opfill.txt, each block's place and file opfN.bin)"""
    S = states()
    items = []                                          # (tick, b ops, a ops, recs, pen, size)
    for t in range(START, END):
        recs, a, b = stream(S[t - 1], S[t], t > START)
        if t > START and S[t - 1].show and not recs:
            recs = [(SCRATCH, bytes(REC))]
        assert len(recs) < DH
        s = S[t]
        top, bot = s.lines if not s.show else (0, H)
        pen = (B255, s.colour) if not s.show and 0 < top < 3 else None   # (PRI 0 is off: from line 255's interrupt)
        if not s.show and t > START:
            assert S[t - 1].show == 0 or top >= 3, t
        size = len(compile_ops(b, 0xC000, pen)[0]) + len(compile_ops(a, 0xC000)[0]) + REC2 * len(recs)
        items.append((t, b, a, recs, pen, size))
    pl = place()
    where = []                                          # each item's (block, page, offset) (+ the END's ret)
    if pl is None:
        pages = [0]
        for *_, size in items + [(None,) * 5 + (1,)]:
            if pages[-1] + size > 0x4000:
                pages.append(0)
            where.append((homeblk(), cartpg(PAGE0 + len(pages) - 1), pages[-1], PAGE0 + len(pages) - 1))
            pages[-1] += size
        pages = [bytearray() for _ in pages]
    else:
        assert len(pl) == len(items) + 1, (len(pl), len(items))
        where = [tuple(w) + (None,) for w in pl]
        fill = []
    ctrl = []
    for k, (t, b, a, recs, pen, size) in enumerate(items):
        s = S[t]
        top, bot = s.lines if not s.show else (0, H)
        blk, pg, off, lp = where[k]
        at = 0xC000 + off
        b = compile_ops(b, at, pen)[0]
        a = compile_ops(a, at + len(b))[0]
        block = b + a
        rec_at = len(block)
        block += b"".join(bytes([x & 255, x >> 8 & 255]) + v for x, v in recs)
        assert len(block) == size and off + size <= 0x4000
        if pl is None:
            assert len(pages[lp - PAGE0]) == off
            pages[lp - PAGE0] += block
        else:
            (out / f"opf{k}.bin").write_bytes(block)
            fill.append(f"{blk} {pg} {off} opf{k}.bin")
        ctrl.append(bytes([1 if not s.show else 0, {1: 0x10, 3: 0x30, 0: 0x10}[s.show]])
                    + ({1: TABLE1, 3: TABLE2, 0: 0}[s.show]).to_bytes(2, "little")
                    + bytes([0x80 + pg]) + at.to_bytes(2, "little") + (at + len(b)).to_bytes(2, "little")
                    + ((at + rec_at) & 0xFFFF).to_bytes(2, "little") + bytes([len(recs), 0xFF if pen else top, bot if bot < H else 0])
                    + word(s.colour).to_bytes(2, "little") + bytes([0xFF - blk]))   # (its block's read: 0x3FFF - blk's low byte)
        assert len(ctrl[-1]) == CTRL, len(ctrl[-1])
    blk, pg, off, lp = where[-1]                        # (END: the frame before it looks here, at a ret; nothing more is shown)
    at = 0xC000 + off
    if pl is None:
        pages[lp - PAGE0].append(0xC9)
    else:
        (out / f"opf{len(items)}.bin").write_bytes(b"\xC9")
        fill.append(f"{blk} {pg} {off} opf{len(items)}.bin")
    ctrl.append(bytes([1, 0x10, 0, 0, 0x80 + pg]) + at.to_bytes(2, "little") * 3 + bytes([0, 0, 0])
                + word(S[END - 1].colour).to_bytes(2, "little") + bytes([0xFF - blk]))
    assert len(ctrl[-1]) == CTRL
    if pl is None:
        for n, p in enumerate(pages):
            (out / f"op{PAGE0 + n}.bin").write_bytes(bytes(p))
            print(f"  the opening's page {PAGE0 + n}: {len(p)} bytes")
        npages = len(pages)
    else:
        (out / "opfill.txt").write_text("\n".join(fill) + "\n")
        for n in range(5):                              # (the module's page: the last, 30, as without: build_welcome.sh's OMPG, at 0)
            (out / f"op{PAGE0 + n}.bin").write_bytes(b"")
        npages = 5
        print(f"  the opening: {len(fill)} blocks where $OPPLACE puts them, {sum(i[-1] for i in items) + 1} bytes")
    (out / "opsizes.txt").write_text("".join(f"{i[-1]}\n" for i in items) + "1\n")   # (each block's bytes: the cart tool's)
    inc = ["; by poc/opening/gen.py"] + [f"O{k} equ {v}" for k, v in dict(
        START=START, LABEL=LABEL, FULL=FULL, END=END, DY=DY, DH=DH, TABLE1=TABLE1, TABLE2=TABLE2, CTRL=CTRL, PAGES=npages
        ).items()]
    inc += ["octrl:"] + ["        defb " + ",".join(map(str, c)) for c in ctrl]
    (out / "opening.inc").write_text("\n".join(inc) + "\n")


if __name__ == "__main__":
    if sys.argv[1:] == ["--report"]:
        report()
    elif len(sys.argv) == 2:
        main(pathlib.Path(sys.argv[1]))
    elif sys.argv[1].endswith(".png"):
        from PIL import Image
        S = states()
        ts = [int(v) for v in sys.argv[2:]]
        o = Image.new("RGB", (W * len(ts), H))
        for n, t in enumerate(ts):
            o.paste(picture(S[t]), (n * W, 0))
        o.save(sys.argv[1])
