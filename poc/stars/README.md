# Disk 2: the starfield ("HIS MASTER'S RASTERS... BUT HOW ABOUT 4800 STARS IN 2 BPLS?")

From tick about 2373 of subtune 3 (the first stars; the recording 54.96 s) to about 3744, where the cube comes in with 1024 of the
stars still flying.  `stars.py` is the model.  Before it, 2235 to 2365, a light blue band wipes diagonally over the bars' purple,
then black: not studied yet (the bars' program or the loader).

## The original (read from its code)

- A program of its own: disk 2 at offset 0x14000, loaded at 0x45000 (the bars' is at 0x400).  A state saved in FS-UAE in the
  scene (`cache/work/disk2/s3/stars1.uss`, about tick 3120: restored from the bars' state and run 30 s) gives the rest.
- 1800 stars made at its start from random numbers (the beam's position, so each run of the demo differs): x -1280 to 1275,
  y -1066 to 0, depths 0 to 510 spread 18 apart.  Each frame every depth falls by 8 (64 frames a turn) and the stars are
  projected (x, y times 0x290400 / (300 + 1.5 depth) / 65536, y + 140); a star deeper than 200 goes to bitplane 2 (colour
  0x79A), the others to bitplane 1 (0xDEF); where both, 0xFFF.  All 64 frames are worked out at the start into slow RAM
  (345600 bytes: a byte offset and a bit for each star) and drawn from there.
- Each star is drawn again mirrored through the screen's middle (offset 0x6013 - its own, its bit reversed): so a pair count c
  draws 4 (c + 1) stars.  The count runs from 1 pair to 900 (3600 stars, the text's 4800 is a boast) and down to 256 (1024 stars,
  "1200").
- 352 x 279, two bitplanes interleaved (88 bytes a line), three screens in turn: a frame is shown two frames after it is drawn,
  the oldest cleared by the blitter.  `stars.py` makes the original's table exactly (all 64 frames, `stars.bin` (not in this repository) = its 1800 stars,
  10.8 KB); a frame drawn from it equals the state's screen but for 8 bits.
- The text: two bands, each a 3-bitplane picture (`band.bin`: 352 x 110, text in 7 shades of 0x023, its own font drawn by the
  blitter), shown by the copper between a top and a bottom line: it opens upward from line 206 to 118, two lines a frame, and
  closes the same way.  Its first and last line are 0xEEF.  Shades used: 0xABD mostly, 0x246 for the shadow, the others a few
  highlight pixels.
- The timeline (`stars.timeline()`) is counted in frames from the scene's start; checked against the recording: the first band
  at 2475 (model 2475), the second opening from 3300, closing by 3574 (the recording's band crosses the middle at 3317 and 3537).
  From 3744 the cube's interrupt draws the stars (256 pairs, fewer each frame later) and the cube every frame, until the tune
  reaches position 13 (`0x1432`), then the next text ("BY THE WAY... BIG BALLS") and the next program at 0x4F500.

## On the Plus (to decide)

- Mode 1, 352 x 256 (as the bars; 23 lines of the original's 279 lost, top and bottom), pens 1, 2, 3 the stars' colours.
- The band: a split (the Plus's screen split) to its picture at the band's top and back at its bottom, its palette written in
  the line before; in mode 1 four colours: 0x023, 0xABD, 0x246, and 0xEEF for its edge lines.  Its picture: about 110 lines x 88
  bytes (10 KB) a text.
- The stars cannot be worked out live: a star a frame costs a multiply.  From a table, a star is about 8 us to draw (POP the
  address, OR its pixel) and its mirror about 6 more; clearing the last frame's 6 a star.  The full 3600 at 50 a second would need
  about 70 ms a frame: about 14 pictures a second.  At 25 a second about 1800 stars fit; at 50, about 900.
- The table: 64 frames x 1800 stars x 2 bytes = 230 KB (the pixel's place in the byte from the list it is in); at 25 a second
  only 32 frames are shown (115 KB); half the stars halves it again.
- Our choice (2026-12-16): 25 pictures a second with 1800 stars (900 and their mirrors; the original's counts halved where
  they are higher).  So every second frame of the loop: 32 frames x 900 stars x 2 bytes, about 58 KB.
- Then 1300 (our choice, 2026-12-16): with 1800 a picture took about 49 ms where the tune plays samples (their DMA about 3.3 ms a
  frame, the volumes' copy 2.2 ms, in konCePCja's timing), not 40; the bigger table that would have kept 1800 (the mirror's address
  stored, 64 KB more) was not worth the cart.  650 stars and their mirrors: `NMAX` 325 in `gen.py`.
- The table (our choice, 2026-12-16, over 168 KB of ready bytes): one address a star, the mirror worked out, the pixel ORed
  in; stars grouped by their pixel's place, near or far and the mirror's sum, with counts for each picture: about 68 KB.  The
  second screen lies under the ROMs (banks 3 and 0), so while it is drawn the table is the lower ROM at 0x4000 (a page of the
  first 8), the drawing code runs from RAM and the interrupts are IM 2.

## Fixes (2026-12-16, our report from the emulators)

- The stars came out in two clusters, one near the left side and its mirror on the right: `gen.py` took the original's 0x16
  bytes as a margin, but its line starts there before x = 0 (`stars.py`'s `planes` reads from offset 0), so x = 0 is the middle.
  Also each star's mirror stays in its own bitplane (offset 0x6013 - its own: the same half of the 88-byte line), not the other
  (`gtab`'s mirror mask).  Now one cluster from the middle, as the recording; HW-152's video shows the old two clusters.
- The band's text started a row late, its last line cut off, on the GX4000 (HW-152's video) and AceDL: the split's address is
  the text itself, SIMG, whatever the vertical scroll; konCePCja shows it a row early (FINDINGS K6).
- The texts say what the Plus shows: "1300 STARS AT 25 FPS?" (650 stars and their mirrors, 25 pictures a second for the
  original's "IN 2 BPLS") and "NOW LET'S CUT 1300 STARS DOWN TO 100 STARS" (for "QUARTER IT DOWN TO 1200": the cube's 50 and their mirrors; our choice, 2026-12-16 and 2026-12-19),
  drawn by `font.py` with the original's font and routine (from the state's chip RAM; checked on the original texts first).

## Timing (2026-12-16)

- The screen for the next frame is chosen by channel 2's INT (`slate`): `sframe` starts its list (PAUSE `SPA`, INT, STOPs) at
  line 170, so it comes about line 290, after the tune and before the frame's end even an interrupt's latency late.  A picture
  is drawn from that choice (about line 300) to the same line two frames on: 624 lines, less the interrupts.  (At the frame
  interrupt's start it had to be done by line 170, and the tune's 4.5 ms there could not be used: 537.)
- The drawing: 32 entries a time with the interrupts off (about 0.6 ms with the DMA), so the bands' warnings are `WL` = 16 lines
  ahead (at 12 one came a line short at tick 2589 and the frame was lost).
- The band's edges are sprites 0 to 10 (pen 1, the edge's colour), so the edges' pens need no timing to the microsecond.
- Measured in konCePCja (patch 0036: the CPU held about 9 us for each DMA LOAD): where the tune plays samples (two channels a
  line) about 5 ms a frame go to the DMA, and the drawing keeps up to about n = 244 (970 stars); at 325 a picture takes about
  716 lines of the 624.  Where no samples play, 1300 fit.  HW-146 tells whether a GX4000 stops the CPU that long.
