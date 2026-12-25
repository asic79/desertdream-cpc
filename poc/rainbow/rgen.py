"""rgen.py: the rainbow cube's tables and generated code (README.md, port.py).  python3 rgen.py OUT

Out:
  rtab.bin   the tables, 16 KB: a cart page at RTAB (0xC000: the upper ROM)
  rtab.inc   their addresses and the constants
  rkern.inc  the ramp's raster interrupts: rq0 to rq19 (line RQ0 + 6q: the pens of rows 3q + 5 to 3q + 7), rbot (line
             RBLINE: the next frame's tick and picture, the pens of rows 0 to 4)
  rcorn.inc  the 8 corners (from the axes, rax) projected to rpt
Tables (each 256-aligned):
  S8      1024: the 8-bit sine + 128 (port.S8)
  QL/QH   512 each: floor(n * n / 4) for n = index - 256 (a * b = Q[a' + b'] - Q[a' - b' + 256], a' = a + 128)
  DZL/DZH 512 each: (v * ZK) >> 8 for v = index - 256 (the depth of an axis sum)
  PK0/1/2 256 each: 2 K v, three bytes (the projection's numerator)
  RAMPC   11 x 64 words: the ramp's colour of shade s on row j (the ASIC's G << 8 | R << 4 | B), 128 bytes a shade
  PENS    3 x 64: slot s's pen on row j (port.pen)
  FEDGE   6 x 4 x 3: each face's edges in its order: the edge (0 to 11), its first corner, its second
  ZTAB    a word a picture (M0 ...): the distance
  ZVT     a word a picture: the face test's bound, 38100 // z + 1 (port.visible)
  SHD     3 bytes a picture: slot s's two faces' shades (face 2 (s - 1) low, 2 (s - 1) + 1 high)"""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import cube  # noqa: E402
import port  # noqa: E402

RTAB = 0xC000                   # the tables: the upper ROM
RQ0 = 70                        # rq0's raster line (PRI); then every 6 lines (a handler sets 3 rows: row r + 2's pens are row
NQ = 20                         # r - 3's, shown by line RQ0 + 6q - 1; row r shows from RQ0 + 6q + 4)
RBLINE = 200                    # rbot's: after the grid's last line (191)
RTLINE = 52                     # rqtop's: above the grid's first line (64)
PENR = 0x6422                   # sprite pen 1


def palw(c):
    return ((c >> 4) & 15) << 8 | ((c >> 8) & 15) << 4 | (c & 15)


def pen_addr(slot, j):
    return PENR + 2 * (port.pen(slot, j) - 1)


def edges():
    """each face's directed edges [(edge 0 to 11, a, b)]"""
    ids, fe = {}, []
    for f in cube.FACES:
        row = []
        for k in range(4):
            a, b = f[k], f[(k + 1) % 4]
            row.append((ids.setdefault(tuple(sorted((a, b))), len(ids)), a, b))
        fe.append(row)
    assert len(ids) == 12
    return fe


