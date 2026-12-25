# Desert Dream on the CPC Plus: how the effects are made

Kefrens' *Desert Dream* (Amiga, 1993, two disks) ported to the Amstrad CPC Plus / GX4000. The whole demo, both disks, nothing
cut, runs from one 1.5 MB cartridge (not in this repository) on a machine with 128 KB of RAM. This page explains how each
scene is done: what is worked out live by the Z80, what is stored as tables or pictures, and the numbers behind each choice. Each
scene's own `README.md` in `poc/` has more detail. `docs/SCENES.md` gives the order and the ticks, and `docs/CPC-PLUS-NOTES.md`
covers the hardware facts.

## The two machines

| | Amiga 500 (the original) | CPC Plus / GX4000 (the port) |
|---|---|---|
| CPU | 68000, 7.09 MHz, 32-bit registers, hardware multiply | Z80, 4 MHz (in practice ~1 µs per NOP slot), 8-bit, no multiply |
| Help | blitter (copies, line draw, fill), copper (writes any register at any line) | none: every pixel is written by the Z80 |
| Screen | up to 5 bitplanes, 32 colours from 4096, overscan to 352 x 280 | mode 0: 160 px, 16 pens; mode 1: 320 px, 4 pens; mode 2: 640 px, 2 pens; colours from 4096 |
| Sprites | 8, 16 px wide | 16 hardware sprites of 16 x 16, 15 colours of their own, magnified x1, x2 or x4 |
| Sound | 4 sample channels (Paula) | the AY-3-8912 (3 square voices, noise, envelope) plus the Plus's 3 sound DMA channels, which write the AY's registers once a scan line |
| Memory | chip RAM shared with the blitter and copper, plus a disk drive to load each part | 128 KB RAM; the cartridge's 16 KB pages as ROM, no loading |

So the port has no blitter, no copper and no multiply. Most of the work below comes from those three gaps.

## What every scene shares

### One clock: the tune's tick
Each scene is timed by the tune's frame counter (50 a second), as the original is. A picture is made for the tick it will be
seen at, not the tick it starts being drawn at. If a picture is late, the next one catches up: nothing drifts. Each disk's
tick table comes from the recording of the original (`cache/ref/desert-dream-amiga.mkv`, and the FS-UAE video of disk 2) and
from the 68000 code itself where it could be read.

### A model for every scene, checked to the bit
Each scene has a Python model (`poc/<scene>/<scene>.py`) of what the original shows. Where possible it is read from the 68000 code
in FS-UAE save states and checked against their RAM: copper lists word for word, bitplanes byte for byte. A second model (the
`cpc()` of each generator) says what the Plus must show. `tools/test_<scene>.py` runs the cart in konCePCja and compares every
frame, or every picture, with that model, byte for byte, and checks that each picture is ready before the frame that shows it.
AceDL is the second emulator and the reference for timing, and ASiC's GX4000 is the final word.

### The CRTC's line-by-line trick (the port's copper)
The CRTC normally reads one start address per frame. With R4 = 0 and R9 = 0 each scan line becomes a whole CRTC "frame" of
its own, and it takes a new start address (R12/R13) from the line before. The Z80 then writes, line by line, which stored row
the next line shows, plus a colour or two, in a loop counted to exactly 64 µs per line with the interrupts off. This stands in for
the Amiga's copper pointing bitplanes at a library of rows. The bars, the wipe, the floor (in pairs of lines), the creature's
rotozoom and the logo all use it (tested on the GX4000: HW-130). Only the 2 KB slices that the CRTC's row address 0 reaches can
be shown that way: 4 x 2 KB.

### The ASIC
- **The screen split** (a second start address from a given line) and the **soft scroll** (0 to 15 half pixels across, 0 to 7
  lines down) move pictures without copying them: the WELCOME band, the poem, the credits, the zooming text.
- **Raster interrupts** change pens mid-screen. Mode 0's 16 pens become many more colours where a picture needs them: the skull
  gets 3 new colours a line, so each line has 16 of its own from 4096; the logo gets 1 new pen a line.
