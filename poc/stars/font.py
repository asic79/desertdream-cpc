#!/usr/bin/env python3
"""font.py: the starfield's texts drawn as the original draws them (its routine at 0x4650A): the font at 0x46E12 in chip RAM (3
bitplanes interleaved, 160 bytes a row, 20 rows), each character's offset at 0x4665C + 2c and width at 0x466D2 + 2c; a line
centred at 0xB0 - its width / 2, each glyph ORed in (the blitter: D = A | B), 22 lines apart.

    font.py CHIP            checks that it draws text1.bin and text2.bin exactly (with NEW's changes)
    font.py CHIP WRITE      writes text1.bin and text2.bin with NEW's changes: what the Plus shows (our choice, 2026-12-16 and 2026-12-19):
                            "4800" -> "1300" (650 stars and their mirrors, gen.py's NMAX), "IN 2 BPLS" -> "AT 25 FPS" (the
                            starfield's rate; our choice: frame rates for bitplanes), "QUARTER IT" -> "CUT 1300 STARS" (the
                            real numbers, not a quarter), "1200" -> "100" (the cube's: gen.py's NCUBE, 25 entries, 50 stars and
                            their mirrors)

CHIP: the FS-UAE state's chip RAM (cache/work/disk2/s3/stars1-chip.bin)."""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
A2, FONT = 0x4665C, 0x46E12
W, LINE = 352, 22
TEXTS = None  # ASSET REMOVED: the starfield's texts (Kefrens' Desert Dream; see MISSING.md)
TOP = {1: 1, 2: 0}                    # textN.bin's first line in the band (as they were cut)
NEW = None  # ASSET REMOVED: the starfield's changed words (Kefrens' Desert Dream; see MISSING.md)


def shown(t):
    """text t's lines as the Plus shows them"""
    out = []
    for s in TEXTS[t]:
        for a, b in NEW[t]:
            s = s.replace(a, b)
        out.append(s)
    return out


def draw(chip, lines, top):
    w16 = lambda a: int.from_bytes(chip[a:a + 2], "big")
    img = [[0] * W for _ in range(88)]
    for k, s in enumerate(lines):
        y0 = top + LINE * k
        x = 0xB0 - (sum(w16(A2 + 0x76 + 2 * ord(c)) for c in s) >> 1)
        for c in s:
            d = 2 * ord(c)
            if c != " ":
                off = w16(A2 + d)
                for y in range(20):
                    if not 0 <= y0 + y < 88:
                        continue
                    for i in range(32):
                        v = 0
                        for p in range(3):
                            v |= ((chip[FONT + off + (3 * y + p) * 160 + i // 8] >> (7 - i % 8)) & 1) << p
                        if v and 0 <= x + i < W:
                            img[y0 + y][x + i] |= v
            x += w16(A2 + 0x76 + d)
    return bytes(v for row in img for v in row)


def main():
    chip = pathlib.Path(sys.argv[1]).read_bytes()
    if len(sys.argv) > 2 and sys.argv[2] == "WRITE":
        for t in TEXTS:
            HERE.joinpath(f"text{t}.bin").write_bytes(draw(chip, shown(t), TOP[t]))
            print(f"text{t}.bin: " + " / ".join(shown(t)))
    for t in TEXTS:
        got, have = draw(chip, shown(t), TOP[t]), HERE.joinpath(f"text{t}.bin").read_bytes()
        bad = sum(a != b for a, b in zip(got, have))
        print(f"text {t}: {'equal to' if not bad else f'{bad} pixels differ from'} text{t}.bin")
        if bad:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
