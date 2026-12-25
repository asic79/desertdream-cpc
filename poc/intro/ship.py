"""The ship of the opening's fly-past: its shape, its path and its light, solved from the
recording (corners traced in ten frames, mirror symmetric, then the whole path fitted to
every second frame).  x right, y down, z ahead; 1 = half the hull's width at the rear.
The Z80 (ship.asm) does all the rest live; picture() is the same in floating point, for
tools/test_ship.py."""
import math

FOCAL = 270.3                                       # pixels
MIDX, MIDY = 160, 80                                # in the window of 160 lines
T0, STEP = 1312, 16                                 # the first key's tick, ticks a key
# pitch, yaw, roll (the ship rolls first), x, y, z; a quadratic B-spline through these
KEYS = None  # ASSET REMOVED: the ship's path (Kefrens' Desert Dream; see MISSING.md)
# the right half's corners; the left half is x mirrored
XS = None  # ASSET REMOVED: the ship's shape (Kefrens' Desert Dream; see MISSING.md)
YZ = None  # ASSET REMOVED: the ship's shape (Kefrens' Desert Dream; see MISSING.md)
# (the first seven, and their mirrors, hold all the others between them: the box is theirs)
CORNERS = ["2c", "2t", "1b", "4e", "4h", "4p", "4j", "1a", "3e", "3h", "3p", "3j", "3d"]
C, T, B, G, H, Q, K, A, E, I, P, J, D = range(13)
BOX = 7
L = 13                                              # + L: the left one
PARTS = None  # ASSET REMOVED: the ship's faces (Kefrens' Desert Dream; see MISSING.md)
LIGHT = (131, -12, -41)                             # grey = the first + the others . the normal seen
INKS = (5, 6, 7, 8, 9, 10, 11)                      # the original's seven, pens 4 to 10 of mode 0
STEPS = tuple(round((a + b) / 2 * 17 + .1) for a, b in zip(INKS, INKS[1:]))     # from one to the next
OVER = 64                                           # a right edge further right, in 1/256 byte: faces that share one leave no gap
GREYS = [(sum(0xC0 >> s for b, s in ((1, 0), (2, 4), (4, 2), (8, 6)) if p & b),) * 2 for p in range(4, 11)]    # even, odd lines


# the planes the faces lie in, by which the code asks whether one is seen; the eye's part they are scaled to
PLANES = {"HULLBOT": "hull1", "HULLTOP": "hull2", "SIDER": "hull3", "BACKR": "hull4", "SIDEL": "hull5", "BACKL": "hull6",
          "WINGR": "wingR0", "WINGL": "wingL0", "PODBOT": "podR1", "PODTOP": "podR2", "PODFRONT": "podR3"}
PLANESCALE = lambda n: abs(n[1])
FIXED = None                                        # or each face's own grey, without a light: {its name: grey}


def masks(over=0):
    """the bytes' masks from a left edge on, 256 steps a byte (mode 0)"""
    return [(0xFF, 0x55, 0)[(i + 32 + over) >> 7] for i in range(256)]


def corner(i):
    x, yz = CORNERS[i % L]
    return (XS[x] * (-1 if i >= L else 1),) + YZ[yz]


def faces():
    """{part: [(corners, outward normal, its distance, lighter)]}; corners as the outside sees them"""
    out = {}
    for part, fs in PARTS.items():
        for side in ((0,) if part == "hull" else (0, L)):
            res = []
            for n, (c, light) in enumerate(fs):
                c = [(i + side) % (2 * L) for i in c]
                p = [corner(i) for i in c]
                nn = [0, 0, 0]                      # Newell
                for a, b in zip(p, p[1:] + p[:1]):
                    for k in range(3):
                        nn[k] += (a[(k + 1) % 3] - b[(k + 1) % 3]) * (a[(k + 2) % 3] + b[(k + 2) % 3])
                s = math.hypot(*nn)
                nn = [v / s for v in nn]
                mid = [sum(q[k] for q in p) / len(p) for k in range(3)]
                d = sum(a * b for a, b in zip(nn, mid))
                inside = {"hull": (0, -.1, 1.8), "pod": (-2.4 if side else 2.4, .4, 1.2), "wing": (0, 99 if n == 0 else -99, 0)}[part]
                if sum(a * b for a, b in zip(nn, inside)) > d:
                    nn, d, c = [-v for v in nn], -d, c[::-1]
                res.append((c, nn, d, light))
            out[part + ("" if part == "hull" else "RL"[side > 0])] = res
    return out


def pose(t):
    u = (t - T0) / STEP
    i = int(u)
    u -= i
    w = (1 - u) ** 2 / 2, .5 + u * (1 - u), u * u / 2
    return [sum(a * k[j] for a, k in zip(w, KEYS[i:i + 3])) for j in range(6)]


def matrix(p):
    (sp, cp), (sy, cy), (sr, cr) = ((math.sin(a), math.cos(a)) for a in p[:3])
    return [[cy * cr + sy * sp * sr, -cy * sr + sy * sp * cr, sy * cp], [cp * sr, cp * cr, -sp],
            [-sy * cr + cy * sp * sr, sy * sr + cy * sp * cr, cy * cp]]


def order(x):
    """the parts from the farthest to the nearest, for an eye at this x: the planes between
    them are x = 1 and x = 2.12"""
    r, l = ["podR", "wingR"], ["podL", "wingL"]
    r, l = r if x < 2.12 else r[::-1], l if x > -2.12 else l[::-1]
    return l + ["hull"] + r if x > 1 else r + ["hull"] + l if x < -1 else l + r + ["hull"]


NEAR = .625


def picture(t, near=NEAR):
    """[(grey, [(x, y) in pixels])]"""
    p = pose(t)
    m = matrix(p)
    eye = [-sum(m[i][j] * p[3 + i] for i in range(3)) for j in range(3)]
    see = [[sum(m[i][j] * corner(c)[j] for j in range(3)) + p[3 + i] for i in range(3)] for c in range(2 * L)]
    out, fs = [], faces()
    for part in order(eye[0]):
        for c, n, d, light in fs[part]:
            if sum(a * b for a, b in zip(n, eye)) <= d:
                continue
            g = LIGHT[0] + light + sum(LIGHT[1 + i] * sum(m[i][j] * n[j] for j in range(3)) for i in range(2))
            q, v = [], [see[i] for i in c]
            for a, b in zip(v, v[1:] + v[:1]):
                if a[2] >= near:
                    q.append(a)
                if (a[2] >= near) != (b[2] >= near):
                    k = (near - a[2]) / (b[2] - a[2])
                    q.append([x + (y - x) * k for x, y in zip(a, b)])
            if len(q) > 2:
                out.append((sum(g >= s for s in STEPS), [(MIDX + FOCAL * x / z, MIDY + FOCAL * y / z) for x, y, z in q]))
    return out