- **The 16 hardware sprites** carry what the screen's pens cannot: the rainbow cube, the snake's head, the melon, the missiles,
  the ship far off, the eyes, the text bands' edges.
- **The sound DMA** plays the drums at 15.6 kHz (one AY volume a scan line), and a second channel plays the "SID voice" melody
  with no CPU time beyond refilling the lists. On the GX4000 the DMA takes no CPU time at all (HW-146), so timed line loops hold.

### Mirror the Amiga's cheap tricks, not its brute force
Where the original draws a picture with the blitter, the port often finds a way to show the same thing without drawing it.
The bars, the floor and the balls' chords are rows chosen per line. The cog is four pictures in four bitplanes, shown in turn by
the inks. THE END falls by the CRTC's start address. Where that is not possible, the Z80 draws, usually through code that a
Python generator writes for that exact job.

### Generated code
Many inner loops are not hand-written. A Python generator emits them, one routine per row, ring or line width, with the data
folded in as immediate operands. Examples: the dot tunnel's 56 rings (24 KB of code), SINEDOTS' rows, the balls' chords as
`ld bc,nn / push bc`, the wipe's 101 line routines (each counted to 64 µs), and the board's copy chains. This trades cartridge
space, which is plentiful, for Z80 time, which is not.

### The cartridge as memory
A PicoGX `.xpr` cart has 3 blocks of 32 pages of 16 KB each. A page can be the lower ROM (0x0000 to 0x3FFF) or the upper ROM
(0xC000, or 0x4000/0x8000 through the Plus's RMR2), so tables are read straight from the cart instead of being copied to RAM. Disk 1
was 3 blocks of 512 KB, and disk 2 was 3 more. `poc/cart` packs both into one cart: pages are cut into 256-byte pieces, two pages
share a cart page where their pieces don't overlap, and a solver (`cart.py`) lays out the 96 pages: about 200 KB of pieces are free before the movable data (the opening's
tick blocks, the balls' lists) is placed into the holes. The
tune's pages sit in every block that plays them, so a block switch never stops the music.

## Live or stored: the summary

| Scene | Rate | Live (worked out each picture) | Stored (precalculated) |
|---|---|---|---|
| Eyes, KEFRENS letters | ~10/s | letters' trapezoid fills (XOR), only those that moved | letter shapes and paths; eyes: 9 sprite pictures |
| Ship flies away | 9 to 22/s | path, rotation, hidden faces, light, perspective, clipping, fill | 13 corners, 23 faces, 45 path keys; squares table for products |
| Earth rises | 12.5/s | the placing | the disc at 4 half-pixel phases |
| Ship past the Earth | 10 to 50/s | ship placing, the faces' fill | visible faces and order lists; the Earth's background page |
| Earth zoom | 10/s | nearest-pixel zoom by generated `LD L,n : LDI` runs | source rows as ready bytes |
| Desert, pyramids flight | 4 to 22/s | 18 corners, faces, shadows, depth order, fill; sky/ground colour list | the eye's path (an entry every 2 ticks); typed texts as code |
| Ship far off | up to 50/s | the choice of picture | 265 smoothed sprite pictures |
| The melon | 6 to 50/s (melon 50/s) | ship and pyramids as polygons | the melon's sprite stream, a piece a tick (2 pages) |
| The blast | still | the fades | the picture and its sprite edges |
| Pyramid, missiles, chase | 5 to 25/s (missiles 50/s) | the ship and pyramids in 3D | the missiles' sprite pixels, changed every 2nd tick |
| Skull picture | still | colours, timed to the beam | 3 pen changes a line, 16 sprites, a table per fade step |
| The poem | 1 line / 2 ticks | nothing: hardware scroll | the letters, each row drawn once into each of two rings |
| DESERT DREAM board | 9 to 11/s | the per-line copy (row and width) | the picture, plus a copy at a half-byte offset; a copy chain per width (48 to 76) |
| "Welcome" zoom | 16.7/s (25 small) | the 8 different lines, repeated by the split | the letter sizes per tick |
| Cube "10000 dots" | 14 to 25/s | tracing, filling, the dots, the place tables | corners and colours, 36 bytes per 2 ticks (10 KB) |
| Dot objects | 50/s | all 448 dots | 2 outlines of 8 rings, a quarter sine, 7 cosines; multiply tables made at start |
| Curves "1200 dots" | 25/s | the line address table (from a 256-byte sine), self-written draw code | nothing else |
| Wire tunnel | 25/s | everything: 4 rings ahead | no picture or sine tables |
| Five discs | 16.7 then 12.5/s | the edges, only where they moved | the fall and the way into the ring; width and square tables made during the flashes |
| Unicorn medal | still | nothing but inks | the 12 KB picture, the inks every 2nd tick |
| The cog | up to 50/s | the edges by XOR, a one-pass fill; 4 pictures in 4 planes | path and spin fitted from the recording |
| The ball | 12.5 to 25/s | the lines' ends (3 angles, 9 products as sums), the lines | the disc's outline per radius (2 KB); the beat's two biggest steps as code (7.5 KB) |
| THE END | 50/s | nothing drawn: CRTC address, split, scroll | the words; the disk's line colours per fade step |
| Disk 2 opening | 50/s | the changes, written behind the beam | 5 pages of compiled writes, one per tick |
| WELCOME scroller | 50/s | the colours by the star's place | the letter strip; colour tables by place |
| The bars | 50/s | per line: row, colour, 2 drum volumes | 88 rows; 951 frames as 14728 runs (5 pages) |
| The wipe | 50/s | per line: row, scroll, sprite X | 100 pictures as line segments, about 7 KB |
| Starfield | 25/s | the mirrored star (address worked out) | 32 frames x 650 stars, one address each (about 68 KB) |
| Rainbow cube | 12.5/s (stars 25/s) | angles, axes, corners, divisions, faces, fills into sprites | the faces' shades, 3 bytes a picture |
| "Big balls" | 10/s | the placing and drawing of the chord code | chords as code; each picture's clear list |
| Dot tunnel | 16.7/s | the ring placing | 56 rings as code (24 KB); each picture's record |
| Golden creature | 16.7/s | every texel of the rotozoom, the row breaks | the texture; 24 bytes a picture |
| SINEDOTS title | 7 to 17/s | the trapezoid fills | the digits' trapezoids per picture |
| SINEDOTS | 25/s | 950 dots: height lookup, address, write, erase list | each row as code; the surface heights (delta-packed) |
| Chequered floor | 50/s | per pair of lines: both sines, row counter, colour family | 77 picture rows; the sine and colour tables |
| KEFRENS logo | 50/s | the pen change per line, the slide | the picture, 92 pen changes, 35 palettes |
| Credits | 25 steps/s | 4 lines a step, drawn from the font | the font, the text; the added picture's runs |

## Disk 1

### The opening: eyes, KEFRENS, credits, the sky (ticks 35 to 1390)
Mode 1. The eyes are four hardware sprites with 9 pictures. The next picture is written into a second set of four sprites, and the
interrupt switches over below the eyes. The KEFRENS letters are trapezoids fitted to the original's frames. The Z80 fills them by
inverting what is there, which is how the original looks where two letters overlap. A buffer remembers each letter's last place,
so only letters that moved are inverted away and drawn again: about 10 pictures a second, 11 as the word shrinks (the Amiga: 25).
The letters are 0.9 of the original's size, because the word was wider than 320 pixels. The credits and stars are the original's
pixels at 1 bit each. The sky is pen 0, changed by raster interrupt down 160 lines.

### The ship flies away (1318 to 1994): live 3D
`ship.py` solved the ship from the recording: 13 corners (mirrored), 23 faces, 45 path keys and one light, from hand-traced corners
in 10 frames and then a fit to every second frame. The Z80 does everything live: the path, rotation, hidden faces, lighting,
perspective, clipping and polygon fill. Products come from a table of squares (ab = ((a+b)² − (a−b)²)/4). There are three
renderers, chosen by stretch of the path: near (faces cut at the near plane and the window), quick (the filler clips by itself)
and far (linear perspective). Rate: 12, 9, 10 and 22 pictures a second over its four stretches, up from 7, 5.5, 6 and 10 in the
first version. Seven flat greys are the original's. `test_ship.py` checks it against the same maths in floating point.

### The Earth (1996 on), the ship past it, the zoom
Mode 0, because the original's 9 blue-greys need 9 pens. The disc is stored four times, half a mode-0 pixel apart, and steps
every 4 ticks as the original does (12.5 a second). Each step is drawn out of sight ahead of time, and the disc's own border of sky
wipes its trail. The caption's small line is in 13 hardware sprites, at 320 pixels across. For the ship past the Earth (3030 to
3664) the ship does not turn, so its corners are constants plus a place from a table, and its visible faces and their order come
from lists. What it covered is copied back from a stored page of the Earth and its stars: 10 to 50 pictures a second. The
zoom (4011 to 4139) is live nearest-pixel scaling: each source row is 256 bytes of ROM with its pixels as ready bytes, a picture
is a generated run of `LD L,n : LDI`, and a row shown twice is copied from the line above. 10 pictures a second.

