# The light blue wipe (disk 2, after the bars)

`wipe.py` is the original read from its 68000 code (the band's corners, the blitter's lines and fill), checked against a chip
RAM dump: 100 pictures, one a frame (50 a second), then the hold and the fade.

## The raster version (being built, 2026-12-16)

The CPU draws nothing.  Each window line is a CRTC frame of its own (R4 = 0, R9 = 0, as the bars), and shows a piece of a few
stored rows, chosen by its address (R13, 8 pixels) and placed to the pixel by the ASIC's soft scroll.  `raster.py` is the model
the Z80 follows; it simulates what the CRTC shows and checks it against `wipe.py`: **all 100 pictures equal, pixel for pixel.**

- Rows (mode 1; pen 0 the paper, pen 1 the band), 816 bytes in the first 2 KB of bank 0: one common row (paper, band, paper)
  for every line whose band touches a side of the window or is empty; two working rows for the "tips" (the band between the
  sides), used in turn, the CPU moving the other's band end to the width of the line after next while the CRTC shows one.
- A picture is at most 5 segments of lines (288 in all): each edge a 24-bit counter (start and step), exact for all lines of a
  segment (none needed cutting).  About 3 KB for all 100 pictures (the archived live version's edge bits: 5.8 KB).
- At most one group of tips a picture.  The fix: 1 to 4 bytes a line in 58 of 64 tip segments; 6 or 10 in the last two pictures
  of the first three sweeps (22-23, 47-48, 72-73), where the band is almost flat.
- 50 pictures a second costs no more than 25: the display is worked out line by line every frame either way.
- The soft scroll is written after each line's last pixel: konCePCja takes it once a line, AceDL at once
  (`tools/test_lineraster.py`, FINDINGS K5); written there, both show the same, so the GX4000's way does not matter.  AceDL
  keeps only even scrolls (A4): mode 1 needs only even ones.
- Time: the band's lines are timed code (64 us each); the frames where the band covers all 255 lines and the tune is heavy
  (pictures 0 to 31: 2.9 to 3.5 ms of tune) leave too little in the border, unless the tune's drum copy (311 volumes into the
  DMA list) is done in the lines, two at a time, as the bars do.

### The kernel's data (`rgen.py`, 2026-12-17)

`rgen.py` turns each picture into what the line loops read, and simulates exactly what they write and the CRTC shows: all 100
pictures equal the model.  About 7 KB in all (ASiC: the CRTC way is to keep memory low; stored tip lines had made 27 KB).
- Runs of one kind are segments: E and EB (no work), LT and RT (one edge's counter), S0 (68 lines in all, too short for a
  counter: 2 bytes a line).
- Tip lines (T): one code byte a line, each a routine that knows its line's exact change - XL // 8's step, the new scroll, how
  many bytes the slot's end moves (band below, paper above) and its new end byte.  No arithmetic in the line.  210 routines
  a slot (one byte each, A and B); a group's lines 0, 1, 2 have their slots (C, B, A) ready before the frame.  Counters for
  the tips were looked at: they do not fit a line (about 75 us before any fix).
- The opening wedges (pictures 22-23, 47-48, 72-73), where the slot's end would move 8 or 9 bytes a line: RS (the band from
  XL out to the right side, RT's row, and a sprite in paper from XR) or LS (from the left side to XR, LT's row, the sprite
  ending at XL).  One sprite, x4 by x4: 32 pixels by 64 lines.  One code byte a line too (38 routines).  Its X is written in
  the right border: both emulators then show it whole from the next line, and both clip it at the display's edge
  (`tools/test_sprline.py`, FINDINGS K5).  Whether a GX4000 clips a sprite at the border too is not known.
- Time on paper, each line 64 us: 12 us for a drum volume (exx, ldi, inc de, exx) and the next code's dispatch; a tip line 44
  us before its fix, 3 us a byte moved (4 at most: 62 us); a wedge line about 45 us.

### The kernel (`kgen.py`, `wpoc.asm`, 2026-12-17)

