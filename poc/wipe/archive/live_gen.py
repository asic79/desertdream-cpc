#!/usr/bin/env python3
"""The wipe's data for the live drawing (wipe.asm): the screens' row addresses, the edge bytes, each shown picture's band as two
edges stepped row by row.

The wipe's screens are as the bars' window: 45 words a line, word 0 under the border (SSCR bit 7), 32 rows of 8 lines, mode 1;
no line crosses a bank's end:
    A: MA 0x0DE4: bank 0 from 0x3C8 of each 2 KB (rows 0 to 11), then bank 1 from 0 (rows 12 to 31)
    B: MA 0x3C22: bank 3 from 0x44 (rows 0 to 21), then bank 0 from 0 (rows 22 to 31: to 0x383, short of A's 0x3C8)
Column c of a line is its byte c (0 and 1: the hidden word); pixel x is in column 2 + x // 4.

The band of picture k (wipe.py's model, its rows 13 to 268 as window lines 0 to 255): in each line one span of pixels L..R.  An
edge position is a word x16 = column << 8 | (pixel in byte) << 6.  From the first line, each next line adds q16 or q16 + 64
(a segment's q, one bit a line).  Pens: 1 the band, the background 2 in strip 0 (lines 192 to 255), 3 in strip 1 (128 to 191),
0 above; a strip swept (wipe.asm turns its pen, or for strip 2 the sprites) is not drawn again.

    live_gen.py OUT [STEP]       OUT/wtab.inc (the tables, page-aligned), OUT/wpics.inc (the pictures), OUT/wspans.pickle
"""
import pathlib
import pickle
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))           # wipe.py
import wipe  # noqa: E402

SWEEP = (23, 48, 73)                    # strip j turns band colour with picture SWEEP[j] (its 24th)
BGPEN = (2, 3, 0, 0)                    # strip j's background pen (strip 3: the top 64 lines, never swept)
MAA, MAB = 0x0DE4, 0x3C22
COLS = 90


def strip(s):
    return (255 - s) // 64


def limit(k):
    """the lines drawn for picture k: 0 to limit - 1 (the swept strips are at the bottom)"""
    return 256 - 64 * sum(1 for j in range(3) if k >= SWEEP[j])


def rowaddr(s, screen):
    if screen == 0:
        o = (s >> 3) * COLS + 968
        return (0x0000 if o < 2048 else 0x4000 - 2048) + (s & 7) * 0x800 + o
    o = (s >> 3) * COLS + 68
    return (0xC000 if o < 2048 else 0x0000 - 2048) + (s & 7) * 0x800 + o


def penbyte(pens):
    """4 pixels' pens -> the mode 1 byte"""
    v = 0
    for q, p in enumerate(pens):
        v |= (p & 1) << (7 - q) | (p >> 1) << (3 - q)
    return v


def edge(bg, lo, hi):
    """a byte whose pixels lo..hi are band, the rest background"""
    return penbyte([1 if lo <= q <= hi else bg for q in range(4)])


def x16(x):
    c = 2 + x // 4
    return c << 8 | (x & 3) << 6


