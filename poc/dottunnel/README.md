# Disk 2: the tunnel of violet dots (ticks 5973 to 6742)

## The original (read from its code in FS-UAE states saved from `cache/work/disk2/s3/cube1.uss`: `home/Save States/dd6`)

`tunnel.py` is the model; its docstring has the details.  In short: 510 rings of 64 dots, generated as code at the start
(`rings.bin` (not in this repository): each ring's wave scale and its dots); each frame the 83 rings 6 apart, from the nearest, each moved up and
down by two waves (`wave.bin` (not in this repository)), at 50 a second, about 5300 dots; three bitplanes by depth (near, middle, far), shown as
the nearest's colour over the others (violet 0xD7F, 0x84A, 0x536), a white flash running from far to near every 48 frames.
The tunnel comes one ring nearer a frame.  From tick 6656 a ring goes each frame from the far end; the screen goes off
at 6742.

Checked: the drawn and shown screens of three states equal the model's draws, and the tune's counters agree.

## On the Plus (welcome.xpr, from tick 5960)

ASiC's choice (2026-12-19): every 3rd ring and every 2nd dot, about 870 bytes of dots a picture, a picture every 3
frames (16.7 a second; every 2nd ring took ~55 ms, so every 4 frames: `TRSTEP` and `TPER` set them), mode 1 full size
(the balls' screen, 88 bytes x 256 lines).  Pen 1 the far plane, 2 the middle, 3 the near (drawn far first, the
middle's clearing the far's bit).  `tgen.py` writes everything:

- each of the 56 rings used is code (24 KB, in the gaps of block 2's pages 1 to 6, run as the lower ROM: at 0x0000
  for screen A, banks 1 and 2; at 0x4000 for B, banks 3 and 0): a row's line from two tables at its centre's line,
  then per byte `ld e,col / add hl,de / ld a,(hl) / [and] / or / ld (hl),a / push hl`; the pushes are the wipe list;
- each picture's record (the end of pages 16 and 30, 7.5 KB): the far ring's directory slot and each ring's centre line; `tprep` makes of
  it the list the rings run from (line, page, code, place in the wipe list);
- the rings' directory, each tick's colours and the picture due, the line tables (page 30's first 10 KB, with
  `tpart.inc`: the RAM code and the interrupt, IM 2).

Block 2's pages 7 to 29 are the tune's and its drums' (all three blocks have them), so the tunnel lives in what the
stars' and balls' pages leave free.

Row 23 (lines 184 to 191) crosses into the next bank at column 24: its lines go to a buffer, copied out after each
picture.  The balls' main loop jumps to `tentry` (page 0) at TTAKE.

Measured in konCePCja (the emulator's timers) with every 2nd ring: a picture took ~55 ms (rings 35, wiping the one
before 9, row 23 3.5, the list 2 to 3, the tune's interrupts the rest), up to 60, so every 3 frames fell behind.  Every
3rd ring keeps up with every 3 frames.  `tools/test_dottunnel.py`: every frame from 5960 to 6745 as tgen.py's pictures, none late.

## The flashes on the drums (ASiC, 2026-12-20)

The original's white flash comes every 48 frames from its own counter (the recording `disk2.mkv` agrees with the model to 2 to
4 frames), so it drifts across the tune's drums (52 and 34 frames apart, 21 twice).  On the Plus it starts at each drum hit:
the far plane white on the hit's tick, the middle 16 ticks later, the near 31 (the original's spacing); a hit 21 ticks after
the last starts it again (`tunnel.colours_hits`; the original's: `tunnel.colours`).  The hits are read from the build's
`expect.pickle`.  `tools/test_dottunnel.py`: 782 frames as the model.
