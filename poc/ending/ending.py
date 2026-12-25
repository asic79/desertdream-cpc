#!/usr/bin/env python3
"""The desert's last part, tick 9833 to 11857: the door in Kefren's pyramid opens and two missiles
slide out; the ship banks away; the missiles fly past; they reach the ship from behind.

    ending.py SHEET.png TICK...     what the model shows at those ticks
    ending.py OUT                   the Z80's data into that folder
All of it is measured from the recording.  The pyramids are flight.py's, the door a rectangle in one
face.  The ship is the opening's (ship.py) with a finer shape, fitted to 13 pictures at once, here in
its own greys: every face has one whatever way it turns.  The missiles are hardware sprites: three-sided,
the body narrower to the front, the nose red.  Ticks are our tune's: the recording's less 3."""
import math
import pathlib
import sys

sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "egypt"), str(HERE.parent / "intro")]
sys.path.insert(0, str(HERE.parent / "cart"))
import pmap  # noqa: E402  (block 2's pages: the cart's)
import flight  # noqa: E402
import melon  # noqa: E402
import ship  # noqa: E402

PART2, PART2PAGE = 12120, 7                              # in the black, the tune silent: poc/picture, whose tune begins at 12176
FROM = 9809                                             # blast.py: the block starts here, in the black
BEGIN, FLASH, CRASH, BLACK = 9833, 10775, 11735, 11857  # white at the first three; from the third on into black
VIEWS = [9833, 10853, 11041, 11413]                     # the cuts: the door, the ship, the missiles, the chase
SHIPVIEWS = 2, 4                                        # (from 1)
LEAD = 8                                                # a picture for so long before a cut is the next view's
FULL = 4                                                # ticks a flash is all white, then 3 a step
HORIZON = None  # ASSET REMOVED: the horizon's line (Kefrens' Desert Dream; see MISSING.md)
SPREAD = None  # ASSET REMOVED: the missiles' spread (Kefrens' Desert Dream; see MISSING.md)


def view(t):
    return max([k for k, a in enumerate(VIEWS, 1) if t >= a], default=0)


def horizon(t):
    return [h for a, h in HORIZON if a <= t][-1]


def spread(t):
    return round(melon.between(SPREAD, min(t, SPREAD[-1][0]))[0]) if t > 0 else SPREAD[0][1]


# ---- the eye over the pyramids (flight.py), and the door
STILL = (-532, 118.2, 44.3, .7198)
EYE = None  # ASSET REMOVED: the eye's path (Kefrens' Desert Dream; see MISSING.md)
INKS = {1: (0xFD9, 0x555, 0xEC8), 2: (0x555, 0x888, 0xBBB), 3: (0xFD9, 0x555, 0xEC8), 4: (0x555, 0x888, 0xBBB)}
PATTERNS = [(0xF0, 0xF0), (0xF5, 0xFA), (0xFF, 0xFF), (0x05, 0x0A), (0x0F, 0x0F)]       # sun, half, dark, shadow, the door
(_px, _pz, _b, _top), _ = flight.WORLD[1]
DOOR = 38, 27, 48                                       # half its width, how high it begins and ends
OPENS, OPEN = 9977, 9999                                # it grows from its middle line


def eye(t):
    return STILL if view(t) < 3 else flight.camera(t, EYE)


def door(t):
    """its four corners as seen: x, y, z in metres; None while it is shut or out of sight"""
    f = max(0, min(1, (t - OPENS) / (OPEN - OPENS)))
    if not f or view(t) % 2 == 0:
        return None
    w, low, high = DOOR
    m, d = (low + high) / 2, (high - low) / 2 * f
    x, z, h, yaw = eye(t)
    s, c = math.sin(yaw), math.cos(yaw)
    out = []
    for dx, y in ((-w, m + d), (-w, m - d), (w, m - d), (w, m + d)):     # counter-clockwise on the screen
        px, pz = _px + dx - x, _pz - _b + y * _b / _top - z
        out.append((px * c - pz * s, h - y, px * s + pz * c))
    if max(p[2] for p in out) < flight.NEAR or all(flight.MIDX + flight.FOCAL * p[0] / max(1, p[2]) > 330 for p in out):
        return None
    return out


