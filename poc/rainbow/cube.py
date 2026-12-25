"""cube.py: the model of disk 2's rainbow cube, as the original computes it (README.md), frame by frame.

The stars' program from 0x45F06: its frame interrupt (0x4607A) turns and draws the cube every frame, 50 a second, and
writes the copper's colours for it; the main loop moves it in, holds it, and from the tune's position 11 row 58 lets it
fly off, until position 13.  Read from its code (`cache/work/disk2/s3/prog2.txt`) and its data (the state cube1.uss; the
first values from the earlier state stars1.uss, which equal the solution of the approach: 158 frames from 28500 at -240).

frames() -> one entry a frame interrupt (k = 1, 2, ...): a dict with
  z          the distance the picture was drawn at
  angles     the three angles (0 to 0x7FE, byte offsets into the sine table)
  pts        the 8 corners on the screen (x, y), the original's 352 x 279 (line 0 = the display's first, beam line 0x1C)
  faces      the faces drawn, front first in the original's order: (corner list, slot 1 to 3)
  shade      the slot's grey (0x000 to 0xAAA)
  ramp       ramp[slot][n]: the slot's colour on copper step n (0 to 79): lines RAMP0 + 2n and the next
A picture drawn by interrupt k is shown in frame k + 1 (its bitplanes and its copper list swap in at the next interrupt)."""
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
SINE = HERE.parent / "bars/sine.bin"            # the sine table at 0x44600, 1024 words; the cosine 256 words on

TICK1 = 3745                                    # the tune's tick of the first frame interrupt (0x45F06 at 3744)
AWAY = 4616                                     # the tune's position 11 row 58 (0x1436 = 0x2B8): it flies off
END = 4844                                      # position 13: the next program
RAMP0 = 0x58 - 0x1C                             # the first line the ramp's colours show on (its WAIT 0x57, hpos 0xDF)
NSTEP = 80                                      # 8 bands of 10 steps, a step 2 lines; then all three black

CORNERS = [(-300, -300, 300), (300, -300, 300), (300, 300, 300), (-300, 300, 300),
           (-300, -300, -300), (300, -300, -300), (300, 300, -300), (-300, 300, -300)]
CENTRES = [(0, 0, -300), (0, 0, 300), (0, -300, 0), (0, 300, 0), (-300, 0, 0), (300, 0, 0)]
FACES = [(4, 5, 6, 7), (3, 2, 1, 0), (0, 1, 5, 4), (2, 3, 7, 6), (4, 7, 3, 0), (1, 2, 6, 5)]  # (byte offsets / 4)
LIGHT = (0, 0, 1000)
RAMPSTEP = [0x100, 0x110, 0x010, 0x011, 0x001, 0x101, 0x100, 0x110]   # 0x46D18: a band's direction in colour
SHADES = [0x111 * i for i in range(11)]         # 0x46D28
TURN = (8, 10, -12)                             # the angles' steps a frame (0x4687A)
Z0, SPEED0 = 28500, -240                        # 0x46D48, 0x46076 at the start
NEAR = 0xBB8                                    # the approach stops at or below


def s16(v):
    v &= 0xFFFF
    return v - 0x10000 if v & 0x8000 else v


def s32(v):
    v &= 0xFFFFFFFF
    return v - 0x100000000 if v & 0x80000000 else v


def hi(v):                                      # ADD.L Dn,Dn then SWAP: the high word of twice the sum, signed
    return s16(s32(2 * v) >> 16)


def divs(n, d):                                 # DIVS.W: 32 / 16, the quotient towards 0
    n, d = s32(n), s16(d)
    q = abs(n) // abs(d)
    q = q if (n < 0) == (d < 0) else -q
    assert -32768 <= q <= 32767, (n, d)
    return q


def divu(n, d):                                 # DIVU.W: 32 / 16 unsigned; on overflow the register is unchanged
    q = (n & 0xFFFFFFFF) // d
    return q if q <= 0xFFFF else None


def sine():
    b = SINE.read_bytes()
    return [s16(b[2 * i] << 8 | b[2 * i + 1]) for i in range(1024)]


SIN = sine()


