"""lgen.py: disk 2's KEFRENS logo on the Plus (lpart.inc): mode 0, the original's picture (logo.py) with 16 pens of which one
changes before each line, and 16 hardware sprites over the snake's head at the original's pixels (ASiC's choice,
2026-12-20).  Every colour is one of the original's 31 (a pen holds an index; each frame's colours come from its palette).

    python3 poc/logo/lgen.py --art   ->  lart.txt (the pens of each line, the sprites' colours: numpy, once)
    python3 poc/logo/lgen.py OUT     ->  OUT/lg17.inc (lpart.inc's tables), OUT/l0pNN.bin (the copies' sources in block 0's
                                         pages' free room), OUT/lcp29.bin (the copy plan, block 1's page 29), OUT/lgen.inc

The screen: 30 rows of 8 lines, 88 bytes a row (R1 44): bytes 6 to 85 the picture's 320 pixels (the original's 16 pixels
right of the floor's left edge), the rest black.  Rows 0 to 21 in bank 0's slots 0 to 21 (the floor's 88-byte rows: fgen.py's
slotrows), 22 to 29 in bank 3's slots 0 to 7: two CRTC frames (176 and 64 lines) from line 8, then the border's frame (72 lines,
its VSYNC at 272).  The sprites in the first frame, whose first line is the first shown after the VSYNC (so their Y is the
same whichever way a machine counts it: from that line or from their CRTC frame's).

The RAM is filled while the floor runs (fpart.inc): each of the floor's steps copies 2 bytes (the 14 us it had spare), from
the upper ROM to the RAM, by a plan of (tick, page, from, to) read once a frame: the RAM the floor does not use (lines 2 to 7
of the logo's rows, the sprites' pixels) in ticks EARLY on, and lines 0 and 1, which are in the floor's rows, once the floor
has shown those rows for the last time (fgen.py's lastuse)."""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "floor"))
import logo as L  # noqa: E402
sys.path.insert(0, str(HERE.parent / "cart"))
import pmap  # noqa: E402

H, W = 239, 320
TOP = 8                                 # the CPC's line of the picture's first
LSTART = 11456                          # its frame 0's tick (logo.py: from the recording)
ROWS0, ROWS3 = 22, 8                    # the rows in bank 0 (the first CRTC frame) and bank 3
X0, Y0 = 84, 112                        # the sprites: 4 x 4 of 16 x 16 pixels from here (the head)
BYTE0 = 6                               # the picture's first byte in a row
WPAL = (.55, .8, .4)