# ---- the ship
KEYS = None  # ASSET REMOVED: the ship's path (Kefrens' Desert Dream; see MISSING.md)
T1 = VIEWS[3] - VIEWS[1]                                # the second stretch's begin, and where its keys are
AT1 = len(KEYS[0]) * 16
# 85, 110, 136, 162, 187 in the recording: the two between are its own checkers of their neighbours
GREYS = [(0xF0, 0xF0), (0xA5, 0x5A), (0x0F, 0x0F), (0x5F, 0xAF), (0xFF, 0xFF)]


def shape():
    """the opening's ship as it is here; once, for good: nothing else in this program wants the other one"""
    ship.XS = {"1": 1.0, "3": 2.128, "4": 2.662, "5": .587, "6": .504, "7": .46}
    ship.YZ = {"a": (0, 0), "b": (.041, 3.321), "c": (.127, 4.703), "t": (-.511, -.025), "r": (-.437, 3.134), "e": (.545, 0), "h": (.22, 0),
               "p": (.611, 2.52), "j": (.301, 2.149), "d": (.578, 1.279)}
    ship.CORNERS = ["7c", "6t", "1b", "4e", "4h", "4p", "4j", "5r", "1a", "3e", "3h", "3p", "3j", "3d"]
    n = ship.L = len(ship.CORNERS)
    ship.BOX = 8
    c, t, b, g, h, q, k, r, a, e, i, p, j, d = range(n)
    ship.PARTS = {"hull": [([a, a + n, t + n, t], 0), ([a, b, c, c + n, b + n, a + n], 0), ([t, t + n, r + n, r], 0), ([r, r + n, c + n, c], 0),
                           ([a, t, r, b], 0), ([r, c, b], 0), ([a + n, b + n, r + n, t + n], 0), ([r + n, b + n, c + n], 0)],
                  "wing": [([a, e, d, b], 0), ([a, b, d, e], 0)],
                  "pod": [([e, i, h, g], 0), ([e, g, q, p], 0), ([i, j, k, h], 0), ([j, p, q, k], 0), ([e, p, j, i], 0), ([g, h, k, q], 0)]}
    ship.FIXED = dict(zip([f"hull{m}" for m in range(8)], (2, 0, 3, 3, 3, 2, 3, 4)), wingR0=4, wingR1=1, wingL0=4, wingL1=1)
    ship.FIXED.update({f"pod{s}{m}": v for s in "RL" for m, v in enumerate((2, 0, 3, 1, 2, 2))})
    ship.PLANES = {"FRONT": "hull0", "BELLY": "hull1", "DECK": "hull2", "REAR": "hull3", "SIDER": "hull4", "BACKR": "hull5", "SIDEL": "hull6",
                   "BACKL": "hull7", "WINGR": "wingR0", "WINGL": "wingL0", "PODBOT": "podR1", "PODTOP": "podR2", "PODFRONT": "podR3"}
    ship.PLANESCALE = lambda n: max(map(abs, n))
    ship.KEYS, ship.T0, ship.STEP = KEYS[0] + KEYS[1], 0, 16
    ship.GREYS, ship.OVER = GREYS, 32
    ship.masks = lambda over=0: [(0xFF, 0x77, 0x33, 0x11, 0)[(i + 31 + over) >> 6] for i in range(256)]


shape()


def pathtick(t):
    return t - VIEWS[1] if t < VIEWS[3] else t - VIEWS[3] + AT1


def shipfaces(t):
    """[(grey, corners in pixels)], the farthest first"""
    p = ship.pose(pathtick(t))
    m = ship.matrix(p)
    at = [-sum(m[i][j] * p[3 + i] for i in range(3)) for j in range(3)]
    see = [[sum(m[i][j] * ship.corner(c)[j] for j in range(3)) + p[3 + i] for i in range(3)] for c in range(2 * ship.L)]
    out, fs = [], ship.faces()
    for part in ship.order(at[0]):
        for n, (c, nn, d, _) in enumerate(fs[part]):
            if sum(a * b for a, b in zip(nn, at)) > d:
                out.append((ship.FIXED[part + str(n)], [(160 + ship.FOCAL * see[i][0] / see[i][2], 80 + ship.FOCAL * see[i][1] / see[i][2]) for i in c]))
    return out


