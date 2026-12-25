# Part 2's fourth scene: the text that grows past

Tick 3100 to 4264 of part 2's tune.  `zoom.py` is the model and makes the data, `zoom.asm` is part of `poc/picture`'s page;
`tools/test_zoom.py` checks every pixel against the model.

- Read from the recording: the letters (`font.txt` (not in this repository), 8 x 8), the size at every second tick (`scale.txt` (not in this repository)).  The text moves a letter's pixel
  to the left each tick, and the left edge of the screen is always at the edge of one.
- A letter has eight rows, so a picture has eight different lines at most.  Up to 55 lines high they are all drawn; above, only the
  eight, and the ASIC's screen split repeats them down the screen, up to 33 raster interrupts a frame.
- All in the RAM at 0x4000: lines are drawn by PUSH with the interrupts on, and what an interrupt puts there has to be read
  back; at 0 and 0xC000 that would read the ROM.
- The eight colours come with three pens, each set a row before it is needed; below 16 lines three colours do.
- The split's delay `ZDELAY` is 8 us.  It was 30, the middle of what is right on konCePCja (6 to 52), and the GX4000 showed garbage
  (HW-79): probably too late: AceDL wants the split before its line's display ends (30 right, 36 not; `tools/emupatches/SPLIT-TIMING.md`).  For lines that follow each
  other the loop is exactly 64 us long; before, it slipped and the later ones came too late (`docs/CPC-PLUS-NOTES.md`).
- A picture every 3 ticks, always (`EVERY` in `zoom.py`): 16.7 a second.  As fast as each could be made it was 25 and more when small, 17 at the largest, and uneven:
  jittery on the GX4000 (HW-82).  Under 16 lines, where it is cheap, every 2 ticks: 25 a second (HW-99).  At odd ticks the size is half way between two of the recording's.
- The smallest part, ticks 3964 to 4032, is a parabola: there the letters cannot be measured in the recording, only the text's right edge.  Letters whose pixels are smaller
  than the screen's are looked up always at the same places of the text (`phase`), or they would change their shape with every picture.
- At the end it goes black before the cube's code is copied over the interrupts' lists.
