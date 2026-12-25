# The opening

The demo's first 28 seconds over its tune (subtune 1): the eyes, the KEFRENS letters,
the credits, the sky with its stars.  `tools/build_intro.sh` -> `build/intro.cpr`;
`tools/test_intro.py` checks it on the emulator.

- The clock is the tune's frame: `script` in `intro.asm` says what happens at which.
  The moments are measured on `cache/ref/desert-dream-amiga.mkv`:
  tick = (seconds - 37.28) * 50 + 321.
- The letters: `letters.py` has them as trapezoids, with their sizes and paths, fitted to
  the original's frames.  The Z80 fills them live, inverting what is there (the original's
  look where two overlap).  A buffer remembers its moment: only a letter that moved is
  inverted away and drawn again.  About 10 pictures a second (the Amiga: 25), 11 as the
  word shrinks; each is drawn for the moment it will show.  0.9 of the Amiga's size: the
  word was wider than 320 pixels.
- The eyes: four hardware sprites, 9 pictures; the next one goes into a second set of four,
  the interrupt changes over below the eyes.  The credits and stars: the original's
  pixels, 1 bit each (`art.bin` (not in this repository), by `gen.py --art`; the build does not need the recording).
- Fades are the palette's, a text never darker than the sky behind it.  The sky: pen 0
  by raster interrupt, 160 lines as the original's window.
- Pad: up / down the tune's section, the pictures follow.
- The ship (tick 1318 to 1994), live 3D.  `ship.py`: 13 corners (mirrored), 23 facets, 45
  keys of a path and one light, solved from the recording (hand-traced corners in 10 frames,
  then the path fitted to every second frame).  The Z80 (`ship.asm`, a cart page of its own
  running at 0x0000, the interrupt's head the same bytes as in page 0) does the path,
  rotation, hidden faces, light, perspective, clipping and fill.  No stored pictures.
  Three ways onto the screen, by the stretch of the path (`gen.py`: `regimes`): near, with
  faces cut at the near plane and the window; a quick one, where the filler (`polyfast.inc`, with `faces.inc`, both also the desert's)
  clips by itself; far off, a linear perspective.  Products by tables of squares.
  `tools/test_ship.py` checks it against the same in floating point, and prints the times.
- Its speed on the emulator, in four stretches of the path: 12, 9, 10, 22 pictures a
  second (the first version: 7, 5.5, 6, 10).  Most of a near picture is the fill itself and
  emptying the last one's box.
- The Earth (tick 1996 on; `earth.asm`, a page of its own as the ship's; `earth.py` makes its
  data from `earth.bin` (not in this repository), the original's pixels).  Mode 0, as the original's 9 blue greys need
  9 pens.  The disc is stored four times, half a mode 0 pixel apart, and moves a step in 4
  ticks as the original does (12.5 a second): drawn out of sight ahead of its time, its own
  border of sky wiping the trail, then the stars again where the sky is.  Captions: the small
  line in hardware sprites (320 pixels fine, 13 of them), the names in the picture, their
  strokes on whole mode 0 pixels.  A scene may keep another mode and the upper ROM on: the
  interrupt gives back `garom` and `uppage`.
- The modes: eyes, letters and credits in mode 1, the ship and the Earth in mode 0.  The
  stars are two mode 1 pixels wide throughout, so a change of mode is not seen; the frame
  interrupt changes it with the picture (`newga`).  The ship's seven flat greys are the
  original's, pens 4 to 10.  Its fill is as quick as it was: bytes, as wide in either mode.
  A right edge reaches half a pixel further (`OVER`), or sky shows between two faces.
- FANTA, of the SID's tune, and TARGHAN, of part 2's AY tune, are not in the original's credits: their F, N,
  R, G and H are drawn in `earth.py` after the original's letters.
- At power-on the screen stays black for 2.5 s in its shape before the eyes open, so that a scaler (an OSSC)
  has locked on (HW-123..131).
- The flight past the Earth (tick 3030 to 3664): `ship.asm` assembled a second time with FLY, in
  pages of its own, with `fly.py`'s data.  The ship does not turn, so its corners are constants
  plus a place from a table, its visible faces and their order come from lists, and what it covered is
  copied back from a page with the Earth and the stars laid out as on the screen.  `test_ship.py fly`.
- The zoom (tick 4011 to 4139, `earth.asm`): live, nearest pixels.  Each source row is 256 bytes of
  ROM, its pixels as ready-made bytes; a picture is a generated run of LD L,n: LDI, and a row
  shown again is copied from the line above.  Then all the colours step to white (4140), and from
  4219 to black: the end of this cart.  It is full now: 32 pages, 512 KB; the demo goes into an .xpr.
- In `build/part1.xpr` (`tools/build_part1.sh`) the cart goes over to the next block at tick 4181,
  while all is white: `poc/egypt`.  `kernel.inc` and `blocks.inc` serve both.
