# The wipe: the ways set aside (2026-12-16)

The light blue wipe after the bars (ticks 2228 to 2366, `../wipe.py`) was first tried by drawing it into two screens.  Both ways
here work in Python against the model (byte for byte), and both were set aside for a raster version (the bars' line-by-line
CRTC frames: each line a stored row, placed by its address and the soft scroll).  They are kept in case that fails.

Common to both: the band's background is pen 2 in strip 0 (the window's bottom 64 lines), pen 3 in strip 1, pen 0 above, so a
strip turns blue on its 24th picture by a pen, not by drawing; strip 2 by a fill (stored) or 11 sprites (live).

## Stored code, 50 pictures a second: `stored_gen.py`

Each picture as Z80 code that PUSHes the bytes that differ from the picture two before (the other screen's), the interrupts off
at most 160 us at a time.  Measured: the slowest picture 11.7 ms (fits a frame with the tune), but **205,619 bytes** of code,
13 cart pages.  The final cart's room for all of disk 2's scenes is ~250 to 310 KB, of which the bars and the stars already take
208 KB (`docs/SCENES.md`, "Room for disk 2"): too big.  ASiC chose live drawing over it.

    stored_gen.py OUT            (set PAGES wider to see it all: it stops at block 2's 8 free pages)

## Live drawing: `live_gen.py`, `live_ref.py`, `live_kernel_draft.asm`

The Z80 draws each picture itself: per line, only the columns between the old span and the new, filled two at a time by PUSH;
the edge bytes from tables.  The band's edges are stored as one-bit steps (2.9 KB at 25 pictures a second, 2.0 KB at 16.7).

- `live_gen.py OUT [STEP]`: the tables (row addresses, edge bytes) and the pictures' edges (`wtab.inc`, `wpics.inc`), for the
  wipe's own screens (45 words as the bars' window, so it does not move: A at MA 0x0DE4, B at 0x3C22, no line across a bank).
- `live_ref.py SPANS [STEP]`: the per-line region rules, checked against the model for every picture (equal), with a time
  estimate: 35.7 ms for the slowest at 25 a second (255 lines, 408 regions, 3180 pairs, 604 edge bytes).
- `live_kernel_draft.asm`: the kernel, unfinished.  Counted instruction by instruction, a line costs ~130 to 170 us, so a
  picture ~46 to 61 ms: 25 a second (33 ms free) cannot fit; 16.7 (50 ms) is at the edge; 12.5 (66 ms) would.

ASiC's choice then (2026-12-16): live at 25 a second, 16.7 if 25 cannot hold; on the estimate above, they asked for the
CRTC and rasters instead.
