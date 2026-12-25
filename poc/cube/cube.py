#!/usr/bin/env python3
"""Part 2's fifth scene: the cube that is not filled (cube.asm).  Read from the recording: it turns by whole steps of a circle
of 1024, it always has the same size, and what looks like a zoom is its pixels moving apart (scale.txt): those are the
10000 dots of the text, that says here how many there are: 4065 to 5093 while it stands.  Smaller than itself it is drawn smaller.

    poc/cube/cube.py OUT PAGE.bin CODE.bin      the pictures go to the end of PAGE.bin, CODE.bin has room for the code; OUT/cube.inc
    poc/cube/cube.py OUT code RAW CODE.bin      the code, from 0x4000 in RAW, into its place
"""
import math
import pathlib
import re
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "cart"))
import pmap  # noqa: E402  (disk 1 block 2's pages: the cart's)

HERE = pathlib.Path(__file__).resolve().parent
BEGIN, FLASH, END = 4268, 4823, 4839                    # ticks
PINK, GREEN, TEXTOFF = 4594, 4738, 4606                 # the colours change, the text goes
TYPE, SPREAD = 4290, 4484                               # the first letter, the pixels begin to move
OPEN = 4336                                             # the black bar is gone: 2 lines a tick at each end
HALF, FAR = 28.2, 194.3                                 # half an edge, the eye's distance, pixels
CX, CY, WIDE, SCREEN = 144, 112, 288, 224
TOP = 24                                                # hidden lines above
SPLIT = 56                                              # above it pen 3 is the text's
BLUE, TEXTINK = 0x036, 0xFDF
TEXTX = 0
TEXT = ["Sick and", "tired of", "filled", "  vectors?", "", "Well...", " This is", "NOT filled,", "it consists", "of", "4500 DOTS!"]
RAMP = [r.split() for r in (                            # a face's colours, edge on to head on
    "000 100 110 210 210 310 310 420 520 630 841 952 a52 b63 c63 d74 e74 f85 fa7 fb8 fc9 fda feb ffc",
    "000 001 101 201 202 302 402 403 503 604 705 805 906 a07 b08 c09 e0b f0c f3d f4e f8f faf fcf fef",
    "000 011 021 032 032 043 043 053 064 075 085 085 0a7 0b8 0c9 0da 0eb 0fc 4fe 6ff 8ff aff cff eff")]
SCALE = [float(r) for r in (HERE / "scale.txt").read_text().split("\n") if r and r[0] != "#"]
SIZE = 36                                               # bytes a picture
N = len(SCALE)


def rot(axis, steps):
    a = steps * math.pi / 512
    c, s, m = math.cos(a), math.sin(a), [[0.0] * 3 for _ in range(3)]
    i, j = (axis + 1) % 3, (axis + 2) % 3
    m[axis][axis], m[i][i], m[j][j], m[i][j], m[j][i] = 1.0, c, c, -s, s
    return m


def mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def faces(t):
    """[(nz, [(u, v) clockwise])] of the faces seen, the brightest first; v grows downwards; + 64"""
    k = (t - 4336) / 2
    r = mul(mul(rot(2, 10 * k - 166.8), rot(1, 8 * k - 236.1)), rot(0, 14 * k + 227.1))
    s, out = min(1.0, SCALE[(t - BEGIN) // 2]), []
    for a in range(3):
        for sg in (1, -1):
            n = [sg * r[i][a] for i in range(3)]
            b, c = [r[i][(a + 1) % 3] for i in range(3)], [r[i][(a + 2) % 3] for i in range(3)]
            q = []
            for p, o in ((1, 1), (1, -1), (-1, -1), (-1, 1)):
                x, y, z = (HALF * (n[i] + p * b[i] + o * c[i]) for i in range(3))
                f = s / (1 - z / FAR)
                q.append((math.floor(x * f + .5) + 64, math.floor(y * f + .5) + 64))
            area = sum(q[i][0] * q[(i + 1) % 4][1] - q[(i + 1) % 4][0] * q[i][1] for i in range(4))
            if n[2] * HALF * HALF > 0 and n[2] * FAR > HALF and area:
                out.append((n[2], q if area > 0 else q[::-1]))
    return sorted(out, key=lambda f: -f[0])


def picture(t):
    """(faces, their colours, how far apart the pixels are in 1/64)"""
    f = faces(t)
    z = max(1.0, SCALE[(t - BEGIN) // 2])
    if SPREAD <= t < TEXTOFF:                           # pen 3 is the text's up there
        f = f[:2]
    ramp = RAMP[0 if t < PINK else 1 if t < GREEN else 2]
    return [q for _, q in f], [int(ramp[min(23, round(nz * 23))], 16) for nz, _ in f], round(z * 64)


def spans(q):
    """{v: [l, r]}: pixels l to r - 1, as the Z80 steps them"""
    s = {}
    for (u0, v0), (u1, v1) in zip(q, q[1:] + q[:1]):
        side = v1 > v0                                  # clockwise: downwards it is the right side
        if not side:
            u0, v0, u1, v1 = u1, v1, u0, v0
        if v0 == v1:
            continue
        d = abs(u1 - u0) * min(65535, 65536 // (v1 - v0)) >> 8
        d, a = d if u1 >= u0 else -d, u0 * 256 + 128
        for v in range(v0, v1):
            s.setdefault(v, [0, 0])[side] = (a & 0xFFFF) >> 8
            a += d
    return s


def places(z, c, end):
    """{u: where}"""
    return {u: (c * 64 + 32 + (u - 64) * z) >> 6 for u in range(128) if 0 <= (c * 64 + 32 + (u - 64) * z) >> 6 < end}


def typed(t):
    """what stands there at t: [(column, row, letter)], the cursor's (column, row)"""
    n, out, x, y = max(0, (t - TYPE) // 2), [], 0, 0
    for c in "\n".join(TEXT):
        if not n:
            break
        n -= 1
        if c == "\n":
            x, y = 0, y + 1
        else:
            if c != " ":
                out.append((x, y, c))
            x += 1
    else:
        x, y = 0, y + 1
    return out, (x, y)


def font():
    f, name = {}, None
    for r in (HERE / "font.txt").read_text().split("\n"):
        if r[:2] == "# ":
            name = r[2]
            f[name] = []
        elif r:
            f[name].append(int(r.replace("#", "1").replace(".", "0"), 2))
    return f


def screen(t):
    """the cube at the even tick t: SCREEN lines of WIDE pens"""
    im = [[0] * WIDE for _ in range(SCREEN)]
    fs, _, z = picture(t)
    xs, ys = places(z, CX, WIDE), places(z, CY, SCREEN - 1)       # (the last line stays empty)
    for pen, q in enumerate(fs, 1):
        for v, (l, r) in spans(q).items():
            if v in ys:
                for u in range(l, r):
                    if u in xs:
                        im[ys[v]][xs[u]] = pen
    return im


def show(k, letters, cursor):
    """the window as it is seen, SCREEN lines of WIDE colours: the cube of tick k with k's letters above, so many letters in
    the sprites"""
    im, inks, up = screen(k), [BLUE] + (picture(k)[1] + [0, 0])[:3], k < TEXTOFF
    if up:
        for x, y, c in typed(k)[0]:
            if y * 8 < SPLIT:
                for j, b in enumerate(font()[c]):
                    for i in range(8):
                        if b >> 7 - i & 1:
                            im[y * 8 + j][TEXTX + x * 8 + i] = 3
    out = [[TEXTINK if p == 3 and up and y < SPLIT else inks[p] for p in r] for y, r in enumerate(im)]
    if letters is not None:
        put, (cx, cy) = typed(TYPE + 2 * letters)
        for x, y, b in [(x, y, font()[c]) for x, y, c in put if y * 8 >= SPLIT] + ([(cx, cy, [0xFF] * 8)] if cursor else []):
            for j in range(8):
                for i in range(8):
                    if b[j] >> 7 - i & 1 and TEXTX + x * 8 + i < WIDE:
                        out[y * 8 + j][TEXTX + x * 8 + i] = TEXTINK
    return out


def paint():
    """the text of the upper rows as it is when the pixels begin to move: {(line, byte): what is in pen 3 there}"""
    f, d = font(), {}
    for x, y, c in typed(SPREAD)[0]:
        for k, v in enumerate(f[c]):
            for i, n in enumerate((v >> 4, v & 15)):
                if n and y * 8 < SPLIT:
                    d[y * 8 + k, TEXTX // 4 + 2 * x + i] = n * 17
    return d


word = lambda c: bytes((c >> 8 << 4 | c & 15, c >> 4 & 15))


def data(out, page, code):
    num = lambda p: int(re.search(r"(\d+)\.bin$", p.name)[1])
    d = b""
    for n in range(N):
        fs, inks, z = picture(BEGIN + 2 * n)
        box = [f(p[k] for q in fs for p in q) for k in (0, 1) for f in (min, max)]
        e = b"".join(bytes(v for p in q for v in p) for q in fs).ljust(24, b"\0")
        d += e + b"".join(map(word, (inks + [0, 0])[:3])) + z.to_bytes(2, "little") + bytes(box)
    assert len(d) == N * SIZE
    b = page.read_bytes().ljust(0x4000, b"\0")
    at = 0x4000 - len(d)
    assert not any(b[at - 64:]), "no room for the pictures"
    page.write_bytes(b[:at] + d)
    b = code.read_bytes().ljust(0x4000, b"\0")
    room = len(b) - len(b.rstrip(b"\0")) - 64
    f = font()
    names = sorted(f)
    s = "\n".join(TEXT)
    t = ["; generated by poc/cube/cube.py", f"CUBEGIN equ {BEGIN}", f"CUFLASH equ {FLASH}", f"CUEND   equ {END}", f"CUOPEN  equ {OPEN}", f"CUTYPE  equ {TYPE}",
         f"CUSPREAD equ {SPREAD}", f"CUOFF   equ {TEXTOFF}", f"CUPG    equ {0x80 + pmap.pg(1, 2, num(page))}", f"CUAT    equ {0xC000 + at}", f"CUCPG   equ {0x80 + pmap.pg(1, 2, num(code))}",
         f"CUCAT   equ {0x10000 - room}", f"CUROOM  equ {room}", f"CUCX    equ {CX}", f"CUCY    equ {CY}", f"CUSPLIT equ {SPLIT}", f"CUTOP   equ {TOP}", f"CUTX    equ {TEXTX}",
         f"CUBLUE  equ {int.from_bytes(word(BLUE), 'little')}", f"CUTINK  equ {int.from_bytes(word(TEXTINK), 'little')}", f"CULEN   equ {len(s)}"]
    (out / "cube.inc").write_text("\n".join(t) + "\n")
    t = ["cutext: defb " + ",".join(str(254 if c == "\n" else 255 if c == " " else names.index(c)) for c in s),
         "; the upper rows once more: a line's address (high 0: the end), how many, then an address's low byte and what goes there",
         "cupaint:"]
    d = paint()
    for y in sorted({y for y, _ in d}):
        a, e = y % 8 * 2048 + y // 8 * 72, sorted((x, v) for (k, x), v in d.items() if k == y)
        assert (a + e[0][0]) >> 8 == (a + e[-1][0]) >> 8
        t += [f"        defb {a >> 8 | 0x40},{len(e)}," + ",".join(f"{a + x & 255},{v}" for x, v in e)]
    t += ["        defb 0", "cufont:"] + ["        defb " + ",".join(map(str, f[c])) for c in names]
    (out / "cubetext.inc").write_text("\n".join(t) + "\n")


if __name__ == "__main__":
    out = pathlib.Path(sys.argv[1])
    if sys.argv[2] == "code":
        raw, page = pathlib.Path(sys.argv[3]).read_bytes()[0x4000:], pathlib.Path(sys.argv[4])
        at = int(re.search(r"CUCAT +equ (\d+)", (out / "cube.inc").read_text())[1]) - 0xC000
        b = page.read_bytes().ljust(0x4000, b"\0")
        assert raw and not any(b[at:]) and at + len(raw) <= 0x4000, "no room for the code"
        page.write_bytes(b[:at] + raw + b[at + len(raw):])
    else:
        data(out, pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3]))
