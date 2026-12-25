# The demo's scenes

From `cache/ref/desert-dream-amiga.mkv` (seconds in the recording; contact sheets, 5 s
steps).  Part 1's tune (subtune 1 = dsrtdrmt1.mod) runs from 30.9 s to the crash at 265.7 s.

| Recording | Tick | Scene | State |
|---|---|---|---|
| 5 | - | a note, "insert disk 2 in DF1:", loading | left out: no disks |
| 31.6 | 35 | two eyes, blinking | `poc/intro` |
| 37.3 | 321 | flash, the KEFRENS letters fly in, the word shrinks | `poc/intro` |
| 43 | 595 | "Presents", credits | `poc/intro` |
| 54 | 1142 | the sky and its stars appear, a credit | `poc/intro` |
| 58 | 1390 | a ship flies past, away from us | `poc/intro`: live 3D, 9 to 22 pictures a second |
| 71 | 2000 | credit, the Earth rises (75 to 86), credit | done: mode 0, the disc stored at 4 half pixels, 12.5 steps a second as the original |
| 91 | 3000 | a ship flies past the Earth | done: `fly.py`, live 3D over the stored Earth, 10 to 50 pictures a second |
| 106 | 3750 | credit, the Earth zooms up, flash (114) | done: the zoom live (10 pictures a second), white, then the desert (`build/intro.cpr` alone: black) |
| 117.7 | 4341 | out of the white: the desert, "CAIRO. EGYPT 1993 A.D." (4369 to 5029) | `poc/egypt`, in the .xpr's second block |
| 131.6 | 5035 | a cut; round the pyramids to Cheops, its text typed (5407 to 5623, gone at 5947) | `poc/egypt/flight.asm`: live 3D, 4 to 22 pictures a second |
| 149 | 5883 | on to Mykerinos, text (6200 to 6729) | the same |
| 164 | 6599 | Kefren, text (6828 to 7040, gone at 7290) | the same |
| 177 | 7291 | past Kefren, at rest from 7605; a ship far off comes near | `poc/egypt`: live 3D, the ship three sprites, up to 50 pictures a second; unlike the original it lands (8082) and comes on level |
| 195 | 8201 | a cut: the ship near, a melon on it; it drops the melon, that tumbles past the pyramids | `poc/egypt/melon.py`: the ship and the pyramids live polygons, 6 to 50 pictures a second, the melon in sprites, moved at every frame once it flies; a tenth slower than the original from the launch on, so that the impact (white from 8995) is on the tune's blast |
| 209 | 8950 | white (ours: 8995 to 9025), the blast behind a black pyramid (9401), to black (ours: 9779 to 9809) | `poc/egypt/blast.py`: the whole screen, 384 x 272 in mode 0, the pyramid's edges 16 sprites |
| 227.5 | 9833 | flash; a pyramid opens (9977), two missiles come out (10196 to 10316), flash (10775) | `poc/ending`, the .xpr's third block: live 3D, the missiles in sprites |
| 248 | 10853 | the ship near, it turns away | the same: live 3D, 5 to 16 pictures a second (it fills the window) |
| 251.7 | 11041 | the missiles over the pyramids, past the eye | the same: the missiles at 50 Hz |
| 259 | 11413 | the missiles after the ship | the same: the ship 16 to 25 pictures a second, the missiles at 50 Hz |
| 265.6 | 11735 | white, and through all greys to black (11857); then black; part 2 from 12176 | the same: part 1 is complete |
| 274.4 | 12176; part 2's 0 | a still picture: a skull in the sand (6 to 582) | `poc/picture`: the whole height of the screen in mode 0, three new colours every line, 16 sprites |
| 286.4 | 598 | a poem scrolls up, white to black from 1328 | `poc/scroll`: 272 lines high, a line each 2 ticks as in the original, all by the hardware |
| 303.8 | 1470 | the DESERT DREAM board: jelly, then a turning box (2000), a white flash (3034) | `poc/board`: mode 0, live, 9 to 10 pictures a second |
| 336.4 | 3100 | "Welcome", text zooms past, to 4264 | `poc/zoom`: live in mode 1, an even 17 pictures a second; "4 BITPLANES" said as the board's rate here, "9 TO 11 FPS" |
| 359.8 | 4268 | a cube and text, its pixels move apart: "10000 DOTS!"; white flash (4823) | `poc/cube`: live in mode 1, 14 to 25 pictures a second |
| 371.2 | 4839 | dot objects: a double cone, a ball, two fins; to 5648 | `poc/dots`: live, 448 dots, 50 pictures a second |
| 387.4 | 5650 | "12000 dots!" (here "1200", as many as there are): two curves of dots (5712), a white flash, "REVOLUTION" (6444), black at 6518 | `poc/curves`: live, 1200 dots, 25 pictures a second as in the original |
| 404.9 | 6526 | a wire tunnel | `poc/tunnel`: live 3D, 4 rings, 25 pictures a second as in the original |
| 431.3 | 7844 | the whole screen flashes white by way of violet, then goes to black by way of teal; five discs fall into a row (7968), go into a ring (8072) that turns and comes nearer; from 8524 they are seen through, from 8820 they go grey | `poc/discs`: live, filled; 16.7 pictures a second, from 8292 on 12.5, in a window of 208 x 160 |
| 451.8 | 8866 | the unicorn medal: out of a flash in greys, from 9030 white | `poc/medal`: still, mode 0, the fades by its 16 inks, each as in the recording |
| 455.6 | 9062 | the medal's white disc grows teeth: a cog that turns ever faster, gets smaller, turns edge on, flies past the eye (9522: big triangles, red and violet in turn), white (9594) | `poc/cog`: live, four pictures in a screen's bit planes, up to 50 a second |
| 470.4 | 9800 | a teal disc uncovered from below; it shrinks, lines grow out of it, it beats to the tune (10726), leaves downwards (12250) | `poc/ball`: live in mode 1, 26 lines, 12.5 pictures a second; the disc's outlines and its two largest steps are precalculated |
| 519.8 | 12262 | "THE END" falls in and bounces with a white flash (12280); "OF PART I" slides in from the right (12398), turns white and goes to its green (12424), black at 12575 | `poc/theend`: 50 pictures a second, every pixel of the recording's letters |
| 527.4 | 12644 | a picture of a disk: the other one is asked for | `poc/theend`: still, in nearly all its colours, to the tune's end (12862); then the demo from its start |

