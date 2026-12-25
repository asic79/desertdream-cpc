# How many dots?

A benchmark for the dot scenes (part 2, tick 4839 on): `tools/build_dots.sh` -> `build/dots.xpr`, measured by `tools/bench_dots.py`.  Part 2's tune
plays.  Pad: left / right fewer / more dots, up / down the way, a button at most 50 or 25 pictures a second.  On the screen: the way, that limit, the
dots, the pictures in the last second.

| Way | a dot costs | 50 Hz | 25 Hz |
|---|---|---|---|
| 1 live, an object that looks the same turned half round: one calculation, four dots | 34 us | 448 | 1024 |
| 2 live, any points (a 32 x 32 x 32 grid): no symmetry used | 78 us | 208 | 464 |
| 3 stored: addresses from the ROM, sorted by the byte that goes there | 15 us | 1024 | 1536 and more |

konCePCja, 2026-12-14; steps of 64, 16 and 256 dots.  Parallel projection.  Ways 1 and 2 take the turn's sines for each picture from a table (96 bytes);
those too live would cost 1 to 2 ms, some 50 dots at 50 Hz (estimated).  Way 3 takes 2 bytes a dot and picture.

Not built, by count of cycles: dots as hardware sprites (about 35 us each to place, as much as a drawn one, and 16 in a band of the screen; more needs
them sorted by height); half of the dots in each frame (drawn twice, or wiped with a mask each: slower than 25 Hz for all).
