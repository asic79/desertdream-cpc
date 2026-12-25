"""cgen.py: the golden creature's data and its rotozoom's frame code for welcome.xpr (README.md), from the model (creature.py).

The CPC's version: the original's 32 colours as 16 (one palette for the picture and the rotozoom, chosen for the least error
over both); the picture at half its width (mode 0: a pixel is two of the original's), the rotozoom's cells one byte each; a
picture each CPER frames (the original's due then); its rows always 4 and 3 lines in turn (the original's even pictures: the
odd ones' 3 and 4 would take half as many CRTC writes again, more than the frame has room for).

The rotozoom's arithmetic on the Z80 (cpc(), what the cart must show): u and v as 16-bit U' = 2u, V' = 2v, so that the high
bytes are the texel's column (and 0x80, the mask) and row.  Across a row the original's 32-bit add carries from v into u when v's
step is negative and v does not wrap: the Z80 adds that carry always (a bias of 1 in u's step); each row's start is exact (the
carries of the row before counted in closed form: Steps.t), so the bias errs only in the cells after a wrap within a row.  Over all
1026 pictures 161 cells of 2 million differ from the original (0.008 %).  The rows are made from the bottom one up, each from its
right end: the screen's pushes run down through the buffer without a break.

The frame (frame(): ckern.inc, cpswap.inc): from line 304 (the raster interrupt's sync, cpart.inc) a CRTC frame a line (R4 = 0,
R9 = 0) to line 263, each showing the 2 KB row its R12 and R13 name (written in the line before: the events), then the border's
frame of 5 rows (264 to 303, its VSYNC at 272).  The code is one frame's, the same in each: the tune's 311 volumes for its DMA
(the copy), then 21 of the picture's 63 rows (the row break rb, then 31 texels), the CRTC's writes and the palette's change at the
reflection put in where their lines need them (padded when a row break would pass a write's line).

python3 cgen.py OUT -> OUT/c7.bin (block 2's page 7: the texture's columns 0 to 63, the lower ROM at 0x8000), the other pages'
images with the creature's data in their free room (ctb2stB2.bin, ctb2stA1.bin, cz11.bin, cballs12.bin to cballs15.bin),
cgen.inc (the constants, the pieces), ckern.inc (the frame's code, for RAM at 0x4800), cpswap.inc (the palette's change, ROM).
"""
import collections
import os
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import creature as C  # noqa: E402

PER = int(os.environ.get("CPER", "3"))              # a picture each PER frames
NSHOW = (2 * C.NPIC + PER - 1) // PER               # pictures shown: the m-th from tick ROTO + PER m
ROWS_F = 63 // PER                                  # rows a frame
assert ROWS_F * PER == 63
BUFOFF = 24                                         # row b at buffer + 24 + 32 b (shown from MA 16 b: 24 bytes under sprites)
BLACKMA = 1008                                      # a line of black: the buffer's last 8 bytes and first 24
CREF = 221                                          # the reflection's first line (line 0 = 305, the original's 34)
NLINE = 270                                         # lines 0 to 269 shown (to 262), 270 black (263)
PICX, PICW, PICR1 = 18, 44, 31                      # the picture: bytes 18 to 61 of 62 (R1 31), lines 7 to 246
PICL0 = 7


def rgb(c):
    return ((c >> 8 & 15) * 17, (c >> 4 & 15) * 17, (c & 15) * 17)


def d2(a, b):
    return sum((x - y) ** 2 for x, y in zip(rgb(a), rgb(b)))


def palette16():
    """16 of the 32 colours: merged greedily, the one whose loss costs least (count x distance) first; black kept"""
    pics = (C.planar(0x388FA, 128, 240, 80), C.picture())
    cnt = collections.Counter(C.COLOURS[p] for im in pics for row in im for p in row)
    keep = set(cnt)

    def cost(k):
        return sum(n * min(d2(c, q) for q in k) for c, n in cnt.items())
    while len(keep) > 16:
        keep.remove(min((q for q in keep if q != 0), key=lambda q: cost(keep - {q})))
    return sorted(keep, key=lambda c: (sum(rgb(c)), c))