### The desert and the pyramids (4341 to 7605): live 3D
The sky and the ground are pen 0 only. The Z80 makes the colour list from two numbers, the horizon's line and the eye's height, so the
sky's eight colours keep their distance to the horizon and the ground's are as far below it as the eye is high. The flight's world and path were measured from the recording: the three pyramids'
corners and the eye fitted over the whole shot at once, then the path as B-splines with 81 keys, most within a pixel of the edges.
Live each picture: 18 corners rotated and projected, the faces the eye sees, the shadows, the depth order and the fill. A
pyramid out of sight is skipped early. Mode 1 has four pens, but white letters, black shadows, two tones of sand and the sky make
five, so the sunny sand is a dither of the letters' cream among the other sand. The texts are typed a letter a tick as in the
original. Over a moving picture the whole text is code (three pages), so only the rows the pyramids touch are redrawn. Speed: 20
pictures a second while the pyramids are small, 8 to 12 as they fill the window, 4 to 6 with a text over it (the original: 25).

### The ship far off and the melon (7605 to 8997)
The far ship is at most 19 pixels wide, in three hardware sprites of half pixels. Its recorded pixels flickered on hardware, so
its outline was redrawn from the mean of the recording's last 150 pictures: 265 smoothed pictures, one for each quarter pixel it
moves, up to 50 a second. The melon was ASiC's idea: the ship as polygons (more corners for `flight.asm`) and the melon in
up to 16 sprites, for the green and red the four pens don't have. The melon is a stream with one piece a tick (2 pages). The
interrupt writes a piece a frame in at most ~3 ms between the window's end and its next start, so the melon moves at 50 Hz
whatever the polygons cost. From the launch on everything runs a tenth slower than the recording, so that the impact lands on
the tune's blast (HW-52).

