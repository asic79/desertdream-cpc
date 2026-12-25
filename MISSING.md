# What is missing, and why

This repository is the code and the documentation of a conversion of Kefrens' *Desert Dream* (Amiga, 1993) to the Amstrad
CPC Plus / GX4000, published for study.  Everything that belongs to the original, or to the music conversions it was built
on, has been left out, so **the sources do not build**: there is no cartridge here and no way to make one from this
repository alone.

Left out:

- the original's pictures, fonts, 3D shapes, flight paths, motion and texts, including values measured from a recording
  of the original (they reproduce its design);
- all music: the modules, the C64 SID version and the AY conversions the tunes were arranged from, and the samples;
- the release cartridge and the test cartridges' reference pictures.

What remains is our own: the Z80 code, the generators and the maths that turn the data into Z80 code and tables, the
build, the test harness, the emulator test carts and the notes.

## Files left out

Each path below is read by the build or a test and is not in this repository.

- `poc/balls/`: `chords.bin`, `text.bin`
- `poc/bars/`: `orig.bin`, `sine.bin`
- `poc/board/`: `board.png`, `jelly.txt`
- `poc/cog/`: `path.txt`, `spin.txt`
- `poc/creature/`: `data.bin`
- `poc/credits/`: `orig.bin`, `pic.bin`, `sq.bin`, `sqpal.bin`
- `poc/cube/`: `font.txt`, `scale.txt`
- `poc/curves/`: `font.txt`, `word.txt`
- `poc/desert/`: `caption.png`, `melon/fly*.png`, `melon/melon.txt`, `melon/ride.png`
- `poc/dots/`: `font.txt`
- `poc/dottunnel/`: `rings.bin`, `wave.bin`
- `poc/egypt/`: `cairo.png`
- `poc/floor/`: `fcols.bin`, `fkeep.txt`, `fsine.bin`, `fsrc.bin`
- `poc/intro/`: `art.bin`, `earth.bin`
- `poc/logo/`: `lart.txt`, `orig.bin`
- `poc/medal/`: `fades.txt`, `medal.png`
- `poc/opening/`: `disk.png`, `disk.txt`, `rects.txt`
- `poc/picture/`: `skull.png`, `skull.txt`
- `poc/scroll/`: `font.txt`
- `poc/sinedots/`: `data.bin`, `tsine.bin`, `ttext.bin`
- `poc/stars/`: `stars.bin`, `text1.bin`, `text2.bin`
- `poc/theend/`: `disk.png`, `disk.txt`, `theend.png`
- `poc/welcome/`: `orig.bin`
- `poc/zoom/`: `font.txt`, `scale.txt`
- the release cartridge (`release/`) and a photo of a GX4000 test (`test/snaps/`)
- inputs that were never in the repository: the original disks (`amiga/`), the modules, the SID and AY versions of the
  tunes (`amiga/music/`), and a recording of the original (`cache/ref/`)

## Values removed from the code

In these files a value that held the original's data or text is now `None`, marked `# ASSET REMOVED:`.

- `poc/ball/ball.py`: `PULSE` (the ball's radius on the beat); `SMALLER` (the ball's size as it goes); `FARTHER` (the ball's size as it flies off); `SINKING` (the ball's sinking)
- `poc/desert/path.py`: `KEYS` (the flight's path); `FLY_KEYS` (the path behind the melon)
- `poc/desert/scene.py`: `PYR` (the pyramids' places and sizes)
- `poc/desert/ship.py`: `PYRAMIDS` (the pyramids' shapes); `SHIP` (the ship's shape)
- `poc/discs/discs.py`: `DROP` (the discs' drop); `KEYS` (the discs' path)
- `poc/dots/dots.py`: `TEXT` (the dots' text)
- `poc/egypt/far.py`: `SHIP` (the far ship's outline)
- `poc/egypt/flight.py`: `WORLD` (the pyramids' places); `PATH` (the flight's path); `PATH2` (the second flight's path); `HORIZON` (the horizon's line); `TEXTS` (the pyramid captions' texts)
- `poc/egypt/melon.py`: `SHIP` (the ship's outline); `SHIPAT` (the ship's places); `HULL` (the hull's outline); `_HALF` (the melon's outline); `_SIDE` (the melon's rind); `STILL` (the melon at rest); `MELON` (the melon's path); `STRETCHES` (the melon's outline by line); `TINY` (the far ship's pixels)
- `poc/ending/ending.py`: `HORIZON` (the horizon's line); `SPREAD` (the missiles' spread); `EYE` (the eye's path); `KEYS` (the ship's path); `FLY` (the ship's flight); `TUBES` (the missiles' outlines)
- `poc/intro/earth.py`: `TEXTS` (the intro's texts); `GLYPHS` (the intro font's letters)
- `poc/intro/fly.py`: `C` (the ship's corners); `KEYS` (the ship's path); `SIDES` (the ship's faces)
- `poc/intro/letters.py`: `STROKE` (the letters' strokes); `PATH` (the letters' path)
- `poc/intro/ship.py`: `KEYS` (the ship's path); `XS` (the ship's shape); `YZ` (the ship's shape); `PARTS` (the ship's faces)
- `poc/scroll/scroll.py`: `TEXT` (the poem's text)
- `poc/sinedots/title.py`: `RAW` (the title's letter outlines)
- `poc/stars/font.py`: `TEXTS` (the starfield's texts); `NEW` (the starfield's changed words)
- `poc/theend/theend.py`: `EDGE` (PART's slide)
- `poc/tunnel/path.py`: `ACROSS` (the tunnel's path, across); `DOWN` (the tunnel's path, down)
- `poc/zoom/zoom.py`: `TEXT` (the scroller's text)
