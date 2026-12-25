# Part 2's fifth scene: the cube that is not filled

Tick 4268 to 4839 of part 2's tune.  `cube.py` is the model and makes the data, `cube.asm` the Z80's side; `tools/test_cube.py` checks
every pixel against the model.

- Read from the recording: the cube turns by 10, 8 and 14 steps of a circle of 1024 every second tick, and it always has the same size.
  What looks like a zoom is its pixels moving apart (`scale.txt` (not in this repository), every second tick): those are the 10000 dots of the text; here it says 4500, about what is drawn (4065 to 5093).  Only in the
  middle of the scene is it really smaller.
- So a face is traced in the small cube's own rows and columns, in bytes, and two tables say where a column and a row are on the screen.  A
  row of a face is a piece of one long row of dots, copied with a mask at both ends; with the pixels side by side a plain fill.
- The corners and colours come from a table, 36 bytes for every second tick (10 KB); tracing, filling, the dots and the tables of places
  are live.
- Three pens for three faces, and the text needs a fourth: above line 56 pen 3 is the text's (the cube does not get there before its pixels
  move), and while there are dots and text only two faces are drawn.  The rows beside the cube and the cursor are 13 hardware sprites.
- The syncs stay where the scenes before have them: a scaler loses the picture for a second when they move.  So the window is 288 x 224, begins
  24 lines down, and what is fetched above it is hidden, all pens blue.
- The bar that closes at the beginning, the text's pen and the window's top are raster interrupts, from a list made anew each frame.
- The old picture is wiped by PUSH with the interrupts off for 60 us at most; more, and the colours of the window's first line came late.
- The code does not fit into the page of the other scenes: it lies in another one and runs at 0x8000, the text at 0xB300.
- 25 pictures a second with a small cube or wide dots, 19 at rest, 14 where the pixels begin to move (the most bytes).
