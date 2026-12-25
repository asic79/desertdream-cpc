#!/usr/bin/env python3
"""Tables and artwork for the opening (poc/intro/intro.asm): the letters, their paths,
the credits and the eyes.  gen.py OUT writes itables.inc.  Text, eyes and stars are
pixels of the original, from cache/ref/desert-dream-amiga.mkv into art.bin once
(gen.py --art); the build needs only art.bin."""
import math
import pathlib
import subprocess
import sys

sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import ship  # noqa: E402
from letters import HIGH, PATH, SHRINK, START, STROKE, WIDE, WORD  # noqa: E402

sys.path.insert(0, str(ROOT / "poc/sid2ay"))
import importlib.util  # noqa: E402
_s = importlib.util.spec_from_file_location("tune", ROOT / "poc/sid2ay/gen.py")
tune = importlib.util.module_from_spec(_s)
_s.loader.exec_module(tune)

REF = ROOT / "cache/ref/desert-dream-amiga.mkv"
ART = HERE / "art.bin"
ZOOM = .9                                           # the word is 328 Amiga pixels wide, the CPC has 320
MID = 188                                           # the Amiga's middle column in the recording
SKY = 16                                            # the sky's window: 160 lines from here
UP = 43                                             # its line 43 is our line 0
TEXTS = [44.5, 48.5, 52, 54.6]                      # seconds in the recording: a credit each
EYES = [40, 41, 42, 43, 44, 45, 46, 47, 48]         # frames after 30 s: opening, the last one open
EYEX, EYEY = (143, 202), 130


def frame(second):
    p = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", str(second), "-i", str(REF), "-frames:v", "1", "-vf",
                        "scale=376:287:flags=neighbor", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    return [[p[(y * 376 + x) * 3:(y * 376 + x) * 3 + 3] for x in range(376)] for y in range(287)]


