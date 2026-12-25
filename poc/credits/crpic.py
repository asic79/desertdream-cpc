"""crpic.py: the port's addition to the credits' end, the picture under "CONVERSION BY ASiC", "WITH ASSISTANCE FROM" (test/snaps/b7zn60.jpg, 500 x 579).

`crpic.py make` (numpy, PIL: cache/work/npenv) makes the data the build and the model read without them:
- pic.bin: the picture's H lines of TW hires pixels, 1 bit each (bit 7 the leftmost), lit white: the line art inverted (dark on white
  becomes white on black), the caption's letters by their white fill (enclosed by the outline), the body's "ASIC" label redrawn in a
  3 x 5 font of double-width pixels (too small to survive the scale), the orange square left black: the sprites show it,
  its colours inverted (an orange splat in a white square).
- sq.bin: the square, SQW x SQH sprite pixels (each 2 hires pixels wide, 1 line high: magnified x 2 across), pens 1 to 15;
  sqpal.bin: the pens' colours, 12 bits (0x0RGB), 2 bytes each, little-endian.

Scale: H / 579 down, twice that across (the Plus's mode 2 pixel is half as wide as it is high).  The picture sits centred on the
original's x 352 (as its text): its left edge at hires x PX, on a byte.
"""
import sys, pathlib

HERE = pathlib.Path(__file__).parent
SRC = HERE.parent.parent / "test/snaps/b7zn60.jpg"
H, TW = 250, 432                        # lines, hires pixels
PX = 352 - TW // 2                      # the picture's left edge (hires x): 136, byte 17
SQ = (214, 390, 340, 516)               # the square in the jpg (x0, y0, x1, y1: exclusive)
SQX, SQY = 185, 168                     # its place in the picture (hires x, line)
SQW, SQH = 55, 55                       # its sprite pixels
assert PX % 8 == 0 and TW % 8 == 0


def load():
    """(lines [H] of TW // 8 bytes, square [SQH][SQW] pens, palette [15] 12-bit) from the made files"""
    p = (HERE / "pic.bin").read_bytes()
    s = (HERE / "sq.bin").read_bytes()
    c = (HERE / "sqpal.bin").read_bytes()
    n = TW // 8
    assert len(p) == H * n and len(s) == SQW * SQH
    return ([p[n * y:n * y + n] for y in range(H)], [list(s[SQW * y:SQW * y + SQW]) for y in range(SQH)],
            [c[2 * i] | c[2 * i + 1] << 8 for i in range(len(c) // 2)])


def make():
    import numpy as np
    from PIL import Image
    from collections import deque
    im = Image.open(SRC).convert("RGB")
    L = np.array(im.convert("L")).astype(int)
    h, w = L.shape
    sy, sx = H / h, TW / w
    white = L > 128
    bg = np.zeros_like(white)           # the white that reaches the edge: the background (the rest, enclosed: the caption's fill)
    q = deque((y, x) for y in range(h) for x in (0, w - 1) if white[y, x])
    q.extend((y, x) for x in range(w) for y in (0, h - 1) if white[y, x])
    for y, x in q:
        bg[y, x] = True
    while q:
        y, x = q.popleft()
        for yy, xx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
            if 0 <= yy < h and 0 <= xx < w and white[yy, xx] and not bg[yy, xx]:
                bg[yy, xx] = True
                q.append((yy, xx))
    cap = np.zeros_like(white)
    cap[0:115, 170:w] = True            # the caption, "C'ON, DO SOMETHING"
    rs = lambda f: np.array(Image.fromarray((f * 255).astype("uint8")).resize((TW, H), Image.LANCZOS)).astype(int)
    art = rs((255 - L) / 255.0 * ~cap) > 85
    lit = (art & ~(rs(cap.astype(float)) > 0)) | (rs((white & ~bg & cap).astype(float)) > 110)
    lit[SQY:SQY + SQH, SQX:SQX + 2 * SQW] = False
    # "SOMETHING": the jpg's E and T touch, their shadow leaves broken islands between them: the gap made clean (E's arms
    # end at x 257, T's bar starts at 259 and its stem at 264)
    lit[30:44, 258:264] = False
    lit[30:33, 253:258] = False
    lit[37:40, 253:258] = False
    # the label: the jpg's (rows 75 to 81, the body's inside x 33 to 57) cleared, then "ASIC" in a 3 x 5 font, each of its
    # pixels 2 hires pixels wide (a mode 2 pixel is half as wide as high: square letters)
    font = {"A": ["010", "101", "111", "101", "101"], "S": ["011", "100", "010", "001", "110"],
            "I": ["1", "1", "1", "1", "1"], "C": ["011", "100", "100", "100", "011"]}
    lx, ly = 34, round(176 * sy)
    lit[ly - 1:ly + 6, 33:58] = False
    for ch in "ASIC":
        for r, row in enumerate(font[ch]):
            for c, v in enumerate(row):
                if v == "1":
                    lit[ly + r, lx + 2 * c:lx + 2 * c + 2] = True
        lx += 2 * len(font[ch][0]) + 1
    assert lx - 1 <= 58
    (HERE / "pic.bin").write_bytes(np.packbits(lit, axis=1).tobytes())
    # the square: its colours to 12 bits, at most 15 of them (the most frequent, each new one apart from those taken)
    sq = np.array(im.crop(SQ).resize((SQW, SQH), Image.BOX)).astype(int)
    # inverted at ASiC's request (2026-12-20): an orange splat in a white square; each colour c to orange + white - c,
    # so white and the square's orange trade places and the blends between them stay blends
    sq = np.clip(np.array([0xDD, 0x77, 0x55]) + 255 - sq, 0, 255)
    c12 = (sq + 8) // 17
    cnt = {}
    for v in c12.reshape(-1, 3):
        cnt[tuple(int(e) for e in v)] = cnt.get(tuple(int(e) for e in v), 0) + 1
    pal = []
    for v, _ in sorted(cnt.items(), key=lambda e: -e[1]):
        if len(pal) < 15 and all(sum((a - b) ** 2 for a, b in zip(v, p)) > 3 for p in pal):
            pal.append(v)
    P = np.array(pal)
    pens = np.argmin(((c12[:, :, None, :] - P[None, None]) ** 2).sum(-1), -1) + 1
    (HERE / "sq.bin").write_bytes(bytes(pens.astype(np.uint8).reshape(-1)))
    (HERE / "sqpal.bin").write_bytes(b"".join((r << 8 | g << 4 | b).to_bytes(2, "little") for r, g, b in pal))
    print("picture", H, "x", TW, "lit", int(lit.sum()), "; square pens", len(pal), [f"{r:X}{g:X}{b:X}" for r, g, b in pal])


if __name__ == "__main__":
    if sys.argv[1:] == ["make"]:
        make()
