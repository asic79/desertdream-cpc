# Disk 2: the chequered floor (ticks 10792 to 11455)

## The original (read from its code: the FS-UAE state dd8/5, `cache/work/sinedots/dd8-5.bin`, code at 0x37000)

`floor.py` is the model; its docstring has the details.  In short: one bitplane picture of 352 x 256 (`fsrc.bin` (not in this repository)), each line
stripes of one width about x 177 (100 pixels at the top, ~4 at the bottom: a floor's columns in perspective).  A copper list
of 280 lines (352 x 280, DIW 0x1C71 to 0x33D1) sets for each line which picture line it shows, COLOR00 and COLOR01; the
vertical blank interrupt rewrites it each frame from the sum of two sines (`fsine.bin` (not in this repository)) that move at different speeds, so
the floor bends and its depth changes line by line.  The rows of the chequer: a counter less the depth each line, so near
rows are tall and far ones thin; each row the next of five colour families (`fcols.bin` (not in this repository), 11 shades by depth), the stripes'
colour and black swapped from row to row.  50 frames a second; from 3 lines at the top it grows by 3 lines a frame to the
whole height (92 frames).

Checked: state 5's copper list, all 279 lines, and the next frame's start, equal the model's.  The recording (fitted at 32
points, 94% of the pixels at the best) gives the time: frame k at tick 11106 + k, the first at 10792, the last at about
11455; then the KEFRENS logo.

## On the Plus (option A, ASiC's choice, 2026-12-19)

`fgen.py` makes the tables and checks the Z80's way (`walk`) against the model (`cpc`) in every frame; `fpart.inc` is the
code, in block 1's page 11 (its free room) with its tables in page 21's, from SINEDOTS's end (10785).

- **Pairs of lines.**  Each pair is a CRTC frame of its own (R9 1, R4 0): 139 pairs from line 299 to 264 (the original's
  lines 28 to 305; its line 306, the last, is left out), then a frame of 34 lines (265 to 298, its VSYNC at 272 as in every
  scene) for the tune.  So the floor's slanted edges step every 2 lines, and its rows' edges fall on even lines only.
- **77 rows.**  The picture's 255 lines are shown with 77 of them, chosen by `fgen.py --choose` (the fewest pixels wrong,
  each line weighted by how often it is shown: `fkeep.txt` (not in this repository)).  They sit at 88 bytes apiece in the first 2 KB of the four
  banks (RA 0) and again in the next 2 KB (RA 1), mode 1, the first word under the border.
- **A step a pair, 128 us.**  With interrupts off, the Z80 works out each pair as the original works its lines: the two
  sines read backwards (SP two a line, BC one), the row counter, the next family and parity (one of 10 copies of the step),
  the pair's row into R12/R13 and its two pens in the blank before it.  The border works out the next frame's start and its
  pairs 0 and 1, then waits in a HALT for the sync at line 298: DMA channel 2's interrupt, from a list (PAUSE 33, INT,
  STOP) started at line 265.  Not the raster interrupt: in a frame of 1-line rows konCePCja and AceDL count its line
  differently (FINDINGS.md A5), while a DMA list steps once a line in both (and on the GX4000).
- **The drums' volumes are not copied.**  No drum plays in the floor's ticks: their DMA channel is off throughout (the
  test checks it), so the tune leaves the volumes (`b_on` 1) and the floor skips them.  The logo after it copies them
  in its lines (`poc/logo`).
- **It fills the logo's RAM.**  The 14 us each step had spare (where the drums' volumes were) copy 2 bytes from the upper
  ROM (`exx`, 2 `ldi`, `exx`): HL', DE', which nothing in the border touches.  `fhalt0` reads the plan (`lgen.py`, block 1's
  page 29) when the tick reaches its next entry, puts DE' back at a sink in idle frames, and `fsync` selects block 0 and
  the copy's page; `ftr2` selects block 1 again.  The rows are laid so that the 30 the floor leaves first are in the
  logo's slots (`fgen.py`'s `slotrows`), so its lines 0 and 1 can be copied in the floor's last 22 frames.
- **Timing.**  The border needs about 8 lines besides the tune; the tune takes up to 24 lines in these ticks
  (`cache/work/floor/tune2.txt`).  The HALT's row, measured in every frame (`cache/work/logo/probe4.txt`, with the logo's
  copy, which costs 29 us): at worst 33.12 at tick 11294, 37 us before the sync's INT (~33.7); without the copy it was
  ~1 line.  (The 3.5 lines once written here came from the tune's 24 heaviest ticks only.)  The setup copies the rows already expanded (`fgen.py`'s banks: pages 11, 17 and 19) and ends about
  110 lines before the entry at line 255 of tick 10791, so the first frame is on time; were it ever late, the border
  catches up to the frame the tick says.

Checked: `tools/test_floor.py`, every frame's picture from tick 10790 to 11456 in konCePCja, all of its 272 lines on
screen; its first 9 lines (CPC 299 to 307) are above konCePCja's screen, as in the original they are above the usual
picture.  AceDL: three frames grabbed (ticks ~10860, ~11012, ~11303), every sampled pixel as the model; black after.
