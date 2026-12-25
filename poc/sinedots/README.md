# Disk 2: "4250 SINEDOTS 3D" (ticks ~9025 to 10784)

## The original (read from its code: disk 2's plain ADF, byte 0x23000 for 0x46000; FS-UAE states `cache/work/disk2/home/Save States/dd8`)

Two programs:

- **the title** (0x45000, loaded with the creature's part): "4250 SINEDOTS 3D" in vector letters drawn by the blitter,
  zooming and turning in, its colours faded; then faded out by the interrupt.  `title.py` is the model (from the code at
  0x45000: the digits' polygons, the rotation and zoom of each of 120 frames, the text, the reveal, the fades; its ticks
  fitted to the recording).
- **the dots** (0x46000, loaded by the title's): `sinedots.py` is the model; its docstring has the details.  In short:
  75 depth rows of 50 dots in perspective, 3 bitplanes by depth (near, middle, far: colours 1, 2, 4; where they meet,
  white or a light shade), 50 a second.  Each row's dots stand on a sine across x (1 period over the row, 2 in the second
  surface, a half in the third), its height and sign from the sum of two sines along the depth that move each frame.
  Three surfaces: blue (growing in from the far row, a row a frame), violet, green; each fades in and out over 16 frames.

Checked: the wave tables of states 2 and 4 equal the model's; the six screens in states 2, 3 and 4 (drawn and shown) equal
the model's dots exactly; the recording's frames (22 fitted, 96 to 99% of the dots) give the ticks: draw n of the three
surfaces is shown at 9250 + n, 9267 + n and 9283 + n.

## On the Plus (welcome.xpr: the title from tick 9034, the dots from 9251)

### The title

It says "950 SINEDOTS 3D", what is shown (a 9 drawn in the original's digit style in the 2's place).  `stgen.py` makes the
data and `cpc()`; `stitle.inc` is the part (block 1's page 16, its pictures in pages 25 and 29's free room).

- The same screens as the dots (mode 1, 232 lines, A and B, the split).  The text "SINEDOTS 3D" unrolls line by line as in
  the original (from 9036), in its violet; the digits spin and zoom in as filled polygons, the text over them, in the
  original's fading greys; the end's fade through white to black as the original's.
- The digits are trapezoids, precalculated (x in 64ths, a step a line): a line's first and last bytes from mask tables,
  the bytes between by an unrolled fill; in the text's 14 lines each byte ORed with the text.  The bytes two trapezoids
  share are rewritten after them.  The picture before in the screen is erased by its own trapezoids.
- Pictures: 23 of the original's 120 frames, each as soon after the last as the Z80 has time for (a model of its time,
  fitted to konCePCja's: 72 us a line, 3 a byte), so 3 to 7 frames apart (7 to 17 a second), faster as the digits shrink.
- Checked by `tools/test_stitle.py` (konCePCja): every picture byte for byte as `cpc()`, each made in time (at least 141
  lines early), the pens at every frame, four screenshots line by line as the screen's memory (line 200's split
  included), and the dots after it none late.  AceDL looked at: the same.

### The dots


Every 2nd row and every 2nd dot (38 x 25 = 950 dots), a picture every 2 frames (25 a second; ASiC's choice,
2026-12-19), the original's draw due at the picture's first tick.  `sgen.py` makes the data and `cpc()`, the model of what
the Plus shows; `spart.inc` is the part (block 1's page 16, from page 0's `sentry` at the creature's end).

- Mode 1, 80-byte rows, 232 lines (R6 29, so no change of the screen's shape): line y + 9, pixel x + 153 (15 pixels left of
  the original's place).  Two screens, A in bank 3 and B in bank 0, their lines 200 to 231 from bank 2's first 640 bytes
  of each 2 KB by the ASIC's split.  Pens 3, 2, 1: near, middle, far (the original's colours 1, 2, 4); a byte two dots
  share shows the nearer (no mixed shades).
- Each row is generated code (block 1's page 15, run as the upper ROM, the interrupts off within it): per dot the height
  from the surface's dot-major table, the line's address from the line table, the byte written whole, its address pushed
  for the erase.  The row's wave row is one table a row: the original's (s K) >> 16 with s's lowest bit dropped, so about
  10% of the dots sit a line off the original's (2 of 950 by two lines).
- The surfaces' heights (6400 bytes each) are delta-coded per page and packed (4.2 KB for all three); a surface is unpacked into
  SWAVE 64 bytes at a time in the idle time of the 8 empty pictures before it.  Surface 0 is stored unpacked in D2B1's page 18
  (`swave1r.bin`) and copied at the set-up: unpacking it there took 10 frames and made picture 0 seven ticks late (the title's
  RAM covers SWAVE, so it cannot be unpacked during the title).

Timing in konCePCja: a picture takes 505 to 515 lines (of 624), the tune included; checked by `tools/test_sinedots.py`
(every picture made before the interrupt that shows it, every 25th screen byte for byte as `cpc()` has it, its pens).

The split's register is set to 199: the ASIC's split comes a line later (as in the other parts); at 200, line 200 showed
the screen's own row 25 (found by the title's screenshots, in konCePCja and AceDL alike).
