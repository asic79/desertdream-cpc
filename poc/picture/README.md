# Part 2's first scene: the still picture

In page 7 of the `.xpr`'s third block, after the desert's end (`poc/ending`): a skull in the sand, from tick 6 of part 2's
tune to 582 (the shots: `docs/SCENES.md`).  `tools/build_part1.sh`; `tools/test_picture.py` checks it.

- Nothing moves, so the Z80 does nothing but colours.  296 x 272 of the recording's pixels, over the whole height of the
  screen, in mode 0; before every line from the third on three of the sixteen pens get a new colour, so each place has sixteen
  of its own out of 4096.  Over the eyes, the teeth and the lizard 16 hardware sprites in mode 1's pixels.
- `picture.py --art` chose pens, changes and sprites (numpy; not part of the build): `skull.png` (not in this repository), `skull.txt` (not in this repository).  Its
  source is the median of thirty recorded frames from 277 s on, cut out at 86, 6 (592 x 544) and halved.
- The loop (`picture.asm`) is in step with the beam: one interrupt at line 1, HALT before it, then 64 us a line to the
  end of the picture.  Colours come by POP from a table in the upper ROM.  `INSTEP` is the delay: 24 to 32 us give a
  clean picture on konCePCja; it is 28.
- **No sampled sound while it runs**: the sound DMA takes the bus for a moment in every line, and the loop slips.
- A fade is another table for each of its steps.  In: every colour but the darkest starts at light grey and goes down to its own,
  a step each 2 ticks, so first it is an ink drawing.  Out (540 to 582): a step darker each 3.
- The screen changes shape in the black before and after it, the syncs always 312 lines apart.
- Part 2's tune starts with the picture: module tick 0 = 274.44 s in the recording = tick 12176 of part 1's.  (Found by the later
  cuts: they are on the first rows of its patterns.)
- After it the poem (`poc/scroll`), the board (`poc/board`) and the zooming text (`poc/zoom`), all in this page.  Then, until the
  next scenes are there: a screen to listen to the tune on, with left and right for its sections.
- Pages of this block: 7 the code, 8 to 11 and 21 the picture, 22 to 29 the tune; only those of part 1's tune it plays
  are left (12 to 20); 26 also has data of the board and the zooming text, 30 and 31 are the board's.
