# Disk 2: "BY THE WAY..." and the big balls (ticks 4844 to 5996)

## The original (read from its code in FS-UAE states saved from `cache/work/disk2/s3/cube1.uss`: `home/Save States/dd5`)

- Tick 4844 (the tune's position 13): the text page's program (frame interrupt 0x460AC) shows white, clears the screen, draws "BY THE
  WAY... I'VE GOT SOME REALLY BIG BALLS... WOULD YOU LIKE TO SEE THEM?" and fades from white to its colours, a step every 2nd frame;
  it loads the balls' program from the disk, waits 100 frames, fades to black and jumps to 0x4F500.  The load sets when the balls
  start: their first frame interrupt at about tick 5138 (from three states: 181, 478 and 776 frames after it; to pin by the picture).
- The balls' program (`balls.py`, the model; frame interrupt 0x4F608): two playfields of 3 bitplanes, one ball each, 280 lines.
  Each line's bitplane pointers point into a library of 160 shaded chords (`chords.bin` (not in this repository), from the disk: row k 2k + 2 pixels wide,
  centred on 160, dithered, the highlight left of the middle), so nothing is drawn: per frame, per line, a chord and a shift.
  - Two points at -400 and +400 on an axis, turned by three angles (+0x10, +8, -8 a frame), divided by the depth: the centre (line
    140, x the middle), the radius 0xC800 / depth / 2 (8 to 159).  The nearer ball in front (BPLCON2).
  - The depth falls from 2400 (speed -20, one less a frame, half of it added) and bounces off 210, half as fast each time.
  - Colours: 12 pairs of 7 shades (silver, pink, purple, teal, cream...); every 4th frame each pen steps one unit of R, G, B
    towards the pair; a new pair every 16 steps (the first after 80, from black).  From the tune's position 15 row ~48 (tick
    ~5900) towards black.  The next part at position 16 (tick 5996).
  - Checked: the model's 153 row tables equal the RAM's; the motion matches the three states.

## On the Plus

- "BY THE WAY..." (`btext.py`, `b0.inc`, `bpart.inc`): done.  At tick 4842 the cube's main loop goes to block 2's page 16 and writes
  the text into the screen the stars' last picture is not in; in frame 4843 the stars' slate takes the interrupts (IM 1, line 255:
  the colours by the tick, the screen, the tune).  `tools/test_balls.py`: every frame from 4844 to 5139 as the model, the border too.
- The balls (from tick 5139, the recording's fit: model frame k at 5139 + k): drawn by the Z80 into two mode-0 screens.  The
  Amiga's way (a row a line) cannot show two balls on one line here.  Full size measured too slow (about 95 ms a picture: the
  balls are mostly wider than the 320-pixel window, and clipped lines need the slow copy); our choice (2026-12-17): the
  balls at 75% (positions and radii about the centre, line 140), a picture every 5 frames (10 a second); 75% measured too slow
  as well, so 65% (our choice, 2026-12-18).
  - `bgen.py`: the model (what the screen shows each frame) and the data.  Block 2's pages 12 and 13: each ball's chords as code
    (`ld bc,nn; push bc` from the right, `jp (iy)`; the centre on either pixel of a byte; an odd chord's first byte empty), 14:
    each radius's chords, a line each, 15: each picture's balls and list's place, the colours a frame.  Blocks 0 and 1, pages
    12 to 16 (page 0 is the same kernel in every block): each picture's list, worked out here as the Z80 cannot afford it: what
    the old picture in that screen had and the new does not cover (runs to clear), and the front's end bytes where the back
    shows in their empty pixels.  The colours as the original's, to black from tick 5900 (0x4F65C: the tune's position 15,
    row 48).
  - `b0.inc` (page 0, the lower ROM: the code runs while the data pages and blocks change): the free screen cleared, the
    text's once black (5104); then picture n into screen n & 1 once picture n - 1 shows: the back ball, the front (each line's
    chord code pushes onto the screen, the interrupts off but for a moment each line; through a buffer only for row 23,
    which crosses into the next bank; a line past the left edge goes straight on, as no chord passes column 0, and the list
    clears what lands in columns 0 to 3; the back's lines the front's chord covers are skipped, bgen.py's hidden), then the
    list.  Every picture on time in konCePCja (test_balls, 2026-12-19).  The interrupt (in block 2 for its reads, then
    the main loop's block again) shows the picture due, or the last ready (late), and sets the colours.
  - `tools/test_balls.py`: every frame from 4844 to the next part, against the model; a picture shown late is counted.
