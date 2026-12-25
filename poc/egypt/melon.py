#!/usr/bin/env python3
"""The melon's four views, tick 8201 to 8997: on the ship as both sink away, a flash, then flying off
past the pyramids.  The pyramids as in flight.py; the ship as polygons; the melon in hardware sprites.

    melon.py SHEET.png TICK...      what the model shows at those ticks
    melon.py OUT                    the Z80's data into that folder
The melon is a wedge: two flat faces that meet in its upper edge, the rind between them.  Its shape is
traced from the recording, its path and turn fitted to the recording's pictures, as are the ship's."""
import math
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "cart"))
import pmap  # noqa: E402  (block 1's pages: the cart's)

sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import flight  # noqa: E402
from flight import FOCAL, MIDX  # noqa: E402

VIEWS = [(a, b) for a, b, _ in flight.PATH2]
FLASH, WHITE = 8517, 8995                               # two ticks of white; from here on to white, 2 ticks a step: on the blast
READY = [8191, 8511, 8674, 8801]                        # a picture for this tick or later is the next view's: so it is done in time
INKS = {0: (0xAAA, 0x777, 0xFD9), 1: (0xAAA, 0x777, 0xFD9), 2: (0xFD9, 0xEC8, 0xFC8), 3: (0xFD9, 0xEC8, 0xFC8)}
# the fills, even and odd lines: the pyramids' four (sun, half, dark, shadow) with three sands, then with one and two
# greys; the ship's: light, less so, middle, rather dark, dark
PATTERNS = [(0xF0, 0xF0), (0xFF, 0xFF), (0x0F, 0x0F), (0x05, 0x0A), (0xFF, 0xFF), (0xFF, 0xFF), (0xFF, 0xFF), (0x05, 0x0A),
            (0xF0, 0xF0), (0x78, 0xD2), (0xA5, 0x5A), (0x87, 0x2D), (0x0F, 0x0F)]

# ---- the ship.  First view: ship.py's corners as the eye sees them (its nose is higher here), the place at some ticks
SHIP = None  # ASSET REMOVED: the ship's outline (Kefrens' Desert Dream; see MISSING.md)
SHIPAT = None  # ASSET REMOVED: the ship's places (Kefrens' Desert Dream; see MISSING.md)
# the farthest first: grey, corners
SHIPFACES = [(2, "E_ G_ H_ I_"), (0, "B_ D_ E_ A_"), (3, "I J P E"), (2, "E G H I"), (4, "A B D E"), (4, "A B B_ A_"), (1, "T_ C_ B_ A_"), (2, "T T_ A_ A")]
UNIT = 32
# second view: its side, sliding off to the left: pixels from the upper right corner, that one's place
HULL = None  # ASSET REMOVED: the hull's outline (Kefrens' Desert Dream; see MISSING.md)
HULLAT = [(8519, 197.5, 146.5), (8521, 197.5, 146.5), (8549, -7, 151.5)]
HULLFACES = [(2, "d c e f"), (3, "b g e c"), (0, "a b c d")]
HULLZ = 4099                                            # so far off that ten units are a pixel


def between(keys, t):
    (a, *p), (b, *q) = next((k for k in zip(keys, keys[1:]) if t <= k[1][0]), (keys[-2], keys[-1]))
    return [u + (v - u) * (t - a) / (b - a) for u, v in zip(p, q)]


def view(t):
    return max(k for k, (a, _) in enumerate(VIEWS) if t >= a)


def ship(t):
    """{corner: as seen, x, y, z in the Z80's units}, its faces, or None"""
    if view(t) == 0:
        at = between(SHIPAT, t)
        return {k: tuple((v + w) * UNIT for v, w in zip(c, at)) for k, c in SHIP.items()}, SHIPFACES
    if t < HULLAT[-1][0] and view(t) == 1:
        x, y = between(HULLAT, t)
        return {k: ((x + u - MIDX) * HULLZ / FOCAL, (y + v - flight.horizon(t) - .5) * HULLZ / FOCAL, HULLZ) for k, (u, v) in HULL.items()}, HULLFACES


def shipfaces(t):
    """[(grey, its corners in pixels)]"""
    c, faces = ship(t) or ({}, [])
    line = flight.horizon(t) + .5
    return [(k, [(MIDX + FOCAL * c[n][0] / c[n][2], line + FOCAL * c[n][1] / c[n][2]) for n in names.split()]) for k, names in faces]