### The blast, the pyramid that opens, the missiles, the chase (8995 to 11857)
The blast is a still mode-0 picture of 320 x 200: five rings with a pen each, and the pyramid's golden edges in 16 sprites. Each
colour fades by itself. It was 384 x 272 overscan until the OSSC scaler lost sync at the change of shape (HW-123), so the
standard screen won. The ending reuses the earlier 3D code assembled again with its own data: the pyramids with the door as one
more polygon, and the ship with a fixed grey per face, at 5 to 25 pictures a second. The missiles are hardware sprites moved
every frame, with pixels changed every second tick. Each hit's flash is five frames of white from the interrupt.

### Part 2 of disk 1: the skull, the poem, the board, the zoom, the cube, the dots...
- **Skull** (still): 296 x 272, the full height, in mode 0. Before every line three of the 16 pens take a new colour (popped from
  a table in ROM by a loop counted to the beam, 64 µs a line), so each line has its own 16 of 4096 colours. 16 sprites in mode-1
  pixels cover the eyes, teeth and lizard. No sampled sound may play over it: the DMA's bus slot would move the loop.
- **The poem**: a line every 2 ticks by the ASIC's vertical soft scroll and the CRTC's start address every 8 lines. 272 lines need
  21 KB but the CRTC wraps at 16 KB, so there are two 16 KB rings, joined by the split at line 136. Each new row of letters is
  drawn twice; nothing else is drawn.
