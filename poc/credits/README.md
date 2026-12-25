# Disk 2: the credits (from tick 11743, for ever)

## The original (read from its code: FS-UAE state dd9/4, `cache/work/credits/s4.chip`, code 0x40344)

`credits.py` is the model; its docstring has the details.  In short:
- **Screen:** hires, 2 bitplanes, interlaced, 704 x 280 (DIW 0x1C71 to 0x34D1, as the floor's).  Both planes come from one bitmap
  of 88-byte rows, plane 2 a row below plane 1, so a display line mixes two of its rows: black, white, 0xBBB and 0x777.
- **Scroll:** on each long frame (25 a second) the blitter copies the picture two rows up into the other buffer, so it rises a
  line a step.
- **Text:** every 20 steps (10 for an empty line) a text line is drawn below the picture, centred, in a proportional font
  (`orig.bin` (not in this repository): the tables, the text, the font, from chip RAM 0x40448).  After the last line it starts again: the demo never ends.

Checked: the model's pictures against the recording (`disk2.mkv`, 242 to 272 s, the lowest lit line each frame): median error 0.55
lines with step k at tick 11743 + 2k.  That is 7 ticks after the logo's last frame, the original's clear of its buffers.  A loop
of the text is 1460 steps, 58.4 s.

## On the Plus (mode 2)

`crgen.py` makes the tables and checks the Z80's way against the model, line by line, for two loops of the text.  `crpart.inc` is
the code, in block 0's page 17 after the logo's (7653 of the page's 7676 free bytes).

- **Mode 2, the original's pixels.**  A hires pixel is a mode 2 pixel, at the floor's place: x at the row's byte 2 + x / 8.  The
  text spans x 53 to 651, inside the 88-byte rows.  Mode 2 has two pens, so a pixel is lit where exactly one plane is: white and
  0xBBB lit, 0x777 (both planes) black, the nearest (it smooths the letters' edges, ~7% of the lit pixels).
- **Two rings, no copying.**  A bank's 2 KB of a plane is a ring for the CRTC: MA's bits 10 and 11 are not wired, so the rows
  run round it.  Frame A (lines 296 to 167, 23 rows) shows bank 0's ring; frame B (168 to 295, 16 rows: rows 0 to 12 shown, its
  VSYNC at row 13, line 272) shows bank 3's.  Both start at line t (row t >> 3, the vertical soft scroll t & 7); a step is t + 1.
  A row 23 rows on shares 64 bytes with it, but always in another plane while both show.
- **A step's lines.**  Four lines change a step, and nothing on the screen is read (the ROMs lie over both banks):
  - bank 0's t + 2 black (the window's lines 0 to 2, above the original's first, stay black);
  - bank 3's t + 103 black (its lines 99 to 103, below the original's last, stay black);
  - the new line into bank 3's t + 98 (the window's line 282: the original's 279);
  - the line that left B's top drawn again into bank 0's t + 183.

  A line is drawn from the font: each glyph's line a 16-bit pattern ORed in at its x (40 glyphs, 1040 bytes; the text 1045).
- **Registers in wide windows.**  R9 is 7 throughout.  The raster interrupt at line 48 of A and of B (A5: the emulators agree with
  rows of 8) writes R4, R6, R7 and B's start; at B's line 70 (CPC 238) A's start, and the main loop's frame begins; at B's line
  106 (CPC 274, the border) the soft scroll.  Each write is 20 lines or more from where it counts.  R6 is safe under both
  emulators' readings (FINDINGS A6).
- **The frame's work.**  From line 238: A's line t + 2 black, the tune (~56 lines, to ~296), then the step's other lines.  The new
  line waits for line 274 (its place shows at 266).  The tune reads its data with the upper ROM in: under `SCENEROM` its ROM
  switch (`mu1`) now keeps the scene's mode, since here it runs during the picture (mode 1 showed its last lines at 2 px).
- **Entry.**  The logo's border at tick 11736 sets the next frame's sync list to INT at line 287 (PAUSE 38).  At 11737 its handler
  writes R9 7 at line 288's start and R4 40, so A starts at 296.  The banks are cleared in the next 8 frames (4 KB each, the interrupts off for each 256 bytes), pen 1 black until then; steps 0 and 1 draw nothing.
- **The tune.**  It runs from the main loop with the interrupts on.  The handlers are in the RAM (the tune switches the upper ROM)
  and keep the ASIC's page in, since the tune writes the ASIC (its SID voice).  The drums' volumes: the tune copies them (`b_on` 0);
  the logo's last frame's by `crvolr`.  The tune loops as the original's (`m_tab`, `tools/test_music.py`).

## The port's addition (ASiC, 2026-12-20)

After the original's last text and two empty lines: "CONVERSION BY ASiC", "WITH ASSISTANCE FROM" (the font has capitals only: a lowercase i drawn in its way,
a 3-pixel dot over an 8-line stem), then a picture (`crpic.py` from a picture not in this repository), 250 lines, a line a step, then the
original's empty lines.  A loop is 1750 steps now (1460).  `credits.py` models it (`extra=True`; `extra=False` the original alone).

- **The picture** in mode 2: the line art inverted to white on black, the caption's letters by their white fill, the body's "ASIC"
  label redrawn in a 4 x 5 font, 432 x 250 (H down by 250/579, twice that across for mode 2's pixels).  Its lines are runs (a byte
  skip << 4 | count, then the bytes; 2852 bytes) drawn by `crpicl` in the RAM, which pages them in.
- **The square** in the 16 sprites, 4 x 4 at X x 2 (55 x 55 sprite pixels, 5 pens), its colours inverted at ASiC's request:
  an orange splat in a white square (each colour c to orange + white - c, so the edges' blends stay).  Put into the ASIC a sprite a frame
  after the banks' clear.  Their Y follows the picture (written in the border with the soft scroll); they are off from the window's
  line 283 (B's line 96: `croff`, only the two rows that can be there, timed between the square's end on line 282 and its start on
  283) until the border (`crhd`, which gives `croff` its rows with the Y, as both show from the next frame).  The window's top 3
  lines are black, so the square shows 3 lines above the picture as it leaves.
- **Room.**  Page 17 was full, so the text's tables (1788 bytes with the picture's line addresses) live in the RAM at 0xB350 (the
  bars' old room, past the variables the tune still uses: b_on to b_dma2, 0xB330 to 0xB340; at 0xB340 they broke the DCSR's
  writes and a frame), copied from block 0's free room in 4 pieces, one a frame from the entry.  The picture's lines and the sprites'
  stream fill the rest of block 0's free room (`crgen.py`'s `crlay.txt`, laid by `tools/build_welcome.sh`, which asserts every byte
  it fills was zero): 720 bytes are left.

Checked: `tools/test_credits.py` in konCePCja, every picture as the model, the square's sprites included, for 3811 ticks (11739 to
15549: a loop of 1750 steps with the picture, and its restart).  Before the addition, AceDL grabs at six ticks to 14700 matched
their steps (`cache/work/credits/acegrab.py`, `acecmp.py`).
