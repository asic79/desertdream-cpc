#!/usr/bin/env python3
"""The flight over the pyramids: the world, the path, the typed texts, and the same pictures in
floating point.  All of it measured from the recording: the corners' places fitted over the whole
shot at once, the path as B-splines against every other picture.

    flight.py SHEET.png TICK...     what the model shows at those ticks
    flight.py OUT                   the Z80's data into that folder
Lengths are metres (Cheops 150.9 high), the angles radians, the ticks those of the part's tune.
"""
import collections
import math
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "cart"))
import pmap  # noqa: E402  (block 1's pages: the cart's)

sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent

# centre x, z, half the base, height; the faces' shades: to -z, +x, +z, -x (0 in the sun, 1 half, 2 dark)
WORLD = None  # ASSET REMOVED: the pyramids' places (Kefrens' Desert Dream; see MISSING.md)
SUN = .932, 1.222                                       # where a shadow ends, for each metre of height
FOCAL, MIDX = 409.9, 160
NEAR = 32
START = 5035                                            # a cut: from Cairo's view to this one
# from tick to tick: the keys of a uniform cubic B-spline, x, z, height, angle; at rest between them
PATH = None  # ASSET REMOVED: the flight's path (Kefrens' Desert Dream; see MISSING.md)
# the melon's views (melon.py), from a cut each; until the second one's pyramid comes, and the first
# of the fourth's, only the ground's lines show the way.  From the launch on a tenth slower than the
# recording (its cuts 8661, 8777, the white from 8950), so that the melon hits on the tune's blast, 8997
PATH2 = None  # ASSET REMOVED: the second flight's path (Kefrens' Desert Dream; see MISSING.md)
END = 7290                                              # (the last text goes)
# the horizon's line in the window from a tick on
HORIZON = None  # ASSET REMOVED: the horizon's line (Kefrens' Desert Dream; see MISSING.md)

TEXTS = None  # ASSET REMOVED: the pyramid captions' texts (Kefrens' Desert Dream; see MISSING.md)
TEXTX, TEXTY, PITCH = 8, 10, 13
FONT = {                                                # 10 lines of 8 pixels; the shadow falls one to the right, one down
    "'": "18183000000000000000", "(": "1C303030303030303C1C", ")": "380C0C0C0C0C0C0C3C38", ",": "00000000000000181830", "-": "000000003C0000000000",
    ".": "00000000000000001818", "0": "3C66666E766666667E3C", "1": "18381818181818187E7E", "2": "3C66660C183066667E7E", "3": "3C6666060C0666667E3C",
    "4": "666666667E0606060606", "6": "3C6666607C6666667E3C", "7": "7E66660C0C1818181818", "8": "3C6666663C6666667E3C", ":": "00001818001818000000",
    "A": "3C6666667E6666666666", "B": "7C6666667C6666667E7C", "C": "3C666660606066667E3C", "D": "7C666666666666667E7C", "E": "3C666660786066667E3C",
    "F": "3C666660786060606060", "G": "3C6666606E6666667E3E", "H": "666666667E6666666666", "I": "7E181818181818187E7E", "K": "666666667C6666666666",
    "L": "60606060606066667E3C", "M": "42667E7E666666666666", "N": "4666767E6E6666666666", "O": "3C666666666666667E3C", "P": "7C6666667C6060606060",
    "R": "7C6666667C6666666666", "S": "3C6666603C0666667E3C", "T": "7E181818181818181818", "U": "66666666666666667E3C", "V": "66666666666666663C18",
    "W": "6666666666667E7E6642", "X": "666666663C6666666666", "Y": "666666663E0666667E3C", "Z": "7E66660C183066667E7E"}

# Pens: 0 the background's, 1 the sand in the sun, 2 the shadow on the ground, 3 the dark sand.
# Pen 1 is the texts' white, a creamy one, pen 2 their black and the shadows', pen 3 the sand; the
# faces in the sun have every other pixel of that white, the half dark ones one in four.  The same
# with and without a text, so nothing changes as one comes or goes
INKS = 0xFEB, 0x000, 0xFD8
# the fills' bytes on even and odd lines: sun, half, dark, the shadow
PATTERNS = (0xF5, 0xFA), (0xF7, 0xFD), (0xFF, 0xFF), (0x05, 0x0A)


