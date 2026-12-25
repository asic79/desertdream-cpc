# Part 2's ninth scene: two flashes and the five discs

Tick 7844 to 8866 of part 2's tune.  `discs.py` is the model, to the bit, and makes the data; `discs.asm` (interrupts, space), `inks.asm` (the 16 inks), `draw.asm`
(the edges) are the Z80's side; `tools/test_discs.py` checks every pixel against the model.

- Read from the recording: the flashes' colours; the discs' fall, one curve for all five, 10 ticks apart; the way from the row to the ring; the ring: five discs 72 degrees
  apart, turned by Rz(-a) Rx(a) Rz(2a), a 256th of a turn a tick; it comes nearer by 2 a tick from 8164; a disc is lighter the nearer it is.
- Mode 0, each disc exclusive-ored with a code of its own (1, 2, 4, 8, 15): black, the five and each two on each other have a pen each.  In front of or seen through is only
  a matter of inks.  Three on each other have the pen of the other two; when both are to be seen, an interrupt changes that ink between them.  Wrong are at most a few pixels.
- One screen.  Only what lies between a disc's old edges and its new ones is changed, two lines at a time.  A disc is drawn when the beam is not on its way through it;
  if there is no time left for that, at once: then for a frame a disc can be seen half where it was.
- Nothing stored but the fall and the way into the ring.  Worked out during the flashes: half the width of a disc of each size at each line, squares, and the code for the edges, a
  piece for each row.
- Speed: a picture each 3 frames (50 ms of 60 needed) until the ring is near (8292), then each 4 (76 of 80).  None is left out, 10 of 252 are a frame late.  The
  original's size does not fit: most of the time goes to the bytes between the edges, and the nearest disc moves 34 lines from picture to picture.  So the window is 208 x 160
  points of mode 1 (the shape of the original's) and the discs are made smaller with it.  Tried: 256 x 200, 256 x 176, 224 x 176 (6 frames late), 224 x 160 (2 frames late).
- The code lies at 0x8000 and at 0x9000: 0x8E00 to 0x8FFF belongs to the tune.
- The split (line 55) is off from line 250 to line 26: it is line 311 too, and then the GX4000 begins the next frame with it (HW-105, docs/CPC-PLUS-NOTES.md).
