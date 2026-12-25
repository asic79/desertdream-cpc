"""crgen.py OUT: the credits' tables for crpart.inc, checked against the model (credits.py): every line the Z80 draws, for two loops
of the text, as the model's picture.

On the Plus (mode 2, 88-byte rows, the original's hires pixel x at byte 2 + x // 8): a display line of the original is two rows of its
bitmap, two planes, four colours; mode 2 has two, so a pixel is lit when exactly one of the two is (0xFFF, 0xBBB lit; 0x777, both,
black: the nearest of black and white).  The text's glyphs never overlap, so each glyph's line j is a 16-bit pattern (its rows 2j xor
2j + 1) ORed in at the glyph's x.

The Z80's tape: step n's new line (the original's display line 279 at step n) from a cursor (li, p): text line li, its line p; a line
lasts 20 steps (13 drawn, 7 black), empty 10, the picture (the port's addition: crpic.py) H, its line p from its runs.

Out:
- crdata.inc (page 17, with the code): the glyphs' widths and patterns; the copy list (the RAM's tables, from block 0's free room); the
  sprites' palette.
- RAM at CRTXT (copied in by the copy list, a piece a frame from the entry): crlin (a word a text line: its bytes' address, 0 empty,
  1 the picture), the lines' bytes, crpix (the picture's lines' addresses; crpchk in page 17: the line each page's lines start at).
- block 0's free room (crlay.txt: page, offset, file for tools/build_welcome.sh): the RAM's pieces, the picture's lines (runs: a byte
  skip << 4 | count then the count's bytes; 0xFF ends; skip at most 14, 0xF0 skips 15), the sprites' stream (a byte (count - 1) << 3
  | pen; never across a sprite's 256 pixels).
"""
import sys, pathlib

HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE))
import credits as C
import crpic

CSTEP0 = 11743                  # the model's step 0 at this tick and the next (fitted to the recording: credits.py's steps(count0=1))
CEN = 11737                     # the logo's border of this tick hands over (its frames black from 11737)
XB = 2                          # the original's x 0 at the row's byte 2 (the floor's place: same DIW and DDF)
PB0 = XB + crpic.PX // 8        # the picture's first byte in a row
CRTXT = 0xB350                  # the RAM's tables: the bars' old room (their IM 2 table, records), past the SID's list (0xB300) and the
                                # variables the tune still uses (bars.asm's BVARS, 0xB330 to b_dma2 at 0xB340)
CRTXTE = 0xC000
PIECE = 520                     # a copy's most bytes (a frame: the banks' clear runs too)
MARGIN = 8                      # after another's data in a page
FREE0 = {}                      # (lgen.py's: block 0's free room, before the logo's pieces: 19, 21, 29, 31; main, poc/disk2/rooms.py)
TUNEP = (18, 20, 22, 23, 24, 26, 27, 28)                       # the tune's pages with room after it (page<n>.bin)
SX0 = 16 + crpic.PX + crpic.SQX  # the square's left (sprite X: mode 2 pixels from the screen's left, the row's byte 0)


def glyphs():
    """the glyphs the text uses: index 0 the space; {char: index}, widths, patterns [13][n] (16 bits, bit 15 leftmost)"""
    lines, font, off, wid = C.xtables()
    used = sorted({c for s in lines if s != C.PIC for c in s} - {0x20})
    order = [0x20] + used
    idx = {c: i for i, c in enumerate(order)}
    pats = [[0] * len(order) for _ in range(13)]
    for c in used:
        o = off[c] // 2
        assert not any(font[r][o + 1] for r in range(26)), chr(c)  # (the spread font: the second word empty)
        for j in range(13):
            pats[j][idx[c]] = int(font[2 * j][o]) ^ int(font[2 * j + 1][o])
    return idx, [wid[c] for c in order], pats


def tape():
    """the text lines as the Z80 has them: [(b0, s0, [glyph indices]), None (empty) or PIC]"""
    lines, font, off, wid = C.xtables()
    idx = glyphs()[0]
    out = []
    for s in lines:
        if s == C.PIC or not s:
            out.append(s or None)
            continue
        x = 0x160 - sum(wid[c] for c in s) // 2
        out.append((XB + (x >> 3), x & 7, [idx[c] for c in s]))
    return out


