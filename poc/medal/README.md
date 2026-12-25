# Part 2's tenth scene: the unicorn medal

Tick 8866 to 9066 of part 2's tune.  `medal.py` is the model and makes the data, `medal.asm` the Z80's side; `tools/test_medal.py` checks every pixel.

- `medal.png` (not in this repository; 110 x 220, mode 0, 16 inks) and `fades.txt` (not in this repository; those inks every second tick) are made from the recording: the flash, the fade to its teal, the
  fade to white are nothing but inks.  The picture lies in the ROM as it is, 12 KB: unpacking it would take longer than the flash.
- The window is 72 bytes x 224 lines, 24 lines down.  No split: while the screen is all of one colour the frame gets three rows more, once, and the syncs then come
  three rows sooner in it; they stay 312 lines apart.
- The flash begins at 8866 (the original's tick), the medal is there from 8872: four ticks of copying.
- Pages 12 and 13 of the third block had the first half of part 1's tune, which that block never plays.
- After it come the cog (`poc/cog`) and the ball (`poc/ball`).
- The change of shape begins a frame after the medal's start: its first interrupt can be the discs' own, late, in any line, and then both
  steps fell in one frame and a sync came too early (the OSSC lost its picture once, HW-120).
