# Disk 2's first scene, part two: the bars

Tick 1218 to 2169 of subtune 3 (951 Amiga frames, 50 a second), after the WELCOME scroller.  `bars.py` is the model.

## The original (read from its code, not the recording)

- The code is on disk 2 at offset 0x400, loaded at 0x45000; a vertical blank interrupt (0x4518C) runs seven phases, each changing two
  speeds, the height's and the distance's (`Bars.frame`).  A state saved in FS-UAE (`cache/work/disk2/bars.uss`, frame 402) matches the
  model's copper list on all 256 lines.
- 21 bars, each a point (y, z) turned about the horizontal axis by the angle (+10 a frame, 0x800 a turn), its height and its start in
  a band of colours (6 bands of 24).  Divided by the depth: the top line, the height, the width (row 0xF000 / z, at most 175).  Later
  bars are drawn over earlier ones; one of four orders, chosen by the angle's quarter, puts the near ones last.
- One bitplane, 352 x 256 (overscan: DIW 0x2971 to 0x29D1).  The copper sets for each line the bitplane pointer to a row of a library
  at 0x60000 (row r: pixels 176 - r to 175 + r, so 2r wide, centred) and colour 1 from the band.  Paper 0x306.
- `orig.bin` (not in this repository): the original's bytes 0x4553E to 0x4591F (the band, the start values, the four lists); `sine.bin` (not in this repository): its sine table,
  1024 words, made at run time and not a plain formula.
- The recording is scaled and can be caught half way through a frame, so it does not compare pixel for pixel; it gives the start
  (the bars show from tick 1219 to 2163).

## On the Plus

ASiC's choice (2026-12-15): ready-made rows, as the Amiga does, through the CRTC's line-by-line trick; 50 pictures a second
where it fits, every line exact, mode 0.  (Drawing was measured first: 44 % of pictures would miss even 25 a second.)

- The trick (`tools/emutests/rlal_test.asm`, HW-130: it works on the GX4000): R4 = 0 and R9 = 0 from line 0 to 255, so that each
  line is a frame of its own and takes its address from R12 / R13, written in the line before; pen 1 is written in the same line.
  Then R9 = 7, R4 = 6, R7 = 2, so that the frame is 312 lines and its sync where the scroller's is (no change of shape).
- Only RA 0's slices can be shown: 4 x 2 KB, room for 88 rows of 45 words, 22 a bank.  Row n: pixels 88 - n to 87 + n in pen 1.  The
  original's row r (2r wide of 352) becomes n = (r + 1) / 2.  A line with no bar: any row, pen 1 the paper's colour.
- The frames are runs of lines (`runs.py`, checked against the model): a run is a row and where its colours start in a sequence of
  its band and height (118 sequences, 6 KB, copied at the start into the holes of bank 2 the rows and the kernel leave).  951
  frames, 14728 runs, 31 at most in a frame: 5 pages, 5 bytes a run (the count, R12 / R13, the colours' address).  Each frame's
  are made 8 bytes a run in RAM in the border (`POP`s in the lines).
- The lines are timed by counting, interrupts off: on a GX4000 the sound DMA takes no CPU time, not a microsecond a line
  (HW-146; AceDL agrees; konCePCja with `asic.dma_cpu_free=1`, patch 0037).  Each line is a 64 us step from BTC = 44 us into it
  (CRTC character 52): it writes the colour the step before worked out (it lands at characters 56 to 58: between the end of the
  line's pixels, ~46, and the next line's first, ~66), then, a run going on, the next colour and two of the tune's sample volumes,
  or, a new run, its row (R12, R13, from about 17 us into the next line) and its first colour; both ways 45 us, then a wait.
  (Before 2026-12-16 each line started from a DMA channel 2 INT: on a GX4000 that INT comes 2 us late, 11 when channel 0 runs a
  LOAD first, HW-142, so the colour changed inside the picture at the left, HW-143; and in AceDL, later still, the frame ended early.)
- The volumes: the tune's copy of a frame's 311 volumes into its DMA list (34 lines in the border) is done by the lines, two each
  line a run goes on (223 such lines at least); when the 311 are done the rest go to RAM no one uses (0x0800).
- The border (lines 256 to 311, one frame of 7 rows): R9 = 7, R4 = 6, R7 = 2 at line 256; the raster interrupt set to its line
  54 (line 310); the tune; the next frame's runs; HALT, at line 304 at the latest, until that interrupt; line 0 from it (the
  handler starts at CRTC character 57 of line 310, measured; line 0's CRTC writes at character 9).  It is the only interrupt
  (IM 2, every slot the same handler: the Plus's vectored interrupt bug cannot send it elsewhere).  Before the first frame the
  same at line 255 of the scroller's last frame.
- The setup (the rows, the colours) takes 4.7 frames, from tick 1211.
- konCePCja's Z80 did not give the bus to the DMA while in HALT (a HALT waiting for a DMA INT never ended): fixed in the local
  build (the real Z80 does, at the end of each of HALT's M1 cycles).
- The test: `tools/test_bars.py`, every line of every frame against the model.
- The whole per-line lists precalculated instead: 487 KB, 27 KB with lzma, 53 with zlib; too slow to unpack every frame.
