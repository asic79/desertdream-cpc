# Part 2's second scene: the poem

Text that scrolls up, tick 598 to 1400 of part 2's tune.  `scroll.py` makes the data, `scroll.asm` is part of `poc/picture`'s
page; `tools/test_scroll.py` checks every pixel.

- A line every second tick, as in the original: the ASIC's vertical soft scroll (0 to 7), and the CRTC's start address every 8 lines.
- The screen is 272 lines high, 21 K, but an address comes round after 16 K.  So two rings of 16 K, the RAM at 0 for rows 0
  to 16 and the one at 0x4000 for rows 17 to 33; the ASIC's screen split changes over at line 136.
- A new row of letters is drawn twice, once into each ring, below what is seen of it.  Nothing else is drawn.
- The letters (`font.txt` (not in this repository)) and the text are read from the recording: white, with corners at half the brightness.
- The fade, 1328 to 1358, is a change of two colours.
