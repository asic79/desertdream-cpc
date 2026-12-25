"""port.py: what the Plus draws for the rainbow cube (README.md): the model the Z80's pictures are checked against.

The cube is in the 16 sprites, 4 x 4, magnified 4 across and 2 down: a grid of 64 x 64 sprite pixels, each 2 of mode 1's
pixels wide and 2 lines high, its top left at x 112, line 64 (our line 0 = the original's 12): its centre is the original's
(176, 140).  8% smaller than the original (its biggest pictures lose a pixel at an edge).
A picture every PER = 4 frames (12.5 a second; ASiC aimed at 3, 2026-12-17, but it does not fit beside 100 stars and the
tune: 4 chosen): picture m shows at ticks TP0 + PER m to TP0 + PER m + PER - 1, drawn from the original's frame interrupt
k = PER m + 1 (the picture the original shows at the first of those ticks).

Live on the Z80, each picture: the angles (+24, +30, -36 from the last, of 2048), the distance (a table: the original's),
three axes from 8-bit sines (products >> 7), the 8 corners as their sums, each projected by one division; the faces that face
the eye (visible()) are drawn, each in its pair's slot (faces 0 and 1 slot 1, 2 and 3 slot 2, 4 and 5 slot 3: opposite
faces, never both drawn, so a face keeps its pens from picture to picture), each filled between its edges stepped in 8.8 fixed
point (an edge shared by two faces is stepped the same way for both: no gaps, no overlap).  From a table: each face's shade (the
original's arithmetic, square root and all: 6 nibbles a picture).

Colours: row j of the grid (lines 64 + 2j, 65 + 2j) is the original's ramp step 8 + j.  A pixel of slot s in row j has pen
5 (s - 1) + 1 + (j mod 5): five pens a slot in turn, so a pen is used again only 5 rows later, and the raster interrupts that
rewrite the pens have 4 rows (8 lines) to do it, not the line's border."""
import os
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import cube  # noqa: E402

PER = int(os.environ.get("RPICT", "4"))   # frames a picture (12.5 a second: 3 does not fit beside the stars and the tune, 2026-12-17; RPICT: another, to try)
TP0 = cube.TICK1 + 1            # picture 0's first tick (k = 1)
X0, Y0 = 112, 64                # the grid's top left: x (mode 1 pixels), our line
N = 64                          # the grid's size in sprite pixels
K = 869                         # 300 / 127 * 400 * 0.92: an axis sum (1/127 of 300) to pixels at distance 1
ZK = 605                        # 300 / 127 * 256: an axis sum to the distance's units, >> 8
SIGNS = [tuple(1 if v > 0 else -1 for v in c) for c in cube.CORNERS]


