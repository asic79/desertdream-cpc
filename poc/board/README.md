# Part 2's third scene: the DESERT DREAM board

Tick 1470 to 3049 of part 2's tune.  `motion.py` is the model (measured from the recording), `board.py` makes the data, `board.asm`
is part of `poc/picture`'s page; `tools/test_board.py` checks every pixel against the model.

- The board is a picture of 140 x 194 in mode 0 (`board.png` (not in this repository), the palette its own).  Everything that happens to it is a list for each
  line of the screen: which of its lines, and how wide.  First it is jelly (lines, width and bulge swing out), from 2000 the side of a box
  that turns, at 3034 a white flash that fades in 15 ticks.
- A width is a chain of copies that leaves columns out or doubles them, a page for each width from 48 to 76.  A second copy of the picture,
  half a byte to the right, gives the odd widths.
- Two buffers (the RAM at 0 and at 0xC000).  9 pictures a second as a box, 10 to 11 as jelly; a picture is for the tick it
  will be seen at, so it keeps time with the tune.
- The board's 208 lines are in the middle of the screen, 32 lines down, with the syncs left alone: the CRTC begins with four rows of
  empty memory, 36 words wide, all pens black; an interrupt in the last of them sets the colours and the width, and the ASIC's split
  goes to the buffer.  The box's corners swing out 0.6 times as far as the original's, so that it fits.
- The jelly comes in from above and is cut at the window's first line, as the original's is at the screen's.
- The original moves at 50 pictures a second.
- Faster than 9 pictures a second (asked after HW-122): the time goes into the copies, an LDI for each byte of each line, some 70 ms for the box
  at its widest; 15 a second leaves 60 ms in all.  Lines made beforehand for each width and copied by the stack would need some 350 KB; the
  cartridge has about 76 KB free, in pieces.
