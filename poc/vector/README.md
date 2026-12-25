# Vector PoC

The desert fly-by as real vector graphics on the Z80, no stored drawing.
`tools/build_vector.sh` -> `build/vector.cpr`; the graphics are one 16 KB page: from 7 camera keys
and 3 pyramids (140 bytes) the Z80 does the camera, yaw, back faces, depth
order, perspective, near plane, clipping and the fill.  A second pass that read
projected polygons from the cart was dropped (HW-4): hardly faster.

With the music of `poc/music`: about 6-7 fps on a GX4000.  The motion follows the
clock.  Pad: one fire button the music's version, the other holds the flight, up / down
the music's section, left / right the ink write's moment (INK);
in `tunes.xpr` left / right change the tune (the other 512 KB block, from its start).

- `math.inc` multiply, sine, reciprocal; `world.inc` the 3D; `poly.inc` the
  filler (in RAM, self-modifying); `vector.asm` the player; `gen.py` tables,
  models and keys, with the scene and path of `poc/desert`.
- The interrupt has its own stack: the filler uses SP for tables and fills.
- `tools/test_vector.py` runs the routines in a Z80 emulator against a floating
  point model and a reference fill.
- Not in yet: pitch and roll, the captions, the ship, the melon.