def picture():
    """the original's colour indices, H lines of W"""
    d = (HERE / "orig.bin").read_bytes()
    return [[sum(((d[y * 200 + p * 40 + x // 8] >> (7 - x % 8)) & 1) << p for p in range(5)) for x in range(W)] for y in range(H)]


def rgb(c):
    return tuple(((c >> s) & 15) * 17 for s in (8, 4, 0))


TPAL = [0] + L.TARGET


def dist(a, b):
    ca, cb = rgb(TPAL[a]), rgb(TPAL[b])
    return sum(w * (u - v) ** 2 for w, u, v in zip(WPAL, ca, cb))


D = [[dist(a, b) for b in range(32)] for a in range(32)]


def art():
    """the pens of each line (16 indices, pen 0 the black's) with one changed a line, and the sprites' 15 colours"""
    import numpy as np
    idx = np.array(picture())
    Dn = np.array(D, float)
    pairs = idx.reshape(H, W // 2, 2)
    cost = Dn[:, pairs[..., 0]] + Dn[:, pairs[..., 1]]             # 32 x H x 160
    cnt = np.bincount(idx[:8].ravel(), minlength=32)
    cnt[0] = -1
    pens = [0] + [int(c) for c in np.argsort(-cnt)[:15]]
    lines = [list(pens)]
    for y in range(1, H):
        c = cost[:, y:min(H, y + 6)].reshape(32, -1)
        base = c[pens].min(0).sum()
        best = (0, None, None)
        for i in range(1, 16):
            rest = pens[:i] + pens[i + 1:]
            m = c[rest].min(0)
            for n in range(1, 32):
                if n not in pens:
                    g = base - np.minimum(m, c[n]).sum()
                    if g > best[0]:
                        best = (g, i, n)
        if best[1] is not None:
            pens[best[1]] = best[2]
        lines.append(list(pens))
    m0 = mode0(lines, idx.tolist())
    blk = idx[Y0:Y0 + 64, X0:X0 + 64]
    under = np.array([r[X0:X0 + 64] for r in m0[Y0:Y0 + 64]])
    spr = []
    for _ in range(15):
        best = None
        for n in range(32):
            if n in spr:
                continue
            s = spr + [n]
            shown = np.where(np.isin(blk, s), blk, under)
            e = Dn[shown, blk].sum()
            if best is None or e < best[0]:
                best = (e, n)
        spr.append(best[1])
    t = ["# made by lgen.py --art: the 16 pens of each line (pen 0 the black's), then the sprites' 15 colours"]
    t += [" ".join(map(str, p)) for p in lines]
    t += [" ".join(map(str, spr))]
    (HERE / "lart.txt").write_text("\n".join(t) + "\n")
    print("lart.txt: pens changed", sum(a != b for p, q in zip(lines, lines[1:]) for a, b in zip(p, q)), "sprite colours", spr)


def load():
    t = [ln for ln in (HERE / "lart.txt").read_text().split("\n") if ln and not ln.startswith("#")]
    lines = [[int(v) for v in ln.split()] for ln in t[:H]]
    spr = [int(v) for v in t[H].split()]
    return lines, spr


def mode0(lines, idx):
    """each line's 160 pixels as indices, shown twice: the pen nearest both of the original's two"""
    out = []
    for y in range(H):
        ps = lines[y]
        row = []
        for x in range(0, W, 2):
            a, b = idx[y][x], idx[y][x + 1]
            c = min(ps, key=lambda p: (D[p][a] + D[p][b], p))
            row += [c, c]
        out.append(row)
    return out


def sprites(spr, idx):
    """the 16 sprites' pixels (pens 1 to 15, 0 clear) by sprite 4 cy + cx, 16 lines of 16"""
    out = []
    for cy in range(4):
        for cx in range(4):
            px = bytearray(256)
            for y in range(16):
                for x in range(16):
                    c = idx[Y0 + 16 * cy + y][X0 + 16 * cx + x]
                    px[16 * y + x] = spr.index(c) + 1 if c in spr else 0
            out.append(bytes(px))
    return out


def screen(lines, spr, idx):
    """what the Plus shows (indices, sprites on top), H x W: the model's picture"""
    m0 = mode0(lines, idx)
    for y in range(64):
        for x in range(64):
            c = idx[Y0 + y][X0 + x]
            if c in spr:
                m0[Y0 + y][X0 + x] = c
    return m0


def m0byte(a, b):
    return ((a & 1) << 7 | (a & 2) << 2 | (a & 4) << 3 | (a & 8) >> 2 | (b & 1) << 6 | (b & 2) << 1 | (b & 4) << 2 | (b & 8) >> 3)


def rowbytes(lines, idx):
    """[row][ra] -> 88 bytes"""
    m0 = mode0(lines, idx)
    out = []
    for r in range(30):
        rr = []
        for ra in range(8):
            y = 8 * r + ra
            b = bytearray(88)
            if y < H:
                ps = lines[y]
                for i in range(80):
                    b[BYTE0 + i] = m0byte(ps.index(m0[y][4 * i]), ps.index(m0[y][4 * i + 2]))
            rr.append(bytes(b))
        out.append(rr)
    return out


LSWR, LVR = 0x8400, 0x8600              # the lines' pens and the drums' volumes' routine (lpart.inc): the bars' old rows' RAM
LPAGE = 17


def swaps(lines):
    """before each line from the second: (index x 2, pen x 2) of the pen that changes ((0, 0): pen 0 black again)"""
    out = bytearray()
    for y in range(1, H):
        a, b = lines[y - 1], lines[y]
        d = [(i, b[i]) for i in range(16) if a[i] != b[i]]
        assert len(d) <= 1
        i, v = d[0] if d else (0, 0)
        out += bytes((2 * v, 2 * i))
    return bytes(out)


def lvr():
    """LVR: two volumes from the upper ROM's page (its byte at LVR + 2: the border's), then LPAGE again; back by IY (30 us + 2).
    LVR + 20 (LV1): one, a call (its page at LV1 + 2)"""
    return bytes([0xD9, 0x01, 0x80, 0xDF, 0xED, 0x49, 0xED, 0xA0, 0x13, 0xED, 0xA0, 0x13,
                  0x01, 0x80 + pmap.pg(2, 0, LPAGE), 0xDF, 0xED, 0x49, 0xD9, 0xFD, 0xE9,
                  0xD9, 0x01, 0x80, 0xDF, 0xED, 0x49, 0xED, 0xA0, 0x13,
                  0x01, 0x80 + pmap.pg(2, 0, LPAGE), 0xDF, 0xED, 0x49, 0xD9, 0xC9])


def ram(lines, spr, idx):
    """the RAM the logo needs, {address: byte}: its rows, the 2 bytes before each slice's first (black: the shift's word),
    the sprites' pixels at 0x4000 (the ASIC's), the lines' pens, the volumes' routine"""
    m = {}
    for a, b in ((LSWR, swaps(lines)), (LVR, lvr())):
        for i, v in enumerate(b):
            m[a + i] = v
    rb = rowbytes(lines, idx)
    for r in range(30):
        base, s = (0x0000, r) if r < ROWS0 else (0xC000, r - ROWS0)
        for ra in range(8):
            a = base + ra * 0x800 + 88 * s + 2
            for i, v in enumerate(rb[r][ra]):
                m[a + i] = v
    for base in (0x0000, 0xC000):
        for ra in range(8):
            m[base + ra * 0x800] = 0
            m[base + ra * 0x800 + 1] = 0
    for n, px in enumerate(sprites(spr, idx)):
        for i, v in enumerate(px):
            m[0x4000 + 256 * n + i] = v
    return m


# ---- the copies while the floor runs
CHUNK = 276                             # bytes a frame once the floor shows all its pairs (138 steps of 2)
EARLY = 10900                           # the first tick of the early copies
TOP0 = {}                               # (their free room's end, if not 0x4000: rooms.py's top)
FREE0 = {}                              # block 0's pages: their free room's start (main: poc/disk2/rooms.py, but page 17)
SINK = 0xD300                           # a frame with nothing to copy writes here (bank 3, after the logo's line 2s)
CPPG, CPOFF = 19, 0x2000                # the plan: block 1's page 19's free room (after SINEDOTS's sttrap19, before its records)


def floor_bytes(tick):
    """the bytes the floor's steps copy in the frame of this tick (2 a step with a pair shown)"""
    import fgen as G
    F = G.F
    n = tick - F.K0 - F.KS
    if not 0 <= n <= F.TEND - F.K0 - F.KS:
        return 0
    fcnt = min(G.NSHOW, (4 + 3 * n) // 2) if n < G.NPN else G.NSHOW
    return 2 * (fcnt - 1)


def regions():
    """(to, length, earliest tick) in the order copied"""
    out = [(0x1000, 0x4000, EARLY)]                                         # bank 0's lines 2 to 7, the sprites
    out += [(0xC000 + ra * 0x800, 2 + 88 * ROWS3, EARLY) for ra in range(2, 8)]
    out += [(LSWR, LVR + len(lvr()) - LSWR, EARLY)]
    return out


def late():
    """lines 0 and 1: (to, length) in the order copied, each slot's floor row's last tick"""
    import fgen as G
    last = G.lastuse()
    rows = G.slotrows()
    out = []
    for base, n, s0 in ((0x0000, ROWS0, 0), (0xC000, ROWS3, G.SLOTS[0] + G.SLOTS[1])):
        for ra in (0, 1):
            out.append((base + ra * 0x800 + 2, 88 * n, [last[rows[s0 + s]] for s in range(n)]))
    return out


def plan(m):
    """lay the regions' bytes in block 0's pages' free room, pieces of CHUNK or more; then (tick, page byte, from, to): a piece
    from its tick, a frame a CHUNK on, its last frame's chunk ending at its end; SINK between"""
    pages = {pg: bytearray() for pg in FREE0}
    pieces = []                                                             # (page, from, to, length)
    jobs = [(a, n, t, None) for a, n, t in regions()] + [(a, n, None, lu) for a, n, lu in late()]

    def put(a, n):
        while n:
            room = [(pg, FREE0[pg] + len(pages[pg]), TOP0.get(pg, 0x4000) - FREE0[pg] - len(pages[pg])) for pg in sorted(FREE0)]
            whole = [r for r in room if r[2] >= n]          # (a piece whole in the first page it fits: the pages filled in turn)
            pg, at, left = whole[0] if whole else max(room, key=lambda t: t[2])
            k = min(n, left)
            assert k >= CHUNK and (n - k == 0 or n - k >= CHUNK), ("no room", a, n, left)
            pieces.append((pg, 0xC000 + at, a, k))
            pages[pg] += bytes(m.get(a + i, 0) for i in range(k))
            a += k
            n -= k
    sched = []                                                              # (tick, page, from, to)
    t = EARLY
    for a, n, t0, lu in jobs:
        first = len(pieces)
        put(a, n)
        mine = pieces[first:]
        if lu is not None:
            continue
        for pg, src, dst, k in mine:
            t = max(t, t0)
            t = emit(sched, t, pg, src, dst, k)
    t_early_end = t
    # lines 0 and 1: as late as the floor allows, ending at its last frame
    lt = [p for p in pieces if p[2] < 0x1000 or 0xC000 <= p[2] < 0xD000]
    need = sum(-(-k // CHUNK) for *_, k in lt)
    import fgen as G
    t = G.F.TEND - need + 1
    tl = t
    for pg, src, dst, k in lt:
        t = emit(sched, t, pg, src, dst, k, check=lambda tick, d, n: release(tick, d, n))
    assert t == G.F.TEND + 1
    assert t_early_end <= tl
    return pieces, pages, sched, (t_early_end, tl)


def release(tick, d, n):
    """the floor no longer shows any row under [d, d + n) after tick - 1"""
    import fgen as G
    last = G.lastuse()
    rows = G.slotrows()
    base = d & 0xC000
    s0 = 0 if base == 0 else G.SLOTS[0] + G.SLOTS[1]
    for a in range(d, d + n):
        off = (a & 0x7FF) - 2
        s = off // 88
        assert last[rows[s0 + s]] < tick, ("the floor still shows it", tick, hex(a), last[rows[s0 + s]])


def emit(sched, t, pg, src, dst, k, check=None):
    n = -(-k // CHUNK)
    for i in range(n):
        assert floor_bytes(t) == CHUNK, (t, floor_bytes(t))
        o = min(i * CHUNK, k - CHUNK)
        if i == 0 or o != i * CHUNK:
            sched.append((t, pg, src + o, dst + o))
        if check:
            check(t, dst + o, CHUNK)
        t += 1
    sched.append((t, 0x80 | pg, src, SINK))                                # (the next piece's own entry, if any, replaces it)
    return t


def table(sched):
    """the plan as fpart.inc's fhalt0 reads it: tick (2), the page's byte (0x80 + page, bit 6 a sink: DE' LSINK each frame), from
    (HL'), to (DE'); the first's tick 1 (the floor's first frame), the last's 0xFFFF"""
    byt = {}
    for t, pg, src, dst in sched:                                           # (in their order: a later entry of a tick wins)
        byt[t] = 0x80 | pmap.pg(2, 0, pg & 0x1F) | (0x40 if pg & 0x80 else 0), src, dst   # (block 0's: the cart's page)
    out = bytearray()
    out += (1).to_bytes(2, "little") + bytes([0xC0 | pmap.pg(2, 0, LPAGE)]) + (0xC000).to_bytes(2, "little") + SINK.to_bytes(2, "little")
    for t in sorted(byt):
        pg, src, dst = byt[t]
        out += t.to_bytes(2, "little") + bytes([pg]) + src.to_bytes(2, "little") + dst.to_bytes(2, "little")
    out += (0xFFFF).to_bytes(2, "little")
    return bytes(out)


def asicw(c):
    return ((c >> 8 & 15) << 4 | (c & 15)) | (c >> 4 & 15) << 8


def frames():
    """each frame's (palette, shift): logo.frames(), the shift by whole mode 0 pixels (2 of the original's, every second step).
    The GX4000 showed garbage from the slide's first step with the half pixels (soft scroll 2, 6, 10, 14 in mode 0; ASiC,
    2026-12-24, on the OSSC, whose mode 2 is sharp); both emulators show those clean, and no other scene scrolls mode 0 by them."""
    return [(p, sh & ~1) for p, sh in L.frames()]


def main():
    if sys.argv[1] == "--art":
        art()
        return
    out = pathlib.Path(sys.argv[1])
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "disk2"))
    import rooms as d2rooms
    FREE0.update(d2rooms.free0(out))
    TOP0.update(d2rooms.top(out))                       # (single cart: the welcome strip at the top of one)
    globals()["LPAGE"] = d2rooms.lpage(out)
    lines, spr = load()
    idx = picture()
    m = ram(lines, spr, idx)
    pieces, pages, sched, (te, tl) = plan(m)
    for pg, b in pages.items():
        (out / f"l0p{pg}.bin").write_bytes(bytes(b))
    cp = table(sched)
    (out / "lcp29.bin").write_bytes(cp)
    # the palettes: each distinct frame's, 64 bytes (index i at 2 i), and black
    fr = frames()
    pals, pi = [], []
    for p, sh in fr:
        b = bytes(2) + b"".join(asicw(c).to_bytes(2, "little") for c in p)
        if b not in pals:
            pals.append(b)
        pi.append(pals.index(b))
    black = bytes(64)
    if black not in pals:
        pals.append(black)
    nblack = pals.index(black)
    inc = ["; made by poc/logo/lgen.py: the logo's tables (lpart.inc)", "        align 64", "lpals:                                  ; each frame's: index i's colour at 2 i"]
    for b in pals:
        inc.append("        defb " + ",".join(str(v) for v in b))
    inc.append(f"LPBLACK equ lpals+{64 * nblack}")
    inc.append("lfrm:                                   ; each frame's palette, shift")
    for (p, sh), i in zip(fr, pi):
        inc.append(f"        defw lpals+{64 * i}")
        inc.append(f"        defb {sh}")
    mac = ["        macro LSETP                     ; the first line's pens 1 to 15, the sprites' 15, from LPAL (300 us)"]
    for i, v in enumerate(lines[0][1:], 1):
        mac.append(f"        ld hl,(LPAL+{2 * v})")
        mac.append(f"        ld (ASIC_PAL+{2 * i}),hl")
    for j, v in enumerate(spr):
        mac.append(f"        ld hl,(LPAL+{2 * v})")
        mac.append(f"        ld (ASIC_SPRPAL+{2 * j}),hl")
    mac.append("        endm")
    (out / "lg17.inc").write_text("\n".join(inc) + "\n")
    (out / "lgen.inc").write_text(f"""; made by poc/logo/lgen.py
LSTART  equ {LSTART}
LNFR    equ {len(fr)}
LX0     equ {X0}
LY0     equ {Y0}
LCPPG   equ PG1_{CPPG}
LCPOFF  equ {CPOFF}
LCPLEN  equ {len(cp)}
LSINK   equ {SINK}
LSWR    equ {LSWR}
LVR     equ {LVR}
LV1     equ {LVR + 20}
LPAGE   equ PG0_{LPAGE}
""" + "\n".join(mac) + "\n")
    print(f"lgen: {len(pieces)} pieces, {sum(p[3] for p in pieces)} bytes; early copies to tick {te}, lines 0 and 1 from {tl}; "
          f"{len(pals)} palettes; plan {len(cp)} bytes; pages " + " ".join(f"{pg}:{len(b)}" for pg, b in pages.items()))


if __name__ == "__main__":
    main()
