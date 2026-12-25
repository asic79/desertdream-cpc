# Part 2's seventh scene: "1200 dots!"

Tick 5648 to 6520 of part 2's tune.  `curves.py` is the model, to the bit, and makes the few data; `curves.asm` the Z80's side, `setup.asm` what it does once at the
beginning; `tools/test_curves.py` checks every pixel against the model.

- Read from the recording (the sums and what they fit are there to 1 or 2 pixels): `F(a) = (4 sin 9a + 2 sin 11a + sin 13a + sin 18a) / 8`.  A dot's x is F(a), its y
  F(a + s); a runs from 0 to 5.69, only s grows, by 0.00474 a picture.  At s = 0, tick 5703, the curve is a diagonal line.  The blue curve is the magenta one
  upside down, 4 pixels to the right; where both are, white.  25 pictures a second, as here.
- 1200 dots (the original says 12000, the text here says the real number; about 2300 pixels of each colour are seen).  The number is `APART` in `curves.py`: the steps of the table from dot to
  dot; 4: 1200, 5: 960.  3 would be 1600: too many for the RAM, and by count of cycles also for 25 pictures a second.
- A dot's column never changes, and its line is the table's entry one further each tick.  So the Z80 makes a table of lines' addresses (3144, live from a sine of 256
  bytes), sorted so that the dots' entries are neighbours, and writes itself the code that draws: `POP HL`, the dot's column, `SET`; the blue one by turning the lines' bits
  round.  24 us for the two, 21 to wipe them again by the same way through the table.
- SP is in the table meanwhile, so no interrupt may come: it waits for the end of 40 dots, 1 ms at most.
- The table and the code take the time from 5648 to 5710, while the text is typed (`poc/dots/typing.asm`, 12 hardware sprites and the cursor).
- In the flash the interrupt waits until the beam is below the last line seen, so that the paper changes as a whole.
- No dot further right than 251: the soft scroll of 4 takes the last four pixels off, and konCePCja shows them at the window's left.
- The word REVOLUTION is in the middle as the original's: part 2's sync is set for windows 72 bytes wide, so this narrower one is left of the middle
  (the soft scroll moves the dots 4 pixels back).  The word's picture has rows of 68 bytes (R1 = 34) and no soft scroll, which would bring a line's last
  pixels to the left of the next; the change comes in the white flash.