def camera(t, path=None):
    """x, z, height, angle"""
    at = None
    for a, b, k in path or PATH + PATH2:
        if t < a and at:
            return at
        n = len(k) - 3                                  # the knots: evenly, four at each end
        knot = lambda i: max(0, min(n, i - 3))
        u = max(0, min(1, (t - a) / (b - a))) * n
        i = min(n - 1, int(u)) + 3
        d = list(k[i - 3:i + 1])
        for r in (1, 2, 3):
            for j in range(3, r - 1, -1):
                q = i - 3 + j
                f = (u - knot(q)) / (knot(q + 4 - r) - knot(q))
                d[j] = tuple(v + (w - v) * f for v, w in zip(d[j - 1], d[j]))
        at = d[3]
        if t <= b:
            return at
    return at


def horizon(t):
    return [h for a, h in HORIZON if a <= t][-1]


def spread(t):
    """of the ground's colours (egypt.py): by the height; the first pictures' is measured"""
    return round(max(camera(t)[2] * .364, 176 - (t - START) * .78))


def texted(t):
    """the text there is at that tick, and how much of it, or None"""
    for a, b, ls in TEXTS:
        if a <= t < b:
            return ls, t - a + 1
    return None


def cut(p):
    out = []
    for a, b in zip(p, p[1:] + p[:1]):
        if a[2] >= NEAR:
            out.append(a)
        if (a[2] >= NEAR) != (b[2] >= NEAR):
            u = (NEAR - a[2]) / (b[2] - a[2])
            out.append(tuple(v + (w - v) * u for v, w in zip(a, b)))
    return out