def art():
    """art.bin: the texts (line, left byte, width, height, 8 pixels a byte), the eyes
    (palette, then 2 pixels a byte), the stars (x low, line * 2 + x high, pen)"""
    out = bytearray()
    for i, s in enumerate(TEXTS):
        a = frame(s)
        on = {(x, y) for y in range(90, 190) for x in range(60, 316) if min(a[y][x]) > 120}
        if i in (1, 3):                             # stray dots in the original, stars: few neighbours
            on = {(x, y) for x, y in on if 105 < x < 250}
            on = {(x, y) for x, y in on if sum((x + u, y + v) in on for u in (-1, 0, 1) for v in (-1, 0, 1)) > 3}
        y0, y1 = min(y for _, y in on), max(y for _, y in on)
        to = lambda x: x - MID + 160
        b0, b1 = to(min(x for x, _ in on)) // 8, to(max(x for x, _ in on)) // 8
        out += bytes([y0 - UP, b0 * 2, b1 - b0 + 1, y1 - y0 + 1])
        for y in range(y0, y1 + 1):
            for b in range(b0, b1 + 1):
                out.append(sum(0x80 >> k for k in range(8) if (b * 8 + k - 160 + MID, y) in on))
    eyes = []
    for n in EYES:
        a = frame(30 + (n - 1) / 25)
        eyes.append([[a[EYEY + y][ex + x] if x < 23 else (0, 0, 0) for x in range(32)] for ex in EYEX for y in range(16)])
    seen = {}
    for e in eyes:
        for r in e:
            for c in r:
                c = tuple(round(v / 17) for v in c)
                if max(c) > 2:
                    seen[c] = seen.get(c, 0) + 1
    far = lambda a, b: sum((p - q) ** 2 for p, q in zip(a, b))
    pal = [max(seen, key=seen.get)]
    while len(pal) < 15:
        pal.append(max(seen, key=lambda c: min(far(c, p) for p in pal) * seen[c] ** .5))
    for _ in range(8):                              # k-means
        near = {c: min(range(15), key=lambda k: far(c, pal[k])) for c in seen}
        for k in range(15):
            q = [(c, seen[c]) for c in seen if near[c] == k]
            w = sum(n for _, n in q)
            if w:
                pal[k] = tuple(round(sum(c[i] * n for c, n in q) / w) for i in range(3))
    for r, g, b in pal:
        out += bytes([r << 4 | b, g])
    for e in eyes:
        for spr in range(4):                        # left eye's halves, right eye's
            for y in range(16):
                row = e[(spr >> 1) * 16 + y][(spr & 1) * 16:][:16]
                px = []
                for c in row:
                    c = tuple(round(v / 17) for v in c)
                    px.append(1 + min(range(15), key=lambda k: far(c, pal[k])) if max(c) > 2 else 0)
                out += bytes(px[x] << 4 | px[x + 1] for x in range(0, 16, 2))
    a, stars = [frame(t) for t in (58.2, 66.5, 68.9, 70.6)], []      # what never moves: no ship
    a = [[[min(f[y][x][c] for f in a) for c in range(3)] for x in range(376)] for y in range(287)]
    for y in range(59, 219):
        for x in range(29, 347):
            if max(a[y][x]) > 90 and all(max(a[y + v][x + u]) <= max(a[y][x]) for u in (-1, 0, 1) for v in (-1, 0, 1) if 59 <= y + v < 219):
                q = x - MID + 160
                stars.append((q & 255, (y - UP) | (q >> 8) << 8, max(a[y][x]) > 150))
    stars = apart([stars[i * len(stars) // 160] for i in range(160)])
    out.append(len(stars))
    for x, y, bright in stars:
        out += bytes([x, y & 255, (y >> 8) | bright << 7])
    ART.write_bytes(out)
    print(len(out), "bytes of art,", len(stars), "stars, inks", pal)


def apart(stars):
    """without those that touch the Earth at rest: they look like stray pixels of its edge"""
    import earth
    disc, (top, left) = earth.load()[0], earth.place(earth.STEPS - 1)
    on = lambda x, y: 0 <= y - top < earth.H and 0 <= x - left < earth.W and disc[y - top][x - left] > 0
    out = []
    for x, y, bright in stars:
        u, v = (x | (y >> 8) << 8) & ~1, (y & 255) - earth.SKY
        near = [on(u + i, v + j) for i in range(-2, 4) for j in (-1, 0, 1)]
        if all(near) or not any(near):
            out.append((x, y, bright))
    return out


def scale(high):
    return round(high * ZOOM / 212 * 65536)


def main(out):
    t = ["; generated by poc/intro/gen.py"]
    half = [k for k in range(128)]
    t += ["        align 256", "t_left: ; -> the mask from it on", "        defb " + ",".join(str(0xF0 >> (k & 3) & 0xF0) for k in half)]
    t += ["t_right: equ t_left + 128", "        defb " + ",".join(str(0xF0 & ~(0xF0 >> (k & 3))) for k in half)]
    at = {}
    for ch in dict.fromkeys(WORD):
        t.append(f"l_{ch}:   defb {len(STROKE[ch])}        ; parts: top, bottom from the middle, left, right, their steps a line")
        for y0, y1, l0, l1, r0, r1 in STROKE[ch]:
            d = [round((b - a) / (y1 - y0) * 256) for a, b in ((l0, l1), (r0, r1))]
            t.append(f"        defb {y0 - 106},{y1 - 106},{l0},{r0}\n        defw {d[0]},{d[1]}")
    t.append("l_word: defw " + ",".join(f"l_{c}" for c in WORD))
    t.append("l_path: ; a letter: its left edge every 2 frames")
    for p in PATH:
        t.append("        defw " + ",".join(str(round((x - MID) * ZOOM + 160)) for x in p))
    t.append("l_high: defw " + ",".join(str(scale(h)) for h in HIGH))
    # the word as it shrinks about its middle: each letter's place from there
    mid = (PATH[0][-1] + PATH[-1][-1] + 39) / 2
    # (in 4 units of the letters' own size)
    t.append("l_off:  defb " + ",".join(str(round((p[-1] - mid) * ZOOM / (scale(HIGH[-1]) / 65536) / 4)) for p in PATH))
    t.append(f"L_MID   equ {round((mid - MID) * ZOOM + 160)}")
    t.append(f"L_STEP  equ {round(1.08 / WIDE * scale(HIGH[-1]))}")
    t.append(f"SHRINK  equ {SHRINK}")
    t.append(f"START   equ {START}\nEYELX   equ {EYEX[0] - MID + 160}\nEYERX   equ {EYEX[1] - MID + 160}\nEYELY   equ {EYEY - UP}")
    t.append(f"TUNELEN equ {tune.LENGTH1}\nsectat: defw " + ",".join(str(s) for s in tune.SECTIONS1))
    data = ART.read_bytes()
    t.append("a_text: defw " + ",".join(f"art+{o}" for o in offsets(data)[0]))
    p = offsets(data)[1]
    t.append(f"a_eyepal equ art+{p}\na_eyes  equ art+{p + 30}\na_stars equ art+{p + 30 + 512 * len(EYES)}")
    (out / "itables.inc").write_text("\n".join(t) + "\n")
    shipdata(out, data[p + 30 + 512 * len(EYES):])
    import fly
    fly.data(out, LINE0)


def digits(c, tol):
    """c as a sum of +- 2^-k, the cheapest for the Z80: [(k, sign)], k rising, the last one +"""
    best = None

    def grow(rest, at, got, cost):
        nonlocal best
        if best and cost >= best[0]:
            return
        if abs(rest) <= tol and got and got[-1][1] > 0:
            best = cost, got
            return
        if len(got) < 6:
            for k in range(at, 13):
                if abs(rest) > 2.1 * 2. ** -k + tol:
                    break
                for s in (1, -1):
                    grow(rest - s * 2. ** -k, k + 1, got + [(k, s)], 4 * k + 4 * len(got))
    grow(c, 0, [], 0)
    return best[1]


def times(c, tol):
    """code: HL = c x HL (0 < c < 2), by shifts and adds from the last digit up; DE is lost"""
    d = digits(c, tol)
    t = ["        ld d,h", "        ld e,l"] if len(d) > 1 else []
    for (k, s), (k2, _) in zip(d[-2::-1], d[:0:-1]):
        t += ["        sra h", "        rr l"] * (k2 - k) + (["        add hl,de"] if s > 0 else ["        or a", "        sbc hl,de"])
    return t + ["        sra h", "        rr l"] * d[0][0]


def sumof(terms, tol=.004):
    """code: HL = the sum of c x (variable); BC, DE are lost"""
    terms = sorted((x for x in terms if abs(x[0]) > tol), key=lambda x: x[0] > 0)
    t, sign = [], 0
    for n, (c, v) in enumerate(terms):
        t += [f"        ld hl,({v})"] + (times(abs(c), tol) if abs(abs(c) - 1) > tol else [])
        if n:
            if (c > 0) == (sign > 0):
                t += ["        add hl,bc"]
            else:
                t += ["        or a", "        sbc hl,bc"]
        sign = 1 if c > 0 else -1
        if n < len(terms) - 1:
            t += ["        ld b,h", "        ld c,l"]
    return t + (["        call neghl"] if sign < 0 else [])


LINE0 = 0, 144, 192                                             # what the window's first line is called then


def regimes():
    """for each stretch between two keys: how the corners get onto the screen (0 the long way,
    with the near plane and the window's edges; 1 quick, all ahead; 2 far off: the perspective
    is linear), + 4 or 8 if some are above the window (LINE0), and the scale, 256 << s to a unit"""
    out = []
    for i in range(len(ship.KEYS) - 2):
        ahead, far, zmax, big, top, low = True, True, 0, 0, 999, 0
        for t in range(ship.T0 + i * ship.STEP, ship.T0 + (i + 1) * ship.STEP, 2):
            p = ship.pose(t)
            m = ship.matrix(p)
            see = [[sum(m[r][j] * ship.corner(c)[j] for j in range(3)) + p[3 + r] for r in range(3)] for c in range(2 * ship.L)]
            mid = [m[r][2] * ship.YZ["j"][1] + p[3 + r] for r in range(3)]
            zmax = max(zmax, max(v[2] for v in see))
            big = max(big, max(abs(a) for v in see + [p[3:]] for a in v))
            ahead &= all(v[2] > .9 and max(abs(v[0]), abs(v[1])) < 1.75 * v[2] for v in see)
            for v in see:
                x, y = (ship.FOCAL * v[k] / v[2] for k in range(2))
                top, low = min(top, 80 + y - 1), max(low, 80 + y + 1)
                ahead &= abs(x) < 500 and v[2] > 0
                far &= abs(x) < 159 and abs(y) < 79 and v[2] > 8
                far = far and all(abs(ship.FOCAL / mid[2] * (v[k] - mid[k] * (v[2] - mid[2]) / mid[2] - mid[k] + mid[k]) - ship.FOCAL * v[k] / v[2]) < 1.1 for k in range(2))
        mode = 2 if far else 1 if ahead and zmax * 256 < 0x4400 and (top > 0 and low < 160 or any(top > -z and low < 255 - z for z in LINE0[1:])) else 0
        s = max(k for k in range(4) if (zmax * (256 << k) < 0x4400 if mode == 1 else big * (256 << k) < 32000))
        if mode == 1 and top <= 0:
            mode += 4 * next(n for n, z in enumerate(LINE0) if n and top > -z and low < 255 - z)
        elif mode == 0 and low < 255 - LINE0[2]:
            mode += 8
        out.append((mode, s))
    return out


def shipdata(out, stars):
    """the ship's page: its path, corners and faces, the tables and the sums its code wants"""
    w = lambda v: "\n".join("        defw " + ",".join(str(round(x) & 0xFFFF) for x in v[i:i + 12]) for i in range(0, len(v), 12))
    b = lambda v: "\n".join("        defb " + ",".join(str(x & 255) for x in v[i:i + 24]) for i in range(0, len(v), 24))
    t = ["; generated by poc/intro/gen.py"]
    mac = lambda name, *lines: t.extend(["        macro " + name, *lines, "        endm"])
    mac("KEYDATA", *(w([a / math.tau * 65536 for a in k[:3]] + [c * 256 for c in k[3:]]) for k in ship.KEYS))
    st = []
    for i in range(stars[0]):
        x, y, h = stars[1 + 3 * i:4 + 3 * i]
        x |= (h & 1) << 8
        st.append((y, x, (0x08 if h & 128 else 0x88) >> (x >> 1 & 1)))
    st = sorted(s for s in st if SKY <= s[0] < SKY + 160)
    adr = lambda y: (y >> 3) * 80 + (y & 7) * 0x800
    mac("STARINDEX", b([sum(s[0] - SKY < y for s in st) for y in range(161)]))
    mac("MASKS", b(ship.masks()))
    mac("MASKSR", b(ship.masks(ship.OVER)))
    lines = [0x4000 + adr(y + SKY) for y in range(160)] + [0x4000] * 96
    mac("LINETABS", *(b(v) for v in ([a & 255 for a in lines], [a >> 8 for a in lines])))
    sq = [((i - 256) ** 2 >> 2) for i in range(768)]
    mac("SQUARES_LO", b([v & 255 for v in sq]))
    mac("SQUARES_HI", b([v >> 8 & 255 for v in sq]))
    # the faces: n, the corners' places (of their lines) twice over, so both ways round need no test
    fs, at, f = ship.faces(), lambda c: f"(SC&255)+{c % ship.L * 12 + (6 if c >= ship.L else 0) + 1}", []
    for part, faces in fs.items():
        for n, (c, *_) in enumerate(faces):
            if ship.FIXED:
                f.append(f"        defb {ship.FIXED[part + str(n)]}")
            f.append(f"f_{part.lower()}{n}: defb {len(c)}," + ",".join(at(i) for i in c + c))
    t.append("        ifndef FLY")
    mac("SHIPFACES", *f)
    t.append("        endif")
    # which side of a plane the eye is on, over the largest of y's and x's part; its distance for the 4 scales
    dist = []
    for name, f in ship.PLANES.items():
        _, n, d, light = fs[f[:-1]][int(f[-1])]
        k = ship.PLANESCALE(n)
        mac("EYE_" + name, *sumof([(n[0] / k, "eye"), (n[1] / k, "eye+2"), (n[2] / k, "eye+4")], .0015))
        mac("LIT_" + name, *(() if ship.FIXED else sumof([(n[0], "light"), (n[1], "light+2"), (n[2], "light+4")], .006)))
        t.append(f"D_{name} equ dist+{2 * len(dist)}")
        dist.append(d / k)
    for name, d in (("1", 1), ("IN", ship.XS["3"]), ("OUT", ship.XS["4"])):
        t.append(f"D_{name} equ dist+{2 * len(dist)}")
        dist.append(d)
    t.append(f"NDIST   equ {len(dist)}")
    for j in range(3):                                  # 8.8 greys from the matrix's 1.14
        mac(f"LIGHT{j}", *sumof([(-ship.LIGHT[1] / 64, f"M_+{2 * j}"), (-ship.LIGHT[2] / 64, f"M_+{6 + 2 * j}")], .003), "        call neghl")
    # a row's products: the 4 distances, the 9 places; then the 26 corners
    mac("ROWX", *(x for n, v in enumerate(ship.XS.values()) for x in ["        ld hl,(r_x)", *times(v / 8, .0004), f"        ld (XV+{2 * n}),hl"]))
    ys = sorted({abs(y) for y, _ in ship.YZ.values()} - {0})
    t.append(f"NYS     equ {max(8, len(ys))}")
    r = []
    for n, y in enumerate(ys):
        r += ["        ld hl,(r_y)", *times(y / 8, .0004), f"        ld (YV+{2 * n}),hl"]
    for n, (y, z) in enumerate(ship.YZ.values()):
        if z:
            r += ["        ld hl,(r_z)", *times(z / 8, .0004), "        ld bc,(r_p)", "        add hl,bc"]
        else:
            r += ["        ld hl,(r_p)"]
        if y:
            r += [f"        ld de,(YV+{2 * ys.index(abs(y))})"] + (["        add hl,de"] if y > 0 else ["        or a", "        sbc hl,de"])
        r += [f"        ld (PV+{2 * n}),hl"]
    mac("ROWYZ", *r)
    mac("TIMESZJ", *times(ship.YZ["j"][1] / 8, .0004))
    r, yz = [], list(ship.YZ)
    for k, x in enumerate(ship.XS):
        r += [f"        ld bc,(XV+{2 * k})"]
        for n, (cx, p) in enumerate(ship.CORNERS):
            if cx == x:
                v = f"        ld hl,(PV+{2 * yz.index(p)})"
                r += [v, "        add hl,bc", f"        ld (SC+{12 * n}+at),hl", v, "        or a", "        sbc hl,bc", f"        ld (SC+{12 * n + 6}+at),hl"]
    mac("ROWOUT at", *r)
    t += [f"NXS     equ {len(ship.XS)}", f"NYZ     equ {len(ship.YZ)}"]
    t += ["        ifndef FLY", f"NBOX    equ {2 * ship.BOX}", f"NCORN   equ {2 * ship.L}", f"SHIPT0  equ {ship.T0}", f"NEARHI  equ {round(ship.NEAR * 2048) // 256}", "        endif"]
    mac("LINE0S", "        defb " + ",".join(map(str, LINE0)))
    f8 = ship.FOCAL * 8
    rec = lambda i: max(128, min(255, round(f8 * 1024 / (32 * i + 16))))     # by z / 32, without its bit 9
    mac("RECIP8", b([rec(i) for i in range(0x200, 0x220)]), "DIV8T:", b([0, 255] + [round(256 / i) for i in range(2, 17)]), "regtab:", b([m * 4 + s for m, s in regimes()]),
        "disttab:", *(w([d * (64 << s) for d in dist]) for s in range(4)), "        ds RECTAB8+0x110-$", b([rec(i) for i in range(0x110, 0x200)]))
    mac("TIMESK15", *times(32768 / f8 / 16, .0005))
    mac("SHIPDIV", "DIVTAB:", w([65535, 65535] + [65536 / i for i in range(2, 256)]))
    mac("SHIPREC", "RECTAB:", w([f8 * 2 ** 18 / (0x4000 + 32 * i + 16) for i in range(512)]))
    mac("SINES", w([16383 * math.sin(math.pi / 2 * i / 1024) for i in range(1025)]))
    t.append("        ifndef FLY")
    mac("SHIPPENS", w([i * 0x111 for i in ship.INKS]))
    t.append("        endif")
    mac("SHIPTABLES", "PATTAB:", b([x for g in ship.GREYS for x in g]), "STARTAB:", *(f"        defw {adr(y) + x // 4}\n        defb {m}" for y, x, m in st))
    for n, s in enumerate(ship.STEPS):
        t.append(f"STEP{n}   equ {s}")
    t += [f"GREY    equ {ship.LIGHT[0]}", f"WINGREY equ {ship.LIGHT[0] + ship.PARTS['wing'][0][1]}"]
    (out / "shipdata.inc").write_text("\n".join(t) + "\n")


def offsets(data):
    at, p = [], 0
    for _ in TEXTS:
        at.append(p)
        p += 4 + data[p + 2] * data[p + 3]
    return at, p


if __name__ == "__main__":
    if sys.argv[1] == "--art":
        art()
    else:
        o = pathlib.Path(sys.argv[1])
        o.mkdir(parents=True, exist_ok=True)
        main(o)