def polygons(t):
    """pattern (its two bytes), corners: what the Z80 draws"""
    if view(t) % 2 == 0:
        return [(GREYS[g], p) for g, p in shipfaces(t)]
    out = [(PATTERNS[k], p) for k, p in flight.polygons(t, eye(t), horizon(t))]
    d, line = door(t), horizon(t) + .5
    return out + ([(PATTERNS[4], [(flight.MIDX + flight.FOCAL * x / z, line + flight.FOCAL * y / z) for x, y, z in d])] if d else [])


# ---- the missiles.  Half the body's width at the rear, how high and low it is there, how long; the nose: so much
# wider than that, so long; the body at the nose, of that at the rear
MISSILE = dict(a=.981, b=1.36, c=.737, L=14.0, k=.9, m=2.4, q=.235)
FOCAL = 270.3
# the rear end on the screen, ln of how far, its heading and climb: keys of a uniform cubic B-spline over the ticks
FLY = None  # ASSET REMOVED: the ship's flight (Kefrens' Desert Dream; see MISSING.md)

# the faces' colours: the rear, right, below, left; the nose's the same way.  Seen from its left, then from behind
COLOURS = [(0x666, 0xBBB, 0xBBB, 0xAAA, 0x845, 0xB42, 0x845, 0xB87), (0x777, 0xBBB, 0x999, 0xAAA, 0x843, 0xB42, 0x843, 0xB87)]


def missile(t, n):
    """[(colour, corners in pixels)] of that one, the farthest first, and the tip of its nose; None: not there"""
    for (a, b, keys), paint in zip(FLY, COLOURS):
        if a <= t <= b + 4:
            break
    else:
        return None
    k = keys[n]
    m = len(k) - 3
    u = (t - a) / (b - a) * m
    i = min(m - 1, int(u))
    f = u - i
    w = (1 - f) ** 3 / 6, (3 * f ** 3 - 6 * f * f + 4) / 6, (-3 * f ** 3 + 3 * f * f + 3 * f + 1) / 6, f ** 3 / 6
    x, y, z, yaw, climb = (sum(c * v[j] for c, v in zip(w, k[i:i + 4])) for j in range(5))
    z = math.exp(z)
    at = (x - 160) / FOCAL * z, (y - 80) / FOCAL * z, z
    (sy, cy), (sp, cp) = ((math.sin(v), math.cos(v)) for v in (yaw, climb))
    s = MISSILE
    out = lambda p: (p[0] * cy + sy * (p[1] * sp + p[2] * cp) + at[0], p[1] * cp - p[2] * sp + at[1], -p[0] * sy + cy * (p[1] * sp + p[2] * cp) + at[2])
    ends = (0, -s["a"]), (s["b"], s["c"]), (-s["b"], s["c"])
    rear, front = [(x, y, 0) for x, y in ends], [(x * s["q"], y * s["q"], s["L"]) for x, y in ends]
    nose, tip = [(x * s["k"], y * s["k"], s["L"]) for x, y in ends], (0, 0, s["L"] + s["m"])
    pair = (0, 1), (1, 2), (2, 0)
    body = [[rear[0], rear[2], rear[1]]] + [[rear[i], rear[j], front[j], front[i]] for i, j in pair], (0, 0, s["L"] / 2)
    head = [[nose[0], nose[2], nose[1]]] + [[nose[i], nose[j], tip] for i, j in pair], (0, 0, s["L"] + s["m"] / 4)
    put = lambda p: (160 + FOCAL * p[0] / p[2], 80 + FOCAL * p[1] / p[2])
    polys = []
    ahead = -at[0] * sy * cp + at[1] * sp - at[2] * cy * cp < s["L"]        # the eye is behind the nose's base: the nose first
    for (faces, inside), c in [(head, paint[4:]), (body, paint[:4])][::1 if ahead else -1]:
        o = out(inside)
        for p, col in zip(faces, c):
            p = [out(v) for v in p]
            d1, d2 = [b - a for a, b in zip(p[0], p[1])], [b - a for a, b in zip(p[0], p[2])]
            nn = [d1[(i + 1) % 3] * d2[(i + 2) % 3] - d1[(i + 2) % 3] * d2[(i + 1) % 3] for i in range(3)]
            dot = lambda v: sum(a * b for a, b in zip(nn, v))
            if dot(p[0]) * dot([a - b for a, b in zip(p[0], o)]) < 0:
                polys.append((col, [put(v) for v in p]))
    return polys, put(out(tip))


