# Disk 2's first scene: WELCOME TO THE DESERT DREAM PART II...

Purple from tick 54 of subtune 3; frame 0 of the scroller is tick 161 (the star's first fade step shows at 166, the W at the right
edge at 226: frames 5 and 65), its 1056 frames end at 1217; the bars (`poc/bars`) begin at 1218.

## The original (read from its code: loaded at 0x50000, a state saved in FS-UAE at tick about 690)

- Overscan 352 x 256, paper 0x306.  Lines 0x90 to 0xBF (48) show three interleaved bitplanes, 50 bytes a row (400 pixels, 352 seen):
  the band of letters.  Each frame (0x50432) the blitter moves the band 2 pixels to the left; when the letter's width (a table,
  0x5050C: 48 pixels, I 16, V 40) has gone by, the next letter of the text (0x5052C, "    WELCOME TO THE DESERT DREAM PART II...", 15
  spaces after) is copied in at the right from the font sheet (0x50566: 6 letters of 48 x 48 a row, 36 bytes a line, three planes).
- The font has pens 1 to 5.  Their colours are lit by the star: each frame (0x502B8) pens 1, 2 and 4 come from a ramp (dark - light -
  dark, 0x501F0) by the star's height, 3 and 5 by its place across.  So up to 5 colours of letters at once (531 of 1056 frames), 4 in
  398.
- The star: three sprites, where it is and where it was the two frames before, on a path of two sums of sines (0x502B8; 0x503B2: four
  phases; the second pair's step is one long addition, so its -5 carries into the other's +4).  Its 9 colours fade in over 16 steps, a
  step each 6 frames, and out at the end (0x50230: each nibble one step).
- The frames: the counter (0x500D2) starts at 960; then the fade out (96 frames), then the bars (`poc/bars`).
- `welcome.py`: the model; at frame 389 its band, its colours and the star's three sprites are those of a state saved in FS-UAE
  (`cache/work/disk2/scroll.uss`).
- `orig.bin` (not in this repository): the file as it is on disk 2 (offset 0x1600), 0x50000 to 0x56E55.

## On the Plus (`welcome.asm`, build: `tools/build_welcome.sh` -> `build/welcome.xpr`, check: `tools/test_welcome.py`)

- Mode 0, all the colours (ASiC's choice, 2026-12-15, `cache/work/disk2/scroll-options2.png`): a pixel for two of the original's
  (of a pair, the thin light line of pen 1 wins, else the left one).  Mode 1 would have had to join two of the five lit colours in half
  the frames, and the lighting went flat; an earlier choice of mode 1 (0x578 as 0x467) was made on one frame's colours, before it was
  known that they change.
- 45 words a line (R1), the first under the border: the soft scroll's bit 7 widens the border by 16 half pixels, so the original's
  352 pixels show, and the strip the soft scroll uncovers at the left (docs/CPC-PLUS-NOTES.md) is never seen.
- The band is a ring in bank 3: 1024 words in each of the CRTC's 2 KB.  The ASIC's split shows it from line 103 (the split takes effect
  a line late, and line 103 is the CRTC's line 7 of a row) to 150; the lines above and below show a part of the ring that is always
  empty.  It moves by the split's address, a word every 4 frames, and the soft scroll between: no copying.  Every 4 frames the main
  loop writes the word that comes in at the right (48 lines, from the strip in the cartridge, 2 pages) and clears one that has gone by,
  in a frame whose soft scroll is 0 (the word at the left, that it overwrites, is then all under the border).
- The 5 lit pens' colours: tables by the star's place (256 entries each), set at the frame's last line by the interrupt; pens 6 and 7
  do not change.
- The star: three hardware sprites (sprite 0 in front, as on the Amiga), their places from a table by the star's place across, their
  9 colours from a table of the 33 steps of the fades.
- Its frame 0 on tick 161, as the original.  The check: every frame of the 1056, pixel by pixel, on its tick.