- **The DESERT DREAM board**: a 140 x 194 mode-0 picture. Each screen line is a list entry (which picture line, how wide). A width
  is a chain of copies that drops or doubles columns, one page per width from 48 to 76, and a copy half a byte to the right gives
  the odd widths. 9 pictures a second as a box, 10 to 11 as jelly (the original: 50). Lines made beforehand for every width
  would have needed ~350 KB.
- **"Welcome" zoom**: a letter has 8 rows, so a picture has at most 8 different lines. Above 55 lines high only those 8 are drawn
  (by PUSH), and the screen split repeats them down the screen with up to 33 raster interrupts a frame. Fixed at a picture every 3
  ticks (16.7 a second, steady), since varying rates looked jittery on the GX4000 (HW-82); every 2 ticks below 16 lines.
- **Cube, "10000 dots"** (here 4500, what is drawn): the cube never really shrinks, its pixels move apart. Each face is traced in
  the small cube's own grid and two tables place each column and row on screen, with a row of a face copied with a mask at each
  end. Corners and colours stored, 36 bytes every 2 ticks (10 KB); tracing, fill, dots and place tables live. 14 to 25 a second.
- **Dot objects**: 448 dots (the original ~1150), 16 rings of 28, at 50 pictures a second, all live. The tricks: each ring looks the
  same turned half round, so one step of one ring gives four dots. The dot opposite another has all its address bits inverted,
  because the screen is exactly 64 bytes x 256 lines. A multiply is one table lookup (a 256-byte page per size from 2 to 126,
  built in RAM at the start). A picture takes ~290 of 312 lines, the tune included.
- **Curves, "1200 dots"**: the formula was read from the recording: F(a) = (4 sin 9a + 2 sin 11a + sin 13a + sin 18a) / 8, the dot at
  (F(a), F(a + s)). A dot's column never changes and its line is the next table entry each tick, so the Z80 builds a table of
  3144 line addresses from a 256-byte sine, sorted so the dots' entries are neighbours, and writes its own draw code (`POP HL`, the
  column, `SET`). 24 µs for a dot and its mirror, 21 µs to wipe them. 1200 dots at 25 a second.
- **Wire tunnel**: all live, no tables of pictures or sines, 25 a second (34 ms of 40 on average). 4 rings ahead, not 5 (picked on
  the GX4000, HW-97: 5 rings took 46 ms). Work two lines share is done once, a line goes two pixels a step, and the next picture's
  rings are worked out before the last one is shown.
- **Five discs**: each disc in mode 0 is XORed with its own code (1, 2, 4, 8, 15), so overlaps get their own pens and in-front or
  see-through is only a matter of inks. Only the strip between a disc's old and new edge is changed, two lines at a time, while the
  beam is elsewhere. 16.7 then 12.5 pictures a second in a 208 x 160 window. Larger windows were tried and fell behind.
- **Unicorn medal**: a still mode-0 picture (110 x 220, 12 KB, stored as-is: unpacking would take longer than the flash), with every
  fade done by its 16 inks only.
- **The cog**: four pictures in a mode-0 screen's four bitplanes, three screens. Edges drawn with XOR and filled in one pass; the
  interrupt shows a picture by the inks and R12 alone, so it moves 50 times a second wherever pictures are ready.
- **The ball**: mode 1, one bitplane the disc and the other the lines; two screens, only changes drawn, lines erased by the list
  of bytes they went into. The lines' ends are live: three angles, nine products as sums, a generated adder. Too slow live, so
  stored: the disc's outline per radius (2 KB) and the beat's two biggest steps as code that writes their bytes (7.5 KB). That
  took the slowest picture from 105 ms to 71 ms of an 80 ms budget. 26 lines (the original ~60), 12.5 pictures a second.
- **THE END / OF PART I**: nothing drawn while it runs. THE END falls by the CRTC start address, the split and the vertical scroll at
  50 steps a second. OF PART I slides in as 15 sprites at half detail, and a white flash hides the swap to the real letters. The
  disk picture has 3 pens a line changed to the beam and 16 sprites, with 1164 of 27000 points not exact.