# the missiles while they slide out of the door, on the screen: where they leave it, where their ends come to
SLIDE = 10196, 10316
TUBES = None  # ASSET REMOVED: the missiles' outlines (Kefrens' Desert Dream; see MISSING.md)


def tubes(t):
    """[(colour, corners)] of both"""
    f = max(0, min(1, (t - SLIDE[0]) / (SLIDE[1] - SLIDE[0])))
    if not f or view(t) != 1:
        return []
    out = []
    for a, b, (side, below) in TUBES:
        e = [(x + (u - x) * f, y + (v - y) * f) for (x, y), (u, v) in zip(a, b)]
        out += [(side, [a[0], e[0], e[1], a[1]]), (below, [a[1], e[1], e[2], a[2]]), (0x555, e)]
    return out


# ---- all of them as hardware sprites, by melon.py's stream: a sprite's pixel is one of mode 1's.  A missile's hang
# in one row from the tip of its nose, so that only its edges change as it comes nearer
SPRITES = [0xBBB, 0xAAA, 0x999, 0x888, 0x777, 0x666, 0x555, 0xB87, 0x845, 0xB42, 0x843, 0xB76, 0x966, 0xA98, 0x754]
ROWS = {3: (-1, 7, -10), 4: (-47, 3, -14)}              # from the nose: the first one's left edge, how many, the top
STEP = 2                                                # ticks a picture
END = CRASH + 1
ONE = 2 << 2 | 1                                        # two half pixels wide, a line high


def boxes(mask):
    """upper left corners of 16 x 16 squares that cover those pixels"""
    left, out = set(mask), []
    while left:
        x0 = min(x for x, _ in left)
        y0 = min(y for x, y in left if x < x0 + 16)
        out.append((x0, y0))
        left = {(x, y) for x, y in left if not (x0 <= x < x0 + 16 and y0 <= y < y0 + 16)}
    return out