def picline(j):
    buf = bytearray(88)
    buf[PB0:PB0 + crpic.TW // 8] = crpic.load()[0][j]
    return bytes(buf)


def draw(li, j):
    """the Z80's line: text line li's line j as 88 bytes (crender's way)"""
    if tape()[li] == C.PIC:
        return picline(j)
    idx, w, pats = glyphs()
    b, s, gl = tape()[li]
    buf = bytearray(88)
    for g in gl:
        if g:
            v = pats[j][g] << 8 >> s
            buf[b] |= v >> 16
            buf[b + 1] |= (v >> 8) & 255
            buf[b + 2] |= v & 255
        s += w[g]
        b += s >> 3
        s &= 7
    return bytes(buf)


def period(li):
    e = tape()[li]
    return crpic.H if e == C.PIC else 20 if e is not None else 10


def mode2(row):
    """an original display line (colour indices, 704) as the Plus's 88 bytes"""
    out = bytearray(88)
    for x, c in enumerate(row):
        if c in (1, 2):
            out[XB + (x >> 3)] |= 0x80 >> (x & 7)
    return bytes(out)


def check(nsteps):
    """the Z80's tape against the model's line 279, step by step; (li0, p0)"""
    want = [mode2(C.picture(bm)[279]) for bm in C.steps(nsteps)]
    li0, p0 = len(tape()) - 1, period(len(tape()) - 1) - 2          # (the model draws its first line at step 0: on line 279 at 2)
    li, p = li0, p0
    for n in range(nsteps):
        e = tape()[li]
        got = draw(li, p) if e == C.PIC or (e is not None and p < 13) else bytes(88)
        assert got == want[n], (n, li, p)
        p += 1
        if p == period(li):
            p, li = 0, (li + 1) % len(tape())
    return li0, p0


def runs(line):
    """a picture line's runs from byte PB0 (gaps of 2 zeros or less inside a run), as the Z80 reads them"""
    nz = [k for k, v in enumerate(line) if v]
    out, pos, k = bytearray(), PB0, 0
    while k < len(nz):
        j = k
        while j + 1 < len(nz) and nz[j + 1] - nz[j] <= 3:
            j += 1
        a, e = nz[k], nz[j] + 1
        while a - pos >= 15:
            out.append(0xF0)
            pos += 15
        while a < e:
            n = min(15, e - a)
            out += bytes(((a - pos) << 4 | n,)) + bytes(line[a:a + n])
            a = pos = a + n
        k = j + 1
    return bytes(out + b"\xFF")


def unruns(d):
    """runs() back to 88 bytes (crpicl's way)"""
    buf, pos, i = bytearray(88), PB0, 0
    while d[i] != 0xFF:
        pos += d[i] >> 4
        n = d[i] & 15
        buf[pos:pos + n] = d[i + 1:i + 1 + n]
        pos, i = pos + n, i + 1 + n
    return bytes(buf)


def sprite_stream():
    """the 16 sprites' pixels (sprite 4i + j: the square's rows 16i.., columns 16j..; 0 past it): (count, pen) runs"""
    sq = crpic.load()[1]
    out = bytearray()
    for n in range(16):
        i, j = divmod(n, 4)
        px = [sq[16 * i + y][16 * j + x] if 16 * i + y < crpic.SQH and 16 * j + x < crpic.SQW else 0
              for y in range(16) for x in range(16)]
        k = 0
        while k < 256:
            e = k
            while e < 256 and e - k < 32 and px[e] == px[k]:
                e += 1
            assert px[k] < 8
            out.append((e - k - 1) << 3 | px[k])
            k = e
    return bytes(out)


def rooms(out):
    """block 0's free room: {page: [start, end]} (end exclusive)"""
    r = {}
    for pg in TUNEP:
        r[pg] = [len((out / f"page{pg}.bin").read_bytes()) + MARGIN, 0x4000]
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "disk2"))
    import rooms as d2rooms
    top = d2rooms.top(out)                                          # (single cart: the welcome strip at the top of one)
    for pg, a in FREE0.items():
        lp = out / f"l0p{pg}.bin"
        r[pg] = [a + (len(lp.read_bytes()) if lp.exists() else 0) + MARGIN, top.get(pg, 0x4000)]
    return r


