#!/usr/bin/env python3
"""Part 2's tenth scene: out of a flash the unicorn medal, 16 inks, that at last goes white.  medal.py OUT PAGE: the page with the picture and its
inks at each time (fades.txt, from the recording); medal.py OUT code RAW PAGE: the code behind them."""
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "cart"))
import pmap  # noqa: E402  (disk 1 block 2's pages: the cart's)

sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tunnel"))
import tunnel as tn  # noqa: E402

WIDE, HIGH, BYTES = 110, 220, 55                        # pixels of mode 0, lines
COL, ROW, STRIDE, ROWS = 8, 2, 72, 28                   # where in the window (in bytes, lines), that has 72 x 224
BEGIN, STILL, OUT, END = 8866, 8930, 9030, 9062         # the flash; its inks at rest; to white; the cog (poc/cog) goes on from here
LEN = 0x0800                                            # room for the code


def picture():
    from PIL import Image
    im = Image.open(HERE / "medal.png")
    p = list(im.get_flattened_data() if hasattr(im, "get_flattened_data") else im.getdata())
    return [p[y * WIDE:(y + 1) * WIDE] for y in range(HIGH)]


def fades():
    """[(tick, 16 inks (r, g, b))]"""
    rows = [r.split() for r in (HERE / "fades.txt").read_text().split("\n") if r and r[0] != "#"]
    return [(int(r[0]), [tuple(int(c, 16) for c in q) for q in r[1:]]) for r in rows]


def at(t):
    """the inks in the frame of tick t"""
    rows = fades()
    return ([rows[0]] + [r for r in rows if r[0] <= t])[-1][1]


def pen(a, b):
    """two pixels of mode 0 in a byte"""
    bits = lambda p: (p & 1) << 6 | (p & 2) << 1 | (p & 4) << 2 | (p & 8) >> 3
    return bits(a) << 1 | bits(b)


def words(inks):
    return b"".join(bytes([r << 4 | b, g]) for r, g, b in inks)


def data():
    """the picture, then 32 bytes for each two ticks: the fade in, at rest, the fade to white"""
    raw = b"".join(bytes(pen(*r[x:x + 2]) for x in range(0, WIDE, 2)) for r in picture())
    rows = fades()
    for k, (t, _) in enumerate(rows):
        assert t == (BEGIN + 2 * k if t <= STILL else OUT + 2 * (k - (STILL - BEGIN) // 2 - 1)), (k, t)
    raw = bytes(BYTES * ROW) + raw + bytes(BYTES * (8 * ROWS - HIGH - ROW))
    return raw, b"".join(words(q) for _, q in rows)


def main():
    out, rest = pathlib.Path(sys.argv[1]), sys.argv[2:]
    if rest[0] == "code":
        raw = pathlib.Path(rest[1]).read_bytes()[:LEN]
        tn.put(pathlib.Path(rest[2]), tn.end_of(pathlib.Path(rest[2])), raw)
        assert not any(pathlib.Path(rest[2]).read_bytes()[0x3F80:0x3FC0])
        return
    raw, inks = data()
    first = sum(t < OUT for t, _ in fades())        # the rows of the fade in
    page = pathlib.Path(rest[0])
    page.write_bytes((raw + inks).ljust(0x4000, b"\0"))
    (out / "medal.inc").write_text("; by poc/medal/medal.py\n" + "".join(f"{k} equ {v}\n" for k, v in dict(
        MDBLANK=0xC000, MDNIL=0xFF80, MDLEFT=COL, MDINKS=0xC000 + len(raw), MDBYTES=BYTES, MDBEGIN=BEGIN, MDOUT=OUT, MDEND=END, MDFIRST=first,
        MDROWS=len(fades())).items()))
    (out / "medhead.inc").write_text(f"; by poc/medal/medal.py\nMDPG equ {0x80 + pmap.pg(1, 2, int(page.stem.split('_')[-1]))}\nMDAT equ {0xC000 + tn.end_of(page)}\nMDLEN equ {LEN}\n")


if __name__ == "__main__":
    main()