## Disk 2

### The opening (ticks −92 to 53)
Disk 1's last picture (the disk asking for disk 2) becomes disk 2's: the label changes, the shutter opens, and a grey rectangle grows
out of the window to fill the screen, through white to purple. Timed from the video at ASiC's choice. Mode 1, three pens a line
changed to the beam (as THE END's disk) and 16 sprites. Every tick's change is precompiled as writes (5 pages, ~65 KB) and done
in the frame before, behind the beam: 5 bytes a line during the disk, the rest after.

### WELCOME TO THE DESERT DREAM PART II... (54 to 1217)
Read from the 68000 code. Mode 0 with all five lit colours, a pixel for two of the original's. The letter band is a ring in bank 3
shown by the split: it moves by the split's address (a word every 4 frames) and the soft scroll between, with no copying. Every 4
frames the main loop writes the word coming in at the right from a strip in the cart (2 pages) and clears one gone by. The five
lit pens come from 256-entry tables by the star's place, set at the frame's last line. The star is three hardware sprites (now
and the two frames before, as on the Amiga). Checked: all 1056 frames pixel for pixel on their ticks.

### The bars (1218 to 2169): 50 a second, every line exact
The Amiga points each line's bitplane at a library row and sets colour 1 by copper. The port does the same with the CRTC's
line-by-line trick: 88 stored rows of 45 words (row n: pixels 88 − n to 87 + n), 4 x 2 KB, and per line a row address and a colour.
The 951 frames are 14728 runs (a row and where its colours start in one of 118 colour sequences), 31 at most a frame, 5 bytes
a run: 5 pages. Each line is a 64 µs step, interrupts off. It writes the colour the step before worked out, then the next colour
and two of the tune's drum volumes, or a new run's row. Drawing the bars was measured first: 44% of pictures would have missed even
25 a second. Precalculating every line instead would be 487 KB (27 KB with lzma, too slow to unpack per frame).

### The light-blue wipe (2227 to 2367)
The CPU draws nothing. Every window line is a CRTC frame of its own showing a piece of a few stored rows (816 bytes), chosen by R13
(8 pixels) and placed to the pixel by the soft scroll. A picture is at most 5 segments of lines, each edge a 24-bit counter
exact for its segment. The "tips", where the band lies between the sides, are one code byte a line: each byte selects a routine
that knows its line's exact change (210 routines a slot). The almost-flat wedges use a sprite x4 by x4 moved every line. All 100
pictures take about 7 KB (stored tip lines had made 27 KB). 101 line routines, each counted to 64 µs. 50 pictures a second costs no
more than 25 here, because the display is worked out line by line either way.

### The starfield (2373 to 3744)
The original makes 1800 random stars, works all 64 frames of its loop into slow RAM (345600 bytes), and draws each star again
mirrored through the middle: up to 3600 shown ("4800" in its text). On the Z80 a live star costs a multiply, so it comes from a
table: about 8 µs to POP an address and OR a pixel, 6 more for the mirror, 6 to clear. 3600 at 50 a second would need ~70 ms a
frame. ASiC chose 25 a second; 1800 took 49 ms where the tune plays samples, so 1300: 650 stars and their mirrors. The table
holds one address a star, grouped by pixel place, near/far and mirror sum, with the mirror worked out: about 68 KB (168 KB as ready
bytes). The text bands are split screens with their edges in 11 sprites. The texts say what the Plus shows: "1300 STARS AT 25 FPS?".

### The rainbow cube (3744 to 4844)
On the Amiga a second playfield. Here the cube is in the 16 hardware sprites (4 x 4, magnified 4 across and 2 down: a 64 x 64 grid
over 128 x 128 pixels), which sit in front of the stars as the playfield did, so the stars stay as they are. Live: the angles, the
axes from 8-bit sines, the 8 corners as sums of axes, a division each, the faces that face the eye, and the fill between edges in
8.8 fixed point. Stored: the faces' shades, 3 bytes a picture. The rainbow is the original's colour ramp written by raster
interrupts. Slot s on row j uses pen 5(s − 1) + 1 + (j mod 5), so each pen recurs 5 rows later and an interrupt has 8 lines to
rewrite it. A sprite loses its pixels for a line while the CPU writes its RAM (HW-155), so the changes are written as a list of runs
(194 at most) while the beam is below the grid. A picture every 4 frames (12.5 a second); the stars cut to 100 with their mirrors, at 25.

### "BY THE WAY..." and the big balls (4844 to 5996)
The Amiga shows two balls with nothing drawn: each line's bitplane pointer picks one of 160 shaded chords from a library. A CPC line
cannot show two rows, so the Z80 draws. Each chord is code (`ld bc,nn / push bc` from the right, both pixel phases), the stack is
the screen pointer, and the interrupts are off but for a moment each line. Each picture's clear list (what the old picture had that
the new does not cover) is worked out in Python and stored, because the Z80 cannot afford it. Full size took ~95 ms a picture; 75%
was still too slow. ASiC chose 65% at a picture every 5 frames (10 a second).