PAL = palette16()                                   # pen -> 12-bit colour (pen 0 black)
assert PAL[0] == 0 and len(PAL) == 16
PEN = {c: min(range(16), key=lambda k: d2(c, PAL[k])) for c in set(C.COLOURS)}
DARK = [(c >> 1) & 0x777 for c in PAL]              # the reflection's


def m0(a, b):
    """two mode 0 pens -> the byte"""
    v = 0
    for i, p in ((0, a), (1, b)):
        v |= ((p & 1) << (7 - i)) | ((p >> 2 & 1) << (5 - i)) | ((p >> 1 & 1) << (3 - i)) | ((p >> 3 & 1) << (1 - i))
    return v


def asic(c):
    return bytes((((c >> 8) & 15) << 4 | (c & 15), (c >> 4) & 15))


def asicw(c):
    lo, hi = asic(c)
    return hi << 8 | lo


def texpens():
    """256 rows of 128 pens"""
    return [[PEN[c] for c in row] for row in C.texture()]


def picpens():
    """the picture: 240 lines of 88 pens (each the left one of the original's two)"""
    return [[PEN[C.COLOURS[row[2 * x]]] for x in range(88)] for row in C.picture()]


def setup(z, ang, p):
    """the original's per-picture values (0x38462): S, C, d4's halves, the start (u, v)"""
    sn, cs = C.SINE[(ang & 0x7FE) // 2], C.SINE[((ang + 0x200) & 0x7FE) // 2]
    d0 = C.swap((C.s32(cs * C.s16(z)) >> 5) & 0xFFFFFFFF)
    d2_ = ((C.s32(sn * C.s16(z)) >> 5) & 0xFFFF0000) | (d0 & 0xFFFF)
    a = (d2_ & 0xFFFF) * 31
    d4 = C.swap((C.swap(d2_) & 0xFFFF) * 31) & 0xFFFF0000
    d4 = (-((d4 + a) & 0xFFFFFFFF)) & 0xFFFFFFFF
    d4 = (d4 & 0xFFFF0000) | C.w16(d4 + (C.swap(d2_) & 0xFFFF))
    d4 = C.swap(d4)
    d4 = (d4 & 0xFFFF0000) | C.w16(d4 - (d2_ & 0xFFFF))
    d4 = C.swap(d4)
    pos = (C.s32(d2_) >> 1) & 0xFFFFFFFF
    lo = C.w16(pos + C.SINE[(p[0] & 0x7FE) // 2] + 0x4320)
    hi = C.w16((pos >> 16) + C.SINE[(p[1] & 0x7FE) // 2] + 0xA300)
    return d2_ >> 16, d2_ & 0xFFFF, d4 >> 16, d4 & 0xFFFF, hi, lo


PARAMS = C.params()


class Steps:
    """a picture's values as the Z80 has them"""
    def __init__(self, n):
        S, Cc, D4u, D4v, u, v = setup(*PARAMS[n])
        self.S, self.C, self.D4u, self.D4v = S, Cc, D4u, D4v
        neg = Cc >= 0x8000
        self.dU = 2 * (S + neg) & 0xFFFF                # the step across a row (the carry as a bias)
        self.dV = 2 * Cc & 0xFFFF
        self.K31 = 31 * self.dV if neg else 0           # a row's carries: K31 >> 16, + 1 if V' + (K31 & 0xFFFF) carries
        self.K30 = 30 * self.dV & 0xFFFF
        self.U30 = 30 * self.dU & 0xFFFF
        self.M = -2 * (31 * S + D4u) & 0xFFFF           # U' a row up: + M - 2t
        self.Q2 = 2 * (31 * Cc + D4v) & 0xFFFF          # V' a row down
        U, V = 2 * (u & 0x3FFF) & 0xFFFF, 2 * (v & 0x7FFF) & 0xFFFF
        self.starts = [(U, V)]
        for _ in range(62):
            U, V = self.down(U, V)
            self.starts.append((U, V))

    def t(self, V):
        """the carries from v into u over a row from V' (its 31 steps and the step to the next row)"""
        n = (self.K31 >> 16) + ((V + (self.K31 & 0xFFFF)) >> 16)
        L = (((V + self.K30) & 0xFFFF) >> 1) + self.C & 0xFFFF
        return n + ((L + self.D4v) >> 16)

    def down(self, U, V):
        return (U - self.M + 2 * self.t(V)) & 0xFFFF, (V + self.Q2) & 0xFFFF

    def up(self, U, V):
        """the row above (rb: the Z80's)"""
        V = (V - self.Q2) & 0xFFFF
        return (U + self.M - 2 * self.t(V)) & 0xFFFF, V

    def record(self):
        """rb's and the frame's values for this picture (24 bytes, in cparm's order): the values before row 62 (rb's first step
        makes them row 62's), -Q2, K31's halves, K30, C, D4v, M, 30 dU, -dU, -dV"""
        U, V = self.starts[62]
        cv = (V + self.Q2) & 0xFFFF
        cu = (U - self.M + 2 * self.t(V)) & 0xFFFF
        assert self.up(cu, cv) == (U, V)
        return struct.pack("<12H", cv, cu, -self.Q2 & 0xFFFF, self.K31 & 0xFFFF, self.K31 >> 16, self.K30, self.C,
                           self.D4v, self.M, self.U30, -self.dU & 0xFFFF, -self.dV & 0xFFFF)


def cpc(n, tex=None):
    """picture n as the cart makes it: 63 rows of 31 pens (bottom row first up, each from its right end)"""
    tex = tex or texpens()
    st = Steps(n)
    rows = [None] * 63
    U, V = st.starts[62]
    for r in range(62, -1, -1):
        if r < 62:
            U, V = st.up(U, V)
            assert (U, V) == st.starts[r]
        u, v = (U + st.U30) & 0xFFFF, (V + st.K30) & 0xFFFF
        row = []
        for _ in range(31):
            row.append(tex[v >> 8][(u >> 8) & 0x7F])
            u, v = (u - st.dU) & 0xFFFF, (v - st.dV) & 0xFFFF
        rows[r] = row[::-1]
    return rows


def shown(m):
    """the picture shown m-th (from tick ROTO + PER m): the original's due then"""
    return min(C.NPIC - 1, PER * m // 2)


def bufimage(rows):
    """a buffer's 2 KB: row b's 31 cells and a black byte at 24 + 32 b"""
    img = bytearray(0x800)
    for b, row in enumerate(rows):
        img[BUFOFF + 32 * b:BUFOFF + 32 * b + 31] = bytes(m0(p, p) for p in row)
    return img


def lineval():
    """line y (0 = line 305, to NLINE) -> the MA (in words, in a buffer's bank) of the row it shows: the original's even
    pictures' rows, the reflection's from line CREF, then black"""
    rl = [L - 34 for L in C.rowlines(0)]
    assert rl[63] == CREF and rl[77] == NLINE
    out = []
    for y in range(NLINE + 1):
        if y >= rl[77]:
            out.append(BLACKMA)
        else:
            r = max(i for i in range(77) if rl[i] <= y)
            out.append(16 * (r if r <= 62 else 125 - r))
    return out


# ---- Z80 code with its time (us: the CPC's CPU takes each instruction in a whole number of them)
US = {"ld a,h": 1, "exx": 1, "ld b,a": 1, "set 7,b": 2, "ld c,h": 1, "ld a,(bc)": 2, "add hl,de": 3, "ld c,a": 1,
      "push bc": 4, "out (c),c": 4, "ldi": 5, "inc de": 2, "nop": 1, "push af": 4, "push hl": 4, "push de": 4,
      "pop af": 3, "pop hl": 3, "pop de": 3, "pop bc": 3, "ret": 3, "add hl,bc": 3, "ld b,h": 1, "ld c,l": 1,
      "srl h": 2, "rr l": 2, "add a,a": 1, "or a": 1, "sbc hl,bc": 4, "push ix": 5, "push iy": 5, "ex af,af'": 1}


def us(ins):
    if ins in US:
        return US[ins]
    op = ins.split()[0]
    a = ins[len(op):].strip()
    if op == "ld":
        d, s = [x.strip() for x in a.split(",", 1)]
        ind = s.startswith("(")
        if d in ("bc", "de", "hl", "sp") and not ind:
            return 3
        if d in ("ix", "iy") and not ind:
            return 4
        if len(d) == 1 and d in "abcdehl" and not ind:
            return 2
        if d.startswith("(") and s == "hl":
            return 5
        if d.startswith("(") and s in ("sp", "de", "bc"):
            return 6
        if d == "hl" and ind:
            return 5
        if d in ("de", "bc", "sp") and ind:
            return 6
    if op == "adc" and a.startswith("a,"):
        return 2
    if op == "call":
        return 5
    if op == "jp":
        return 3
    raise ValueError(ins)


class Code:
    def __init__(self):
        self.lines, self.t = [], 0

    def __call__(self, *ins):
        for i in ins:
            self.lines.append("\t" + i)
            self.t += us(i)

    def label(self, name):
        self.lines.append(f"{name}:")

    def wait(self, n):
        """n us (B destroyed)"""
        assert n >= 0
        while n > 0:
            if n >= 5:
                k = min((n - 1) // 4, 255)
                self.lines.append(f"\tld b,{k}\n\tdjnz $")
                self.t += 4 * k + 1
                n -= 4 * k + 1
            else:
                self("nop")
                n -= 1


def ev_crtc(code, writes):
    """(register or None: R13 selected already, value or a label for a patched one) pairs; returns the first and last writes'
    landing (the out's I/O cycle, 3 us into it)"""
    lands = []
    for reg, val in writes:
        if reg is not None:
            code(f"ld bc,0xBC00+{reg}", "out (c),c")
        if isinstance(val, str):
            code.label(val)
            code("ld bc,0xBD00")
        else:
            code(f"ld bc,0xBD00+{val}")
        code("out (c),c")
        lands.append(code.t - 1)
    return lands[0], lands[-1]


# an event's start to its first and last writes' landing
LAND = {"r13": (6, 6), "r12": (13, 27), "r6off": (13, 13), "r9r4": (13, 27), "prest": (0, 0)}
CPREST_T = 5 + 7 + 3 + 3 + 30 * 5 + 7 + 3           # cprest (cpart.inc): the call, the ASIC in, 15 pens, the ASIC out, ret


def cpswap():
    """cpswap.inc (ROM, called with the upper ROM's page on; the ASIC's page in at 0x4000 while it runs): the darkened pens 15
    to 6 in one line's hidden time, 5 to 1 in the next's (WAIT2 between, set by frame()); its time from the call's start to the
    first batch's first push, to WAIT2"""
    c = Code()
    c.label("cpswap")
    c.t = 5                                         # (the call)
    c("ld bc,0x7F00+RMR2_P0_ASIC", "out (c),c")
    c("ld (cpsp),sp")
    p = [asicw(DARK[k]) for k in range(16)]
    c("ld sp,cpsaf", "pop af", "ex af,af'", "pop af", "ex af,af'")           # af: pen 10, af': pen 6
    c(f"ld hl,{p[15]}", f"ld de,{p[14]}", f"ld bc,{p[13]}", f"ld ix,{p[12]}", f"ld iy,{p[11]}")
    c("exx", f"ld hl,{p[9]}", f"ld de,{p[8]}", f"ld bc,{p[7]}", "exx")
    c("ld sp,ASIC_PAL+32")
    t1 = c.t
    c("push hl", "push de", "push bc", "push ix", "push iy", "push af")
    c("exx", "push hl", "push de", "push bc", "ex af,af'", "push af")
    c("exx", f"ld hl,{p[5]}", f"ld de,{p[4]}", f"ld bc,{p[3]}", f"ld ix,{p[2]}", f"ld iy,{p[1]}")
    t2w = c.t
    tail = Code()
    tail("push hl", "push de", "push bc", "push ix", "push iy")
    tail("ld sp,(cpsp)")
    tail("ld bc,0x7F00+0xB0+PG2_7", "out (c),c")           # the texture's page at 0x8000 again
    tail("ret")
    return c, t1, t2w, tail, f"cpsaf:\tdefw {p[10]},{p[6]}"


def frame(out):
    """ckern.inc and cpswap.inc; returns the frame's statistics"""
    T = lambda y: 64 * (y + 1) - 1                  # line y's start, from the code's (line 304, 1 us in; y = -1)
    lv = lineval()
    ev = []                                         # (lo, hi: the landings' window, kind, line)
    for y in range(1, NLINE + 1):
        if lv[y] != lv[y - 1]:
            ev.append([T(y - 1) + 4, T(y) - 4, "r12" if lv[y] >> 8 != lv[y - 1] >> 8 or y == NLINE else "r13", y])
    ev.append([T(NLINE) + 4, T(NLINE + 1) - 4, "r6off", NLINE])
    ev.append([T(NLINE + 1) + 4, T(NLINE + 2) - 4, "r9r4", NLINE + 1])
    ev.append([T(NLINE + 1) + 40, 10 ** 6, "prest", NLINE + 1])
    ev.sort()
    n12 = {e[3]: i + 1 for i, e in enumerate(e for e in ev if e[2] == "r12" and e[3] < NLINE)}
    # the palette: the first batch's pushes land from char 32 of line CREF - 1 (its last pixel at 28 + 2) to char 10 of CREF
    # (its first shown at 12 + 2, past the sprites), the second batch's in the next line's same time
    sw, sw_t1, sw_t2w, sw_tail, sw_af = cpswap()
    SW_PRE, SW_POST = 39, 26                        # the event's code before the call, after it
    psw_at = T(CREF - 1) + 29 - sw_t1 - SW_PRE
    wait2 = (T(CREF) + 29) - (psw_at + SW_PRE + sw_t2w)
    assert wait2 >= 0, wait2
    sw.wait(wait2)
    sw.lines += tail_lines(sw_tail)
    sw.t += sw_tail.t
    sw_len = SW_PRE + sw.t + SW_POST
    (out / "cpswap.inc").write_text("; generated by poc/creature/cgen.py: the palette's change at the reflection (line %d)\n"
                                    % (CREF + 305 - 312) + "\n".join(sw.lines) + "\n" + sw_af + "\n")
    pend = list(ev)
    k = Code()
    stats = collections.Counter()

    def emit(e):
        lo, hi, kind, y = e
        if kind == "r12" and y == NLINE:            # the black line: always buffer A's (bank 0)
            f, l = ev_crtc(k, [(12, BLACKMA >> 8), (13, BLACKMA & 0xFF)])
        elif kind == "r13":
            f, l = ev_crtc(k, [(None, lv[y] & 0xFF)])
        elif kind == "r12":
            f, l = ev_crtc(k, [(12, f"cev12_{n12[y]}"), (13, lv[y] & 0xFF)])
        elif kind == "r6off":
            f, l = ev_crtc(k, [(6, 0)])
        elif kind == "r9r4":
            f, l = ev_crtc(k, [(9, 7), (4, 4)])
        else:                                       # the pens back (cprest: past line 262, the reflection's last)
            k("ld bc,UROM_PORT+0x80+CPAGE", "out (c),c", "ld bc,0x7F00+GA_MODE0_LOUP", "out (c),c")
            k.lines.append("\tcall cprest")
            k.t += CPREST_T
            f = l = k.t
        assert lo <= f and l <= hi, (kind, y, lo, f, l, hi)
        stats[kind] += 1

    def ip(delta, ctx):
        """a point where the events can go in; delta: the time to the next one"""
        nonlocal psw_at
        while True:
            if psw_at is not None and k.t <= psw_at < k.t + delta:
                assert ctx in ("alt", "main"), ctx
                k.wait(psw_at - k.t)
                for e in pend:
                    assert e[1] > k.t + sw_len, ("the palette's change over a write", e)
                k("push af", "push hl", "push de", "exx", "push hl", "push de", "push bc")
                k("ld bc,UROM_PORT+0x80+CPAGE", "out (c),c", "ld bc,0x7F00+GA_MODE0_LOUP", "out (c),c")
                k.lines.append("\tcall cpswap")
                k.t += sw.t
                k("ld bc,0x7F00+GA_MODE0_LO", "out (c),c", "pop bc", "pop de", "pop hl", "exx", "pop de", "pop hl",
                  "pop af")
                stats["pswap_at"] = k.t
                psw_at = None
                continue
            if not pend:
                return
            e = pend[0]
            f, l = LAND[e[2]]
            if k.t + f >= e[0]:
                pend.pop(0)
                emit(e)
                continue
            if k.t + delta + l > e[1]:              # the next point would be too late for its line: wait for it here
                stats["padded"] += e[0] - k.t - f
                k.wait(e[0] - k.t - f)
                continue
            return

    # the prologue (from csync: line 304, 1 us in; the texture's page 7 at 0x8000 already): one-line frames from line 305, its row
    k.label("cfr")
    ev_crtc(k, [(9, 0), (4, 0)])
    f, l = ev_crtc(k, [(12, "cfr12"), (13, 0)])
    assert l <= T(0) - 4
    k("ld bc,0x7F00+GA_MODE0_LO", "out (c),c")      # the upper ROM off: texture B in the RAM at 0xC000
    k.label("cfr_sp")
    k("ld sp,0")
    k.label("cfr_du")
    k("ld de,0")
    k("exx")
    k.label("cfr_dv")
    k("ld de,0")
    k("exx")
    # the tune's volumes into its DMA list (music.inc's copy, BARSDMA): from its page in the upper ROM, 2 bytes apart
    ip(27, "main")
    k.label("cpg")
    k("ld bc,UROM_PORT")
    k("out (c),c", "ld bc,0x7F00+GA_MODE0_LOUP", "out (c),c")
    k.label("csrc")
    k("ld hl,0")
    k.label("cdst")
    k("ld de,0")
    for i in range(311):
        k("ldi", "inc de")
        ip(7 if i < 310 else 13, "copy")
    k("ld bc,0x7F00+GA_MODE0_LO", "out (c),c")
    k("ld de,(cfr_du+1)")
    RB_T = 5 + 94
    for r in range(ROWS_F):
        ip(RB_T + 8, "main")
        k.lines.append("\tcall rb")
        k.t += RB_T
        for x in range(30, -1, -1):
            k("ld a,h", "exx", "ld b,a", "set 7,b", "ld c,h", "ld a,(bc)")
            last = x == 0
            ip((8 + 8 if not last else 2) + (4 if x % 2 == 0 else 0), "alt")
            if not last:
                k("add hl,de")
            k("exx", "ld c,a" if x % 2 == 0 else "ld b,a")
            if not last:
                k("add hl,de")
            if x % 2 == 0:
                k("push bc")
    t_kernel = k.t
    k("ld (cfr_sp+1),sp")
    k("ld sp,STACK")                                # (before cprest's call: the buffer's first bytes are the black line's)
    while pend:
        ip(10 ** 6, "main")
    k("ld bc,0x7F00+RMR2_P0", "out (c),c")
    k("ld bc,0x7F00+GA_MODE0_LOUP", "out (c),c")
    k("ld bc,UROM_PORT+0x80+CPAGE", "out (c),c")
    k("jp cborder")
    t_end = k.t
    assert stats["pswap_at"] and stats["prest"], "the palette's changes not placed"
    # rb: the next row's start (the row above): V -= Q2, t its carries, U += M - 2 t; HL = U + 30 dU, HL' = V + 30 dV, B = 0
    rb = Code()
    rb.label("rb")
    rb("ld hl,0")
    rb.label("rb_q2")
    rb("ld bc,0", "add hl,bc", "ld (rb+1),hl", "ld b,h", "ld c,l")
    rb.label("rb_k31lo")
    rb("ld hl,0", "add hl,bc")
    rb.label("rb_k31hi")
    rb("ld a,0", "adc a,0")
    rb.label("rb_k30")
    rb("ld hl,0", "add hl,bc", "ld (rbv+1),hl", "srl h", "rr l")
    rb.label("rb_c")
    rb("ld bc,0", "add hl,bc")
    rb.label("rb_d4v")
    rb("ld bc,0", "add hl,bc", "adc a,0", "add a,a", "ld c,a", "ld b,0")
    rb.label("rb_cu")
    rb("ld hl,0", "or a", "sbc hl,bc")
    rb.label("rb_m")
    rb("ld bc,0", "add hl,bc", "ld (rb_cu+1),hl")
    rb.label("rb_u30")
    rb("ld bc,0", "add hl,bc", "exx")
    rb.label("rbv")
    rb("ld hl,0", "exx", "ld b,0", "ret")
    assert rb.t == 94, rb.t
    line = lambda t: (304 + (t + 1) // 64) % 312
    txt = ["; generated by poc/creature/cgen.py: the rotozoom's frame (RAM at 0x4800), its row break rb",
           f"; the work ends {t_kernel} us from line 304 (line {line(t_kernel)}), the frame's code {t_end} us (line {line(t_end)})"]
    txt += k.lines + rb.lines
    txt += [f"CNR12   equ {len(n12)}", f"CFREND  equ {t_end}"]
    (out / "ckern.inc").write_text("\n".join(txt) + "\n")
    return dict(t_kernel=t_kernel, t_end=t_end, end_line=line(t_end), sw_len=sw_len, **stats)


def tail_lines(c):
    return c.lines


# ---- the data's room in block 2 (what the tunnel's build left free: b2free.txt's gaps still zero; the tails of 11 to 15)
def runs(o):
    gaps = [tuple(map(int, ln.split())) for ln in (o / "b2free.txt").read_text().split("\n") if ln]
    out = {}
    for p, nm in ((3, "tb2stB2"), (4, "tb2stA0"), (5, "tb2stA1"), (6, "tb2sdat")):   # (4, 6: no rings since the single cart, tgen.py)
        d = (o / f"{nm}.bin").read_bytes()
        best = (0, 0)
        for gp, a, e in gaps:
            i = a
            while gp == p and i < e:
                if d[i] == 0:
                    j = i
                    while j < e and d[j] == 0:
                        j += 1
                    if j - i > best[1] - best[0]:
                        best = (i, j)
                    i = j
                else:
                    i += 1
        out[p] = (nm, best[0] + 16, best[1] - 16)
    used = {int(k): int(v) for k, v in (ln.split() for ln in (o / "bused.txt").read_text().split("\n") if ln)}
    (o / "z11.bin").write_bytes(bytes(0x4000))      # block 2's page 11: only the creature's (the tune is block 0's alone)
    for p, nm in ((11, "z11"), (12, "balls12"), (13, "balls13"), (14, "balls14"), (15, "balls15")):
        d = (o / f"{nm}.bin").read_bytes().ljust(0x4000, b"\0")
        i = len(d)
        while i and d[i - 1] == 0:
            i -= 1
        i = max(i, used.get(p, 0))                  # (the balls' own end: bgen.py's bused.txt; trailing zeros may be data)
        out[p] = (nm, i + 16, 0x4000)
    t9 = o / "page9.bin"                            # (single cart: page 11 shares a page with block 0's 9, the tune's end: after it)
    if t9.exists():
        out[11] = ("z11", max(out[11][1], (len(t9.read_bytes().rstrip(b"\0")) + 0x1FF) & ~0xFF), 0x4000)
    return out


def main(out):
    out = pathlib.Path(out)
    tex = texpens()
    (out / "c7.bin").write_bytes(bytes(m0(tex[r][c], tex[r][c]) for c in range(64) for r in range(256)))
    texb = [bytes(m0(tex[r][c], tex[r][c]) for r in range(240)) for c in range(64, 128)]
    picl = [bytes(m0(row[2 * x], row[2 * x + 1]) for x in range(PICW)) for row in picpens()]
    pic0 = bufimage(cpc(shown(0), tex))
    R = runs(out)
    imgs = {p: bytearray((out / f"{nm}.bin").read_bytes().ljust(0x4000, b"\0")) for p, (nm, a, e) in R.items()}
    room = {p: [a, e] for p, (nm, a, e) in R.items()}

    def put(p, data):
        a, e = room[p]
        assert a + len(data) <= e, (p, len(data), e - a)
        assert not any(imgs[p][a:a + len(data)])
        imgs[p][a:a + len(data)] = data
        room[p][0] += len(data)
        return 0xC000 + a
    inc = ["; generated by poc/creature/cgen.py", f"CPER    equ {PER}", f"CNSHOW  equ {NSHOW}", f"CROTO   equ {C.ROTO}",
           f"CFADEIN equ {C.FADEIN}", f"CFADEOUT equ {C.FADEOUT}", f"CPICX   equ {PICX}", f"CPICW   equ {PICW}",
           f"CPICR1  equ {PICR1}", f"CPICL0  equ {PICL0}", f"CBLACKMA equ {BLACKMA}", f"CBUFOFF equ {BUFOFF}"]
    inc.append(f"cpic0:  defb 0x80+PG2_3 : defw 0x{put(3, bytes(pic0[BUFOFF:BUFOFF + 63 * 32])):04X}   ; picture 0's rows (to buffer B + 24)")
    n3 = min(240, (room[3][1] - room[3][0]) // PICW)
    a3 = put(3, b"".join(picl[:n3]))
    rest = lambda n: next(p for p in (4, 6, 11) if room[p][1] - room[p][0] >= n)   # (the rest: the first page with room)
    p2 = rest(PICW * (240 - n3))
    a11 = put(p2, b"".join(picl[n3:]))
    inc.append(f"cpicp:  defb 0x80+PG2_3 : defw 0x{a3:04X} : defb {n3}       ; the picture's lines (44 bytes): page, address, count")
    inc.append(f"        defb 0x80+PG2_{p2} : defw 0x{a11:04X} : defb {240 - n3}")
    n5 = min(64, (room[5][1] - room[5][0]) // 240)
    a5 = put(5, b"".join(texb[:n5]))
    p5 = rest(240 * (64 - n5))
    a11b = put(p5, b"".join(texb[n5:]))
    inc.append(f"ctexp:  defb 0x80+PG2_5 : defw 0x{a5:04X} : defb {n5}       ; texture B's columns (240 bytes): page, address, count")
    inc.append(f"        defb 0x80+PG2_{p5} : defw 0x{a11b:04X} : defb {64 - n5}")
    recs = [Steps(shown(m)).record() for m in range(NSHOW)]
    pieces, m = [], 0
    for p in (12, 13, 14, 15):
        n = min((room[p][1] - room[p][0]) // 24, NSHOW - m)
        if n:
            pieces.append((p, put(p, b"".join(recs[m:m + n])), n))
            m += n
    assert m == NSHOW, m
    inc.append("cparp:  ; the shown pictures' records (24 bytes, m = 0 first): page, address, count")
    inc += [f"        defb 0x80+PG2_{p} : defw 0x{a:04X} : defw {n}" for p, a, n in pieces]
    inc.append("        defb 0")
    inc.append("cpal:   ; the 16 pens as the ASIC has them")
    inc += ["        defb " + ",".join(str(b) for b in asic(c)) for c in PAL]
    inc.append("cfade:  ; the picture's fade: step 0 to 15, 16 pens each")
    for s in range(16):
        inc.append("        defb " + ",".join(str(b) for c in PAL for b in asic(C.fade(c, s))))
    st = frame(out)
    inc += [f"; {k} {v}" for k, v in st.items()]
    (out / "cgen.inc").write_text("\n".join(inc) + "\n")
    for p, (nm, a, e) in R.items():
        (out / f"c{nm}.bin").write_bytes(bytes(imgs[p]))
    print(f"palette {' '.join(f'{c:03x}' for c in PAL)}; pictures shown {NSHOW} (every {PER} frames); {st}; "
          f"room left {dict((p, e - a) for p, (a, e) in room.items())}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "build/welcome")