def cells():
    """as melon.cells: each tick's {cell: (pens, half pixels and lines from its anchor, magnification)}, the anchors"""
    from PIL import Image, ImageDraw
    melon.SPRITES = SPRITES
    out, anchors = {t: {} for t in range(BEGIN, END)}, {}
    im = Image.new("1", (320, 160))
    for _, p in tubes(SLIDE[1]):
        ImageDraw.Draw(im).polygon(p, fill=1, outline=1)
    at, was = boxes([(x, y) for x in range(320) for y in range(160) if im.getpixel((x, y))]), {}
    for t in range(SLIDE[0], VIEWS[1]):
        if t <= SLIDE[1] + STEP and not (t - SLIDE[0]) % STEP:
            was = {k: melon.painted(tubes(t), x, y, 1, (1,), 1, {(0, 0): was[k]} if k in was else {}).get((0, 0)) for k, (x, y) in enumerate(at)}
            was = {k: [0 if any(0 <= at[k][0] + (i & 15) - x < 16 and 0 <= at[k][1] + (i >> 4) - y < 16 for x, y in at[:k]) else p
                       for i, p in enumerate(v)] for k, v in was.items() if v}     # (a pixel is one sprite's)
        out[t] = {(1, k): (px, 2 * at[k][0], at[k][1], ONE) for k, px in was.items()}
    for v, (a, b, _) in zip((3, 4), FLY):
        x0, n, y0 = ROWS[v]
        b = VIEWS[3] if v == 3 else END
        for m in (0, 1):
            was = {}
            for t in range(a, b):
                _, (u, w) = missile(t, m)
                if not (t - a) % STEP:
                    polys, (nx, ny) = missile(min(t + STEP // 2, b - 1), m)
                    was = melon.painted([(c, [(x - nx, y - ny) for x, y in p]) for c, p in polys], x0, y0, n, (1,), 1, was)
                for (c, _), px in was.items():
                    if u + x0 + 16 * c < 322 and u + x0 + 16 * c > -18:
                        hid = max(0, -(round(w) + y0))  # above the window
                        out[t][(v, c) if m == 0 else (-v, c)] = [0] * 16 * hid + px[16 * hid:], 2 * (x0 + 16 * c), y0, ONE
    for t in out:
        n = [missile(t, m) for m in (0, 1)]
        (x, y), (u, w) = (p[1] if p else (0, 0) for p in n)
        if view(t) == 3:
            x = max(x, -ROWS[3][0])                     # (no sprite left of the screen: the last ticks stand still)
        anchors[t] = round(2 * x), round(y) + 16, round(2 * u), round(w) + 16
    for t in out:
        for c in [c for c, v in out[t].items() if not any(v[0])]:
            del out[t][c]
    return out, anchors


# ---- for the Z80
FLYPAGE, SHIPPAGE, PAGE, FREE = 1, 3, 5, 7              # the code's pages, each with the one after it; the stream's


def data(out):
    import gen                                          # the opening's: the ship's page
    shape_ = out / "ending"
    shape_.mkdir(exist_ok=True)
    gen.shipdata(shape_, [0])
    w = lambda v: "        defw " + ",".join(str(round(x) & 0xFFFF) for x in v)
    # the ship's: the horizon and the spread, every second tick of both stretches
    rows = {pathtick(t): (horizon(t), spread(t)) for a, b in ((VIEWS[1], VIEWS[2]), (VIEWS[3], CRASH + 8)) for t in range(a, b, 2)}
    last, h = rows[0], []
    for k in range(0, max(rows) + 2, 2):
        last = rows.get(k, last)
        h.append(last)
    t = [f"ENDT0   equ {VIEWS[1]}", f"ENDT1   equ {VIEWS[3]}", f"ENDAT1  equ {AT1}", "        macro HORIZONS"]
    t += ["        defb " + ",".join(f"{a},{b}" for a, b in h[i:i + 12]) for i in range(0, len(h), 12)] + ["        endm"]
    lines = [0xC000 + (y + 16 >> 3) * 80 + (y & 7) * 0x800 for y in range(160)] + [0xC000] * 96
    t += ["        macro LINETABC", *("        defb " + ",".join(str(a >> k & 255) for a in lines[i:i + 16]) for k in (0, 8) for i in range(0, 256, 16)), "        endm"]
    (shape_ / "endship.inc").write_text("\n".join(t) + "\n")
    # the pyramids': the door's opening, the missiles' flight; what moves in it after the last pyramid is the horizon
    path = [(OPENS, OPEN + 1, None), (VIEWS[2], VIEWS[3] - 2, None)]
    ticks, _ = flight.steps(path)
    s = flight.SCALE
    doors = [door(k) for k in ticks]
    n = max(k for k, d in enumerate(doors) if d) + 1
    t = flight.tables(path, PATTERNS, 4, [("f_door", [0, 1, 2, 3])], lambda k: (eye(k), horizon(k), spread(k)))
    t += [f"NDOOR   equ {n}", "THIRD   equ 0", "        macro SHIPS", "nofaces: defb 0", "doorface: defb f_door&255,4,0", "doorat:"]
    t += [w([c * s for x, y, z in d for c in (y, x, z)]) if d else w([0x7F00] * 12) for d in doors[:n]] + ["        endm"]
    (shape_ / "enddata.inc").write_text("\n".join(t) + "\n")
    # the sprites
    st, lays, most = melon.stream(cells(), lambda t: False, VIEWS[1:], view, lambda c: range(16) if c[0] == 1 else range(8, 16) if c[0] > 0 else range(8))
    pages = melon.packed(st, lays)
    assert len(pages) <= FREE, [len(p) for p in pages]
    for k, p in enumerate(pages):
        (out / f"end{k}.bin").write_bytes(bytes(p).ljust(0x4000, b"\0"))
    raw = lambda c: f"0x{c >> 4:02X},{c & 15}"
    t = ["; generated by poc/ending/ending.py", f"BEGIN   equ {BEGIN}", f"FLASH   equ {FLASH}", f"CRASH   equ {CRASH}", f"FULL    equ {FULL}",
         f"MELONS  equ {BEGIN}", f"ENDFROM equ {FROM}", f"PART2   equ {PART2}", f"PART2PAGE equ {pmap.pg(1, 2, PART2PAGE)}", f"MELPAGE equ {pmap.pg(1, 2, PAGE)}", f"MELEND  equ {CRASH}",
         f"ENFLYPG equ {pmap.pg(1, 2, FLYPAGE)}", f"ENSHIPPG equ {pmap.pg(1, 2, SHIPPAGE)}", f"ENFLYSET equ {pmap.pg(1, 2, FLYPAGE + 1)}", f"ENSHIPSET equ {pmap.pg(1, 2, SHIPPAGE + 1)}",   # (the cart's)
         "cuts:                                   ; from which tick on a picture is of that view; (melon.asm); it is seen",
         *(f"        defw {a - LEAD if k else FROM - 9},{a},{a}" for k, a in enumerate(VIEWS)), "        defw 0xFFFF",
         "engines: defb " + ",".join(str(pmap.pg(1, 2, SHIPPAGE if k in SHIPVIEWS else FLYPAGE)) for k in (1, 2, 3, 4)),
         "flyinks:",
         "melinks:                                ; each view's pens: red and green, blue"]
    t += ["        defb " + ",".join(raw(c) for c in INKS[k]) for k in (1, 2, 3, 4)]
    t += ["sprinks:", *("        defb " + raw(c) for c in SPRITES)]
    (out / "ending.inc").write_text("\n".join(t + melon.layouts(lays)) + "\n")
    print(f"  the ending: {len(lays)} layouts, {sum(map(len, pages))} bytes; at most {most[0]} us a frame, over 1500 in {most[2]}; {most[1]} frames late at most")


def sheet(out, ticks):
    from PIL import Image, ImageDraw
    import egypt
    rgb = lambda c: tuple((c >> s & 15) * 17 for s in (8, 4, 0))
    im = Image.new("RGB", (330 * min(4, len(ticks)), 170 * ((len(ticks) + 3) // 4)))
    for n, t in enumerate(ticks):
        one = Image.new("RGB", (320, 160))
        d = ImageDraw.Draw(one)
        for a, c in egypt.bands(horizon(t), spread(t)):
            d.rectangle((0, a, 319, 159), fill=rgb(c))
        pen = (None,) + INKS[view(t)]
        for pat, p in polygons(t):
            mask = Image.new("1", (320, 160))
            ImageDraw.Draw(mask).polygon([(max(-999, min(1999, x)) - .5, max(-999, min(1999, y)) - .5) for x, y in p], fill=1)
            for y in range(160):
                for x in range(320):
                    if mask.getpixel((x, y)):
                        b = pat[y & 1]
                        v = (b >> 7 - (x & 3) & 1) | (b >> 3 - (x & 3) & 1) << 1
                        if v:
                            one.putpixel((x, y), rgb(pen[v]))
        for c, p in tubes(t) + [q for m in (0, 1) for q in (missile(t, m) or ([],))[0]]:
            d.polygon([(x - .5, y - .5) for x, y in p], fill=rgb(c))
        im.paste(one, (330 * (n % 4), 170 * (n // 4)))
    im.save(out)


if __name__ == "__main__":
    if sys.argv[2:]:
        sheet(sys.argv[1], [int(v) for v in sys.argv[2:]])
    else:
        data(pathlib.Path(sys.argv[1]))
