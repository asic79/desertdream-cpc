"""The ship's flight past the Earth (ticks 3030 to 3660): the ship of ship.py seen from above
and behind, with the nose's upper side, which the first fly-past never shows.  Solved from the
recording: corners read in nine frames, then shape, attitude and path fitted to every fourth.
It does not turn: its corners are constants, only the place moves; nor does its light change.
The Z80 (ship.asm with FLY) adds the place, does the perspective, the cutting and the fill.
picture() is the same in floating point, for tools/test_ship.py."""
import math

import ship
from ship import FOCAL, MIDX, MIDY, NEAR, OVER  # noqa: F401

ROT = (0.1979, 0.2495, -0.0054)
C = None  # ASSET REMOVED: the ship's corners (Kefrens' Desert Dream; see MISSING.md)
KEYS = None  # ASSET REMOVED: the ship's path (Kefrens' Desert Dream; see MISSING.md)
K0, STEP = 3024, 16                                 # the first key's tick, ticks a key
T0, T1 = 3032, 3668                                 # what is in the table, an entry every 2 ticks
INKS = (8, 10, 11)                                  # greys, pens 14, 13, 15
PENS = (14, 13, 15)
MASK = [(sum(0xC0 >> s for b, s in ((1, 0), (2, 4), (4, 2), (8, 6)) if p & b),) * 2 for p in range(16)]
GREYS = [MASK[p] for p in PENS]
# a right half's face, its grey there and on the left; those across the middle
SIDES = None  # ASSET REMOVED: the ship's faces (Kefrens' Desert Dream; see MISSING.md)
ACROSS = [("AT", 0), ("TP", 2), ("PU", 2), ("UN", 1)]
WITHIN = {"hull": (0, -.1, 1.8), "podR": (2.4, .4, 1.2), "podL": (-2.4, .4, 1.2)}
M = ship.matrix(ROT + (0, 0, 0))


def corner(c):
    """a name, small for the left one"""
    x, y, z = C[c.upper()]
    return (-x if c.islower() else x), y, z


def faces():
    """[(part, corners, grey, normal, distance)], the corners clockwise on the screen or not"""
    fs = []
    for part, c, right, left in SIDES:
        fs += [(part + "R" * (part != "hull"), c, right), (part + "L" * (part != "hull"), c.lower(), left)]
    fs += [("hull", c[0] + c[0].lower() + c[1].lower() + c[1], g) for c, g in ACROSS]
    out = []
    for part, c, g in fs:
        p = [corner(i) for i in c]
        u, v = ([a - b for a, b in zip(p[i], p[0])] for i in (1, 2))
        n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]
        s = math.hypot(*n)
        n = [a / s for a in n]
        d = sum(a * b for a, b in zip(n, p[0]))
        if (n[1] > 0) if part.startswith("wing") else sum(a * b for a, b in zip(n, WITHIN[part])) > d:
            n, d, c = [-a for a in n], -d, c[::-1]
        out.append((part, c, g, n, d))
    return out


def place(t):
    u = (t - K0) / STEP
    i = int(u)
    u -= i
    w = (1 - u) ** 2 / 2, .5 + u * (1 - u), u * u / 2
    return [sum(a * k[j] for a, k in zip(w, KEYS[i:i + 3])) for j in range(3)]


def turned(c):
    return [sum(M[r][j] * corner(c)[j] for j in range(3)) for r in range(3)]


def visible(t, near=NEAR):
    """the faces that look at the eye and are, in part, within the window: (index, cut polygon), the farthest first"""
    p = place(t)
    eye = [-sum(M[i][j] * p[i] for i in range(3)) for j in range(3)]
    out = []
    for part in ship.order(eye[0]):
        for n, (pt, c, g, nn, d) in enumerate(FACES[:SINGLE]):
            if pt != part or sum(a * b for a, b in zip(nn, eye)) <= d or t > T1 - 12:
                continue
            q, v = [], [[a + b for a, b in zip(turned(i), p)] for i in c]
            for a, b in zip(v, v[1:] + v[:1]):
                if a[2] >= near:
                    q.append(a)
                if (a[2] >= near) != (b[2] >= near):
                    k = (near - a[2]) / (b[2] - a[2])
                    q.append([x + (y - x) * k for x, y in zip(a, b)])
            q = [(MIDX + FOCAL * x / z, MIDY + FOCAL * y / z) for x, y, z in q]
            if len(q) > 2 and min(y for _, y in q) < 161 and max(y for _, y in q) > -1 and min(x for x, _ in q) < 321 and max(x for x, _ in q) > -1:
                out.append((n, q))
    return out


FACES = faces()


def merge():
    """faces of one grey that touch, as one outline: {the set: its number in FACES}, the largest first"""
    out = {}

    def grow(have, ring):
        for n, (part, c, g, *_) in enumerate(FACES[:SINGLE]):
            f = FACES[min(have)]
            if n in have or part != f[0] or g != f[2] or frozenset(have | {n}) in out:
                continue
            for i in range(len(ring)):                  # a side in common: the new one's other corners go in between
                a, b = ring[i], ring[(i + 1) % len(ring)]
                if any(c[j] == b and c[(j + 1) % len(c)] == a for j in range(len(c))):
                    j = next(j for j in range(len(c)) if c[j] == a)
                    new = [c[(j + k) % len(c)] for k in range(1, len(c) - 1)]
                    r = ring[:i + 1] + new + ring[i + 1:]
                    for k in range(len(r) - 1, -1, -1):  # there and back: not a corner
                        if len(r) > 2 and r[k - 1] == r[(k + 1) % len(r)]:
                            r = [v for q, v in enumerate(r) if q not in (k, (k + 1) % len(r))]
                    if len(set(r)) == len(r) and 3 <= len(r) <= 8:
                        out[frozenset(have | {n})] = len(FACES)
                        FACES.append((part, r, g, None, None))
                        grow(have | {n}, r)
                    break
    for n in range(SINGLE):
        grow({n}, list(FACES[n][1]))
    return dict(sorted(out.items(), key=lambda v: -len(v[0])))