def polygons(t):
    """pattern, corners: the pyramids, then the ship"""
    low = 4 * (view(t) < 2)
    return [(k + low, p) for k, p in flight.polygons(t)] + [(k + 8, p) for k, p in shipfaces(t)]


# ---- the melon: half of a face's outline, and of its red part, from the upper edge down; 300 = half as long as it is
_HALF = None  # ASSET REMOVED: the melon's outline (Kefrens' Desert Dream; see MISSING.md)
OUTLINE = {k: [(-a / 300, b / 300) for a, b in h] + [(a / 300, b / 300) for a, b in h[::-1]] for k, h in _HALF.items()}
# on the ship it only comes nearer: its outline at tick 8405, in pixels of the window
STILLAT = 8405
_SIDE = None  # ASSET REMOVED: the melon's rind (Kefrens' Desert Dream; see MISSING.md)
STILL = None  # ASSET REMOVED: the melon at rest (Kefrens' Desert Dream; see MISSING.md)
OPEN = .39                                              # half the angle between its faces
GREEN, RED, RIND = 0x4B2, 0xB42, 0x6A5
# x / z, y / z, 1 / z, how it is turned, pitch, roll: the keys of a uniform cubic B-spline over the ticks
MELON = None  # ASSET REMOVED: the melon's path (Kefrens' Desert Dream; see MISSING.md)


def spline(a, b, keys, t):
    n = len(keys) - 3
    knot = lambda i: max(0, min(n, i - 3))
    u = max(0, min(1, (t - a) / (b - a))) * n
    i = min(n - 1, int(u)) + 3
    d = list(keys[i - 3:i + 1])
    for r in (1, 2, 3):
        for j in range(3, r - 1, -1):
            q = i - 3 + j
            f = (u - knot(q)) / (knot(q + 4 - r) - knot(q))
            d[j] = tuple(v + (w - v) * f for v, w in zip(d[j - 1], d[j]))
    return d[3]


def pose(t):
    a, b, k = MELON[view(t)]
    x, y, n, *turn = spline(a, b, k, t)
    return x / n, y / n, 1 / n, *(turn + [0, 0])[:3]


def middle(t):
    """where the sprites hang from: the middle of the melon's upper edge, in the window"""
    x, y, z = pose(t)[:3]
    return MIDX + FOCAL * x / z, flight.horizon(t) + .5 + FOCAL * y / z


def melon(t):
    """[(colour, corners in pixels)], the farthest first"""
    if view(t) == 0:
        (u, v), (x, y), k = middle(STILLAT), middle(t), pose(STILLAT)[2] / pose(t)[2]
        return [({"rind": RIND, "green": GREEN, "red": RED}[c], [(x + (a - u) * k, y + (b - v) * k) for a, b in p]) for c, p in STILL]
    x, y, z, yaw, pitch, roll = pose(t)
    (sp, cp), (sy, cy), (sr, cr) = ((math.sin(a), math.cos(a)) for a in (pitch, yaw, roll))
    m = [[cy * cr + sy * sp * sr, -cy * sr + sy * sp * cr, sy * cp], [cp * sr, cp * cr, -sp], [-sy * cr + cy * sp * sr, sy * sr + cy * sp * cr, cy * cp]]
    so, co = math.sin(OPEN), math.cos(OPEN)
    side = {(k, s): [tuple(sum(r[i] * v for i, v in enumerate((u, d * co, s * d * so))) + o for r, o in zip(m, (x, y, z))) for u, d in p]
            for k, p in OUTLINE.items() for s in (-1, 1)}
    line = flight.horizon(t) + .5
    put = lambda p: [(MIDX + FOCAL * a / c, line + FOCAL * b / c) for a, b, c in p]
    heart = [sum(v[i] for s in (-1, 1) for v in side["rind", s]) / 2 / len(OUTLINE["rind"]) for i in range(3)]

    def seen(a, b, c):
        p, q = [v - w for v, w in zip(b, a)], [v - w for v, w in zip(c, a)]
        n = p[1] * q[2] - p[2] * q[1], p[2] * q[0] - p[0] * q[2], p[0] * q[1] - p[1] * q[0]
        dot = lambda v: sum(i * j for i, j in zip(n, v))
        return dot(a) * dot([v - w for v, w in zip(a, heart)]) < 0

    out, f, g = [], side["rind", -1], side["rind", 1]
    for i in range(len(f) - 1):
        q = [f[i], f[i + 1], g[i + 1], g[i]]
        if seen(q[0], q[1], q[3] if i else q[2]):   # (both ends are triangles)
            out.append((RIND, put(q)))
    for s in (-1, 1):
        f = side["rind", s]
        if seen(f[0], f[3], f[8]):
            out += [(GREEN, put(f)), (RED, put(side["red", s]))]
    return out