Whole 3D scenes (the desert, the ships) run in real time; only an effect that gains a lot from
little data is precalculated (the Earth's zoom would hardly be faster so: copying alone takes most of its time).  The aim is 50 Hz wherever the
hardware allows.
Static pictures fill the whole screen (overscan) if the RAM allows it.
Disk 1's ticks from 1390 on are computed from the seconds, not measured, except where a range is given.

## Disk 2

From a recording of disk 2 in FS-UAE (the plain ADFs of the 1993-04-07 release, silent; not in this repository; seconds in that video, Disk 2 put in
at 0, it starts at 8.6).  The tune: subtune 3 (`dsrtdrm3.mod`).  The WHDLoad `Disk.2` differs and does not pass disk 1's check for it.

| Video | Tick | Scene | State |
|---|---|---|---|
| before 8.6 | before 54 | the disk: a 3.5" disk's shutter opens, the purple behind it zooms out until it fills the whole overscan, on the tune's opening cymbal crash (heard 2026-12-19) | ported alone (`poc/opening`, `build/opening.cpr`, 2026-12-21): every frame as the model in konCePCja and AceDL; into disk 2 with the single cart |
| 8.6 | 54 | purple; from 161 "WELCOME TO THE DESERT DREAM PART II..." scrolls in large letters, lit by a star | done (`poc/welcome`): every frame as the model |
| 30.6 | 1218 | the bars: 21 bars of shaded colour turn and fly, 352 x 256, to 2169 | model (`poc/bars`) |
| 52.2 | 2227 | a light blue band wipes diagonally over the purple, 100 pictures to 2326; the band to 2351, white at 2352, black by 2367 | in `welcome.xpr` (`poc/wipe`): by the raster, block 0's page 6; konCePCja every frame as the model |
| 55 | 2373 | the starfield: up to 3600 stars flying out (a 64-frame loop, mirrored), two text bands open and close: "HIS MASTER'S RASTERS... BUT HOW ABOUT 4800 STARS IN 2 BPLS?" from 2475, "NOW LET'S QUARTER IT DOWN TO 1200 STARS..." from 3300 | Z80 code (`poc/stars`, in `welcome.xpr` after the bars): 25 a second, 1300 stars; the texts say "1300 STARS AT 25 FPS?" and "NOW LET'S CUT 1300 STARS DOWN TO 100 STARS", what is shown (our choice, 2026-12-16 and 2026-12-19) |
| 81.6 | 3744 | 1024 stars and a cube in rainbow bands (seen from about 3825, flying in; gone by about 4775), 50 a second, the stars thinning; to the tune's position 13; a flash at about 4865 | in `welcome.xpr` (`poc/rainbow`, block 2's page 31): the cube in the 16 sprites, 8% smaller, a picture every 4 frames (12.5 a second; 3 did not fit); the stars cut to 100 (with their mirrors) from 3744, 25 a second (our choice, 2026-12-17).  `tools/test_rbwel.py`: right except a picture's first frame while the cube is large (its lower rows a picture behind: accepted, 2026-12-17) |
| 104 | 4844 | white, then "BY THE WAY... I'VE GOT SOME REALLY BIG BALLS... WOULD YOU LIKE TO SEE THEM?" (fades in, to ~5090); from ~5138 two large shaded balls fly in, bounce and circle, changing colour pair by pair; to black from ~5900 | in welcome.xpr (`poc/balls`): the text as the original; the balls drawn by the Z80 at 65% size, a picture every 5 frames (our choice); every frame as the model, none late (konCePCja) |
| 127 | 5977 | a tunnel of violet dots: 83 rings of 64 dots a frame, coming nearer, moved by two waves; from 6656 they go from the far end, black from 6742 | model (`poc/dottunnel`): every draw as the original's; in welcome.xpr: every 3rd ring and 2nd dot, mode 1, a picture every 3 frames (16.7 a second; our choice, 2026-12-19), every frame as tgen.py's, none late (konCePCja) |
| 143 | 6746 | a golden creature: the picture fades in (6746) and out (6952), then a rotozoom of its texture, 31 by 63 cells and a darkened reflection of 14 rows, a picture each 2 frames to 9033 | model (`poc/creature`, from the code and states: every picture as the original); in welcome.xpr: 16 colours, a picture every 3 frames (16.7 a second), rows always 4 and 3 lines, every byte as cgen.py's (konCePCja; AceDL looked at) |
| 188 | 9025 | "SINEDOTS 3D": surfaces of dots in waves, blue, violet, green | in welcome.xpr (`poc/sinedots`): the title says "950 SINEDOTS 3D", its digits filled, 23 of the 120 pictures (7 to 17 a second), every byte as stgen.py's; the dots 950, 25 a second; none late (konCePCja) |
| 223 | 10792 | a chequered floor that bends and moves in depth, 352 x 280, growing from the top (to 10884), to 11455 | `poc/floor`: every pair of lines a CRTC frame (its edges step every 2 lines), 77 rows, 50 pictures a second as in the original |
| 238 | 11457 | the KEFRENS logo with a snake, faded in with three white flashes, held, faded out sliding right, to 11736 | `poc/logo`: mode 0 with a pen changed each line, the snake's head in 16 sprites, every frame's colours as the original's |
| 242 | 11743 | the credits scroll up, a line every 2 frames, and again and again (the demo never ends; the music loops) | `poc/credits`: mode 2, the original's pixels (its grey 0x777 black), two 2 KB rings shown in two CRTC frames, 4 lines drawn a step, every picture as the model for a whole loop; the port's addition after the last line: "PORTED BY ASiC" and a picture (mode 2 runs, its square in 16 sprites) |

