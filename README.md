# Desert Dream on the CPC Plus / GX4000: the code and how it works

Kefrens' *Desert Dream* (Amiga, 1993), the whole two-disk demo, converted to the Amstrad CPC Plus / GX4000: one 1.5 MB
cartridge, 128 KB of RAM, a 4 MHz Z80 with no blitter, no copper and no multiply.  Every effect is redone with the Plus's
sprites, raster interrupts, split screen, soft scroll and sound DMA, and a lot of generated code.

This repository is for study.  It holds the Z80 code, the Python generators that make its code and tables, the build and
test tools, the emulator test carts and the write-ups.  **It does not build**: the original's graphics, shapes, paths,
texts and music, and the music conversions the tunes were arranged from, belong to their authors and are not here.
`MISSING.md` lists every file and value left out.

## Where to start

| Read | For |
|---|---|
| `docs/EFFECTS.md` | how each effect is done: what is computed live and what is stored, with the numbers |
| `docs/SCENES.md` | the scenes in order, with their timing |
| `docs/CPC-PLUS-NOTES.md` | the Plus hardware facts the port relies on, as measured on a GX4000 |
| `docs/TOOLCHAIN.md`, `docs/USER-GUIDE.md` | the assembler, the emulators and how the pieces fit |
| `poc/<scene>/README.md` | each scene's own notes |
| `tools/emupatches/FINDINGS.md` | where the emulators and the GX4000 disagree |

## Layout

| Path | What |
|---|---|
| `src/` | the shared Plus routines (`plus.inc`, `plus_lib.inc`, `kbd.inc`, the LZ decoders `unzxp.inc`, `unzxs.inc`) and a small example cart (`main.asm`, `page1.asm`) |
| `poc/<scene>/` | one folder a scene: the Z80 side (`.asm`, `.inc`) and its generator (`.py`) |
| `poc/cart/` | how the scenes are packed into the 1.5 MB cartridge |
| `poc/music/`, `poc/sid2ay/` | the AY player, the sound DMA drums and the converters the tunes were arranged with |
| `tools/` | build, test and capture tools (`docs/TOOLS-INDEX.md` lists them) |
| `tools/emuharness/` | headless konCePCja driven from Python |
| `tools/emutests/` | small test carts that settled hardware questions |

`tools/build_cart.sh` builds the whole demo cart, and stops here at the first missing asset.  What builds and runs without
the assets: the example cart (`./build.sh`), the emulator test carts (`tools/build_emutest.sh NAME`), and the tests of the
shared routines (`tools/test_unzxp.py`, `tools/test_boot.py`).

## Paths the notes mention that are not here

- `build/`: build products.
- `cache/`: working files: a recording of the original (`cache/ref/`), measurements and scratch (`cache/work/`).
- `amiga/`: the original's disks and the music it was converted from.
- `release/`: the finished cartridge.
- `test/`: photos and videos of the hardware tests on a GX4000.
- A file marked "(not in this repository)", and every file `MISSING.md` lists.

"ASiC" in the notes is the conversion's author, who also ran every test on real hardware.  "HW-n" numbers those tests
(`docs/HWTESTS.md`); "K" numbers the emulator findings (`tools/emupatches/FINDINGS.md`).

## Tools used

- sjasmplus 1.24.0, the assembler
- konCePCja, the emulator the tests run on (with the fixes in `tools/emupatches/FINDINGS.md`, sent upstream)
- AceDL, the second emulator, for timing
- Python 3 with Pillow, numpy and the `z80` module, for the generators and the tests
- FS-UAE, to read the original on the Amiga side
- a GX4000 through an OSSC, the final word on every timing question

## Credits

*Desert Dream* by Kefrens, presented at The Gathering 1993: main coding and design Laxity; additional coding and design
Zeus; graphics R.W.O, Laxity, Mellica, Blizzart, Airwalk; all soundtracks and effects Laxity.

Conversion to the CPC Plus / GX4000: ASiC, with assistance from Claude (Anthropic).

## Licence

The code and the notes in this repository are under the MIT licence (`LICENSE`).  It does not cover *Desert Dream* itself:
its graphics, data, texts and music, and the music conversions, belong to their authors and are not here (`MISSING.md`).