# ---- the melon as hardware sprites.  A stretch: from, to, ticks a picture, pixels a sprite's pixel is wide, its
# rows' heights.  Each sprite has 16 x 16 of them.  Large, it needs all 16 of them enlarged; its sides go
# straight down at the top, so there two lines a pixel do, and the round below is in full.
STRETCHES = None  # ASSET REMOVED: the melon's outline by line (Kefrens' Desert Dream; see MISSING.md)
END = 8998
KEEP = 7                                                # how wrong it may be more than the best pen
SMOOTH = 4                                              # samples a pixel, and a line; even
_mix = lambda a, b, k: sum(round(((a >> s & 15) * (4 - k) + (b >> s & 15) * k) / 4) << s for s in (8, 4, 0))
SPRITES = [GREEN, RED, RIND, _mix(GREEN, RED, 1), _mix(GREEN, RED, 2), _mix(GREEN, RED, 3), _mix(GREEN, RIND, 2), _mix(RED, RIND, 2),
           0x444, 0x555, 0x666, 0x777, 0x888, 0x999, 0xBBB]
# the ship far off in the last view: from its left end and its top, in pixels, as in the recording at 8777
TINY = None  # ASSET REMOVED: the far ship's pixels (Kefrens' Desert Dream; see MISSING.md)
TINY = None  # ASSET REMOVED: the far ship's pixels (Kefrens' Desert Dream; see MISSING.md)
TINYEND = 8844
BUDGET = 3000                                           # microseconds a frame at most for the sprites' pixels, about


def tinyplace(t):
    return 212 + 2.53 * (t - 8801), 79.3 + .053 * (t - 8801)


def stretch(t):
    """the one at that tick, or None: no melon"""
    return next((s for s in STRETCHES if s[0] <= t < s[1]), None)


def painted(polys, x0, y0, cols, rows, wide, was={}):
    """{(column, row): 256 pens} of sprites whose upper left corner is at x0, y0; a pixel at an edge stays as it was
    in the picture before unless that is clearly wrong: so edges do not flicker, and there is less to write"""
    from PIL import Image, ImageDraw
    S = SMOOTH
    im = Image.new("P", (round(cols * 16 * wide * S), sum(rows) * 16 * S), 0)
    d, cs = ImageDraw.Draw(im), sorted({c for c, _ in polys})
    for c, p in polys:
        d.polygon([((x - x0) * S - .5, (y - y0) * S - .5) for x, y in p], fill=1 + cs.index(c))
    px, w, out, top = im.load(), round(wide * S), {}, 0
    for r, tall in enumerate(rows):
        for c in range(cols):
            cell, before = [], was.get((c, r), [0] * 256)
            for y in range(16):
                for x in range(16):
                    old = before[len(cell)]
                    on = [px[(c * 16 + x) * w + i, (top + y * tall) * S + j] for i in range(w) for j in range(tall * S)]
                    n = sum(map(bool, on))
                    if n < (.4 if old else .6 if was else .5) * len(on):
                        cell.append(0)
                        continue
                    v = [sum((cs[k - 1] >> s & 15) for k in on if k) / n for s in (8, 4, 0)]
                    off = [sum(f * ((i >> s & 15) - u) ** 2 for f, s, u in zip((3, 6, 1), (8, 4, 0), v)) for i in SPRITES]
                    cell.append(old if old and len(set(on)) > 1 and off[old - 1] ** .5 < min(off) ** .5 + KEEP else 1 + off.index(min(off)))
            if any(cell):
                out[c, r] = cell
        top += 16 * tall
    return out


def around(t):
    """the melon's corners from the place its sprites hang from"""
    mx, my = middle(t)
    return [(c, [(x - mx, y - my) for x, y in p]) for c, p in melon(t)]


_made = None


