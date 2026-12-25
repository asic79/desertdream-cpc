"""creature.py: the model of disk 2's golden creature, as the original computes it, picture by picture.

The program at 0x38000 (started by the tunnel's, poc/dottunnel/tunnel.py), read from its code: on disk 2 (the plain ADF,
offset 38578 - 0xB2 for 0x38000: its start values) and in the FS-UAE state cache/work/disk2/home/Save States/dd6 5, taken
in the rotozoom's loop (data.bin: its bytes 0x3886A to 0x43B1A, the colours, the picture and the texture's source).

1. The picture (0x3D3FA: 176 x 240, 5 bitplanes interleaved, 22 bytes a plane's line; DIW 0x3081 to 0x20C1, DDF 0x58 to
   0xA8) fades in: the 32 colours (0x388BA) at steps 0 to 15, one each 2 frames (0x3810E, fade()); it never reaches 16, so the
   picture stays at 15 / 16.  It stays while the program makes the texture and the copper lists and loads the next part from
   the disk (SINEDOTS, to 0x45000), then 50 frames, then fades out, steps 15 to 0.
2. The rotozoom: a grid of 31 columns of 4 pixels (a still bitplane pattern, pens 1 to 31 in turn: one line repeated, x
   0xE0 to 0x15F of the beam, 124 pixels and a black column) whose 31 colours the copper sets anew on each of 77 rows.  Rows
   0 to 62 are the picture, from line 34, 4 and 3 lines in turn (even pictures, the list at 0x70000) or 3 and 4 (odd, 0x72684);
   rows 63 to 76 (from line 255, odd 254) its reflection: the copper has the blitter copy rows 62 down to 49 into them, each
   colour's components halved.
   A picture (0x38462, one()): the texture (0x60000: the 128 x 240 texture at 0x388FA, one 12-bit colour a texel, 256 rows of
   128, rows 240 on black) read at a point (u, v), 9.7 fixed point, wrapping at 128 and 256 texels, that steps across a row by
   (S, C) and from row to row by d4 (the row's 31 steps undone and one step at right angles).  The zoom Z (0x3885E): a sine
   times K plus 0x4000, K (the immediate at 0x380C0) one more each picture, 0x7000 to 0x73FF; the angle and the start point step
   with each picture.  Two pictures before the loop, then 1024: 1026, a picture each 2 frames.

The times (ticks of the tune, from the recording cache/work/disk2/disk2.mkv: the fades' brightness, the rotozoom's pictures
matched to the model's, 22 frames from 6991 to 8995): timeline(t).

pictures() -> 1026 pictures, each 63 rows of 31 colours (the reflection: reflection(rows)).
"""
import pathlib
import struct

HERE = pathlib.Path(__file__).resolve().parent
D = (HERE / "data.bin").read_bytes()
BASE = 0x3886A
SINE = struct.unpack(">1024h", (HERE.parent / "bars/sine.bin").read_bytes()[:2048])


def at(a, n):
    return D[a - BASE:a - BASE + n]


COLOURS = struct.unpack(">32H", at(0x388BA, 64))   # pen -> 12-bit colour
NCOL, NROW, NREF = 31, 63, 14                       # the grid: 31 columns, 63 rows, 14 rows of reflection
K0, K1 = 0x7000, 0x7400                             # the zoom's factor, one more a loop's picture
Z0, IDX0, ANG0, P0 = 0x0600, 0x0600, 0x07D0, (0x0600, 0x0200)   # the start values (on disk)
NPIC = 2 + K1 - K0                                  # 1026 pictures
FADEIN, FADEOUT, ROTO = 6746, 6952, 6982            # step 0 of the fade in; step 15 of the fade out; picture 0