def turn(p, cs):
    """0x469C2: the three rotations, each a pair of MULS and the high word of twice the sum"""
    x, y, z = p
    (c0, s0), (c1, s1), (c2, s2) = cs
    y, z = hi(y * c0 + z * s0), hi(z * c0 - y * s0)
    x, z = hi(x * c1 + z * s1), hi(z * c1 - x * s1)
    x, y = hi(x * c2 + y * s2), hi(y * c2 - x * s2)
    return x, y, z


def isqrt(n):
    """0x46C4E: two steps of Newton from 2 ^ (the top bit / 2), as the original (DIVU, LSR.W)"""
    b = n.bit_length() - 1
    r = 1 << (b >> 1)
    q = divu(n, r)
    if q is not None:
        r = ((r + q) & 0xFFFF) >> 1
    if r == 0:
        return 0
    q = divu(n, r)
    if q is not None:
        r = ((r + q) & 0xFFFF) >> 1
    return r


def shade(c, z):
    """0x46C2A: a face's grey from its centre c (turned, the distance added) against the light"""
    d = [LIGHT[i] - c[i] for i in range(3)]
    n = sum(v * v for v in d) & 0xFFFFFFFF
    if n:
        r = isqrt(n)
        if r:
            d = [divs(v << 14, r) for v in d]
    e = (c[0], c[1], c[2] - z)
    dot = s32(sum(s16(d[i]) * s16(e[i]) for i in range(3)))
    if dot < 0:
        dot = 0
    k = divs(s16(dot >> 16) * 10, 75)
    return SHADES[k]


def picture(z, ang):
    cs = [(SIN[(a // 2 + 256) % 1024], SIN[a // 2]) for a in ang]
    pts = []
    for p in CORNERS:
        x, y, d = turn(p, cs)
        d = s16(d + z)
        pts.append((divs(x * 400, d) + 176, divs(y * 400, d) + 140))
    cen = []
    for p in CENTRES:
        x, y, d = turn(p, cs)
        cen.append((x, y, s16(d + z)))
    faces, shade_of, ramp = [], {}, {}
    slot = 0
    for f, c in zip(FACES, cen):
        (x0, y0), (x1, y1), (x2, y2) = (pts[f[i]] for i in range(3))
        if (x1 - x0) * (y2 - y0) - (y1 - y0) * (x2 - x0) <= 0:
            continue
        slot += 1
        faces.append((f, slot))
        g = shade(c, z)
        shade_of[slot] = g
        r, v = [], g
        for d in RAMPSTEP:
            for k in range(10):
                r.append(v)
                v = (v + d if k < 5 else v - d) & 0xFFFF
        ramp[slot] = r
    return pts, faces, shade_of, ramp


def schedule():
    """the distance each frame interrupt draws at (k = 1 ...); the main loop's steps run after each frame's wait"""
    zs, z, sp = [], Z0, SPEED0
    k, steps = 1, 0
    while TICK1 + k - 1 < END:
        zs.append(z)
        tick = TICK1 + k - 1
        if tick >= AWAY:                        # 0x45FA8: from rest, faster each frame
            if steps >= 0:
                sp, steps = 0, -1
            z = s16(z + sp)
            sp += 1
        elif k >= 1 and z > NEAR:               # 0x45F1C...: the approach (it ends at 2983, the speed -82)
            z = s16(z + sp)
            sp += 1
        k += 1
    return zs


def frames():
    out, ang = [], [0, 0, 0]
    for k, z in enumerate(schedule(), 1):
        pts, faces, sh, ramp = picture(z, ang)
        out.append(dict(k=k, tick=TICK1 + k - 1, z=z, angles=tuple(ang), pts=pts, faces=faces, shade=sh, ramp=ramp))
        ang = [(a + t) & 0x7FE for a, t in zip(ang, TURN)]
    return out


if __name__ == "__main__":
    fr = frames()
    arrive = next(f for f in fr if f["z"] <= NEAR)
    print(len(fr), "frames; at rest from interrupt", arrive["k"], "(tick", arrive["tick"], ") z", arrive["z"])
    for f in fr[::50]:
        xs = [p[0] for p in f["pts"]]
        ys = [p[1] for p in f["pts"]]
        print(f["tick"], "z", f["z"], "box", min(xs), max(xs), min(ys), max(ys), "faces", len(f["faces"]),
              "shades", [hex(v) for v in f["shade"].values()])
