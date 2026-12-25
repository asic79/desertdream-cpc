# Disk 2: the KEFRENS logo with the snake (ticks 11456 to 11736)

## The original (read from its code: FS-UAE states dd9/1 and dd9/2, code at 0x40000)

`logo.py` is the model.  A picture of 320 x 239, 5 bitplanes (`orig.bin` (not in this repository), from 0x40996), 27 of its 31 colours used (up to
25 on one line).  The palette moves 1 a channel per step toward its target (0x402b2):
- **Fade in:** 2 steps a frame from black; every 5 frames, after the steps, all colours white, 3 times; then white again,
  then 2 frames of 2 steps.
- **Hold:** 216 frames of 1 step.
- **Fade out:** 16 times: 3 frames, then 1 step toward black and the picture 1 pixel right (BPLCON1; the shift shows a
  frame later).  Black after the 16th.

The copper writes each frame's colours while the CPU is still stepping them, so a colour shows the step only if its write
comes after the CPU's: `last_write()` counts the 68000's cycles.  With that, 2094 of 2100 colour samples from the
recording match (the 6 others are blur at small regions' edges).  Frame 0 (white) is tick 11456; 281 frames.

## On the Plus (ASiC's choice, 2026-12-20: mode 0 and sprites on the head)

`lgen.py` makes everything from `logo.py` and `lart.txt` (not in this repository); `lpart.inc` is the code, in block 0's page 17 (its free room).

- **Mode 0, one pen changed a line.**  Each 2 Amiga pixels are one mode-0 pixel (the pen nearest both).  15 pens plus
  black; before each line one pen may take another of the 31 colours (`lgen.py --art` chose them, `lart.txt`: 92 changes).
  Only 73 pixels are lost to the pens beyond mode 0's halving.
- **The snake's head in sprites.**  16 hardware sprites, 4 x 4 at Amiga (84, 112), X x 2 Y x 1: the head's 64 x 64 pixels at
  the original's resolution, in the 15 colours that put the most of them right.
- **Every frame's colours exact.**  A pen holds a colour index; each frame's 31 colours are a 64-byte palette in ROM (35
  distinct), copied to RAM in the border; a line's pen change is `pop bc`, `ld l,c`, `ld e,b`, `ldi`, `ldi` (15 us).
- **The fade-out's slide.**  By whole mode 0 pixels: 2 of the original's every second step, soft scroll 4 a mode 0 pixel (0, 4, 8,
  12); from 8 of the original's pixels on, R13 one word back and the scroll from 0 again.  (Half pixels, soft scroll 2, 6, 10, 14,
  showed garbage on the GX4000 from the slide's first step, though both emulators show them clean: ASiC, 2026-12-24.)  The
  soft scroll's bit 7 is always on (the first word, black, under the border: the scroll's left edge shows garbage else).
  The sprites' X moves with it.  (The original also hides the pixels that slide past its right edge; here they stay, as
  they fade to black.)
- **Screen.**  30 rows of 8 lines, 88 bytes each (R1 44): rows 0 to 21 in bank 0, 22 to 29 in bank 3, in the floor's
  88-byte slots.  Three CRTC frames: A (lines 8 to 183), B (184 to 247), the border (248 to 7, 72 rows of one line, its
  VSYNC at 272).  R6 0 from line 247 (black) and 30 from line 7, so the border is dark whether the CRTC blanks at
  VCC = R6 only (AceDL) or at VCC >= R6 (konCePCja).
- **Robust timing.**  The sync is DMA channel 2 (PAUSE 70, INT) from line 248, as in the floor.  AceDL's INT comes up to
  9 us late in frames where the pad's DMA channel plays: the R9 writes (7 at line 8, 0 at line 248) are placed at the
  line's start, ~30 us from the CRTC's decision either side; R4 71 mid-line 250.  (With them near the decision a late
  frame slipped the CRTC a row for good.)
- **The drums.**  The pad plays from 11477.  Copying its 311 volumes in the border would make it overrun, so the lines do it
  (`b_on` 1, as the bars): 2 a line in lines 10 to 164 through `LVR`, a routine in RAM that pages the sample in and back.
- **Filled by the floor.**  Every byte (picture, sprites, the lines' table, `LVR`) is copied in by the floor's steps (its
  README), from block 0's pages' free room: the picture's lines 2 to 7 and the rest at ticks 10900 to 10981, its lines 0
  and 1 (in the floor's rows) once the floor has shown those rows for the last time, from 11434.  The entry has only CRTC
  writes left: `lentry` in the floor's border, `ltr` at line 299 (frame 0's palette, the sprites), then the frames.
- **Time.**  The border's work ends by its row 36 of 71 (konCePCja and AceDL).

Checked: `tools/test_logo.py`, every frame from 11456 to 11741 in konCePCja as the model (the original's frames through the
pens and sprites), then black; `tools/test_floor.py` still verified.  AceDL: 250 frames with the CRTC on its rows, the hold
grabbed twice and every pixel as the model (26 colours one to one; only its status bar's line differs).