Ticks: subtune 3's, 50 a second, from the module's start: tick = (video s - 7.5) x 50.  Matched by the music: a second recording with its sound
(`disk2s.mkv`, `sound.wav`, the sound written to a file by OpenAL's wave output) follows the module to 0.08 s over 272 s; its pictures are 1.26 s
earlier than this video's.  The scenes' times are from a sheet at 5 s steps: each to be measured when it is ported.
The end: the module's last pattern jumps back to position 36 (tick about 13055, its end at 14342), and the last four patterns repeat for ever
under the credits; the AY version must loop there too.

### Room for disk 2

Disk 2 needs some 430 to 510 KB: subtune 3 packed as the SID version (5 pages of stream, 75 KB, and 182 KB of samples: 18 pages), and some
170 to 250 KB for the scenes (estimated from disk 1's: code and tables for most, pictures for the creature, the logo, the floor, the balls).

Part 1's tune was in all three blocks, 26 pages of copies (358 KB), as the player reads it from the ROM each frame.  Each block now keeps
only the pages it plays (`tools/tunepages.txt`, checked by `tools/test_tunepages.py`): block 0 (ticks 0 to 4181) plays no samples and
needs stream pages 12 and 13, block 1 (to 9809) 13 to 15 and samples 21 to 30, block 2 (to the end) 15 and samples 16 to 20.  Nothing
changes while it plays.  A skip with the pad seeks in the block it is pressed in, which plays a frame or more of the section before the
block whose it is goes on from there: so test carts also keep the stream page each section starts in (12 to 15; no section starts with
a sample; block 2's 12 and 13 are the medal's and the cog's, as always).  The final cart has no skips (`FINAL=1 tools/build_part1.sh`):
room there 332 KB in block 0 (18 empty pages, 44 KB in pages' ends), 201 KB in block 1 (7, 89 KB), 37 KB in block 2 (1, 21 KB): 570 KB;
in test carts 302, 185 and 21 KB: 508 KB.  The pad's code is still in a final cart, and a skip there would go wrong: it has to go
before one is given out.  A disk 2 that spans blocks takes its own tune in the same way: each block the part it plays.
Further, if needed: samples two to a byte (half; some 0.5 ms a frame while one plays), packing what scenes unpack at their start; reading
one copy of a tune across blocks (needs a hardware test of switching twice a frame) and a second cart last.