def polygons(t, eye=None, line=None):
    """what there is to draw, the farthest first: pattern, its corners on the screen"""
    x, z, h, yaw = eye or camera(t)
    s, c = math.sin(yaw), math.cos(yaw)
    see = lambda px, py, pz: ((px - x) * c - (pz - z) * s, h - py, (px - x) * s + (pz - z) * c)
    line = (horizon(t) if line is None else line) + .5
    out = [[], []]
    for (px, pz, b, top), shades in sorted(WORLD, key=lambda w: -see(w[0][0], 0, w[0][1])[2]):
        base = [see(px + i * b, 0, pz + j * b) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        tip = see(px, top, pz)
        out[0].append((3, [base[3], base[1], see(px + SUN[0] * top, 0, pz + SUN[1] * top)]))
        least = b - h * b / top                         # the eye is so far from the middle, at least, where it sees a face
        for i, d in enumerate((pz - z, x - px, z - pz, px - x)):
            if d > least:
                out[1].append((shades[i], [base[i], base[(i + 1) % 4], tip]))
    flat = [(k, [(MIDX + FOCAL * a / d, line + FOCAL * b / d) for a, b, d in cut(p)]) for k, p in out[0] + out[1]]
    return [(k, p) for k, p in flat if len(p) > 2]


def letters(t):
    """{(x, line): 1 white or 2 black} of the text at that tick"""
    return _letters(*(texted(t) or ([], 0)))


def _letters(ls, n):
    out = {}
    for r, l in enumerate(ls):
        for i, ch in enumerate(l[:max(0, n)]):
            if ch != " ":
                g = [int(FONT[ch][2 * k:2 * k + 2], 16) for k in range(10)] + [0]
                for y, v in enumerate(g):
                    dark = (g[y - 1] if y else 0) >> 1 & ~v
                    for k in range(8):
                        if (v | dark) >> 7 - k & 1:
                            out[TEXTX + 8 * i + k, TEXTY + PITCH * r + y] = 1 if v >> 7 - k & 1 else 2
        n -= len(l) + 1
    return out


def pens(t, text=True, polys=None, patterns=PATTERNS):
    """the window, 160 lines of 320 pens"""
    scr = [[0] * 320 for _ in range(160)]
    for k, p in polys or polygons(t):
        pat = patterns[k]
        for y in range(160):
            xs = sorted(a[0] + (b[0] - a[0]) * (y + .5 - a[1]) / (b[1] - a[1]) for a, b in zip(p, p[1:] + p[:1]) if (a[1] <= y + .5) != (b[1] <= y + .5))
            if len(xs) == 2:
                for x in range(max(0, math.ceil(xs[0] - .5)), min(320, math.ceil(xs[1] - .5))):
                    b = pat[y & 1] << (x & 3)
                    scr[y][x] = (b >> 7 & 1) | (b >> 3 & 1) << 1
    for (x, y), v in letters(t).items() if text else ():
        if y < 160 and x < 320:
            scr[y][x] = v
    return scr


# ---- for the Z80
SCALE = 8                                               # steps a metre
LINE0 = 72                                              # a line of the window, + this, must fit in a byte; 23 lines
                                                        # below it at most: their table ends where the screen begins
BOX = 6                                                 # bytes a corner; a pyramid's: the base, the top, the shadow's tip


def steps(path=PATH):
    """the path's entries, one every two ticks: the tick, the first entry of each stretch"""
    out, first = [], []
    for a, b, _ in path:
        first.append((a, b, len(out)))
        out += range(a, b + 1, 2)
    return out, first


def glyphs():
    return sorted(FONT)


# The typed texts' code (letters.asm), in this order: page 3 whole, the ends of page 0 (egypt.asm: up to TXT0AT), 6 (the melon's
# code: MELTXT) and 1 (the flight's: FLYTXT), page 4 whole: one page fewer below 8 than a page each (single cart).  Single cart:
# the two whole ones are "pages" RAM0 and RAM1, the RAM under the lower ROM (0x0000), packed (ramtext.py), unpacked a step at a time
# while the flight waits (egypt.asm's rtidle): RAM0 from the flight's start until the text that has it ends (RTSWAP), then RAM1
TXT0AT, MELTXT, FLYTXT = 0x2E00, 0x3580, 0x3A80
RAM0 = 0x80
TSLOTS = [(RAM0, 0x100, 0x3FF0), (0, TXT0AT, 0x3FF0), (6, MELTXT, 0x3FF0), (RAM0 + 1, 0x100, 0x3FF0), (1, FLYTXT, 0x3FF0)]


def compiled(ls, slots):
    """a whole text as Z80 code in pieces that fit in a page, for letters.asm: C = 0 or 0x80, the
    buffer; with each the registers it wants and where its rows begin"""
    px = {}
    full = sum(len(l) + 1 for l in ls)
    for (x, y), v in _letters(ls, full).items():
        m, d = px.get((y, x >> 2), (0, 0))
        k = x & 3
        px[y, x >> 2] = m | 0x88 >> k, d | (0x80 if v == 1 else 0x08) >> k
    often = lambda v, n: ([k for k, _ in collections.Counter(v).most_common(n)] + [0] * n)[:n]
    (keep,), (one, two) = often((255 - m for m, _ in px.values() if m < 255), 1), often((d for m, d in px.values() if m == 255), 2)
    regs = f"        macro REGS\n        ld b,{keep}\n        ld de,{one << 8 | two}\n        endm\n"     # the commonest
    parts, code, rows, row = [], bytearray(), [], None
    slot = slots.pop(0)
    head = 38                                                           # letters.asm's entry, then the rows, the code, a ret

    def end():
        parts.append((bytes(code) + b"\xC9", regs + "\n".join(["        macro ROWS", *(f"        defb {a}\n        defw code+{b}" for a, b in rows), "        defb 255", "        endm\n"]), slot))

    def line(y):
        """the code of one line (H set again at each: a row's code may be jumped into)"""
        l, c, at = y + 16, bytearray(), None
        for x in sorted(k[1] for k in px if k[0] == y):
            a = 0x4000 + (l >> 3) * 80 + (l & 7) * 0x800 + x
            if at is None or at >> 8 != a >> 8:
                c += bytes([0x3E, a >> 8, 0xB1, 0x67, 0x2E, a & 255])        # ld a,n: or c: ld h,a: ld l,n
            elif a == at + 1:
                c += b"\x2C"                           # inc l
            else:
                c += bytes([0x2E, a & 255])
            at = a
            m, d = px[y, x]
            if m == 255:
                c += b"\x72" if d == one else b"\x73" if d == two else bytes([0x36, d])
            else:
                c += bytes([0x7E, *([0xA0] if 255 - m == keep else [0xE6, 255 - m]), 0xF6, d, 0x77])
        return c
    for y in sorted({k[0] for k in px}):
        r = (y - TEXTY) // PITCH
        c = line(y)
        while slot[1] + head + 3 * (len(rows) + (row != r)) + 1 + len(code) + len(c) + 1 > slot[2]:
            if code:
                end()
            slot = slots.pop(0)                                         # (IndexError: the texts need more room)
            code, rows, row = bytearray(), [], None
        if row != r:
            row = r
            rows.append((TEXTY + PITCH * row + 11, len(code)))          # the line after the row's last
        code += c
    end()
    used = slot[1] + head + 3 * len(rows) + 1 + len(code) + 1
    if slot[2] - used >= 256:                                           # the rest of the slot for the next text
        slots.insert(0, (slot[0], used, slot[2]))
    return parts


def tables(path=PATH, patterns=PATTERNS, corners=0, faces=(), at_=None):
    """what flight.asm includes, for a path (at_: tick -> the eye's place, the horizon, the spread); how many corners more than the pyramids', and their faces"""
    w = lambda v: "\n".join("        defw " + ",".join(str(round(x) & 0xFFFF) for x in v[i:i + 12]) for i in range(0, len(v), 12))
    b = lambda v: "\n".join("        defb " + ",".join(str(x & 255) for x in v[i:i + 24]) for i in range(0, len(v), 24))
    t = ["; generated by poc/egypt/flight.py", f"NEARHI  equ {NEAR * SCALE // 256}", f"LINE0   equ {LINE0}", f"NCORN   equ {6 * len(WORLD) + corners}",
         f"NPYR    equ {6 * len(WORLD)}", f"FACELEN equ {35 * len(WORLD) + sum(1 + 2 * len(c) for _, c in faces)}"]
    mac = lambda name, *lines: t.extend(["        macro " + name, *lines, "        endm"])
    ts, first = steps(path)
    mac("STRETCHES", *(f"        defw {a},{e},{n}" for a, e, n in first), "        defw 0xFFFF")
    q = lambda v: max(-32767, min(32767, round(v * 32768)))
    mac("PATHDATA", *(f"        defw {','.join(str(v & 0xFFFF) for v in (round(x * SCALE), round(z * SCALE), round(h * SCALE), q(math.sin(a)), q(math.cos(a))))}\n"
                      f"        defb {hor},{spr}" for k in ts for (x, z, h, a), hor, spr in [at_(k) if at_ else (camera(k), horizon(k), spread(k))]))
    for n, ((x, z, s, h), shades) in enumerate(WORLD):  # centre, half the base (and x 16), its height, the base / the height
        mac(f"PYRAMID{n}", w([x * SCALE, z * SCALE, s * SCALE, s * SCALE * 16, h * SCALE, h * SCALE * 16, s / h * 32768]), b(shades), w([max(math.hypot(*SUN) * h, s * 2 ** .5) * math.hypot(1, MIDX / FOCAL) * SCALE]))
    at = lambda n, c: f"(SC&255)+{BOX * (6 * n + c) + 1}"
    face = lambda n, c: "        defb 3," + ",".join(at(n, k) for k in c + c)
    mac("FACES", *(x for n in range(len(WORLD)) for x in (f"f_{n}: ", face(n, [3, 1, 5]), *(face(n, [i, (i + 1) % 4, 4]) for i in range(4)))),
        *(f"{name}: defb {len(c)}," + ",".join(at(len(WORLD), k) for k in c + c) for name, c in faces))
    t += [f"SUNX    equ {round(SUN[0] * 8192)}", f"SUNZ    equ {round(SUN[1] * 8192)}"]
    mac("PATTERNS", b([v for p in patterns for v in p]))
    mac("MASKS", b([(0xFF, 0x77, 0x33, 0x11, 0)[(i + 31) >> 6] for i in range(256)]))
    sq = [((i - 256) ** 2 >> 2) for i in range(768)]
    mac("SQUARES_LO", b([v & 255 for v in sq]))
    mac("SQUARES_HI", b([v >> 8 & 255 for v in sq]))
    mac("SHIPREC", "RECTAB:", w([FOCAL * 8 * 2 ** 18 / (0x4000 + 32 * i + 16) for i in range(512)]))
    mac("SHIPDIV", "DIVTAB:", w([65535, 65535] + [65536 / i for i in range(2, 256)]), "DIV8T:", b([0, 255] + [round(256 / i) for i in range(2, 17)]))
    adr = [0x4000 + (y + 16 >> 3) * 80 + (y & 7) * 0x800 for y in range(160)]
    mac("LINETABS", b([a & 255 for a in adr] + [0] * 96), b([a >> 8 for a in adr] + [0] * 96))
    return t


def data(out):
    """OUT/flightdata.inc for flight.asm, OUT/texts.inc for egypt.asm, OUT/textN.bin"""
    w = lambda v: "\n".join("        defw " + ",".join(str(round(x) & 0xFFFF) for x in v[i:i + 12]) for i in range(0, len(v), 12))
    b = lambda v: "\n".join("        defb " + ",".join(str(x & 255) for x in v[i:i + 24]) for i in range(0, len(v), 24))
    (out / "flightdata.inc").write_text("\n".join(tables()) + "\n")
    # the texts: 0 a new line, 1 a space, the letters from 2 on; which pages hold them whole, for while the eye moves
    asic = lambda c: (c >> 8) << 4 | (c & 15) | (c >> 4 & 15) << 8
    g = glyphs()
    t, page = ["; generated by poc/egypt/flight.py", f"FLIGHT  equ {START}", f"TEXTX   equ {TEXTX // 4}", f"TEXTY   equ {TEXTY + 16}", f"PITCH   equ {PITCH}", "texts:"], 0
    slots, pieces, rtswap = list(TSLOTS), [], 0
    for n, (a, e, ls) in enumerate(TEXTS):
        moving = any(i < e and j > a for i, j, _ in PATH)
        code = compiled(ls, slots) if moving else []
        for k, (c, i, sl) in enumerate(code):
            (out / f"text{page + k}.bin").write_bytes(c)
            (out / f"text{page + k}.inc").write_text(i)
            pieces.append(sl)
            if sl[0] == RAM0:
                rtswap = e                              # (RAM0's text: until its end)
        t.append(f"        defw {a},{e},text{n}\n        defb {sum(len(l) + 1 for l in ls) - 1},{page},{len(code)}")
        page += len(code)
    t += ["        defw 0xFFFF", f"NTEXTP  equ {page}", "tpieces:                                ; each piece of code: its page, where it starts (letters.asm)"]
    t += [f"        defb {pmap.pg(1, 1, pg) if pg < RAM0 else pg}\n        defw {org}" for pg, org, _ in pieces]   # (the cart's page)
    (out / "textat.inc").write_text(f"; generated by poc/egypt/flight.py: where the texts' code begins in pages 0, 6 and 1\nTXT0AT  equ {TXT0AT}\nMELTXT  equ {MELTXT}\nFLYTXT  equ {FLYTXT}\n"
                                    f"RTSWAP  equ {rtswap}                   ; (from this tick the RAM has RAM1's piece, before it RAM0's)\n")
    (out / "textslots.txt").write_text("".join(f"{k} {pg} {org} {e}\n" for k, (pg, org, e) in enumerate(pieces)))
    for n, (_, _, ls) in enumerate(TEXTS):
        t += [f"text{n}:", b([0 if c == "\n" else 1 if c == " " else 2 + g.index(c) for c in "\n".join(ls)])]
    t += ["font:", b([v for c in g for v in bytes.fromhex(FONT[c])]), "flyinks:", w([asic(c) for c in INKS])]
    (out / "texts.inc").write_text("\n".join(t) + "\n")
    print(f"  the flight: {len(steps()[0])} places, {page} pages of letters")


def sheet(out, ticks):
    from PIL import Image
    import egypt
    im = Image.new("RGB", (330 * min(4, len(ticks)), 170 * ((len(ticks) + 3) // 4)))
    for n, t in enumerate(ticks):
        back = [0] * 160
        for a, c in egypt.bands(horizon(t), spread(t)):
            back[a:] = [c] * max(0, 160 - a)
        for y, r in enumerate(pens(t)):
            for x, p in enumerate(r):
                c = INKS[p - 1] if p else back[y]
                im.putpixel((330 * (n % 4) + x, 170 * (n // 4) + y), tuple((c >> s & 15) * 17 for s in (8, 4, 0)))
    im.save(out)


if __name__ == "__main__":
    sheet(sys.argv[1], [int(v) for v in sys.argv[2:]]) if sys.argv[2:] else data(pathlib.Path(sys.argv[1]))
