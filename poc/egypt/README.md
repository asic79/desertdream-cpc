# The desert

The second 512 KB block of the demo's `.xpr`, from tick 4181 of the first part's tune on (the
shots: `docs/SCENES.md`).  `tools/build_part1.sh` -> `build/part1.xpr`, the opening and this;
`tools/test_part1.py` checks it on the emulator.

- The change of block (`poc/intro/blocks.inc`): while all is white, right after a frame's
  interrupt.  Page 0 of the other block starts with the RAM as it is.  The tune's pages are in
  both blocks at the same place, its variables at the same addresses (`shared.inc`, made from
  the opening's symbols), its sound lists play on: no frame is lost.  Back (the pad, or the tune
  starts again): silence, and the opening starts afresh at the section in register I.
- The interrupt is the opening's (`poc/intro/kernel.inc`), with a list of colours that changes
  from picture to picture.
- The background is pen 0 only: the sky's eight colours keep their distance to the horizon, the
  ground's are as far below it as the eye is high.  The Z80 makes the list from those two
  numbers, at least two lines between two colours.
- White to the desert: no colour is darker than a grey that goes down a step every 2 ticks.
- `cairo.png` (not in this repository): the caption, from the recording (`egypt.py --art`).  Its white and its shadow
  leave the sky's colour in 15 steps.
- The flight over the pyramids (tick 5035 to 7605; `flight.py` the model, `flight.asm` the Z80):
  - The world and the path are measured from the recording: the corners of the three pyramids and
    the eye's place fitted over the whole shot at once, then the path as B-splines, 81 keys,
    against every other picture; most fit within the edges' pixels.  The first 80 ticks show no
    more than the pyramids' tops: the path there rests on those.  The sun from the shadows.
  - Live: the eye from a table, an entry every 2 ticks; 18 corners turned and put into
    perspective, the faces the eye sees, the shadows, the order; then the ship's polygons
    (`poc/intro/faces.inc`, `polyfast.inc`).  A pyramid out of sight is left out early.
  - Each picture has its own list of sky and ground colours; it changes together with the
    picture and the inks.
  - White letters, black shadows, two tones of sand and the background are five colours; mode 1
    has four.  So the sunny sand is dots of the letters' creamy white among the other sand, close
    to it in colour, and the same with and without a text: a pattern that comes and goes with
    the text was seen on hardware (HW-42, HW-45).
  - The texts are typed, a letter or a new line a tick, as in the original.  Over a moving
    picture the whole text is code (`letters.asm`, three pages), only its rows the pyramids touch.
  - Speed on the emulator: 20 pictures a second while the pyramids are small, 8 to 12 as they
    fill the window, 4 to 6 with a text over it.  The original: 25.
  - `tools/test_flight.py` compares it with the model pixel by pixel; `tools/test_part1.py` the
    pictures at rest on the emulator.
- Past Kefren (7291 to 7605), one more stretch of the path.  Only Kefren is in sight, so how far
  away he is follows from the eye's height, which the ground's lines give.
- The ship far off (7605 to 8201; `far.py`; on the ground from 8082 on, the original's is still in the air at the cut): 19 pixels wide at most, in three hardware sprites of
  half pixels.  The recording's flickers, its parts being narrower than a pixel; pictures cut from
  it jittered on hardware (HW-43).  So its outlines are drawn anew, after the mean of the recording's
  last 150 pictures each enlarged by its distance: 265 smoothed pictures, one for each quarter of a
  line or pixel it moves, up to 50 a second.  One is made ready in three sprites not seen, and
  shown right after a frame's interrupt.
- The melon's four views (8201 to 8997; `melon.py` the model, `melon.asm` the Z80), ASiC's idea:
  polygons for the ship, sprites for the melon, for the green and red that the four pens do not have.
  - The ship on which it sits, and later its side, are more corners and faces for `flight.asm`
    (assembled a second time, with MELON: page 6, the same code in the RAM), behind it the same
    pyramids on paths of their own.  With the ship there are greys among the pens, so the sand is
    one; later all three pens are sand, and no dots are needed.
  - The melon is a wedge, two flat faces that meet in its upper edge, the rind between them, fitted to the
    recording's pictures in all views.  `melon.py` draws it in up to 16 sprites, its inner edges
    smoothed; wider than 64 pixels they are enlarged.  The cart holds what changes from picture to
    picture, as a stream with a piece for each tick: pages 10 and 11.
  - The interrupt writes a piece a frame, at most about 3 ms, between the window's end and its next begin, and
    all places: the melon moves at 50 Hz, whatever the polygons take; on the ship it moves
    only with the ship's pictures, or the two would slip against each other.  Sprites for the next view
    or for a finer picture are filled beforehand while they are not in use.
  - A cut: the first picture of the next view is made early and waits for its tick; pens, colours,
    sprites and picture change in one frame.  The flash at 8517 is white from the interrupt until
    the second view's sprites are written.
  - To white, from 8995 on, the tune's blast: a step more for every colour each 2 ticks, the sprites' too.
    (The recording: 8950, a step each 4, the blast a second later; on hardware that did not look in time, HW-52.
    So everything from the launch on is a tenth slower, the cuts at 8677 and 8801.)
  - A picture's change keeps the interrupts off for less than a line: longer, and the colours'
    next line is missed, and with it a frame of the tune.
- The blast (9401 to 9809, when the third block takes over in the black: `poc/ending`; `blast.py` the model, `blast.asm` the Z80, in page 0): still, in the
  standard screen, 320 x 200; the original has its window of 160 lines.  Five rings, a pen each, in mode 0; the pyramid's edges with their golden rim
  in 16 sprites of mode 1 pixels.  Each colour is faded by itself.
  - It was over the whole screen (384 x 272) until HW-123: the change of shape moved the syncs, and the OSSC lost its picture going in and
    coming out.  ASiC's choice: the standard screen, less risky.  The picture is where the overscan's was, less 32 pixels at each side
    and 40 lines above; the ground (black) from line 160 on, as the original's window ends.
  - The screen at 0xC000; the sprites' pixels are unpacked there first, while all is white.
  - From line 160 on all is pen 0: there the frame's interrupt changes colours, and the music the mode for a while.
  - konCePCja shows the sprites in their place since upstream PR #224 (before, they sat 4 lines too low).
- Pages of this block: 0 to 11 are used, 12 to 30 the tune's: only 31 is free, but 4, 9 and 11 are half
  empty.  Only pages 0 to 7 can run at 0 (RMR2); the upper ROM reads them all.
- The interrupt's flip of a new picture takes only its mode, not the ROM switches: one still pending from the last pyramid switched the upper ROM
  off in the middle of the far ship's reading from it, and the GX4000 crashed (when played through, not when skipped to; `poc/intro/kernel.inc`).
