# The desert's last part

The third 512 KB block of the demo's `.xpr`, from tick 9809 of the first part's tune to its end
(the shots: `docs/SCENES.md`): the pyramid that opens, the ship, the two missiles, the chase, the fade to
black.  `tools/build_part1.sh` -> `build/part1.xpr`; `tools/test_ending.py` checks it on the emulator,
`ending.py OUT.png TICK ...` draws the model.

- `ending.py`: the model, taken from the recording: the eye's paths, the door, the ship's and the missiles'
  shapes and flights, the colours.  `ending.asm`: page 0, the main program and the interrupt's colours.
- The scenes' code is the earlier parts', assembled again with `ENDING` and this part's data: `flight.asm`
  (pages 1 and 2) for the pyramids, with the door as one more polygon; `ship.asm` (3 and 4) for the ship,
  with 16 ticks a key, no stars, and a fixed grey for each face; `melon.asm` (in page 0) for
  the sprites.  At a cut from one to the other the new one's page fills the RAM with its tables.
- All pictures are mode 1: the ship's greys in the recording are three and their dots.
- The missiles are hardware sprites: they move at every frame, their pixels change every second tick (`end*.bin`, pages 5
  and 6).  In flight they hang in a row from the tip of the nose, so only edges change.  In the door they are
  still at one end: the sprites stay, the pixels grow.
- No sprite goes left of the screen (konCePCja did not show one at a negative x before patch 0029).
- A hit (9833, 10775): the interrupt makes all of the screen white at its very frame, five frames; then no colour is
  darker than a grey that goes down a step every 3 ticks.  From 11735 on all the screen is one grey, a step every 8, and black
  from 11857; at 12120 part 2 (`poc/picture`, page 7) makes itself ready.
- In from the desert's block: the blast fades by 9809, the block changes in the black.  The first picture
  is made before the flash.
- `music.inc` needs `SCENEROM` here: without it each frame leaves the upper ROM off, and the sprites' stream, when it
  catches up after a jump, reads the screen instead.
- Pages: 0 to 6; the tune's 12 to 20; the others are part 2's (`poc/picture`).