def emit(out):
    idx, w, pats = glyphs()
    tp = tape()
    li0, p0 = len(tp) - 1, period(len(tp) - 1) - 2                  # (check()'s: run with numpy, tools/test_credits.py)
    if C.np is not None:
        assert check(2 * C.cycle() + 40) == (li0, p0)
    room = rooms(out)
    placed = {}                                                     # page: [(offset, bytes)]

    def put(data, pg):
        a = room[pg][0]
        assert a + len(data) <= room[pg][1], (pg, len(data))
        placed.setdefault(pg, []).append((a, data))
        room[pg][0] += len(data)
        return 0xC000 + a

    def fit(n):
        """the page with the least room that holds n bytes"""
        ok = [pg for pg in room if room[pg][1] - room[pg][0] >= n]
        assert ok, n
        return min(ok, key=lambda pg: room[pg][1] - room[pg][0])

    sps = sprite_stream()
    spg = fit(len(sps))
    spa = put(sps, spg)
    pix = []                                                        # the picture's lines, in order, each whole in one page
    for j in range(crpic.H):
        d = runs(picline(j))
        assert unruns(d) == picline(j), j
        pg = fit(len(d)) if not pix or room[pix[-1][0]][1] - room[pix[-1][0]][0] < len(d) else pix[-1][0]
        pix.append((pg, put(d, pg)))
    # the RAM's tables
    texts, at = [], CRTXT + 2 * len(tp)
    lin = []
    for e in tp:
        if e is None:
            lin.append(0)
        elif e == C.PIC:
            lin.append(1)
        else:
            b = bytes((e[0], e[1])) + bytes(e[2]) + b"\xFF"
            lin.append(at)
            texts.append(b)
            at += len(b)
    crpix = at
    ram = b"".join(v.to_bytes(2, "little") for v in lin) + b"".join(texts)
    ram += b"".join(a.to_bytes(2, "little") for pg, a in pix)
    chunks = [(j, pg) for j, (pg, a) in enumerate(pix) if j == 0 or pix[j - 1][0] != pg]
    assert CRTXT + len(ram) <= CRTXTE, hex(CRTXT + len(ram))
    copies, k = [], 0
    while k < len(ram):
        need = min(PIECE, len(ram) - k)                             # (single cart: the fullest page that holds a piece, so the
        ok = [p for p in room if room[p][1] - room[p][0] >= need]   # empty ones stay empty and share a page of the cart)
        pg = min(ok, key=lambda p: room[p][1] - room[p][0]) if ok else max(room, key=lambda p: room[p][1] - room[p][0])
        n = min(PIECE, len(ram) - k, room[pg][1] - room[pg][0])
        assert n > 0
        copies.append((pg, put(ram[k:k + n], pg), CRTXT + k, n))
        k += n
    lay = []
    for pg, items in sorted(placed.items()):
        merged = []
        for a, d in sorted(items):
            if merged and merged[-1][0] + len(merged[-1][1]) == a:
                merged[-1] = (merged[-1][0], merged[-1][1] + d)
            else:
                merged.append((a, d))
        for a, d in merged:
            f = f"crp{pg}_{a}.bin"
            (out / f).write_bytes(d)
            lay.append(f"{pg} {a} {f}")
    (out / "crlay.txt").write_text("\n".join(lay) + "\n")
    pal = crpic.load()[2]
    t = ["; crgen.py: the credits' tables (crpart.inc's): the glyphs' widths, their 13 lines' patterns (big-endian 16 bits,",
         "; bit 15 the leftmost pixel; glyph 0 the space); the copy list (page, source, destination, length; 0 ends); the sprites' pens",
         f"crng    equ {len(w)}",
         "crwid:  defb " + ",".join(str(v) for v in w),
         "        assert crwid/256 == (crwid+crng-1)/256",
         "crpat:"]
    for j in range(13):
        t.append("        defb " + ",".join(f"{pats[j][g] >> 8},{pats[j][g] & 255}" for g in range(len(w))))
    t.append("crcpl:")
    for pg, src, dst, n in copies:
        t.append(f"        defb 0x80+PG0_{pg} : defw 0x{src:04X},0x{dst:04X},{n}")
    t.append("        defb 0")
    t.append("crpchk: defb " + ",".join(f"{j},0x80+PG0_{pg}" for j, pg in chunks) + ",255   ; the picture's pages: from line, page")
    t.append("crspal: defw " + ",".join(f"0x{(c >> 4 & 15) << 8 | (c >> 8 & 15) << 4 | (c & 15):04X}" for c in pal))
    t.append(f"CRSPALN equ {len(pal)}")
    (out / "crdata.inc").write_text("\n".join(t) + "\n")
    g = [f"CSTEP0  equ {CSTEP0}", f"CEN     equ {CEN}", f"CRNL    equ {len(tp)}", f"CRLI0   equ {li0}", f"CRP0    equ {p0}",
         f"CRTXT   equ 0x{CRTXT:04X}", f"crlin   equ CRTXT", f"CRPIX   equ 0x{crpix:04X}", f"CRPH    equ {crpic.H}",
         f"CRPB0   equ {PB0}", f"CRSPG   equ 0x80+PG0_{spg}", f"CRSPA   equ 0x{spa:04X}", f"CRSX0   equ {SX0}",
         f"CRSQY   equ {crpic.SQY}", f"CRSQH   equ {crpic.SQH}"]
    (out / "crgen.inc").write_text("\n".join(g) + "\n")
    return li0, p0, len(ram), len(sps), sum(len(runs(picline(j))) for j in range(crpic.H)), copies, room


if __name__ == '__main__':
    out = pathlib.Path(sys.argv[1])
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "disk2"))
    import rooms as d2rooms
    FREE0.update(d2rooms.free0(out))
    TUNEP = ()                                  # (all in FREE0: after the logo's copies)
    out.mkdir(parents=True, exist_ok=True)
    li0, p0, nram, nsp, npic, copies, room = emit(out)
    print(f"glyphs {len(glyphs()[1])}; RAM tables {nram} bytes in {len(copies)} pieces; picture {npic}; sprites {nsp}; "
          f"cursor at step 0: line {li0}, {p0}; room left {sum(e - a for a, e in room.values())}")
