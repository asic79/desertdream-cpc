#!/usr/bin/env python3
"""The raster wipe's Z80 line routines and per-picture streams, from rgen.py's plan; every routine counted to 64 us here.

Routine i makes line i (2 to 255) and takes exactly 64 us, from CPU 2 us into line i - 1 (CRTC char 10 there; char = CPU + 8,
bars.asm's measure).  In it, at fixed moments (tau, us from its start):
  - R12/R13 for line i: before tau 52 (the CRTC takes them at line i's start, char 64 of line i - 1, tau 54);
  - the soft scroll for line i, the paper sprites' X and their switch: tau 40 to 50 (chars 50 to 60: after line i - 1's last
    pixel, char ~47, and before HSYNC's end, char 62, where konCePCja takes them; AceDL takes them at once: FINDINGS K5);
  - a tip line's fix (the slot line i shows, last shown by line i - 2): before tau 52.
Lines 0 and 1 are set by the border and by line 0's code (wpoc.asm); the stream starts at line 2, the first segment cut there.

Segments (one setup routine each: reads its record and makes its first line; then a loop routine for the rest):
  K   one row for all its lines (R13 0: no band, E; 46: all band, the swept strips, EB)       record: n, R13
  LT  band from the left side to X (R13 = 91 - X / 8), RT from X to the right side (45 - X / 8): X a 24-bit counter
      (X = V >> 13)                                       record: R13, scroll (its first line), V lo, -, D mid, D hi, D lo, n, V mid, V hi
  S0  (R13, scroll) a line from the stream                                  record: n, -; then n x (scroll, R13)
  SW  the same with the paper sprites' X (the opening wedges)              record: n, -; then n x (scroll, R13, X lo, X hi)
  T   tips (page 1): one code byte a line, each a routine of its own        record: R13, scroll, -, D, IXL, IXH; then codes
Variants of the setups: _p (after T: R12 back to 0), _s (after SW: the paper sprites off).  Setups come by `ret` (the record
starts with their address), or after T by a code (6 of each table's 256).  The last record: WEND (the frame's end).

Registers in the lines: B = 0xBD (the CRTC's data port; R13 selected), SP the stream (interrupts off), BC' DE' HL' the drum
copy (one volume a line in every routine but the setups); T: C the scroll, D slot A's R13, E the next code, IXL/IXH the slots'
end bytes (low bytes: A in page 2, B in page 3); LT/RT: HL V >> 8, IYL V's low byte, DE D >> 8, IXL D's low, IXH the count.

    kgen.py OUT        writes OUT/wkern.inc (routines, tables), OUT/wdata.bin (0xC000: the directory, the streams), wdata.inc
"""
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import raster  # noqa: E402
import rgen  # noqa: E402

WIN = raster.WIN
NPIC = rgen.NPIC
TAU_LO, TAU_MID, TAU_HI, TAU_CRTC = 40, 45, 50, 52
SPRX0 = 16                          # the sprites' X (mode 2 pixels) of the window's pixel 0 (display pixel 8: after the hidden word)
SPRW = rgen.SPRW
REGA, REGB, REGC = rgen.REG          # the slots' first bytes: 0x25A, 0x30E, 0x3C4
ROWHI = 0xC0                         # the rows in bank 3's first 2 KB (0xC000: the stars' screen B, cleared after the wipe)
ROWR12 = 0x30                        # R12's bank bits for them; page 0 or 1 in bit 0
SETUPS = ("K_p", "LT_p", "RT_p", "S0_p", "WEND")     # reachable by a code (after T); codes 250 on
CODE0 = 250


