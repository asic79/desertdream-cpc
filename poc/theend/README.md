# Disk 1's last scene: THE END, OF PART I, the second disk

From tick 12180 of part 2's tune (black until 12262) to its end; then the demo begins again.  `theend.py` is the model, to the bit, and makes the data;
`theend.asm` runs in page 7 with the other small scenes; `art.py` made the artwork, once (numpy); `tools/test_theend.py` checks every pixel.

- Mode 1.  Both words lie over each other in the RAM as they are in the end: a pen for each and one for where both are.  Nothing is drawn while it runs.
- THE END falls by the CRTC's start address, the ASIC's split (the empty RAM over or under it) and its vertical scroll: 50 steps a second.
- OF PART I is there from the beginning, with pens that look like what is under it.  What slides are 15 hardware sprites with half the detail ("OF" and "I": a quarter,
  down); the white flash when it lands hides that they give way to the real letters.  While it slides it does not let THE END through, as it does in the original.
- The disk: each line has three pens of its own, changed in step with the beam (64 us a line; 4 to 36 us after the interrupt are all right on konCePCja, it is 20), and 16
  sprites over what has more colours, some with rows 2 or 4 lines high for the long dark edges.  1164 of 27000 points are another of its nine colours.
- The disk's fade: a table of all lines' colours for each of 11 steps, worked out in the black before.
- No sampled sound may play over the disk; "REVOLUTION" is over 9 frames before it.
- Until the scenes between are there, the tune's screen leads here by itself at tick 12180, or by DOWN.
