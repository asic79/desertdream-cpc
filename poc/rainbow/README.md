# Disk 2: the rainbow cube, among 1024 stars

From tick 3744 (`poc/stars`: the stars' program goes on; the cube seen from about 3825, flying in) to the tune's position 13 (the
cube gone by about 4775, a flash at about 4865, then "BY THE WAY... BIG BALLS").  `cube.py` is the model.

## The original (read from its code: the stars' program, a state saved in FS-UAE at about tick 4200, `cache/work/disk2/s3/cube1.uss`)

- From 3744 an interrupt (0x4607A) does everything each frame, 50 a second: the stars (`poc/stars`, 256 pairs: 1024 with the
  mirror, one pair fewer a frame from the tune's position 11 row 0x2B8 on), the cube, the copper's colours.
- Dual playfield, 352 x 279: the stars in playfield 1 (2 bitplanes, as before), the cube in playfield 2 (2 bitplanes, 3 colours),
  in front.  So on a line: black, the stars' three colours and the cube's three.
- The cube: 8 corners turned by three angles (+8, +10, -12 a frame of 0x800, a sine table at 0x44600), its centre at a
  distance that the main loop changes (0x46D48: from far to 0xBB8 as it flies in, then away again), projected 400 / z about
  (176, 140).  Faces facing the viewer drawn as outlines by the blitter, then filled (each face its colour 1 to 3); the box the
  cube covered cleared each frame.
- The colours: each visible face's shade from its normal against a light (a square root, 8 steps, `0x46D28`); the copper sets
  colours 9, 10, 11 every second line from a ramp (each face its own direction in colour: red, green, blue and mixes, up 6
  steps and down 4), so the faces show bands of rainbow that move with the shade.

## On the Plus (ASiC chose A, the sprites, 2026-12-16)

Size, from the corners (8 at +-300, the centre 3000 away, 400 / z): the cube is 89 to 139 pixels across and down, 125 on average,
wider than 128 in about half the frames.  A line crosses three faces in about 10% of the cube's lines (at most 60 lines, when a
corner points at the viewer); otherwise one or two.

Mode 1 has four pens on a line: black and three.  The original shows up to seven (black, three for stars, three faces).  Two ways:

- **A: the cube in the hardware sprites.**  The 16 sprites, 4 x 4, magnified 4 across and 2 down: 128 x 128, a sprite pixel 2 of
  mode 1's pixels wide and 2 lines high.  Sprites are in front of the screen, as the Amiga's second playfield: the stars stay as in
  `poc/stars` (same code, their three pens), hidden where the cube is with no work.  The faces in sprite pens 1 to 3, those three
  colours written every second line by raster interrupts (the Plus's DMA writes only the sound chip, so this is the CPU: about 70
  interrupts a frame, about 2 ms).  Cheap: filling 64 x 64 sprite pixels is 1 to 2 thousand bytes a frame, so the cube can run as
  fast as the stars (25).  The cost: the edges are as coarse as mode 0's (176 across), and the cube 8% smaller to fit 128 (or its
  biggest frames cut).
- **B: all in the screen.**  Faces in screen pens, full mode 1 edges and the full size.  A pen is free for the stars on any line
  where its face is absent, so a star takes the free pen of its line (a lookup by row as it is drawn).  Above and below the cube
  the stars keep their three colours; on the cube's lines they are one colour; on the lines that cross three faces (10% of them)
  no pen is free and the stars there are left out.  Costs more: filling up to 139 x 139 pixels of mode 1 (about 5000 bytes) and
  the stars drawn round it, so the cube at about 15 a second while the stars run at 25.
- (Mode 0 for the whole scene, as before, would keep every colour but the stars would grow twice as wide where the scene before
  had them fine; not recommended.)

## The model (`cube.py`, 2026-12-17)

- The timeline: the first frame interrupt at tick 3745; the cube comes from 28500 at speed -240, one faster a frame, and rests
  at 2983 (speed -82) from interrupt 159 (tick 3903); from the tune's position 11 row 58 (`0x1436` = 0x2B8, 12 a row: tick
  4616) it flies off from rest, one faster a frame, to position 13 (tick 4844).  The first values are those of the earlier
  state (stars1.uss), and the only whole solution of the approach that ends where cube1.uss has it.  The disk's copy at
  0x14000 has the speed 0, a later value.
- Checked against cube1.uss (saved just after interrupt 477: its angles are 477 turns): its two copper lists are interrupts
  476's and 477's, word for word; its two cube buffers are those pictures but for ~256 pixels on the edges (the blitter's
  fill against a polygon's).
- The ramp: colours 9, 10, 11 (the faces drawn, in the order of the face list, slots 1 to 3) from copper line 0x58 (our line
  48: our line 0 is the original's 12), 80 steps of 2 lines, then black; above line 48 black too (the list's last values).
- (The disassembler in `prog2.txt` gives MOVEM's PC-relative addresses 2 too low.)

## The port's model (`port.py`, 2026-12-17)

What the Z80 draws, and what its pictures are checked against.  The grid: 64 x 64 sprite pixels (the 16 sprites, magnified 4
across and 2 down), top left at x 112, line 64; 8% smaller (the biggest pictures lose a pixel at an edge: the corners reach 70
of 64 / 0.92).  Picture m (ticks T0 + 2m and the next, as the stars') is the original's interrupt 2m - 1375: m 688 to 1236.
- Live: the angles, the distance, three axes from 8-bit sines (products >> 7), the 8 corners as sums of the axes, a division
  each (x and y in half pixels), the faces that turn clockwise in the face list's order (slots 1 to 3), filled between edges
  stepped in 8.8 (a shared edge stepped the same way from both faces).  From a table: the 6 faces' shades (the original's
  arithmetic with its square root), 3 bytes a picture.
- Against the original: the corners within 1.5 pixels; the pixels covered differ on the edges only (about 40 sprite pixels a
  picture, 90 at most); 25 pictures draw a face more or less, each edge on (2.5 pixels of area).  The ramp's colours equal.
- The pens: slot s on row j has pen 5 (s - 1) + 1 + (j mod 5).  A pen comes again 5 rows later, so the raster interrupts that
  write the ramp's colours have 4 rows (8 lines, 512 us) to do it, where one pen a slot would leave the line's border (about
  30 us, too short for three pens with the ASIC paged in).
- Covered at most: 2409 sprite pixels.

## The writer (`rcube.inc`, 2026-12-21)

A sprite loses its pixels on screen, for that line, while the CPU writes its RAM (GX4000 HW-155, konCePCja patch 0040).  The
first writer changed each row right behind the beam, a band still on screen, and left specks.  Now:
- `rdiff`, after the picture's spans: the pixels that change from the last picture (each slot's gains, the old union outside
  the new), as a list of entries, one per run and sprite (4 bytes: the first pixel's address, the entry into a 16-pixel fill,
  the pen), pushed with the list as the stack.  Port.py's pictures: at most 194 entries (792 bytes), 2.3 runs a row.
- `rwrite`, from the new picture's tick (rbot, line 200 of the frame before): the list popped into the sprites, band by band,
  while the beam is below the grid (to rqtop, line 52): about 4 ms of a window of 11.  A band the beam is above or past may
  still go (late); a band the beam is on waits.
- konCePCja: every frame of the scene as the models have it, the first frames too (test_rbwel: 1098 of 1098).