### The dot tunnel (5973 to 6742)
The original: 83 rings of 64 dots every frame, about 5300 dots at 50 a second, three bitplanes by depth. The port draws every 3rd
ring and every 2nd dot (about 870 bytes of dots a picture) at a picture every 3 frames, 16.7 a second (ASiC's choice). Every
2nd ring took ~55 ms. Each of the 56 rings is generated code (24 KB, run as the lower ROM): `ld e,col / add hl,de / ld a,(hl) / or /
ld (hl),a / push hl`, and the pushes build the wipe list. The flash runs from far to near on each drum hit of the tune, rather than
on the original's free-running counter that drifts across the drums.

### The golden creature: fade, then rotozoom (6746 to 9033)
The picture's 32 colours merged into one palette of 16 by least error over picture and texture, shown in mode 0 at half width.
The rotozoom is live: 31 x 63 cells of one byte each, every texel read from the texture in ROM at 0x8000 + 256 x column + row,
with u and v as 16-bit steps. Each row's start is exact in closed form, so only 161 of the 1026 pictures' 2 million cells differ
from the original. Each screen line is a CRTC frame of its own showing the 2 KB row R12/R13 names, with rows of 4 and 3 lines as
the original's. The reflection is R13 sent back to rows 62 to 49 with the pens darkened at line 214. The frame's code is the same
every frame: the drum volumes, then 21 rows of 31 texels (16 µs each) with the CRTC writes slotted in at the lines that need them.
A picture every 3 frames, 16.7 a second (the original: 25).

### SINEDOTS 3D (9034 to 10784)
- **Title**: "950 SINEDOTS 3D" (the original says 4250). The digits spin and zoom as filled polygons, stored as trapezoids for 23
  of the original's 120 frames. Each is made as soon as the Z80 has time, so 3 to 7 frames apart, faster as the digits shrink. The
  text unrolls line by line as in the original.
- **Dots**: the original shows 75 rows of 50 dots in perspective on sine waves at 50 a second. The port shows every 2nd row and every
  2nd dot, 38 x 25 = 950 dots, at 25 a second (ASiC's choice). Each row is generated code: per dot the height from the surface's
  table, the line's address from a table, the byte written whole, its address pushed for the erase. A picture takes 505 to 515 lines
  of 624.
- **The heights**: 6400 bytes a surface, three surfaces. They are delta-coded per page and packed (4.2 KB for all three, was 19.2 KB),
  and unpacked 64 bytes at a time in the idle time of the 8 empty pictures before each surface change. Surface 0 is stored unpacked
  in its own page (D2B1:18) and copied at the start, because unpacking it there took 10 frames and made picture 0 seven ticks late.
  The title's RAM covers the buffer, so it cannot be unpacked earlier.

### The chequered floor (10792 to 11455)
The Amiga's copper picks a picture line and two colours for each of 280 lines, from two moving sines. On the Plus each pair of lines
is a CRTC frame of its own (139 pairs), so the edges step every 2 lines. 77 picture rows, chosen by `fgen.py` for the fewest wrong
pixels, stand for the original's 255. Per pair, in a 128 µs step with interrupts off, the Z80 does what the original does per line:
reads both sines backwards (SP two a line, BC one), runs the row counter and the next colour family, then writes the row to R12/R13
and the two pens in the blank before it. The 14 µs each step has spare copies 2 bytes of the next scene (the logo) from ROM into RAM.
50 pictures a second, as the original.

### The KEFRENS logo and the snake (11456 to 11736)
Mode 0, one pen changed per line: 15 pens plus black, and before each line one pen may take any of the 31 colours (92 changes in
all, chosen by `lgen.py --art`). Only 73 pixels are lost beyond mode 0's halving. The snake's head is 16 hardware sprites at the
original's resolution. Every frame's 31 colours are exact: a 64-byte palette per frame in ROM (35 distinct), and a line's pen change
is `pop bc / ld l,c / ld e,b / ldi / ldi`, 15 µs. The slide of the fade-out is the soft scroll, then R13 one word back every 8
pixels. The whole picture was copied in by the floor's spare time.

### The credits (11743, for ever)
The original is interlaced hires, 704 x 280, scrolled by the blitter copying the whole picture two rows up each step. The port uses
mode 2 with the original's pixels. Two 2 KB rings, one per bank, are shown as two CRTC frames: the CRTC's unwired address bits
make each 2 KB a ring, so scrolling is a start address and the soft scroll, with no copying. Four lines change a step: two cleared,
the new one drawn from the font (40 glyphs, each line a 16-bit pattern ORed in), and one redrawn where the rings meet. The port's
addition after the last line: "CONVERSION BY ASiC / WITH ASSISTANCE FROM", then a picture stored as runs (2852 bytes) with a square
in 16 sprites. The text loops as the tune does.

## Music

- **Disk 1 (subtune 1) and disk 2 (subtune 3)**: from the C64 SID conversion of the demo's modules. `sidlog.py` runs the C64's own
  player in a 6502 emulator and logs the SID's registers each frame. `convert.py` turns them into AY registers: envelopes simulated,
  times the waveform's loudness and what the filter leaves. The bass is the AY's hardware envelope ("buzzer"). The melody is a pulse
  wave with the SID's own width played by a sound DMA channel ("SID voice": REPEAT, 4 x LOAD volume / PAUSE / LOAD 0 / PAUSE, LOOP).
  Subtune 1 follows the module's timeline, not the SID's, because the pictures do.
- **Disk 1's part 2** ("Checknobankh"): AY only, from the Amiga module's YM; the voices HUMANOID and REVOLUTION as samples.
- **Drums and voices**: the module's samples played by the sound DMA at 15.6 kHz, one AY volume a scan line. The player copies a
  frame's 311 volumes into the DMA list. Where a scene times its lines, that copy is done 2 volumes a line inside the scene's own
  loop (bars, wipe, creature, logo).
- **Cost**: about 0.6 ms a frame, 2 to 3 ms while a sample plays. Each cart block keeps only the tune pages it plays.

## Numbers in short

- One cart: 96 pages of 16 KB (1.5 MB) in 3 blocks; 128 KB RAM.
- 50 pictures a second (the Amiga's rate): the bars, the wipe, the WELCOME scroller, the dot objects, the floor, the logo, the
  disk 2 opening, the cog at best, THE END, the melon and missiles (as sprites).
- 25 a second: the curves, the wire tunnel, the starfield, SINEDOTS, the credits (as the original).
- 16.7 or 12.5 a second (ASiC's choices, against the Amiga's 25 or 50): the dot tunnel, the creature, the "Welcome" zoom, the
  discs, the rainbow cube (12.5), the ball (12.5).
- 10 a second or under: the big balls (10, at 65%), the board (9 to 11), the KEFRENS letters (~10), and the 3D scenes where they fill
  the screen (4 to 22).
- Dots: 448 (objects, 50/s), 1200 (curves, 25/s), 1300 stars (25/s), 950 SINEDOTS (25/s), ~870 bytes of tunnel dots (16.7/s). The
  texts on screen say the Plus's real counts.
