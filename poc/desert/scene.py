"""Desert PoC, scene side: pyramids + shadows seen from a camera path, turned
into per-line chains of boundaries (edge, left pattern, right pattern) that
desert.asm draws with one 16-bit DDA per edge.  Coordinates: x right, y up,
z forward (metres); the window is 320 x 160 mode-1 pixels."""
import math

W, H = 320, 160
F = 250.0                       # focal length in pixels
NEAR = 4.0
# patterns: 0 background, 1 lit sand, 2 dark sand, 3 = 1/2 dither, 4 = dark/background dither, 5 dark
PYR = None  # ASSET REMOVED: the pyramids' places and sizes (Kefrens' Desert Dream; see MISSING.md)
SUN = (1.75, 0.25)              # shadow offset on the ground per metre of height
FACE = {"front": 1, "right": 2, "back": 2, "left": 3}


def smooth(t):
    return t * t * (3 - 2 * t)


def camera(keys, t):
    """keys: (time, x, z, height, yaw degrees, horizon line)."""
    if t <= keys[0][0]:
        return keys[0][1:]
    for a, b in zip(keys, keys[1:]):
        if t <= b[0]:
            u = smooth((t - a[0]) / (b[0] - a[0]))
            return tuple(p + (q - p) * u for p, q in zip(a[1:], b[1:]))
    return keys[-1][1:]


def view(p, cam):
    cx, cz, ch, yaw, hor = cam
    a = math.radians(yaw)
    dx, dz = p[0] - cx, p[2] - cz
    return (dx * math.cos(a) - dz * math.sin(a), p[1] - ch, dx * math.sin(a) + dz * math.cos(a))


def project(poly, cam):
    """view space, near clip, perspective -> list of (x, y) floats"""
    v = [view(p, cam) for p in poly]
    out = []
    for i, a in enumerate(v):
        b = v[(i + 1) % len(v)]
        if a[2] >= NEAR:
            out.append(a)
        if (a[2] >= NEAR) != (b[2] >= NEAR):
            u = (NEAR - a[2]) / (b[2] - a[2])
            out.append(tuple(p + (q - p) * u for p, q in zip(a, b)))
    return [(W / 2 + F * x / z, cam[4] - F * y / z) for x, y, z in out]


def hull(pts):
    pts = sorted(set(pts))
    def half(ps):
        h = []
        for p in ps:
            while len(h) > 1 and (h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0]) <= 0:
                h.pop()
            h.append(p)
        return h
    a, b = half(pts), half(pts[::-1])
    return a[:-1] + b[:-1]


def polygons(cam):
    """painter's order: [(polygon, pattern)] in screen space"""
    out = []
    order = sorted(PYR, key=lambda p: -math.hypot(p[0] - cam[0], p[1] - cam[1]))
    for x, z, s, h in order:
        base = [(x - s, z - s), (x + s, z - s), (x + s, z + s), (x - s, z + s)]
        g = hull(base + [(x + SUN[0] * h, z + SUN[1] * h)])
        out.append((project([(p[0], 0, p[1]) for p in g], cam), 4))
    for x, z, s, h in order:
        c = [(x - s, 0, z - s), (x + s, 0, z - s), (x + s, 0, z + s), (x - s, 0, z + s)]
        top = (x, h, z)
        for i, name in enumerate(("front", "right", "back", "left")):
            a, b = c[i], c[(i + 1) % 4]
            mid = ((a[0] + b[0]) / 2 - x, (a[2] + b[2]) / 2 - z)
            n = (mid[0] / s * h, s, mid[1] / s * h)      # outward normal of the slope
            d = ((cam[0] - x) * n[0] + (cam[2] - h) * n[1] + (cam[1] - z) * n[2])
            if d > 0:
                out.append((project([a, b, top], cam), FACE[name]))
    return [(p, k) for p, k in out if len(p) > 2]


def chains(polys):
    """per line: [(x in 1/64 pixel, edge key, right pattern)], and the DDAs
    {edge key: (first line, x0, slope)} in integers."""
    edges = {}
    spans = [[] for _ in range(H)]
    for n, (poly, pat) in enumerate(polys):
        for i, a in enumerate(poly):
            b = poly[(i + 1) % len(poly)]
            if a[1] > b[1]:
                a, b = b, a
            y0 = max(0, math.ceil(a[1] - 0.5))
            y1 = min(H - 1, math.ceil(b[1] - 0.5) - 1)
            if y1 < y0:
                continue
            k = (b[0] - a[0]) / (b[1] - a[1])
            x0 = (a[0] + (y0 + 0.5 - a[1]) * k) * 64
            edges[(n, i)] = (y0, round(x0), round(k * 64))
            for y in range(y0, y1 + 1):
                spans[y].append((edges[(n, i)][1] + (y - y0) * edges[(n, i)][2], n, (n, i)))
    lines = []
    for y in range(H):
        ev = {}
        for x, n, e in spans[y]:
            ev.setdefault(n, []).append((x, e))
        pts = []
        iv = []
        for n, l in ev.items():
            l.sort()
            if len(l) == 2:
                iv.append((n, l[0], l[1]))
                pts += l
        pts.sort()
        chain, cur = [], 0
        left = 0                 # the pattern at x = 0
        for n, a, b in sorted(iv):
            if a[0] <= 0 < b[0]:
                left = polys[n][1]
        cur = left
        for j, (x, e) in enumerate(pts):
            if not 0 < x < W * 64:
                continue
            if j + 1 < len(pts) and pts[j + 1][0] == x:
                continue
            pat = 0
            for n, a, b in sorted(iv):
                if a[0] <= x < b[0]:
                    pat = polys[n][1]
            if pat != cur:
                chain.append((x, e, cur, pat))
                cur = pat
        lines.append((left, chain))
    return lines, edges