SINGLE = len(FACES)
MERGED = merge()


def steady(q):
    """both its sides run down all the way, so that the filler can take it: by half a line and more, or it may
    round otherwise (at the top and the bottom corner that does no harm)"""
    n, ys = len(q), [y for _, y in q]
    top, low = ys.index(min(ys)), ys.index(max(ys))
    for s in (1, -1):
        i = top
        while i != low:
            k = (i + s) % n
            if ys[k] < ys[i] + (.5 if i != top and k != low else 0):
                return False
            i = k
    return True


def outlines(t):
    """visible(t), what can be merged merged"""
    v = visible(t)
    have, p = {n for n, _ in v}, place(t)
    for s, m in MERGED.items():
        if s <= have:
            see = [[a + b for a, b in zip(turned(i), p)] for i in FACES[m][1]]
            if min(z for _, _, z in see) < 1:
                continue
            q = [(MIDX + FOCAL * x / z, MIDY + FOCAL * y / z) for x, y, z in see]
            if steady(q):
                at = min(i for i, (n, _) in enumerate(v) if n in s)
                v = [(m, q) if i == at else w for i, w in enumerate(v) if i == at or w[0] not in s]
                have -= s
    return v


def picture(t):
    return [(FACES[n][2], q) for n, q in outlines(t)]


def data(out, LINE0):
    """OUT/flydata.inc, in the place of shipdata.inc"""
    w = lambda v: "\n".join("        defw " + ",".join(str(round(x) & 0xFFFF) for x in v[i:i + 12]) for i in range(0, len(v), 12))
    b = lambda v: "\n".join("        defb " + ",".join(str(x & 255) for x in v[i:i + 24]) for i in range(0, len(v), 24))
    ts = range(T0, T1, 2)
    seen = [tuple(n for n, _ in outlines(t)) for t in ts]
    lists = list(dict.fromkeys(seen))
    used = sorted({n for s in lists for n in s})
    corners = list(dict.fromkeys(c for s in seen for n in s for c in FACES[n][1]))      # as they are wanted
    assert len(corners) <= 30 and all(len(s) < 16 for s in lists), (len(corners), [len(s) for s in lists])
    regs, path = [], []
    for t, s in zip(ts, seen):
        p = place(t)
        many = max((1 + corners.index(c) for n in s for c in FACES[n][1]), default=1)
        see = [[a + q for a, q in zip(turned(c), p)] for c in corners[:many]]
        ys, line = [MIDY + FOCAL * v[1] / max(v[2], .01) for v in see], None
        if all(v[2] > .9 and abs(v[0]) < 1.75 * v[2] and abs(v[1]) < 1.75 * v[2] for v in see):
            if min(ys) > 1 and (max(ys) < 252 and max(ys) - min(ys) < 158):
                line = 0                                # (what is below the window: polyfast.inc)
        if line is None:
            r = 0, 0, 3, many
            assert max(abs(a) for v in see for a in v) * 2048 < 32000
        else:
            z = max(v[2] for v in see)
            r = 1, line, max(k for k in range(-6, 4) if z * 256 * 2. ** k < 0x4380), many
        if r not in regs:
            regs.append(r)
        path.append((p, lists.index(s), regs.index(r), 256 * 2. ** r[2]))
    print(f"  the flight: {len(corners)} corners, {len(used)} faces, {len(lists)} lists, ways {regs}")
    t = ["; generated by poc/intro/fly.py", f"NCORN   equ {len(corners)}", f"NBOX    equ {len(corners)}", f"FLYT0   equ {T0}", f"FLYN    equ {len(path)}",
         f"NEARHI  equ {round(NEAR * 2048) // 256}"]
    mac = lambda name, *lines: t.extend(["        macro " + name, *lines, "        endm"])
    at = lambda c: f"(SC&255)+{6 * corners.index(c) + 1}"
    mac("SHIPFACES", "f_hull0:", *(f"ff_{n}: defb {len(FACES[n][1])}," + ",".join(at(c) for c in FACES[n][1] * 2) for n in used))
    mac("FLYLISTS", "flylists: defw " + ",".join(f"fl{i}" for i in range(len(lists))),
        *(f"fl{i}: defb " + "".join(f"ff_{n}&255,{FACES[n][2]}," for n in s) + "0" for i, s in enumerate(lists)))
    scales = sorted({r[2] for r in regs})
    mac("FLYREGS", "flyregs:", *(f"        defb {r[0]},{LINE0[r[1]]},{r[3]}\n        defw fc{scales.index(r[2])}" for r in regs),
        *(f"fc{i}:\n" + w([turned(c)[k] * 256 * 2. ** s for k in (1, 0, 2) for c in corners]) for i, s in enumerate(scales)))
    mac("FLYPATH", "flypath:", *(f"{w([a * s for a in (p[1], p[0], p[2])])}\n        defb {i},{r}" for p, i, r, s in path))
    mac("SHIPPENS", "        defw " + ",".join(str(INKS[PENS.index(p)] * 0x111) for p in (13, 14, 15)))
    mac("PATTERNS", b([x for g in GREYS for x in g]))
    (out / "flydata.inc").write_text("\n".join(t) + "\n")