`kgen.py` makes the line routines (`wpkern.inc`, 101 of them, each counted to 64 us by its own timing table) and the
pictures' streams (`wpdata.inc`); it runs each stream as the routines read it and checks every line against the model: all 100
pictures equal.  `wpoc.asm` is the wipe alone in a cart (`tools/build_wipe.sh`: build/wipe.xpr; page 0 7.5 KB of code and
tables, page 1 10 KB of pictures), round and round, no tune.  **konCePCja (faithful tier, `tools/test_wipe.py`, in
`check.sh`): all 100 pictures pixel for pixel, one a frame.  AceDL (timed screenshots, a build holding each picture 25
frames, `-DHOLD=25`): all 100 pictures right** (pictures 74 and 75 are the same in the original).
- Routine i makes line i from CPU 2 us into line i - 1: R12/R13 before tau 52 (the CRTC takes them at line i's start); the
  soft scroll and the sprites' X and switch between tau 40 and 50 (chars 50 to 60: after line i - 1's last pixel, before
  HSYNC's end, where konCePCja takes them; AceDL takes them at once); a tip's fix before line i shows.  Lines 0 and 1: the
  border and line 0's code (the R9/R4 switch, as the bars); the stream starts at line 2.
- Segments: K (one row: R13 0, the paper; 46, all band: the swept strips, so no pen changes), LT/RT (counters), S0 and SW
  (a line's values from the stream; SW with the sprites' X), T (a code byte a line, two tables of 256 per slot: the routine
  and its scroll).  Setups start each segment (no drum volume in them: the border copies what the lines did not, 63 at most).
- The slots: each is always a band of e bytes and its edge byte, so getting them ready for the next picture is a fix of any
  size: a few runs a picture for the border (from where the last picture left them).
- The wedges' sprite: sprites 4 and 5 in the paper, both moved every line (one at Y 0, one at the wedge's lines), and black
  masks 0 to 3 over the border at the window's sides (same two Ys).  So the picture is the same whether a GX4000 counts a
  sprite's lines from the 312-line frame (konCePCja) or from each one-line CRTC frame, and whether it shows sprites over the
  border or the hidden first word (both emulators clip them): no hardware test needed for either.

### In the demo (2026-12-17)

`welcome.asm` (WIPE, on unless NOWIPE) puts the wipe between the bars and the starfield, with the tune: block 0's page 6
(empty before) holds the routines, the frame (`wframe.inc`) and the pictures, 15.9 KB; page 0 the setup, the start and the
hold (`wsetup.inc`, `wdefs.inc` the names).  **konCePCja (faithful tier, `tools/test_wipe.py demo`): from the purple to the
starfield's black every frame as it should be: the 100 pictures pixel for pixel in their ticks, the hold, the white, the fade,
one tick a frame.**
- The timeline (the recording, `cache/work/disk2/disk2.mkv`): the purple from the bars' end (SEXIT 2180, stars.asm's sexit:
  plain frames, the screens cleared, done by tick 2218); picture k in the frame after tick WSTART + k (2227, as the recording's
  band; wipe.py's START was 8 late); the band flat to frame 124, white at 125, 0x111 darker a frame, black at 140 = SBLACK
  (2367, was 2365: the fade had run into the starfield's black - the colour conflict seen before).
- The wipe runs from block 0 (page 6 as the lower ROM, with the ASIC's page); the switch to block 1 (the starfield's pages,
  its first text) moved from sexit to the hold.  The tune stays in page 0: a three-byte trampoline in RAM (OUT (C),C: JP (HL))
  changes the lower ROM's page.
- The rows are in bank 3's first 2 KB (the starfield's screen B, cleared before and after); the bars' IM 2 table and run RAM
  are the wipe's.
- The border: the rest of the drum list first (63 volumes' time whatever the rest, the tune at the same line every frame:
  264, char 53; the purple's tune moved there too, so no sample loses lines at the change), the tune, the picture's header and
  its slots' prep (unrolled, 4 us a byte).  The border's work ends by line 300 (the sync at 310).
- In and out: at line 30 of the frame before WSTART the frame is cut at line 255 (R4 = 31; R7 = 2 for the frame of 7 rows that
  follows), at line 255 (char 52, after its pixels) R6 = 0, from line 256 R4 = 6: the bars' border frame.  Out: from the
  border's line 310, R7 = 34, R6 = 32 at line 311's char 52 (konCePCja shows from the write on, a CRTC from the frame's start:
  so it shows nothing either way), R4 = 38 in the next frame.
- The sound DMA: in konCePCja's default tier it holds the CPU and the timed lines slip (pictures 0 to 34, where the drums
  play); a GX4000 does not (HW-146, FINDINGS K1), so the test runs with `asic.dma_cpu_free=1`, as the bars'.
- Room: padding of 2 us a byte (`cp (hl)` where the flags are dead, checked by kgen.py) instead of NOPs, delay loops where A is
  free, the slots' preps as (slot, end, end byte) from where they are: page 6 fits with 470 bytes to spare.
- The starfield's black (sblack) cleared its sprites with the interrupts off for 34 ms and lost a tick; now 6 ms (a push loop).

AceDL (timed screenshots of welcome.xpr, 43 to 50 s): the purple, pictures 0 to 99 in order (tears only between neighbours),
the band, white, the greys down to black, the stars.  The border's work ends by line 299 at the latest (picture 71), 11 lines
before the sync.

Seen on the way: the bars' end (stars.asm's sexit, tick 2180) left one frame black between the bars and the purple (R6 = 32
written after that frame's row 0 had matched R6 = 0); now written at line 311's char 52, as the hold does (AceDL: no black).
`tools/test_stars.py` fails in konCePCja where the text band shows with a vertical scroll: FINDINGS K6 (konCePCja's, not the
demo's).

To do: the hardware (one cart, when blocking: the wipe's look, the change into and out of it).

## Set aside

`archive/`: drawing the pictures into two screens, by stored code (205 KB) or live (too slow at 25 a second).  See its README.
