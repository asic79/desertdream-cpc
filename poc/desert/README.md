# Desert PoC

Mode 1 with a raster background: can the desert scenes keep the Amiga's detail
at a fair speed on a GX4000?  `tools/build_desert.sh` -> `build/desert.cpr`;
`tools/test_desert.py` compares the emulator's screens with the simulation.

- `scene.py`, `path.py`: the pyramids, shadows and camera (modelled by eye on
  the original); `ship.py`: the ship's facets, traced, and the melon.
- `gen.py`: every frame as drawing ops.  Edges are 16-bit DDAs (x in 1/64
  pixel, so the high byte is the screen byte); only strips where an edge moved
  are written.  Both buffers are simulated, and a line the fast op would get
  wrong is sent as explicit bytes (RAW).
- `desert.asm`: the player.  pen 0 = background by raster interrupt, pens 1-3
  per shot, sprites for the melon.  On the caption's rows pen 2 turns from dark
  sand to white and pen 3 is the letters' shadow; sprites patch the dark face
  back above the near sand, a pen 1 / background dither stands in below.  The screen is only
  written, never read, so the cart stays mapped over the buffer at 0xC000.
- `caption.png` (not in this repository), `melon/`: lettering and melon pixels from a recording of the
  original (`cache/ref/desert-dream-amiga.mkv`, git-ignored).

Two background changes must be at least two lines apart (the handler is longer
than a line).  A shot change redraws everything and costs 2-3 late frames.
