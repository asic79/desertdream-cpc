"""The melon shots: (A) the spaceship carrying the melon - the ship's facets are
mode-1 polygons traced from the original (recording 3:16), the melon 16 fixed
sprites at full mode-1 resolution, drifting together; (B) the melon tumbling
away over the desert - its images are sprite pixels, 8 sprites at a time so
that the next image is loaded into the other 8 (melon/, from the original)."""
import pathlib

from PIL import Image

MEL = pathlib.Path(__file__).resolve().parent / "melon"
SIZES = {l.split()[0]: tuple(map(int, l.split()[1:])) for l in (MEL / "melon.txt").read_text().splitlines()}
T_A, T_B = 4.4, 4.48
SCALE_B = 0.86                  # so that the largest image fits 8 sprites of 32 x 32 pixels


def s(*pts):
    """752-wide recording pixels -> window pixels"""
    return [((x - 40) / 2, (y - 119) / 2) for x, y in pts]


PYRAMIDS = None  # ASSET REMOVED: the pyramids' shapes (Kefrens' Desert Dream; see MISSING.md)
SHIP = None  # ASSET REMOVED: the ship's shape (Kefrens' Desert Dream; see MISSING.md)


def drift(t):
    return (t - 1.0) * 6.0, (t - 1.0) * 4.6


def ship_polys(t):
    dx, dy = drift(t)
    return PYRAMIDS + [([(x + dx, y + dy) for x, y in p], k) for p, k in SHIP]


def cut(im, cols, rows):
    """the image as cols x rows sprites: {cell: 256 bytes}, empty cells left out"""
    out = {}
    for r in range(rows):
        for c in range(cols):
            b = bytes(im.getpixel((c * 16 + x, r * 16 + y)) if c * 16 + x < im.width and r * 16 + y < im.height else 0
                      for y in range(16) for x in range(16))
            if any(b):
                out[(c, r)] = b
    return out


def ride():
    return cut(Image.open(MEL / "ride.png"), 4, 4), SIZES["ride"][:2]


def fly(i):
    """-> (cells, x, y, pixel width, pixel height, magnification) or None"""
    x, y, w, h = SIZES[f"fly{i:02d}"]
    if not w:
        return None
    im = Image.open(MEL / f"fly{i:02d}.png")
    sw, sh = w * SCALE_B, h * SCALE_B
    cx, cy = x + w / 2, y + h / 2
    px, mag = (1, 0x09) if sw <= 64 and sh <= 32 else (2, 0x0E)
    small = im.resize((max(1, round(sw / px)), max(1, round(sh / px))), Image.NEAREST)
    return cut(small, 4, 2), round(cx - sw / 2), round(cy - sh / 2), px, px, mag
