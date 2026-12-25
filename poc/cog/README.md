# Part 2's eleventh scene: the cog

Tick 9062 to 9658 of part 2's tune.  `cog.py` is the model and makes the data, `cog.asm` the Z80's side; `tools/test_cog.py` compares the screens with the model byte by byte
and checks inks and screen at every tick.

- The medal's white disc grows 24 teeth (9092), turns, flies about and comes past the eye (9492 to 9522); over it the ground flickers red and violet to 9594, then white,
  and fades to black.
- Mode 0, four pictures in a screen's four bit planes; three screens.  The edges are drawn with exclusive or, one pass fills them; the interrupt shows a picture by the inks and
  R12 alone.  So it moves 50 times a second where the pictures are ready in time.
- `path.txt` (not in this repository; place, size, turn) and `spin.txt` (not in this repository; its angle) are fitted from the recording.  It never swings back: it turns ever faster in one direction, and at 25 pictures a
  second 24 teeth only seem to go backwards.
- The flicker of red and violet stays as in the original, every second tick (our choice, 2026-12-14).  The big triangles in it are, on the Amiga, two bit planes that show
  memory with something else in it; ours are noise, triangles and the cog's own other planes.
- The window (72 bytes x 224 lines) is smaller than the Amiga's picture: what flies past is cut at its edges.
- Edge on it is at least three pixels wide, or it falls apart into steps and dots (HW-121).  In the burst, three pictures in 18 ticks and a third of
  a tooth's turn between them: at its own speed the teeth came where the others had been, and it seemed to stand.
