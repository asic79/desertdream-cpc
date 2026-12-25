# Part 2's twelfth scene: the ball

Tick 9800 to 12211 of part 2's tune.  `ball.py` is the model and makes the data, `ball.asm` the Z80's side; `tools/test_ball.py` compares pictures with the model byte by byte
and checks that each one is there at its tick.

- A teal disc uncovered from below; from 10230 it shrinks, from 10364 lines grow out of it, turning in space; from 10728 it beats every 48 ticks; large from 11516; from 11892
  smaller, and down out of the picture.  Radii and times are measured in the recording.
- Mode 1: one bit plane the disc, the other the lines.  Two screens; on each only what has changed is drawn; the lines are erased by the list of the bytes they went into.
- The lines' ends are worked out live (three angles, nine products as sums, a generated piece of code that adds up multiples), the lines drawn live.
- 12.5 pictures a second while there are lines (every 4 ticks, as the original's beat steps), 25 before.  26 lines, 22 when large; the original has about 60, and white points
  where they cross.
- Precalculated, because working it out was too slow: the disc's outline for each radius (2 KB), and the beat's two largest steps, 44 to 63 and 36 to 54, as code that
  writes their bytes (7.5 KB, in the free ends of pages 27 to 29).  The slowest picture of the beat: 105 ms without (and 30 lines), 71 with them (and 26); there are 80, less
  four interrupts.
- A picture's time has to be counted with the CPC's own timings (every instruction a whole number of microseconds): a count by plain steps of the simulator came out at half.
- The interrupt has its own stack: the lists lie under the lower ROM, which it switches on.
- From tick 12048 the window has 256 lines, its rows 64 bytes (R1 = 32, R6 = 32), so that the ball sinks off the screen's end as the original's,
  not 32 lines above it (HW-122).  `ball.py` finds the bytes of the lines' code that differ for such rows (`places`), the code changes them.
- The triangle (the original's: 474.04 s, magenta): twice two flashes of 6 ticks about the still disc before the lines (9982, 9994, 10174,
  10186).  From 9940 to 10196 it is in both screens' lines plane, its pens hidden (pen 1 black, pen 3 teal); the frame's interrupt makes
  them magenta for the flashes (`bltrp`).  Its bytes are the disc's and its own, written, not read and changed (`trlists`), so the
  code (`trrom`) runs in the upper ROM after them.  The tip, 24 lines above the window, in four sprites: the ASIC shows none outside the
  picture (HW-139), so meanwhile the window is 3 rows taller at the top, those rows black (`blshp`, steps 7, 8 and 5, 6).