def tables(out, pics):
    tab, sym = bytearray(), {}

    def put(name, data, align=256):
        while len(tab) % align:
            tab.append(0)
        sym[name] = RTAB + len(tab)
        tab.extend(data)

    put("S8", bytes((v + 128) & 255 for v in port.S8))
    q = [((i - 256) ** 2) // 4 for i in range(512)]
    put("QL", bytes(v & 255 for v in q))
    put("QH", bytes(v >> 8 for v in q))
    dz = [((i - 256) * port.ZK) >> 8 for i in range(512)]
    put("DZL", bytes(v & 255 for v in dz))
    put("DZH", bytes((v >> 8) & 255 for v in dz))
    pk = [2 * port.K * v for v in range(256)]
    put("PK0", bytes(v & 255 for v in pk))
    put("PK1", bytes((v >> 8) & 255 for v in pk))
    put("PK2", bytes(v >> 16 for v in pk))
    ramp = bytearray()
    for sh in range(11):
        for j in range(port.N):
            w = palw(port.ramp(sh, j))
            ramp += bytes((w & 255, w >> 8))
    put("RAMPC", ramp)
    put("PENS", bytes(port.pen(s, j) for s in (1, 2, 3) for j in range(port.N)))
    put("FEDGE", bytes(v for row in edges() for e in row for v in e))
    z = bytearray()
    for pic in pics:
        v = port.FRAMES[pic["k"] - 1]["z"]
        z += bytes((v & 255, v >> 8))
    put("ZTAB", z)
    put("ZVT", bytes(v for pic in pics for v in (38100 // port.FRAMES[pic["k"] - 1]["z"] + 1, 0)))
    sh = [pic["shades"] for pic in pics]
    put("SHD", bytes(v for s in sh for v in (s[0] | s[1] << 4, s[2] | s[3] << 4, s[4] | s[5] << 4)))
    assert len(tab) <= 0x4000, hex(len(tab))
    (out / "rtab.bin").write_bytes(tab + bytes(0x4000 - len(tab)))
    with open(out / "rtab.inc", "w") as f:
        f.write("; rgen.py: the tables' addresses and the constants\n")
        for k, v in sym.items():
            f.write(f"{k:<7} equ 0x{v:04X}\n")
        f.write("RM0     equ 0\n")
        f.write(f"RM1     equ {port.NPIC}\n")
        f.write(f"RTP0    equ {port.TP0}\n")
        f.write(f"RPERM   equ {port.PER}\n")
        f.write(f"RDA0    equ {4 * port.PER}\nRDA1    equ {5 * port.PER}\nRDA2    equ {-6 * port.PER}\n")   # the angles' steps a picture
        f.write(f"RQ0     equ {RQ0}\n")
        f.write(f"RBLINE  equ {RBLINE}\n")
        f.write(f"RTLINE  equ {RTLINE}\n")
        f.write(f"RTEND   equ 0x{RTAB + len(tab):04X}\n")


def kern(out):
    """the ramp's handlers.  Each: the three slots' running pointers (rp1 to rp3, a word a row) to the pens of its rows"""
    w = []
    assert 3 * NQ + 5 >= port.N > 3 * NQ + 2 and RQ0 + 6 * NQ < RBLINE
    for qq in range(NQ):
        rows = [r for r in (3 * qq + 5, 3 * qq + 6, 3 * qq + 7) if r < port.N]
        nxt, line = (f"rq{qq + 1}", f"RQ0+{6 * (qq + 1)}") if qq < NQ - 1 else ("rbot", "RBLINE")
        w.append(f"rq{qq}:   ld a,{line}\n        ld (ASIC_PRI),a\n")     # the next line first: a late start still catches it
        w.append(f"        push hl\n        ld hl,{nxt}\n        ld (rjump+1),hl\n        ld (rspsv),sp\n")
        for s in (1, 2, 3):
            w.append(f"        ld sp,(rp{s})\n")
            for r in rows:
                w.append(f"        pop hl\n        ld (0x{pen_addr(s, r):04X}),hl\n")
            w.append(f"        ld (rp{s}),sp\n")
        w.append("        ld sp,(rspsv)\n")
        w.append(f"        ld a,{3 * qq + 3}\n        ld (rbeam),a\n")
        w.append("        pop hl\n        jp rqend\n")
    # rbot: the tick; at the picture's tick its colours; rows 0 to 4's pens; rqtop next
    w.append("rbot:   push hl\n        push de\n        RBTICK\n        ld (rtick),hl\n")
    w.append("        ld a,0xC0\n        ld (rbeam),a\n")          # (below the grid: rqtop sets 0)
    w.append("        ld de,(rnewt)\n        or a\n        sbc hl,de\n        jr nz,1F\n")
    for s in (1, 2, 3):
        w.append(f"        ld hl,(rn{s})\n        ld (rc{s}),hl\n")
    w.append("        ld hl,(rnextm)\n        ld (rshowm),hl\n")
    w.append("1:      ld (rspsv),sp\n")
    for s in (1, 2, 3):
        w.append(f"        ld sp,(rc{s})\n")
        for r in range(5):
            w.append(f"        pop hl\n        ld (0x{pen_addr(s, r):04X}),hl\n")
        w.append(f"        ld (rp{s}),sp\n")
    w.append("        ld sp,(rspsv)\n")
    w.append("        ld hl,rqtop\n        ld (rjump+1),hl\n        RBEND\n")
    w.append("        pop de\n        pop hl\n        jp rqend\n")
    # rqtop (line RTLINE, the next frame): the beam about to show row 0 (rbeam 0); rq0 next
    w.append("rqtop:  ld a,RQ0\n        ld (ASIC_PRI),a\n        push hl\n        ld hl,rq0\n        ld (rjump+1),hl\n"
             "        xor a\n        ld (rbeam),a\n        pop hl\n        jp rqend\n")
    (out / "rkern.inc").write_text("; rgen.py: the ramp's raster interrupts\n" + "".join(w))


def corn(out):
    """the corners: v = +-ax +-ay +-az (words at rax: ax0 ax1 ax2 ay0 ... az2); d = z + DZ(v2); x, y = rproj(v0), rproj(v1)"""
    w = []
    for c, sg in enumerate(port.SIGNS):
        for i in (2, 0, 1):
            w.append("        ld hl,0\n")
            for axis in range(3):
                w.append(f"        ld de,(rax+{2 * (3 * axis + i)})\n")
                w.append("        add hl,de\n" if sg[axis] > 0 else "        or a\n        sbc hl,de\n")
            if i == 2:
                w.append("        call rdz\n        ld hl,(rz)\n        add hl,de\n        ld (rd),hl\n")
            else:
                w.append(f"        ld de,(rd)\n        call rproj\n        ld (rpt+{4 * c + 2 * i}),hl\n")
    (out / "rcorn.inc").write_text("; rgen.py: the corners\n" + "".join(w))


def main(out):
    out = pathlib.Path(out)
    pics = port.pictures()
    tables(out, pics)
    kern(out)
    corn(out)


if __name__ == "__main__":
    main(sys.argv[1])