# ---- the CPC's timing (us; an instruction's bus cycles rounded up to 4 T-states)
def us(ins):
    s = re.sub(r"\s+", " ", ins.strip().lower())
    s = re.sub(r"\s*,\s*", ",", s)
    op, _, args = s.partition(" ")
    a = args.split(",") if args else []
    r8 = {"a", "b", "c", "d", "e", "h", "l"}
    ix8 = {"ixl", "ixh", "iyl", "iyh"}
    r16 = {"bc", "de", "hl", "sp"}
    if op in ("nop", "exx", "rrca", "rlca", "rra", "rla", "cpl", "scf", "ccf", "di", "ei"):
        return 1
    if s == "ex de,hl" or s == "ex af,af'":
        return 1
    if op == "ldi":
        return 5
    if op == "ret":
        return 3
    if op == "jp":
        if a[-1] == "(hl)":
            return 1
        if a[-1] in ("(ix)", "(iy)"):
            return 2
        return 3
    if op == "pop":
        return 4 if a[0] in ("ix", "iy") else 3
    if op == "push":
        return 5 if a[0] in ("ix", "iy") else 4
    if op == "out":
        return 4
    if op in ("inc", "dec"):
        x = a[0]
        if x in r8:
            return 1
        if x in ix8 or x in r16:
            return 2
        if x in ("ix", "iy"):
            return 3
        if x == "(hl)":
            return 3
    if op in ("add", "adc", "sub", "sbc", "and", "or", "xor", "cp"):
        if a[0] in ("hl",):
            return 3 if op == "add" else 4
        if a[0] in ("ix", "iy"):
            return 4
        x = a[-1]
        if x in r8:
            return 1
        if x in ix8 or x == "(hl)":
            return 2
        return 2                                          # a number
    if op == "ld":
        d, src = a
        if d in r8 and src in r8:
            return 1
        if (d in ix8 and (src in r8 or src in ix8)) or (src in ix8 and d in r8):
            return 2
        if d == "sp" and src == "hl":
            return 2
        if d == "i" or src == "i":
            return 3
        if d in r8 and src in ("(hl)", "(bc)", "(de)"):
            return 2
        if d in ("(hl)", "(bc)", "(de)") and src in r8:
            return 2
        if d == "(hl)":
            return 3
        if d in ix8:
            return 3
        if d in r8 and not src.startswith("("):
            return 2
        if d in r16 and not src.startswith("("):
            return 3
        if d in ("ix", "iy") and not src.startswith("("):
            return 4
        if d == "a" and src.startswith("("):
            return 4
        if src == "a" and d.startswith("("):
            return 4
        if d == "hl" and src.startswith("("):
            return 5
        if src == "hl" and d.startswith("("):
            return 5
        if src.startswith("(") or d.startswith("("):
            return 6
    raise SystemExit(f"no timing for '{ins}'")