def cells():
    """[tick] of {cell: (its pens, half pixels and lines from its anchor, magnification)}; a cell: stretch, column, row;
    the ship's: its stretch is -1.  And each tick's anchors"""
    global _made
    if _made:
        return _made
    out, zoom = {t: {} for t in range(VIEWS[0][0], END)}, {.5: 1, 1: 2, 2: 3}
    for n, (a, b, step, wide, rows) in enumerate(STRETCHES):
        at = [(t, around(min(t + step // 2, b - 1))) for t in range(a, b, step)]
        xs = [x for _, m in at for _, p in m for x, _ in p]
        ys = [y for _, m in at for _, p in m for _, y in p]
        cols = math.ceil((max(xs) - min(xs) - 1.5 * wide) / 16 / wide)
        x0 = round((min(xs) + max(xs) - cols * 16 * wide) / 2)
        y0 = math.floor(min(ys) + .5)
        assert max(ys) - y0 < sum(rows) * 16 + .5, (n, max(ys) - y0)
        was = {}
        for t, m in at:
            was = painted(m, x0, y0, cols, rows, wide, was)
            for (c, r), px in was.items():
                for u in range(t, min(b, t + step)):
                    out[u][n, c, r] = px, round(2 * (x0 + c * 16 * wide)), y0 + 16 * sum(rows[:r]), zoom[wide] << 2 | rows[r]
    for (c, r), px in painted(TINY, 0, 0, 2, (1,), 1).items():
        for t in range(VIEWS[3][0], TINYEND):
            out[t][-1, c, r] = px, 32 * c, 0, 9
    anchors = {}
    for t in out:
        (x, y), (u, v) = middle(t), tinyplace(t)
        anchors[t] = round(2 * x), round(y) + 16, round(2 * u), round(v) + 16
    _made = out, anchors
    return _made


def runs(old, new):
    """[(where, pen, how many)], within a line each; what is as it was may be written again if that is shorter"""
    out = []
    for y in range(0, 256, 16):
        x = 0
        while x < 16:
            if old[y + x] == new[y + x]:
                x += 1
                continue
            n = last = 1
            while x + n < 16 and new[y + x + n] == new[y + x]:
                n += 1
                if old[y + x + n - 1] != new[y + x + n - 1]:
                    last = n
            out.append((y + x, new[y + x], last))
            x += last
    return out


def stream(made=None, need=lambda t: t in (VIEWS[0][0], VIEWS[1][0]), starts=tuple(s[0] for s in STRETCHES),
           seen=lambda t: 1 + view(t) if t not in (8517, 8518) else 2, pool=lambda c: range(16)):
    """each tick's (view, layout, anchors, {sprite: runs}), the layouts: [(sprite, cell's place)].  made: what
    cells() gives; need: these ticks' are written by the main program, at leisure; starts: no sprite may be late
    then; pool: the sprites a cell may have"""
    want, anchors = made or cells()
    ticks = sorted(want)
    free, own, spans = {s: ticks[0] - 1 for s in range(16)}, {}, []
    last = {}
    for t in ticks:
        for c in want[t]:
            last[c] = t
    for t in ticks:                                     # who gets which: the one longest out of use
        for c in [c for c in own if last[c] < t]:
            free[own.pop(c)] = t
        for c in sorted(want[t]):
            if c not in own:
                mine = [s for s in free if s in pool(c)]
                assert mine, (t, c, "no sprite left")
                s = min(mine, key=free.get)
                spans.append([s, free.pop(s), t, c])
                own[c] = s
    state, jobs = {s: [0] * 256 for s in range(16)}, {t: [] for t in ticks}
    for s, a, b, c in sorted(spans, key=lambda v: v[2]):  # (a sprite's uses come in order)
        was = state[s]
        for t in range(b, last[c] + 1):
            px = want[t].get(c, ([0] * 256,))[0]
            r = runs(was, px)
            if r:
                early = t if t > b or need(t) else next(u for u in ticks if u >= a and (not any(need(v) for v in range(u, t + 1)) or u == t))
                jobs[early].append((t, s, r))
            was = px
        state[s] = was
    layouts, out, queue, most = [], [], [], [0, 0, 0]
    for t in ticks:
        queue = sorted(queue + [[due, s, list(r)] for due, s, r in jobs[t]], key=lambda j: j[0])
        left, now, hidden = BUDGET, {}, False
        for j in queue:
            if j[0] > t and need(t):
                break
            while j[2] and (left > 0 or need(t)):
                at, pen, n = j[2].pop(0)
                now.setdefault(j[1], []).append((at, pen, n))
                left -= 26 + 7 * n
        most[2] += BUDGET - left > 1500
        if not need(t):
            most[0] = max(most[0], BUDGET - left)
        queue = [j for j in queue if j[2]]
        for j in queue:                                 # late: a frame or two, at a change seen
            if j[0] <= t:
                assert t not in starts, (t, j[1], "not ready at the change")
                most[1] = max(most[1], t - j[0] + 1)
                assert t - j[0] < 3, (t, j[0], j[1], len(j[2]))
        lay = []
        for c, (_, x, y, z) in sorted(want[t].items(), reverse=True):
            s = next(s for s, a, b, k in spans if k == c and b <= t <= last[c])
            lay.append((c[0] < 0, s, x, y, z))
        lay.sort()
        if lay not in layouts:
            layouts.append(lay)
        out.append((t, seen(t), layouts.index(lay), anchors[t], now))
    return out, layouts, most


def shipdata(out):
    """OUT/melondata.inc for flight.asm with MELON"""
    ts, _ = flight.steps(flight.PATH2)
    there = [t for t in ts if ship(t)]
    assert there == ts[:len(there)]
    names = [list(SHIP), list(HULL)]
    area = lambda p: sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1]))
    faces = []                                          # counter-clockwise on the screen, for the filler
    for v, fs in enumerate((SHIPFACES, HULLFACES)):
        for k, ((_, cs), (_, p)) in enumerate(zip(fs, shipfaces(VIEWS[v][0]))):
            cs = [names[v].index(c) for c in cs.split()]
            faces.append((f"f_s{v}{k}", cs if area(p) < 0 else cs[::-1]))
    t = flight.tables(flight.PATH2, PATTERNS, len(SHIP), faces)
    w = lambda v: "        defw " + ",".join(str(round(x) & 0xFFFF) for x in v)
    q = HULLZ / FOCAL
    t += [f"NSHIP   equ {len(there)}", f"NSHIP0  equ {sum(view(k) == 0 for k in ts)}", f"THIRD   equ {sum(view(k) < 2 for k in ts)}", "        macro SHIPS",
          "noship: defw nofaces", "        defb 0"]
    for v, (cs, fs) in enumerate((({k: [c * UNIT for c in p] for k, p in SHIP.items()}, SHIPFACES), ({k: (x * q, y * q, 0) for k, (x, y) in HULL.items()}, HULLFACES))):
        t += [f"ship{v}:  defw shfaces{v}", f"        defb {len(cs)}", *(w((y, x, z)) for x, y, z in cs.values())]
        t += [f"shfaces{v}: defb " + ",".join(f"f_s{v}{k}&255,{g + 8}" for k, (g, _) in enumerate(fs))] + ["nofaces:"] * v + ["        defb 0"]
    t.append("shipat:")
    for k in there:                                     # y, x, z
        if view(k) == 0:
            x, y, z = (c * UNIT for c in between(SHIPAT, k))
        else:
            x, y = between(HULLAT, k)
            x, y, z = (x - MIDX) * q, (y - flight.horizon(k) - .5) * q, HULLZ
        t.append(w((y, x, z)))
    t.append("        endm")
    (out / "melondata.inc").write_text("\n".join(t) + "\n")


CODE, PAGE, FREE = 6, 10, 2                            # the pages: the code (it runs at 0, so under 8), the stream's


def packed(st, lays):
    """the stream's pages: a tick: its view (from 1; + 8: a layout's number after the place;
    128: the page ends, 255: all ends), x in half pixels, line, [layout], [the ship's x, line, if that has it: + 16],
    then for each sprite 0x40 + its number, how many runs, each where, length - 1 << 4 | pen; 0"""
    pages, was = [bytearray()], None
    for t, v, lay, (x, y, u, w), now in st:
        two = any(e[0] for e in lays[lay])
        r = bytearray([v | 8 * (lay != was) | 16 * two]) + (x & 0xFFFF).to_bytes(2, "little") + bytes([y & 255])
        if lay != was:
            r.append(lay)
        if two:
            r += (u & 0xFFFF).to_bytes(2, "little") + bytes([w])
        for s, rs in sorted(now.items()):
            for k in range(0, len(rs), 255):
                r += bytes([0x40 + s, len(rs[k:k + 255])]) + bytes(b for a, p, n in rs[k:k + 255] for b in (a, (n - 1) << 4 | p))
        r.append(0)
        was = lay
        if len(pages[-1]) + len(r) > 0x3FFF:
            pages[-1].append(128)
            pages.append(bytearray())
        pages[-1] += r
    pages[-1].append(255)
    return pages


def layouts(lays):
    """the layouts for melon.asm: how many hang from the melon's place, how many from the ship's; each"""
    t = ["layouts:", "        defw " + ",".join(f"lay{k}" for k in range(len(lays)))]
    for k, lay in enumerate(lays):
        t.append(f"lay{k}:  defb {sum(not e[0] for e in lay)},{sum(e[0] for e in lay)}")
        t += [f"        defb {8 * s}\n        defw {x & 0xFFFF}\n        defb {y & 255},{z}" for _, s, x, y, z in lay]
    return t


def data(out):
    """OUT/melon.inc for egypt.asm, OUT/melon0.bin ...: the stream"""
    st, lays, most = stream()
    pages = packed(st, lays)
    assert len(pages) <= FREE, ([len(p) for p in pages], most)
    for k, p in enumerate(pages):
        (out / f"melon{k}.bin").write_bytes(bytes(p).ljust(0x4000, b"\0"))
    import egypt
    asic = lambda c: c >> 8 << 4 | c & 15 | (c >> 4 & 15) << 8
    raw = lambda c: f"0x{c >> 4:02X},{c & 15}"
    t = ["; generated by poc/egypt/melon.py", f"MELONS  equ {VIEWS[0][0]}", f"MELCODE equ {pmap.pg(1, 1, CODE)}", f"MELPAGE equ {pmap.pg(1, 1, PAGE)}", f"FLASH   equ {FLASH}", f"MELWHITE equ {WHITE}", f"MELEND  equ {VIEWS[-1][1]}",
         "cuts:                                   ; from which tick on a picture is of that view; its sprites are made ready; it is seen",
         *(f"        defw {READY[k]},{FLASH if k == 1 else a},{a}" for k, (a, _) in enumerate(VIEWS)), "        defw 0xFFFF",
         "melinks:                                ; each view's pens: red and green, blue"]
    t += ["        defb " + ",".join(raw(c) for c in INKS[k]) for k in range(4)]
    t += ["sprinks:", *("        defb " + raw(c) for c in SPRITES)]
    t += layouts(lays)
    (out / "melon.inc").write_text("\n".join(t) + "\n")
    print(f"  the melon: {len(lays)} layouts, {sum(map(len, pages))} bytes; at most {most[0]} us a frame, over 1500 in {most[2]}; {most[1]} frames late at most")


def sheet(out, ticks):
    """as the model has it, the melon in full detail"""
    from PIL import Image, ImageDraw
    import egypt
    rgb = lambda c: tuple((c >> s & 15) * 17 for s in (8, 4, 0))
    im = Image.new("RGB", (330 * min(4, len(ticks)), 170 * ((len(ticks) + 3) // 4)))
    for n, t in enumerate(ticks):
        one = Image.new("RGB", (320, 160))
        d = ImageDraw.Draw(one)
        for a, c in egypt.bands(flight.horizon(t), flight.spread(t)):
            d.rectangle((0, a, 319, 159), fill=rgb(c))
        pen = (None,) + INKS[view(t)]
        for k, p in polygons(t):
            mask = Image.new("1", (320, 160))
            ImageDraw.Draw(mask).polygon([(max(-999, min(1999, x)) - .5, max(-999, min(1999, y)) - .5) for x, y in p], fill=1)
            for y in range(160):
                b = PATTERNS[k][y & 1]
                for x in range(320):
                    if mask.getpixel((x, y)):
                        v = (b >> 7 - (x & 3) & 1) | (b >> 3 - (x & 3) & 1) << 1
                        if v:
                            one.putpixel((x, y), rgb(pen[v]))
        for c, p in melon(t):
            d.polygon([(x - .5, y - .5) for x, y in p], fill=rgb(c))
        im.paste(one, (330 * (n % 4), 170 * (n // 4)))
    im.save(out)


if __name__ == "__main__":
    if sys.argv[2:]:
        sheet(sys.argv[1], [int(v) for v in sys.argv[2:]])
    else:
        data(pathlib.Path(sys.argv[1]))
        shipdata(pathlib.Path(sys.argv[1]))