def spans(k):
    t, a, y, m, _ = wipe.timeline()[k]
    p = wipe.picture(a, y, m)
    out = []
    for r in range(wipe.TOP, wipe.H):
        xs = [x for x in range(352) if p[r * 44 + x // 8] >> (7 - x % 8) & 1]
        if xs:
            assert xs[-1] - xs[0] + 1 == len(xs)
        out.append((xs[0], xs[-1]) if xs else None)
    return out


def picture_record(k, sp):
    lim = limit(k)
    rows = [s for s in range(lim) if sp[s] is not None]
    if not rows:                                        # (the sweep's last, flat in its strip, swept by its pen)
        return [0, 0, lim & 255]
    s0, n = rows[0], len(rows)
    assert rows == list(range(s0, s0 + n))
    xl = [x16(sp[s][0]) for s in rows]
    xr = [x16(sp[s][1]) for s in rows]
    out = [s0, n, lim & 255, xl[0] & 255, xl[0] >> 8, xr[0] & 255, xr[0] >> 8]
    dl = [xl[i + 1] - xl[i] for i in range(n - 1)]
    dr = [xr[i + 1] - xr[i] for i in range(n - 1)]
    i = 0
    while i < n - 1:                                    # segments: both edges' steps in {q, q + 64}
        ql, qr = min(dl[i], dl[i] - 64 * 0), min(dr[i], dr[i])
        lo_l, hi_l, lo_r, hi_r = dl[i], dl[i], dr[i], dr[i]
        j = i
        while j + 1 < n - 1 and j + 1 - i < 252:
            a, b = dl[j + 1], dr[j + 1]
            if max(hi_l, a) - min(lo_l, a) > 64 or max(hi_r, b) - min(lo_r, b) > 64:
                break
            lo_l, hi_l, lo_r, hi_r = min(lo_l, a), max(hi_l, a), min(lo_r, b), max(hi_r, b)
            j += 1
        cnt = j - i + 1
        ql, qr = lo_l, lo_r
        out += [cnt, ql & 255, (ql >> 8) & 255, (ql + 64) & 255, ((ql + 64) >> 8) & 255,
                qr & 255, (qr >> 8) & 255, (qr + 64) & 255, ((qr + 64) >> 8) & 255]
        bits = []
        for r in range(i, j + 1):
            assert dl[r] - ql in (0, 64) and dr[r] - qr in (0, 64)
            bits += [(dl[r] - ql) // 64, (dr[r] - qr) // 64]
        bits += [0] * (-len(bits) % 8)
        out += [sum(b << (7 - q) for q, b in enumerate(bits[o:o + 8])) for o in range(0, len(bits), 8)]
        i = j + 1
    return out


def db(bs):
    return "".join("        defb " + ",".join(str(b) for b in bs[o:o + 24]) + "\n" for o in range(0, len(bs), 24))


def main():
    out = pathlib.Path(sys.argv[1])
    step = int(sys.argv[2]) if len(sys.argv) > 2 else 2
    cache = out / "wspans.pickle"
    allsp = pickle.loads(cache.read_bytes()) if cache.exists() else {}
    shown = list(range(0, 100, step))
    for k in shown:
        if k not in allsp:
            allsp[k] = spans(k)
    cache.write_bytes(pickle.dumps(allsp))
    # the tables, each a 256-byte page: rows' addresses (A low, A high, B low, B high); the edges by x16's low byte | bg select
    # (0: pen 0, 1: pen 2, 2: pen 3): the left edge, the right; both in one byte: (left's pixel << 6 | right's << 4 | select)
    sel = {0: 0, 2: 1, 3: 2}
    t = [[rowaddr(s, 0) & 255 for s in range(256)], [rowaddr(s, 0) >> 8 for s in range(256)],
         [rowaddr(s, 1) & 255 for s in range(256)], [rowaddr(s, 1) >> 8 for s in range(256)]]
    el, er, e2 = [0] * 256, [0] * 256, [0] * 256
    for bg, v in sel.items():
        for p in range(4):
            el[p << 6 | v] = edge(bg, p, 3)
            er[p << 6 | v] = edge(bg, 0, p)
            for p2 in range(4):
                e2[p << 6 | p2 << 4 | v] = edge(bg, p, p2)
    t += [el, er, e2]
    (out / "wtab.inc").write_text("; generated by poc/wipe/gen.py: the wipe's tables, each 256 bytes (wtab: page-aligned)\n"
                                  "wtrA0:\n" + db(t[0]) + "wtrA1:\n" + db(t[1]) + "wtrB0:\n" + db(t[2]) + "wtrB1:\n" + db(t[3]) +
                                  "wtel:\n" + db(el) + "wter:\n" + db(er) + "wte2:\n" + db(e2))
    recs, size = [], 0
    for k in shown:
        r = picture_record(k, allsp[k])
        recs.append(r)
        size += len(r)
    (out / "wpics.inc").write_text(
        f"; generated by poc/wipe/gen.py: the shown pictures (every {step}th), each: first line, lines, the lines drawn (0: 256),\n"
        "; the first line's left and right x16; then segments: lines, qL, qL + 64, qR, qR + 64, a bit pair a line (L, R)\n"
        f"WNPIC   equ {len(shown)}\nWSTEP   equ {step}\nwpdir:\n" +
        "".join(f"        defw wp{i}\n" for i in range(len(shown))) +
        "".join(f"wp{i}:   ; picture {k}\n" + db(r) for i, (k, r) in enumerate(zip(shown, recs))))
    print(f"  the wipe: {len(shown)} pictures (every {step}th), {size} bytes of edges")


if __name__ == "__main__":
    main()