def s8(i):
    """the 8-bit sine: -127 to 127"""
    v = cube.SIN[i % 1024]
    return max(-127, (v * 127 + (16383 if v >= 0 else -16383)) // 32767)   # (-32768 gave -128: (-128)(-128) >> 7 = 128, a
                                                                            # byte's -128 in the Z80's products: picture 224,
                                                                            # all x mirrored and its faces empty, 2026-12-20)


S8 = [s8(i) for i in range(1024)]


def mul(a, b):                  # 8 x 8 signed, >> 7 (an arithmetic shift: floor)
    return (a * b) >> 7


def axes(ang):
    """the turned axes x, y, z (each three components, 127 = 1), as the original's three rotations"""
    s0, s1, s2 = (S8[a // 2] for a in ang)
    c0, c1, c2 = (S8[(a // 2 + 256) % 1024] for a in ang)
    s0s1, c0s1 = mul(s0, s1), mul(c0, s1)
    ax = (mul(c1, c2), -mul(c1, s2), -s1)
    ay = (mul(c0, s2) - mul(s0s1, c2), mul(c0, c2) + mul(s0s1, s2), -mul(s0, c1))
    az = (mul(c0s1, c2) + mul(s0, s2), mul(s0, c2) - mul(c0s1, s2), mul(c0, c1))
    return ax, ay, az


def tdiv(n, d):                 # toward zero
    q = abs(n) // abs(d)
    return q if (n < 0) == (d < 0) else -q


def corners(z, ang):
    """the 8 corners in half pixels from the centre (x: half mode 1 pixels, y: half lines)"""
    ax, ay, az = axes(ang)
    out = []
    for sx, sy, sz in SIGNS:
        v = [sx * ax[i] + sy * ay[i] + sz * az[i] for i in range(3)]
        d = z + ((v[2] * ZK) >> 8)
        out.append((tdiv(2 * K * v[0], d), tdiv(2 * K * v[1], d)))
    return out


def visible(i, ax, z):
    """face i drawn: its normal (face 2k: -axis 2 - k, face 2k + 1: +axis 2 - k) towards the eye, the face's plane nearer than
    the eye: s n.z z + 300 x 127 < 0, as -s n.z >= floor(38100 / z) + 1 (one small division a picture; the projected corners'
    turn differs only for faces seen edge on, 14 pictures of 366, and leaves no gap)"""
    nz = ax[2 - i // 2][2] * (1 if i & 1 else -1)
    return -nz >= 38100 // z + 1


def edge(a, b):
    """an edge's x (8.8, half pixels) on each row it crosses: {row: x}; the row's sample is half line -126 + 4j"""
    (xa, ya), (xb, yb) = sorted((a, b), key=lambda q: (q[1], q[0]))
    if ya == yb:
        return {}
    m = ((xb - xa) * 256) // (yb - ya)
    j0 = -((-(ya + 126)) // 4)                  # the first row whose sample is at or below ya
    j1 = -((-(yb + 126)) // 4)                  # the first row below the edge
    x = xa * 256 + (-126 + 4 * j0 - ya) * m
    out = {}
    for j in range(j0, j1):
        out[j] = x
        x += 4 * m
    return out


def col(x):
    """the first column whose sample (half pixel -126 + 4i) is at or right of x (8.8)"""
    return -((-(x + 126 * 256)) // 1024)


def grid(p, faces):
    """the 64 x 64 grid of slots (0 = nothing)"""
    g = [[0] * N for _ in range(N)]
    for f, slot in faces:
        left, right = {}, {}
        for k in range(4):
            a, b = p[f[k]], p[f[(k + 1) % 4]]
            (right if b[1] > a[1] else left).update(edge(a, b))
        for j in set(left) & set(right):
            if 0 <= j < N:
                for i in range(max(col(left[j]), 0), min(col(right[j]), N)):
                    g[j][i] = slot
    return g


def shades(k_frame):
    """the original's shade of each of the 6 faces at its frame interrupt k (0 to 10)"""
    f = FRAMES[k_frame - 1]
    cs = [(cube.SIN[(a // 2 + 256) % 1024], cube.SIN[a // 2]) for a in f["angles"]]
    out = []
    for c in cube.CENTRES:
        x, y, d = cube.turn(c, cs)
        out.append(cube.SHADES.index(cube.shade((x, y, cube.s16(d + f["z"])), f["z"])))
    return out


FRAMES = cube.frames()
NPIC = (cube.END - TP0 + PER - 1) // PER       # the pictures: m 0 to NPIC - 1 (the last shows from before END)


def ramp(sh, j):
    """the colour of a face of shade index sh on row j (the original's ramp step 8 + j)"""
    n, v = 8 + j, cube.SHADES[sh]
    d = cube.RAMPSTEP[n // 10]
    k = n % 10
    return v + d * (k if k <= 5 else 10 - k)


def pictures():
    """each picture m: (m, faces drawn [(face index, slot)], the grid of slots, the 6 shades)"""
    out = []
    for m in range(NPIC):
        k = PER * m + 1
        f = FRAMES[k - 1]
        p = corners(f["z"], f["angles"])
        faces = []
        ax = axes(f["angles"])
        for i, fc in enumerate(cube.FACES):
            if visible(i, ax, f["z"]):
                faces.append((fc, i // 2 + 1, i))     # its pair's slot: opposite faces are never both drawn
        g = grid(p, [(fc, s) for fc, s, _ in faces])
        out.append(dict(m=m, k=k, faces=[(i, s) for _, s, i in faces], grid=g, shades=shades(k), pts=p))
    return out


def pen(slot, j):
    return 5 * (slot - 1) + 1 + j % 5


def colours(pic):
    """the picture's colour of each slot on each row: {slot: [64 colours]}"""
    return {s: [ramp(pic["shades"][i], j) for j in range(N)] for i, s in pic["faces"]}


if __name__ == "__main__":
    pics = pictures()
    print(len(pics), "pictures, from tick", TP0, "every", PER)
    worse = 0
    for pic in pics:
        f = FRAMES[pic["k"] - 1]
        orig = [i for i, fc in enumerate(cube.FACES) if any(fc == g for g, _ in f["faces"])]
        if orig != [i for i, _ in pic["faces"]]:
            worse += 1
    print("pictures whose faces drawn differ from the original's:", worse)
    cover = max(sum(1 for row in pic["grid"] for v in row if v) for pic in pics)
    print("the most sprite pixels covered:", cover)