class Rt:
    """a routine: its lines of asm and the time so far; marks: the moments a write ends (tau)"""

    def __init__(self, name):
        name = lab(name)
        self.name, self.out, self.t, self.marks = name, [f"{name}:"], 0, []

    def i(self, *ins):
        for x in ins:
            self.out.append("        " + x)
            self.t += us(x)
        return self

    def mark(self, what):
        self.marks.append((what, self.t))
        return self

    def pad(self, n, afree=False):
        """n us: NOPs, or with A free a loop (ld a,k; dec a; jr nz: 4k + 1 us) and NOPs"""
        if n < 0:
            raise SystemExit(f"{self.name}: {-n} us too long")
        if afree and n >= 9:
            k = (n - 1) // 4
            self.out += [f"        ld a,{k}", "1:      dec a", "        jr nz,1B"]
            self.t += 4 * k + 1
            n -= 4 * k + 1
        if n:
            # 2 us a byte (cp (hl): a read, the flags) where the flags are dead (text() checks; else NOPs)
            self.out.append(("PAD", n))
            self.t += n
        return self

    def to(self, t, afree=False):
        return self.pad(t - self.t, afree)

    def label(self, l):
        self.out.append(f"{l}:")
        return self

    def write(self, x, what, lo=TAU_LO, hi=TAU_HI):
        """an instruction whose write must end within lo..hi"""
        self.i(x)
        if not lo <= self.t <= hi:
            raise SystemExit(f"{self.name}: {what} at tau {self.t}, not in {lo}..{hi}")
        return self.mark(what)

    def crtc(self, x, what="R13"):
        self.i(x)
        if self.t > TAU_CRTC:
            raise SystemExit(f"{self.name}: {what} at tau {self.t}")
        return self

    def text(self):
        out = []
        for q, x in enumerate(self.out):
            if not isinstance(x, tuple):
                out.append(x)
                continue
            n = x[1]
            if flags_dead(self.out[q + 1:]):
                out += ["        cp (hl)"] * (n // 2) + ["        nop"] * (n % 2)
            else:
                out.append(f"        ds {n},0")
        return "\n".join(out)


FLAG_USE = re.compile(r"^\s*(adc|sbc|jr (n?z|n?c),|jp (n?z|n?c|p|m|pe|po),|ret (n?z|n?c|p|m|pe|po)\b|call (n?z|n?c),|rla|rra|rl |rr |ccf|daa)")
FLAG_SET = re.compile(r"^\s*(add|sub|and|or|xor|cp|neg|bit|dec [abcdehl]\b|inc [abcdehl]\b|dec ix[hl]|inc ix[hl]|dec \(|inc \(|cpl|scf)")


def flags_dead(rest):
    """no instruction reads the flags before one sets them (up to a jump away: the routines end in jumps that read none)"""
    for x in rest:
        if isinstance(x, tuple):
            continue
        for ln in x.split("\n"):
            ins = ln.split(":", 1)[1] if re.match(r"^\w+:", ln) else ln
            ins = ins.split(";")[0]
            if not ins.strip():
                continue
            if FLAG_USE.match(ins):
                return False
            if FLAG_SET.match(ins):
                return True
            if re.match(r"^\s*(jp|jr|ret)\b", ins):
                return True
    return True


DRUM = ("exx", "ldi", "inc de", "exx")
R12_1 = ("ld bc,0xBC0C", "out (c),c", "inc b", f"ld a,{ROWR12 | 1}", "out (c),a", "dec b", "inc c", "out (c),c", "inc b")
R12_0 = ("ld bc,0xBC0C", "out (c),c", "inc b", f"ld a,{ROWR12}", "out (c),a", "dec b", "inc c", "out (c),c", "inc b")


def tail(r, loop, end=64):
    """the loop's end: on to the loop's routine, or to the next record's setup (ret): both paths end at 64"""
    r.to(end - 8, afree=True)
    r.i("dec ixh", f"jp z,{r.name}.x").i(f"jp {lab(loop)}")
    assert r.t == end
    r.label(".x").i("ret")
    return r


def disp_a(r):
    """an A routine's end: the next two codes (L: line i + 1's, a B routine; H: the one after, kept in E); C its scroll"""
    r.i("pop hl", "ld e,h", "ld h,TB_SC/256", "ld c,(hl)", "inc h", "ld a,(hl)", "inc h", "ld h,(hl)", "ld l,a")
    r.to(63, afree=True).i("jp (hl)")
    assert r.t == 64, r.name
    return r


def disp_b(r, code="e"):
    r.i(f"ld l,{code}", "ld h,TA_SC/256", "ld c,(hl)", "dec h", "ld a,(hl)", "dec h", "ld h,(hl)", "ld l,a")
    r.to(63, afree=True).i("jp (hl)")
    assert r.t == 64, r.name
    return r


def spr_off(r, keep_a):
    """the paper sprites off (their magnification 0), in the window; then the scroll (A) between"""
    if keep_a:
        r.i("ex af,af'", "xor a")
        r.to(TAU_LO - 4).write("ld (SPR4M),a", "sprite 4 off").write("ld (SPR5M),a", "sprite 5 off")
        r.i("ex af,af'").write("ld (ASIC_SSCR),a", "scroll")
    else:
        r.i("xor a")
        r.to(TAU_LO - 4).write("ld (SPR4M),a", "sprite 4 off").write("ld (SPR5M),a", "sprite 5 off")


def routines(acts):
    """all routines' asm; acts: per slot (0 A, 1 B) the set of (dD, de, w3) used"""
    out = []
    # T: the tips
    for j in (0, 1):
        for dD, de, w3 in sorted(acts[j]):
            r = Rt(tname(j, dD, de, w3))
            r.i(*DRUM)
            if dD == -1:
                r.i("dec d")
            elif dD == 1:
                r.i("inc d")
            elif dD:
                r.i("ld a,d", f"add a,{dD & 255}", "ld d,a")
            if j == 0:
                r.crtc("out (c),d")
            else:
                r.i("ld a,d", "add a,90").crtc("out (c),a")
            p = "ixl" if j == 0 else "ixh"
            r.i(f"ld a,{p}")
            if de:
                r.i(f"add a,{de & 255}", f"ld {p},a")
            r.i("ld l,a", f"ld h,{ROWHI + 2 + j}").crtc(f"ld (hl),{rgen.EBAND[w3]}", "fix")
            if de > 0:
                for _ in range(de):
                    r.i("dec l").crtc("ld (hl),0xF0", "fix")
            elif de < 0:
                r.i("xor a")
                for _ in range(-de):
                    r.i("inc l").crtc("ld (hl),a", "fix")
            r.i("ld a,c")
            r.to(max(r.t, TAU_MID - 4)).write("ld (ASIC_SSCR),a", "scroll")
            (disp_a if j == 0 else disp_b)(r)
            out.append(r)
    # T setups: line in slot C or A (the next a B routine), or in slot B (the next an A routine, its code alone)
    for nm, nxt in (("TS_A", "B"), ("TS_B", "A")):
        r = Rt(nm)
        r.i(*R12_1)
        r.i("pop hl", "pop de", "pop ix").crtc("out (c),l").i("ld c,h", "ld a,c")
        r.to(max(r.t, TAU_MID - 4)).write("ld (ASIC_SSCR),a", "scroll")
        if nxt == "B":
            disp_a(r)
        else:
            r.i("dec sp", "pop hl")
            disp_b(r, "h")
        out.append(r)
    # K
    for v in ("", "_p", "_s"):
        r = Rt("K" + v)
        if v == "_p":
            r.i(*R12_0)
        r.i("pop hl", "ld a,l", "ld ixh,a").crtc("out (c),h")
        if v == "_s":
            spr_off(r, False)
        r.i("ld a,0x80")
        r.to(max(r.t + 4, TAU_MID) - 4).write("ld (ASIC_SSCR),a", "scroll")
        out.append(tail(r, "KL"))
    r = Rt("KL").i(*DRUM)
    out.append(tail(r, "KL"))
    # LT, RT
    for kd, anch in (("LT", raster.C_BAND1 - 1), ("RT", raster.C_BAND0 - 1)):
        for v in ("", "_p", "_s"):
            r = Rt(kd + v)
            if v == "_p":
                r.i(*R12_0)
            r.i("pop hl").crtc("out (c),l").i("ld a,h")      # its first line's R13 and scroll, worked out here
            r.i("pop iy", "pop de", "pop ix", "pop hl")
            if v == "_s":
                spr_off(r, True)
            else:
                r.to(max(r.t, TAU_MID - 4)).write("ld (ASIC_SSCR),a", "scroll")
            out.append(tail(r, kd + "L"))
        r = Rt(kd + "L").i(*DRUM)
        r.i("ld a,iyl", "add a,ixl", "ld iyl,a", "adc hl,de")
        r.i(f"ld a,{anch}", "sub h").crtc("out (c),a")
        r.i("ld a,l", "rrca", "rrca", "rrca", "rrca", "and 0x0E", "or 0x80")
        r.to(max(r.t, TAU_MID - 4)).write("ld (ASIC_SSCR),a", "scroll")
        out.append(tail(r, kd + "L"))
    # S0
    for v in ("", "_p", "_s"):
        r = Rt("S0" + v)
        if v == "_p":
            r.i(*R12_0)
        r.i("pop hl", "ld a,l", "ld ixh,a", "pop hl").crtc("out (c),h").i("ld a,l")
        if v == "_s":
            spr_off(r, True)
        else:
            r.to(max(r.t, TAU_MID - 4)).write("ld (ASIC_SSCR),a", "scroll")
        out.append(tail(r, "S0L"))
    r = Rt("S0L").i(*DRUM, "pop hl").crtc("out (c),h").i("ld a,l")
    r.to(max(r.t, TAU_MID - 4)).write("ld (ASIC_SSCR),a", "scroll")
    out.append(tail(r, "S0L"))
    # SW: the paper sprites on (their X first, then their magnification, in the window)
    r = Rt("SW")
    r.i("pop hl", "ld a,l", "ld ixh,a", "pop hl").crtc("out (c),h").i("pop de", "ld (SPR4X),de", "ld (SPR5X),de")
    r.i("ld a,0x0F")
    r.to(TAU_LO - 4).write("ld (SPR4M),a", "sprite 4 on").write("ld (SPR5M),a", "sprite 5 on")
    r.i("ld a,l").write("ld (ASIC_SSCR),a", "scroll")
    out.append(tail(r, "SWL"))
    r = Rt("SWL").i(*DRUM, "pop hl").crtc("out (c),h").i("pop de", "ld a,l")
    r.to(TAU_LO - 6).write("ld (SPR4X),de", "sprite 4 X").write("ld (ASIC_SSCR),a", "scroll")
    r.write("ld (SPR5X),de", "sprite 5 X")
    out.append(tail(r, "SWL"))
    # WEND: the frame's end (bars.asm's blast): line 255's pixels done, R6 = 0; line 256: the border's frame
    r = Rt("WEND").i("ld bc,0xBC06", "out (c),c", "inc b")
    r.to(max(r.t, TAU_MID - 4)).write("out (c),0", "R6 = 0")
    r.to(64 + 2, afree=True)
    for reg, val in ((9, 7), (4, 6), (7, 2)):
        r.i(f"ld bc,0xBC{reg:02X}", "out (c),c", f"ld bc,0xBD{val:02X}", "out (c),c")
    r.i("jp wborder")
    out.append(r)
    return out


def tname(j, dD, de, w3):
    return f"w_T{'AB'[j]}_{dD & 255:02X}{de & 255:02X}{w3}"


def lab(name):
    return name if name.startswith("w_") or name == "wborder" else "w_" + name


# ---- the pictures as segments of lines 2 to 255, and their records
def picture(k):
    """per line (kind, R12, R13, scroll, sprite X or None, extra), the segments [kind, first, n, info], the tips' prep"""
    runs, lines = rgen.plan(k)
    lim = raster.limit(k)
    vals = [None] * 256
    segs = []
    prep = {}
    for kd, a, n in runs:
        if kd in ("E", "EB"):
            r13 = 0 if kd == "E" else raster.C_BAND0
            for i in range(n):
                vals[a + i] = ("K", 0, r13, rgen.scroll(0), None)
            segs.append(["K", a, n, None])
        elif kd in ("LT", "RT"):
            idx = 2 if kd == "LT" else 1
            V0, D = raster.fit([lines[q][idx] for q in range(a, a + n)])
            for i in range(n):
                X = (V0 + i * D) >> rgen.FB
                assert X == lines[a + i][idx]
                r12, r13, sc = rgen.line_values(kd, X, X, 0)
                vals[a + i] = (kd, r12, r13, sc, None)
            segs.append([kd, a, n, (V0, D)])
        elif kd == "S0":
            for i in range(n):
                k0, XL, XR = lines[a + i]
                r12, r13, sc = rgen.line_values(k0, XL, XR, 0)
                if k0 == "E" and a + i >= lim:
                    raise SystemExit(f"picture {k}: an S0 line in the swept strips")
                vals[a + i] = ("S0", r12, r13, sc, None)
            segs.append(["S0", a, n, None])
        elif kd in ("RS", "LS"):
            for i in range(n):
                _, XL, XR = lines[a + i]
                if kd == "RS":
                    r12, r13, sc = rgen.line_values("RT", XL, None, 0)
                    left = XR
                else:
                    r12, r13, sc = rgen.line_values("LT", None, XR, 0)
                    left = XL - SPRW
                vals[a + i] = ("SW", r12, r13, sc, (SPRX0 + 2 * left) & 0x3FF)
            segs.append(["SW", a, n, None])
        else:
            for i in range(n):
                _, XL, XR = lines[a + i]
                j = 2 if i == 0 else (0 if i % 2 == 0 else 1)
                W = XR - XL
                r12, r13, sc = rgen.line_values("T", XL, XR, j)
                vals[a + i] = ("T", r12, r13, sc, None, j, XL, W)
                if i < 3:
                    prep[j] = W
            segs.append(["T", a, n, None])
    return segs, vals, prep


def cut(segs):
    """the segments of lines 2 on (the first cut at line 2)"""
    out = []
    for kd, a, n, info in segs:
        if a + n <= 2:
            continue
        if a < 2:
            d = 2 - a
            if kd in ("LT", "RT"):
                info = (info[0] + d * info[1], info[1])
            a, n = 2, n - d
        out.append([kd, a, n, info])
    return out


class Enc:
    """the stream's bytes, codes as ('A'|'B', act) until the tables are made"""

    def __init__(self):
        self.b = []
        self.acts = (set(), set())

    def addr(self, name):
        self.b += [("lo", name), ("hi", name)]

    def code(self, j, act):
        self.b.append(("code", j, act))
        if isinstance(act, tuple):
            self.acts[j].add(act[:1] + act[2:])

    def byte(self, *v):
        self.b += [x & 255 for x in v]


def encode(k):
    segs, vals, prep = picture(k)
    st = cut(segs)
    e = Enc()
    prev = vals[1][0]                                    # the kind before line 2
    pos = None                                           # after T: where the next code goes ('A' / 'B'), else None
    ptr = {}                                             # the tips' slots: their end byte (low) as the routines leave it
    for kd, a, n, info in st:
        var = "_p" if prev == "T" else ("_s" if prev == "SW" else "")
        name = (kd + var) if kd != "T" else None
        if kd == "T":
            j0 = vals[a][5]
            name = "TS_B" if j0 == 1 else "TS_A"
        # how the setup is reached
        if pos is None:
            e.addr(name)
        else:
            assert name in SETUPS, (k, name)
            e.code(0 if pos == "A" else 1, name)
            if pos == "B":
                e.byte(0)                                # (the A routine's pair: its second byte unused)
        pos = None
        if kd == "K":
            e.byte(n, vals[a][2])
        elif kd in ("LT", "RT"):
            V0, D = info
            V0 &= 0xFFFFFF
            D &= 0xFFFFFF
            v = vals[a]
            e.byte(v[2], v[3], V0, 0, D >> 8, D >> 16, D, n, V0 >> 8, V0 >> 16)
        elif kd in ("S0", "SW"):
            e.byte(n, 0)
            for i in range(n):
                v = vals[a + i]
                e.byte(v[3], v[2])
                if kd == "SW":
                    e.byte(v[4], v[4] >> 8)
        else:
            v = vals[a]
            XL = v[6]
            D = (raster.T_REG[0] - 1 - XL // 8) & 255
            for jj, base in ((0, REGA), (1, REGB)):
                ptr[jj] = (base + (prep[jj] >> 2)) & 255
            e.byte(v[2], v[3], 0, D, ptr[0], ptr[1])
            for i in range(1, n):
                w = vals[a + i]
                j = w[5]
                dD = (XL // 8) - (w[6] // 8)
                XL = w[6]
                base = REGA if j == 0 else REGB
                new = (base + (w[7] >> 2)) & 255
                de = new - ptr[j]
                ptr[j] = new
                e.code(j, (dD, w[3], de, w[7] & 3))
            pos = "A" if vals[a + n - 1][5] == 1 else "B"
        prev = kd
    if pos is None:
        e.addr("WEND")
    else:
        e.code(0 if pos == "A" else 1, "WEND")
    return e, segs, vals, prep, st


# ---- the stream's meaning, as the routines take it: per line (R12, R13, scroll, sprites' X or None) and the slots' writes
def run_stream(k, b, vals, codes_back):
    """b: the stream's bytes; codes_back: per slot code -> act or setup name"""
    out = {}
    p = 0
    r12 = vals[1][1]
    spr = None

    def take(n):
        nonlocal p
        v = b[p:p + n]
        p += n
        return v

    def setup_by_addr():
        lo, hi = take(2)
        return ADDR_BACK[lo | hi << 8]

    name = setup_by_addr()
    line = 2
    while True:
        kind = name.rstrip("_ps") if name not in ("TS_A", "TS_B", "WEND") else name
        if name.endswith("_p"):
            r12 = 0
        if name.endswith("_s"):
            spr = None
        if name == "WEND":
            assert line == 256, (k, line)
            return out
        if kind == "K":
            n, r13 = take(2)
            for _ in range(n):
                out[line] = (r12, r13, 0x80, spr)
                line += 1
            name = setup_by_addr()
        elif kind in ("LT", "RT"):
            r13, sc = take(2)
            x = take(8)
            V = x[0] | x[6] << 8 | x[7] << 16
            D = x[4] | x[2] << 8 | x[3] << 16
            n = x[5]
            anch = raster.C_BAND1 - 1 if kind == "LT" else raster.C_BAND0 - 1
            out[line] = (r12, r13, sc, spr)
            line += 1
            for i in range(1, n):
                V = (V + D) & 0xFFFFFF
                h, l = V >> 16, (V >> 8) & 255
                out[line] = (r12, (anch - h) & 255, 0x80 | (l >> 4 & 0x0E), spr)
                line += 1
            name = setup_by_addr()
        elif kind in ("S0", "SW"):
            n, _ = take(2)
            for i in range(n):
                sc, r13 = take(2)
                if kind == "SW":
                    lo, hi = take(2)
                    spr = lo | hi << 8
                out[line] = (r12, r13, sc, spr)
                line += 1
            name = setup_by_addr()
        else:                                            # TS_A / TS_B
            r12 = 1
            r13, sc, _, D, pa, pb = take(6)
            out[line] = (r12, r13, sc, spr)
            line += 1
            nxt = 1 if name == "TS_A" else 0
            if nxt == 1:
                c1, c2 = take(2)
            else:
                (c1,) = take(1)
                c2 = None
            while True:
                act = codes_back[nxt][c1]
                if isinstance(act, str):
                    name = act
                    break
                dD, sc, de, w3 = act
                D = (D + dD) & 255
                r13 = D if nxt == 0 else (D + 90) & 255
                out[line] = (1, r13, sc, spr)
                line += 1
                if nxt == 0:                             # an A routine: the next pair
                    c1, c2 = take(2)
                    nxt = 1
                else:
                    c1, c2, nxt = c2, None, 0


ADDR_BACK = {}


def show(mem, r12, r13, sc, spr):
    """what a line shows: 352 pixels (1 band) from the CRTC's row and the paper sprites"""
    s = rgen.Sim()
    s.mem[0x200:0x200 + len(mem)] = mem
    px = s.show(r12, r13, sc)
    if spr is not None:
        x = spr - 0x400 if spr >= 0x400 - 64 else spr
        left = (x - SPRX0) // 2
        for q in range(max(0, left), min(WIN, left + SPRW)):
            px[q] = 0
    return px


def want(k):
    sp, lim = raster.spans(k), raster.limit(k)
    out = []
    for s in range(256):
        w = [0] * WIN
        if s >= lim:
            w = [1] * WIN
        elif sp[s]:
            for x in range(sp[s][0], sp[s][1] + 1):
                w[x] = 1
        out.append(w)
    return out


def main():
    outdir = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else None
    encs = [encode(k) for k in range(NPIC)]
    acts = (set(), set())
    for e, *_ in encs:
        for j in (0, 1):
            acts[j].update(e.acts[j])
    # codes: per slot, the acts (dD, scroll, de, w3) used, then the setups
    codes = ([], [])
    for e, *_ in encs:
        for x in e.b:
            if isinstance(x, tuple) and x[0] == "code" and isinstance(x[2], tuple) and x[2] not in codes[x[1]]:
                codes[x[1]].append(x[2])
    for j in (0, 1):
        codes[j].sort()
        if len(codes[j]) > CODE0:
            raise SystemExit(f"slot {'AB'[j]}: {len(codes[j])} codes")
    cidx = [{a: i for i, a in enumerate(codes[j])} for j in (0, 1)]
    for j in (0, 1):
        for i, s in enumerate(SETUPS):
            cidx[j][s] = CODE0 + i
    codes_back = [{v: a for a, v in cidx[j].items()} for j in (0, 1)]
    rts = routines(acts)
    # the stream: addresses as indexes until assembled; the semantic check uses fake addresses
    names = sorted({x[1] for e, *_ in encs for x in e.b if isinstance(x, tuple) and x[0] in ("lo",)})
    fake = {nm: 0x100 * (i + 1) for i, nm in enumerate(names)}
    ADDR_BACK.update({v: n for n, v in fake.items()})

    def bytes_of(e, resolve):
        out = []
        for x in e.b:
            if isinstance(x, int):
                out.append(x)
            elif x[0] == "lo":
                out.append(resolve(x[1]) & 255)
            elif x[0] == "hi":
                out.append(resolve(x[1]) >> 8)
            else:
                out.append(cidx[x[1]][x[2]])
        return out

    # the slots across the pictures: each always a band of e bytes and its edge byte, so the border makes a slot ready by a
    # fix of any size from where it is (wframe.inc's wprep, the same as this): round twice, from all zero (the demo) and on
    # from picture 99 (the test cart, round and round)
    def prep_apply(state, prep, mem):
        out = []
        for j, base in ((2, REGC), (1, REGB), (0, REGA)):
            if j not in prep:
                continue
            W = prep[j]
            e0, e1 = state[j], W >> 2
            for q in range(e0, e1):
                mem[base + q - 0x200] = 0xF0
            for q in range(e1 + 1, e0 + 1):
                mem[base + q - 0x200] = 0
            mem[base + e1 - 0x200] = rgen.EBAND[W & 3]
            state[j] = e1
            out.append((j, e1, rgen.EBAND[W & 3]))
        return out

    state = {0: 0, 1: 0, 2: 0}
    mem = bytearray(0x280)
    allbad = 0
    worst_drum = 0
    hdrs, streams = [], []
    for rnd in (0, 1):
        hdrs, streams = [], []
        for k in range(NPIC):
            e, segs, vals, prep, st = encs[k]
            pr = prep_apply(state, prep, mem)
            b = bytes_of(e, lambda nm: fake[nm])
            lines = run_stream(k, b, vals, codes_back)
            fixes = line_fixes(k, b, vals, codes_back)
            got = [show(mem, v[1], v[2], v[3], None) for v in vals[:2]]   # lines 0, 1: from the header
            for s in range(2, 256):                      # line s's fix (its routine) before line s shows
                for a, v in fixes.get(s, ()):
                    mem[a - 0x200] = v
                got.append(show(mem, *lines[s]))
            w = want(k)
            bad = [s for s in range(256) if got[s] != w[s]]
            if bad:
                allbad += 1
                print(f"  round {rnd} picture {k}: lines {bad[:8]} differ ({len(bad)})")
            ends = slot_ends(mem)
            if pr:
                state.update({0: ends[0], 1: ends[1]})
            assert state == ends, (k, state, ends)
            ndrum = sum(1 for s in range(2, 256) if not is_setup_line(st, s))
            worst_drum = max(worst_drum, 311 - ndrum)
            hdrs.append((vals, pr, (ends[0], ends[1]) if pr else None, segs, 311 - ndrum))
            streams.append(e)
    nb = sum(len(e.b) for e in streams)
    nrt = len(rts)
    print(f"  {NPIC} pictures, twice round: {'all equal the model' if not allbad else f'{allbad} differ'}; streams {nb} bytes; "
          f"routines {nrt} (tips A {len(acts[0])}, B {len(acts[1])}); codes A {len(codes[0])}, B {len(codes[1])}; "
          f"the border's drum copies at most {worst_drum}")
    if allbad:
        raise SystemExit(1)
    if outdir:
        emit(outdir, rts, codes, cidx, streams, hdrs)


def is_setup_line(st, s):
    return any(a == s for kd, a, n, info in st)


def slot_ends(mem):
    st = {}
    for j, base in ((0, REGA), (1, REGB), (2, REGC)):
        e = 0
        while e < 88 and mem[base - 0x200 + e] == 0xF0:
            e += 1
        st[j] = e
    return st


def line_fixes(k, b, vals, codes_back):
    """the tips' writes, by the line whose routine makes them"""
    fx = {}
    p = [0]

    def take(n):
        v = b[p[0]:p[0] + n]
        p[0] += n
        return v
    line = 2
    lo, hi = take(2)
    name = ADDR_BACK[lo | hi << 8]
    while name != "WEND":
        base = name.rstrip("_ps") if name not in ("TS_A", "TS_B") else name
        if base == "K":
            n, _ = take(2)
            line += n
        elif base in ("LT", "RT"):
            n = take(10)[7]
            line += n
        elif base in ("S0", "SW"):
            n, _ = take(2)
            take(n * (4 if base == "SW" else 2))
            line += n
        else:
            _, _, _, _, pa, pb = take(6)
            line += 1
            ptr = [pa, pb]
            nxt = 1 if name == "TS_A" else 0
            if nxt == 1:
                c1, c2 = take(2)
            else:
                (c1,) = take(1)
            while True:
                act = codes_back[nxt][c1]
                if isinstance(act, str):
                    name = act
                    break
                dD, sc, de, w3 = act
                ptr[nxt] = (ptr[nxt] + de) & 255
                a0 = (2 + nxt) << 8 | ptr[nxt]
                w = [(a0, rgen.EBAND[w3])]
                for q in range(1, abs(de) + 1):
                    w.append((a0 - q if de > 0 else a0 + q, 0xF0 if de > 0 else 0))
                fx[line] = w
                line += 1
                if nxt == 0:
                    c1, c2 = take(2)
                    nxt = 1
                else:
                    c1, nxt = c2, 0
            continue
        lo, hi = take(2)
        name = ADDR_BACK[lo | hi << 8]
    assert line == 256, (k, line)
    return fx


def emit(outdir, rts, codes, cidx, streams, hdrs):
    outdir.mkdir(parents=True, exist_ok=True)
    k = []
    k.append("; generated by poc/wipe/kgen.py: the wipe's line routines and their code tables")
    k.append(f"W_REGA  equ 0x{REGA:03X}                       ; the slots' first bytes in the rows")
    k.append(f"W_REGB  equ 0x{REGB:03X}")
    k.append(f"W_REGC  equ 0x{REGC:03X}")
    k.append("        align 256")
    for nm in ("TA_HI", "TA_LO", "TA_SC", "TB_SC", "TB_LO", "TB_HI"):
        j = 0 if nm.startswith("TA") else 1
        part = nm[3:]
        k.append(f"{nm}:")
        back = {v: a for a, v in cidx[j].items()}
        row = []
        for c in range(256):
            act = back.get(c)
            if act is None:
                row.append("0")
            elif isinstance(act, str):
                row.append({"LO": f"({lab(act)})&255", "HI": f"({lab(act)})>>8", "SC": "0x80"}[part])
            else:
                dD, sc, de, w3 = act
                nm2 = tname(j, dD, de, w3)
                row.append({"LO": f"({nm2})&255", "HI": f"({nm2})>>8", "SC": str(sc)}[part])
        for q in range(0, 256, 16):
            k.append("        defb " + ",".join(row[q:q + 16]))
    for r in rts:
        k.append(r.text())
    (outdir / "wpkern.inc").write_text("\n".join(k) + "\n")
    # the data: the directory (11 bytes a picture: wframe.inc's wwork), the slots' preps, the streams
    d = ["; generated by poc/wipe/kgen.py: the wipe's pictures", "wdir:"]
    for i, (vals, pr, ends, segs, nrem) in enumerate(hdrs):
        v0, v1 = vals[0], vals[1]
        sw = [a for kd, a, n, info in segs if kd == "SW"]
        pages = (v0[1] & 1) | (v1[1] & 1) << 1
        d.append(f"        defw wst{i}")
        d.append(f"        defb {v0[2]},{v0[3]},{v1[2]},{v1[3]},{pages},{sw[0] if sw else 0},{nrem}")
        d.append(f"        defw {f'wpr{i}' if pr else 0}")
    for i, (vals, pr, ends, segs, nrem) in enumerate(hdrs):
        if pr:
            d.append(f"wpr{i}:  defb {len(pr)}," + ",".join(f"{j},{e},{edge}" for j, e, edge in pr) + f",{ends[0]},{ends[1]}")
    for i, e in enumerate(streams):
        d.append(f"wst{i}:")
        row = []
        for x in e.b:
            if isinstance(x, int):
                row.append(str(x))
            elif x[0] == "lo":
                row.append(f"({lab(x[1])})&255")
            elif x[0] == "hi":
                row.append(f"({lab(x[1])})>>8")
            else:
                row.append(str(cidx[x[1]][x[2]]))
        for q in range(0, len(row), 16):
            d.append("        defb " + ",".join(row[q:q + 16]))
    (outdir / "wpdata.inc").write_text("\n".join(d) + "\n")


if __name__ == "__main__":
    main()