def planar(a, w, h, stride):
    """pens of a 5-plane interleaved picture: w x h, a plane's line w / 8 bytes, a line stride bytes"""
    out = []
    for y in range(h):
        row = []
        for x in range(w):
            p = 0
            for k in range(5):
                if at(a + y * stride + k * (w // 8) + x // 8, 1)[0] >> (7 - x % 8) & 1:
                    p |= 1 << k
            row.append(p)
        out.append(row)
    return out


def picture():
    """the faded-in picture: 240 rows of 176 pens"""
    return planar(0x3D3FA, 176, 240, 110)


def texture():
    """the rotozoom's texture: 256 rows of 128 colours (0x3839A: the 128 x 240 picture at 0x388FA, the rest black)"""
    t = [[COLOURS[p] for p in row] for row in planar(0x388FA, 128, 240, 80)]
    return t + [[0] * 128 for _ in range(16)]


def fade(c, s):
    """colour c at step s (0x3810E: the red from the whole colour times s, green and blue each alone; / 16)"""
    return (((c * s) & 0xFFFF) >> 4 & 0xF00) | (((c & 0xF0) * s) >> 4 & 0xF0) | (((c & 0xF) * s) >> 4 & 0xF)


def rowlines(n):
    """the first line of each of picture n's 77 rows (and the line after the last)"""
    y, out = 34, []
    for r in range(78):
        out.append(y)
        y += (4 if r % 2 == 0 else 3) if n % 2 == 0 else (3 if r % 2 == 0 else 4)
    return out


def timeline(t):
    """what tick t shows: ("black",), ("picture", step) or ("roto", n)"""
    if FADEIN <= t < FADEOUT:
        return ("picture", min(15, (t - FADEIN) // 2))
    if FADEOUT <= t < ROTO:
        return ("picture", 15 - (t - FADEOUT) // 2)
    if ROTO <= t < ROTO + 2 * NPIC:
        return ("roto", (t - ROTO) // 2)
    return ("black",)


def w16(v):
    return v & 0xFFFF


def s16(v):
    v &= 0xFFFF
    return v - 0x10000 if v & 0x8000 else v


def s32(v):
    v &= 0xFFFFFFFF
    return v - 0x100000000 if v & 0x80000000 else v


def swap(v):
    return ((v & 0xFFFF) << 16) | ((v >> 16) & 0xFFFF)


def one(tex, z, ang, p):
    """a picture (0x38462): 63 rows of 31 colours"""
    sn, cs = SINE[(ang & 0x7FE) // 2], SINE[((ang + 0x200) & 0x7FE) // 2]
    d0 = (s32(cs * s16(z)) >> 5) & 0xFFFFFFFF
    d2 = (s32(sn * s16(z)) >> 5) & 0xFFFFFFFF
    d0 = swap(d0)
    d2 = (d2 & 0xFFFF0000) | (d0 & 0xFFFF)          # d2 = S:C (u's step, v's)
    d4 = d2
    d0 = (d4 & 0xFFFF) * 31                         # mulu.w #31 of C
    d4 = swap(d4)
    d4 = (d4 & 0xFFFF) * 31                         # of S
    d4 = swap(d4) & 0xFFFF0000
    d4 = (d4 + d0) & 0xFFFFFFFF
    d4 = (-d4) & 0xFFFFFFFF
    d2s = swap(d2)
    d4 = (d4 & 0xFFFF0000) | w16(d4 + (d2s & 0xFFFF))     # add.w (S)
    d4 = swap(d4)
    d4 = (d4 & 0xFFFF0000) | w16(d4 - (d2 & 0xFFFF))      # sub.w (C)
    d4 = swap(d4)                                   # the step from a row's end to the next row's start
    pos = (s32(d2) >> 1) & 0xFFFFFFFF
    lo = w16(pos + SINE[(p[0] & 0x7FE) // 2] + 0x4320)
    hi = w16((pos >> 16) + SINE[(p[1] & 0x7FE) // 2] + 0xA300)
    pos = (hi << 16) | lo
    rows = []
    for _ in range(NROW):
        row = []
        for _ in range(NCOL):
            pos &= 0x3FFF7FFF
            u, v = pos >> 16, pos & 0xFFFF
            row.append(tex[(v & 0x7F80) >> 7][u >> 7])
            pos = (pos + d2) & 0xFFFFFFFF
        pos = (pos + d4) & 0xFFFFFFFF
        rows.append(row)
    return rows


def params():
    """per picture (0 to 1025): (z, angle, the two start phases) as the program calls 0x38462: twice before the loop, then
    once a pass, each pass after it the next Z from K and the sine (0x380B2), K and the sine's index one step on.  (Checked:
    17 pictures on from the disk's values are the state dd6 5's; the states dd7 2 to 4 hold, after c more, K 0x700F + c, the
    index + 4c and the Z of K 0x700E + c; their finished copper lists are the pictures 315, 316, 514, 515 and 714 to the colour.)"""
    z, idx, ang, p, k = Z0, IDX0, ANG0, list(P0), K0
    out = []
    for n in range(NPIC):
        out.append((z, ang, tuple(p)))
        ang = (ang + 6) & 0x7FE
        pl = (((p[0] << 16) | p[1]) + 0xFFFC0004) & 0x07FE07FE
        p = [pl >> 16, pl & 0xFFFF]
        if n >= 2:
            z = w16((s32(SINE[(idx & 0x7FE) // 2] * s16(k)) >> 16) + 0x4000)
            idx = (idx + 4) & 0x7FE
            k += 1
    return out


def reflection(rows):
    """rows 63 to 76: rows 62 down to 49, each component halved (the blitter: >> 1 & 0x777)"""
    return [[(c >> 1) & 0x777 for c in rows[r]] for r in range(NROW - 1, NROW - 1 - NREF, -1)]


def pictures(n=None):
    tex = texture()
    ps = params()
    return [one(tex, *q) for q in ps[:n]]


if __name__ == "__main__":
    import sys
    from PIL import Image
    out = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else HERE
    rgb = lambda c: ((c >> 8 & 15) * 17, (c >> 4 & 15) * 17, (c & 15) * 17)   # noqa: E731
    im = Image.new("RGB", (176, 240))
    im.putdata([rgb(COLOURS[p]) for row in picture() for p in row])
    im.save(out / "picture.png")
    tex = texture()
    im = Image.new("RGB", (128, 256))
    im.putdata([rgb(c) for row in tex for c in row])
    im.save(out / "texture.png")
    ps = params()
    for n in (0, 100, 300, 500, 700, 1017):
        rows = one(tex, *ps[n])
        rows += reflection(rows)
        im = Image.new("RGB", (31, 77))
        im.putdata([rgb(c) for row in rows for c in row])
        im.resize((124, 270), Image.NEAREST).save(out / f"pic{n}.png")
    print(len(ps), "pictures; Z", [hex(q[0]) for q in ps[:4]], "...", hex(ps[-1][0]))
