# Part 2's sixth scene: the dot objects

Tick 4839 to 5648 of part 2's tune: "Dots are my favours...".  `dots.py` is the model, to the bit, and makes the few data; `dots.asm` the Z80's side,
`setup.asm` the making of its tables, `typing.asm` the text (also for `poc/curves`); `tools/test_dots.py` checks every pixel against the model.

- Read from the recording: the object turns by 3 and 2 steps of a circle of 1024 a tick about two axes, parallel projection.  A double cone
  grows; from 5118 each ring goes to its place on the ball at a constant speed (the radius 3/4, the height 5/16 of 2 pixels a tick) and stops there; from
  5396 all dots but two opposite fins of meridians fold onto the axis; a flash at 5600; then all shrinks while the axis alone goes down to nothing in 23
  ticks and out again, and the dots fade.
- 448 dots (the original: about 1150), 16 rings of 28, 50 pictures a second, all live: the only stored things are two outlines of 8 rings, a quarter of a sine and 7
  cosines.  The number is `RINGS` and `STEPS` in `dots.py`.
- Why it is fast enough: the object and each ring look the same turned half round, so one step of one ring gives four dots; and the dot opposite
  another has all the bits of its address turned round, as the screen is 64 bytes x 256 lines.  A multiplication is one look into a table, a page for each size from
  2 to 126 pixels, made at the beginning in the RAM under the lower ROM; so the ROM is off while it draws and the interrupt enters through the RAM's 0x38.
- A picture takes about 290 of a frame's 312 lines, the tune included.
- Two buffers, each with a list of where its dots are, for wiping.  The text is 15 hardware sprites, the cursor the 16th.
- The window is a little left of the middle (9 pixels), as the syncs stay where they are; the soft scroll already takes 7 off, and with that the window's
  last 7 pixels: nothing is further than 120 from the middle.
