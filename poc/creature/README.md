# Disk 2: the golden creature (ticks 6746 to 9033)

## The original (read from its code: disk 2's plain ADF and FS-UAE states `cache/work/disk2/home/Save States/dd6`, `dd7`)

`creature.py` is the model; its docstring has the details.  In short: a picture of a golden creature (176 x 240, 32
colours) fades in from tick 6746 (a step each 2 frames, to 15/16) and out from 6952.  Then a rotozoom of a 128 x 240
texture made from the picture: 31 columns by 63 rows of cells (the copper's colours on a still bitplane pattern), rows
of 4 and 3 lines in turn (3 and 4 for the odd pictures), and 14 rows of reflection (rows 62 to 49 again, each colour
halved).  A picture each 2 frames from 6982, 1026 in all, zoom, angle and position stepping each picture; the last ~30
are dark by themselves.

Checked: the copper lists of FS-UAE states at pictures 17, 315, 316, 514, 515 and 714 equal the model's; the recording
(`cache/work/disk2/disk2.mkv`) matches its pictures and fades at the ticks above.

## On the Plus (welcome.xpr, from tick 6742: the tunnel's loop, all its pictures shown and the screen black)

`cgen.py` makes the data and the rotozoom's frame code; `cpart.inc` is the part (block 2's page 1, the upper ROM).

- **Colours**: the 32 colours as 16, one palette for both halves (merged by least error over the picture and the texture).
- **The picture**: mode 0 at half its width (a pixel is two of the original's), bank 0, 62-byte rows (R1 31), lines 7 to
  246; its pens faded by the interrupt at line 255 (the tune, then the step for the tick).  Meanwhile the main loop puts
  the rotozoom's things in RAM.
- **The rotozoom**, a picture every 3 frames (16.7 a second; the original's due then, `shown(m)`): each cell one byte.
  The texture is read straight: columns 0 to 63 from block 2's page 7 as the lower ROM at 0x8000 (the tune's first page,
  done with by then), 64 to 127 from RAM at 0xC000; a texel at 0x8000 + 256 x column + row.  u and v as 16-bit (2u, 2v):
  across a row the original's carry from v into u is added always, each row's start is exact (the carries counted in
  closed form, `rb`), so 161 cells of all 1026 pictures' 2 million differ from the original's.
  Each line from 304 to 263 is a CRTC frame of its own (R4 = 0, R9 = 0, as the bars) showing the 2 KB row R12 and R13 name;
  rows are 32 bytes (31 cells and a black one) in a buffer's first 2 KB (A at 0x0000, B at 0x4000: the kernel's pushes are
  its stack too, so not under the texture's ROM), shown from 24 bytes before them, those 24 under 15 black sprites.  Rows
  always 4 and 3 lines (the original's even pictures: the odd ones' layout takes half as many CRTC writes again, more than the
  frame has).  The reflection: R13 back to rows 62 to 49, the pens darkened at line 214 (`cpswap`, from the ROM: the ASIC's
  page hides RAM at 0x4000) and back at 263.  Lines 264 to 303 are one border frame (5 rows, VSYNC at 272, as the scroller's).
- **The frame's code** (`ckern.inc`, RAM at 0x4800, the same each frame): from line 304 (the raster interrupt at 302, HALT)
  the tune's 311 drum volumes for its DMA list (music.inc's copy, BARSDMA), then 21 of the picture's 63 rows: the row break
  `rb`, then 31 texels of 16 us and a push each 2; the CRTC's writes put in at the lines that need them (padded where a row
  break would pass one).  The work ends at line 255, the code at 268; then the border: the tune, each 3rd frame the next
  picture's values (24 bytes from the free room of pages 12 to 15, put in RAM the frame before, `cprep`; poked into `rb` with
  pops).  In konCePCja every HALT of the 2051 frames is by line 297 (one; the rest by 294), the sync at 302.

Room: page 7 (texture A), the free room the tunnel left in pages 1 (the part, 11 KB), 3 and 5 (the picture, texture B,
picture 0), the ends of pages 11 to 15 (the rest, the pictures' values).

Checked (`tools/test_creature.py`): konCePCja shows every rotozoom picture byte for byte as `cgen.cpc()`, the fade's pens,
every frame's HALT before the sync, the tick one more each frame; AceDL shows the same pictures (looked at, 6900 to 9100).
