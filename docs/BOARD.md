# Board

Tickets: one entry each, newest first within a section.  Format:

    - NAME (who asked, date) - STATE: the problem; what is known; the plan.
      Updates appended with dates; when done, the commit and how it was
      verified (emulator / hardware).

STATE: OPEN, IN PROGRESS, FIXED IN THE EMULATOR (HW-n pending), DONE,
DECIDED, PARKED.

**Every ticket is closed (ASiC, 2026-12-25): the demo plays end to end on the GX4000.**  Each entry keeps its history as
written; "Was" gives the state it had at its last update.

## OSSC: DISK 2'S START, THE FLOOR, THE SWITCH TO THE CREDITS (ASiC's hardware run, 2026-12-23) -- fixed in by23; closed 2026-12-25
- Disk 2 starts with 2.5 s of black in its own screen (oscene.inc ostart: D2HOLD 125 frames by the PPI's VSYNC bit), so the
  OSSC has locked before the shutter.  Opening 143/143 and hand-over VERIFIED (by22).
- konCePCja showed every frame 312 lines; AceDL's Lines: (its status bar, recorded at 50 fps: cache/work/ossc) showed 313/311
  twice in the floor (ticks 11289, 11294) and 286/311 at the switch.  Causes (AceDL single steps; later found to be AceDL-only: its DMA steals Z80 cycles, FINDINGS A-entry): the floor's
  R4 33 ~6 us before line 265's end, 3-6 us late when the DMA took the bus (now 9 us earlier); the credits' first PRI 48
  written at A's line ~100 (now 144, crha1 puts 48 back).  by23: AceDL no odd frame in disk 2 to the credits; [floor],
  [logo], [d2music] VERIFIED, [credits] as by21.
- The final cart reads no joystick (ASiC, 2026-12-24): FINAL builds' pad is a bare ret (music.inc), disk 1's kernel skips the
  call; the jump code stays for the tests, which write pad_new.  by24b; full suite run24.sh: every test VERIFIED but [credits]
  (as by21: K7/K8), [opening] (K8's tick 43) and [samecart] (only clock 4326's band, then disk 1 alone restarting).
  [picture] first DIVERGED: a race in the test (its write of pad_new between theend's read and clear); press() steps past it.
- The credits' addition reworded (ASiC, 2026-12-24): "CONVERSION BY ASiC", "WITH ASSISTANCE FROM", then the picture
  (credits.py xtables).  by25: [credits] as before (K7's lines 20 steps later, one more text line); AceDL screen checked.
- ASiC's hardware run (2026-12-24): the demo plays end to end; the OSSC still lost sync once in the floor and at the
  logo-to-credits switch.  Which cart they ran (before or after by23's fixes): asked.
- by25 (md5 d9e14c7d8a87dd07f223b9ac2f3f2fd7) on ASiC's GX4000 (2026-12-24): the whole demo end to end, every reported
  fault cleared (the OSSC keeps sync in the floor and at the credits, the shutter seen whole, the pad clean, the new text).
- Checks on konCePCja from the fork's master (upstream 6726428 + PRs #255-#265, 2026-12-24).  Release cart (not in this repository): desert-dream.xpr
  (RELEASE=1 tools/build_cart.sh), md5 91389b9f303ea46cb9943be3e571d207: by25 plus the SINEDOTS fix and the logo's whole-pixel slide below (on
  hardware).  runrel.sh: every test VERIFIED ([credits] and [opening] too: K7/K8 gone) but [samecart] (as by24b: clock 4326's
  band, then the hand-over).  [sinedots] had diverged: picture 0 made at tick 9258, not 9251 (the set-up unpacked surface 0,
  10 frames; the same on the old binary without stops, which saw it on time only through Wake's breakpoint timing, FINDINGS
  K15).  Fixed: surface 0's heights stored unpacked in D2B1 page 18 (sgen.py swave1r.bin, cart page 0:27) and copied at the
  set-up; picture 0 made at tick 9250; test_sinedots VERIFIED, every picture in time.  xprpages.py moved from rc1 to poc/cart.
  [dottunnel]: tunnel.py read the tune's hits from build/, not the build under test; fixed (the cart unchanged).
- The KEFRENS logo's fade-out: garbage on the GX4000 from the slide's first step (ASiC, OSSC + OLED; mode 2 sharp there), clean
  in both emulators.  Its slide was the only mode 0 soft scroll by half pixels (2, 6, 10, 14): now whole mode 0 pixels, 2 of the
  original's every second step (lgen.frames; 23 bytes of the cart).  test_logo VERIFIED.  FINDINGS K16.  Confirmed on the GX4000 (ASiC, 2026-12-24): no garbage, the demo plays end to end perfect.

## Closed 2026-12-25 (were open)

- LOGO GARBLED, TUNE TOO FAST; CREDITS' PAD SCRATCHY (ASiC, 2026-12-23) - DONE (closed 2026-12-25). Was LOGO FIXED in the working copy (wtC by18), the pad
  being checked: in AceDL the logo's frames lost their sync at its first frame (`lgo` two lines early): in the floor's last frame
  channels 0 and 2 both raised an INT on line 298; AceDL served channel 2's ~9 us later, inside the logo's ltr, and kept the Z80's
  request after ltr cleared both flags, so ltr's EI took it at once (FINDINGS A10).  Broken in AceDL since 12-20 at least, at 64
  and 128 KB, any speed; konCePCja never showed it.  Fix: channel 2 runs a twin list with a NOP for the INT (fpart.inc FDLIST + 6,
  written in the floor's setup).  AceDL: `lgo` on line 7 every frame, 19968 us apart; the logo and credits shown right.  The
  credits' pad: FOUND (ASiC's ear: the glitch as the logo leaves).  The credits call the tune from their main loop, on line
  73 or 84 in turn: channel 0's sample lists (311 lines each) were restarted 11 lines early, then 11 late, every other frame (AceDL:
  the list at its 300th of 311 samples, then past its end): 25 times a second 11 samples lost, then 11 lines held.  Fix (by21):
  the credits' crha interrupt starts the list (music.inc's mstart, m_ext), line 50 every frame; AceDL: every list ends as the
  next starts.  [d2music] (allows the early start), [logo] VERIFIED; [credits] the K7/K8 lines as before (one moved: 14390 to 14710,
  konCePCja only, AceDL's screens the same as by18's).
  Suite on by18: every test VERIFIED but `[credits]` (K7/K8, line for line as by10), `[opening]` (K8's line at 43) and
  `[samecart]` (2 single frames, a colour change a line apart; the rest after the hand-over, as expected).

- ROTOZOOM BASS: LOUD START, THEN BARELY HEARD (ASiC, 2026-12-21) - DONE (closed 2026-12-25). Was FIXED (2026-12-21), music: disk 2's golden creature: channel A's
  bass came in abruptly, very loud for about a second (7.8 s into the part), then barely heard (9 s on); heard on the GX4000 and
  in AceDL.  Cause: subtune 3 (poc/sid2ay) played the bass as a plain square swelling from volume 2 to 8 (ticks 6756 to 7150),
  then 40 frames as the full-scale "buzz" (the AY's envelope alone, ticks 7151 to 7190), then from the plain section
  (`PLAIN3`, HW-18) a square at 10.  Fix: `PLAIN3`'s first range from the SID's frame 7160 (tick 7151), not 7200: the swell runs on
  8, 9, 10 into the plain bass.  AceDL's output (cache/work/rzbass, ace-creature.wav before, ace-creature-fixed.wav after):
  the low band at 8.0 to 8.7 s from 0.083 to 0.034, the same as the plain bass around it; nothing else in the part changed.
  `[d2music]` to tick 9300 on the new build.

- DISK 1 CHECKS DIVERGE IN FOUR SCENES (Claude, 2026-12-21) - DONE (closed 2026-12-25). Was PARTLY FIXED 2026-12-22 (single-cart working copy): `[part1]`
  and `[ending]` verified (the intro kernel's colour passes run from the interrupt's RAM copy, only the frame part switches the
  lower ROM; letters.asm's pages carry frame+5).  OPEN: `[cog]` (now ticks 9598, 9618, 9646, 9654) and `[theend]`: THE END lies
  exactly 8 lines (one character row) lower than the model from its fall on (CRTC R7 35, R12/13 0x3000, split 34 and soft scroll 5
  as theend.asm means them; as if the scroll did not apply after the split): to check against AceDL, then fix the side that is wrong.

- SINGLE CART, DISK 2 (Claude, 2026-12-22) - DONE (closed 2026-12-25). Was working copy, every disk 2 check verified but `[credits]` (konCePCja K7, K8 only:
  AceDL right): SINEDOTS's heights delta-coded, unpacked in idle time; the tune's block switched once a call (none in block 0:
  the floor's heaviest frames had 7 us to spare); the credits' interrupts give the tune's extra-bank reads the ASIC page out;
  the logo rebuilds channel C's lists (the stars' and cube's stack lay on them: the credits' drum at 13057).  Next: 6 pages in G3.

- MUSIC CREDITS NOT CENTRED (ASiC, 2026-12-21) - DONE (closed 2026-12-25). Was OPEN, cosmetic: the music author's credits screen (disk 1, `poc/intro`: the
  original's music credit with FANTA, the SID tune's, and TARGHAN, part 2's AY tune's, added under it, `earth.py`) is not centred
  across or down.  To do: find which intro credit it is and its ticks, measure the text block's box against the screen's
  centre (and against the recording, `cache/ref/desert-dream-amiga.mkv`, for where the original has it), centre the block in X
  and Y (the added names included), keep `tools/test_intro.py` verified.

- THE DISCS DO NOT MERGE INTO THE MEDAL (ASiC, 2026-12-19) - DONE (closed 2026-12-25). Was OPEN: disk 1's part 2, the coloured discs' scene (SCENES.md, 7844 to
  8866, before the medal): the discs come close but the screen flashes before they merge into the medal, as they do in the original.
  To do: compare the scene's last frames with the recording (`cache/ref/desert-dream-amiga.mkv`, about 8780 to 8866), find whether
  the discs' path ends early or the flash comes early, and fix that.
  2026-12-23: FIXED in the working copy (wtC by18): in the grey phase (8820 to 8862) the ring closes (x 3 (8862 - t) / 128,
  72 at least) and goes away (4 a tick), so the five gather into one grey cluster, smaller, as the original's, and the flash
  into the medal comes on them (`poc/discs/discs.py` GREY, KMIN, DEEP; discs.asm dcring/dcpatch: the two places patched per
  picture, nothing added outside the grey).  On the way: at most two ink splits, none within 3 lines of the other (8836 on, two
  on one line broke the frame's interrupts: the clock lost 3 ticks).  A small black lens stays where all five overlap (five
  discs on 16 pens: that overlap is pen 0).  `[discs]` VERIFIED (one frame late: 22 pictures, 14 before), `[medal]` VERIFIED.

- DISK 2'S OPENING: THE DISK'S SHUTTER (ASiC, 2026-12-19) - DONE (closed 2026-12-25). Was PORTED ALONE 2026-12-21, to join disk 2 with the single cart.
  Timed from `cache/work/disk2/disk2.mkv` (ASiC's choice; tick = 54 + (seconds - 8.6) x 50, about a frame either way;
  `poc/opening/measure.py` -> `rects.txt`, not in this repository): disk 1's last picture from tick -92; the new label and shutter at -42
  (`poc/opening/art.py`: disk 1's picture with the recording's changed points, 740 of 27040 points off); the grey rectangle
  from its window at -30, the whole screen white, greys and purple by the bounce, WELCOME at 54.  `poc/opening/gen.py` models
  every tick and compiles its writes to Z80 code (the cost exact to the us); `opening.asm`: the disk's frames set 3 pens a
  line from a table (64 us a line) with up to 168 writes in the loop's last lines, the rectangle's frames pen 0 by two raster
  interrupts (PRI two lines before; a top at line 2 by a counted wait from line 255).  The welcome screen's shape all through
  (no OSSC change).  `tools/build_opening.sh` -> `build/opening.cpr` (the opening, then purple and the tune, again);
  `tools/test_opening.py`: konCePCja every frame as the model, one a tick, VERIFIED; AceDL the same, 146 of 146
  (`cache/work/opening/acegrab.py`, `acecmp.py`).  To do with the single cart: the opening in disk 2's pages (5 pages of
  writes, 65 KB) and from theend's last frame; the tune's first 9 SID frames (0-8) are still not played (SIDLAG3).
  2026-12-23, "ghost banding left and right of the zooming rectangle" (ASiC): both emulators draw the frames as the model, but
  after the rectangle first fills the screen (tick 22) the capture's box jumps in and out a few pixels every other tick (the
  bounce), and the port's left black sprite never moved (bands(): max(0, l - 32) covers 0 to 31 for any l under 32), so only
  the right side flickered.  Working copy (by18): once full, the rectangle stays full (gen.py rects(), colours unchanged);
  `[opening]` every frame as the model, one konCePCja-only line past the right edge at tick 43 (FINDINGS K8); AceDL every
  frame right.  The other way, if the bounce is wanted back: keep it and fix bands() so the left edge follows too.

- ZOOM SCROLLER BY SPLIT RASTERS (ASiC, 2026-12-19) - DONE (closed 2026-12-25). Was OPEN: can the "Welcome" text zoom (`poc/zoom`, disk 1's part 2) run faster
  with the CRTC/ASIC splits?  Now: letters up to 55 lines high are drawn whole, line by line (PUSH), 17 to 21 pictures a second
  (`tools/test_zoom.py`); above 55 only their 8 different lines are drawn and the ASIC's split repeats them (up to 33 raster
  interrupts a frame).  The plan: draw only the 8 lines at every size and repeat them by the screen (split rasters, or the
  line-by-line CRTC frames the creature uses), measure the pictures a second and the interrupts' cost for small letters (rows
  a few lines apart; the split's timing, HW-79/SPLIT-TIMING.md), aiming at an even 25.  If it gets faster, the board's text
  "9 TO 11 FPS" is unaffected (it is the board's rate), but the zoom's own README and SCENES.md rate change.

- CREATURE ROTOZOOM FASTER (ASiC, 2026-12-19) - DONE (closed 2026-12-25). Was OPEN: ASiC asked whether the rotozoom (`poc/creature`, 16.7 a second) can be
  sped up with the CRTC's split rasters.  The CRTC is already fully used (rows repeated by R12/R13 line-by-line frames, the
  reflection re-shown); what is left is 1953 texel fetches at ~16 us.  The plan: per-picture precomputed whole-texel offsets
  (~10-11 us a texel) for 25 a second, some cells a texel off the model; measure in konCePCja, show ASiC (PoC), then decide.

- RAINBOW CUBE'S FIRST-FRAME SEAM (Claude, 2026-12-17) - DONE (closed 2026-12-25). Was DECIDED (ASiC, 2026-12-17: "go with option 1. We need to push forward"):
  at a picture every 4 frames the CPU is full (making ~2 frames, writing ~2, with the stars and the ramp), so the writer falls behind
  the beam on a picture's first frame: from about row 35 down the last picture's shape shows for that frame (from tick ~3890, while
  the cube is large; worst at 3962).  Accepted for now.  If it shows on the PicoGX: ~20 ms a picture more speed (the ramp's handlers
  in RAM with their colours in the code; rcomp), or a picture every 5 frames.
  Update 2026-12-21: DONE.  The specks (HW-155) needed a writer that keeps off a sprite on screen; ASiC asked for a third
  buffer and a faster writer (fallback: the stars off for the cube).  rcomp now makes a list of the changed runs (rdiff) and
  rwrite plays it below the grid in ~4 ms (poc/rainbow/README.md, "The writer"); no third buffer was needed.  Verified:
  test_rbwel 1098 of 1098 frames (no seam, no speck) on konCePCja with 0040; AceDL every cube frame as the model (the old build:
  the seams and the specks); test_rainbow, welcome, stars, balls, creature, sinedots, stitle verified.

- THE CUBE VANISHES FOR A PICTURE (found 2026-12-19) - DONE (closed 2026-12-25). Was OPEN: in `welcome.xpr` the cube's sprites show nothing at ticks 4130 to
  4133 (picture 96) and 4642 to 4645 (224), only the stars; in both konCePCja tiers, and already in 49ea713 (the cube's check
  then went only to 3990).  The sprites are placed and magnified (`regs asic`), so their pixels are empty.  Next: the writer's
  spans for those pictures (rcube.inc).  Also 2026-12-19: the writer starts a frame before its picture (was two: rows then
  showed a frame early, 133 frames in the wake tier); now 6 such frames and 194 of the accepted first-frame seam, the checks in
  the wake tier (FINDINGS K4).

- BARS' TRANSITION OFF THE TUNE (ASiC, 2026-12-17) - DONE (closed 2026-12-25). Was FIXED 2026-12-19: "the bar transition sequence is a few ms out of sync with the music"
  (`welcome.xpr`, disk 2's bars and their change to the next part).  Cause: the whole of subtune 3, not the bars.  The pictures follow the
  module (disk 2's ticks are its frames), but the cart played the SID's frames from tick 0, and the SID sounds each note 9 frames after
  the module (14 from its second part, frame 9227): the music was 180 ms behind every disk 2 picture (the module's drop at 2348, the
  original's white at 2352, ours at 2357).  Now `poc/sid2ay/gen.py` (sid3, cart3) starts the SID at its frame 9 and leaves out 5 of its
  still frames before the second part: every note on the module's tick (checked over the whole tune); `tools/test_music.py tune3` and
  the pictures' checks as before.  Both emulators (konCePCja, AceDL), ticks 2185 to 2508: the tune's frame t written to the AY
  at the end of picture t's frame, every tick (no frame skipped or doubled), the drop at 2348, the white at 2352 and black at 2367
  (AceDL's screens, konCePCja's test_wipe) as the original.

- DISK 2'S BARS (ASiC, 2026-12-15: "proceed with the disk 2 bars") - DONE (closed 2026-12-25). Was IN PROGRESS (HW-146, HW-147 pending): the runs of
  lines (`poc/bars/runs.py`) shown by the line-by-line rows (`bars.asm`, in `welcome.xpr`).  Found on the way: konCePCja's sound DMA takes
  the bus from the CPU on the lines a channel reads, and the SID voice reads on lines that change with the note, so a loop timed by
  counting drifted (seams anywhere in a line, 0 to 67 lines a frame).  Now DMA channel 2 raises an INT on each line (IM 2) and each
  line's work starts from it; the tune's volume copy is done by the lines, two a line.  konCePCja's Z80 did not give the bus to the DMA in
  HALT (fixed locally, with a unit test; a pull request to ask for).  `tools/test_bars.py`: all 930 pictures as the model, none late.
  The margin: the colour is seen about 4 us after the handler starts; 1 us more and full-width lines show it at their left end.  Where
  the GX4000 starts the handler: `dmaint_test.cpr` (HW-142).  If later than konCePCja, the write moves to the end of the line before.
  2026-12-15: HW-142: the INT comes about 11 us later on the GX4000 (2 for channel 2's own fetch, 9.2 for the samples' LOAD before
  it), 9.2 more on a line where the SID voice loads too, so the wide lines change colour 8 to 18 us into the line (HW-143 RED).
  konCePCja patched to match (issue #241).  The way out depends on HW-146 (does the DMA stop the CPU?): if not, one sync a frame
  and a loop timed by counting (the design before this one); if it does, the lines' timing has to stop depending on the tune.
  Also fixed: the crash after the bars (the drums' DCSR write stopped channel 2).  With 0036, `tools/test_bars.py` fails from tick 1244
  (the drums): line 256 and half of 257 still show the picture (the end of the frame's CRTC writes late), HW-143's cause.

- ROOM FOR DISK 2 (Claude, 2026-12-15) - DONE (closed 2026-12-25). Was OPEN: the 1.5 MB cart (part 1 and part 2 now) has 22 empty pages (16 to 31, 48 to 52, 63) and
  about 159 KB at page ends.  `welcome.xpr` alone takes 24 pages: the tune (subtune 3) 10, 148 KB, and the scroller's strip 13, 182 KB.
  Packed: the tune 28 KB with zlib (17 lzma), the strip 38 KB (34; zxpack about 10 KB of each 32 KB).  The bars' runs: 79 KB, 5 pages, as
  they are used (5 bytes a run), 23 to 37 KB packed; the colours' sequences 5 KB.  So disk 2 fits only packed: the strip unpacked a column ahead (one every
  4 frames), the tune likewise, the bars' runs in blocks.  Plan: decide with ASiC before the bars' data is laid out.

- [part1]'S MELON CHECK FLAKY (Claude, 2026-12-15) - DONE (closed 2026-12-25). Was OPEN: on the same build it passed (the full run) and then failed three times, each time a
  pixel or two of the melon's or the far ship's sprites one colour step off (the melon's green for a mixed pen from 8204 on; the far ship's grey 0x555
  for 0x666 at 8811 to 8829), with the old blast too.  The pixels are right; a sprite pen's colour comes a frame off.  Likely: konCePCja runs on between
  the test's commands, so a screenshot is a frame away from what the model expects.  Plan: check how kcrun steps; allow a step of colour a frame
  either side, as the test does for the pictures.

- BALL'S TRIANGLE (ASiC, 2026-12-15) - DONE (closed 2026-12-25). Was OPEN: in the ball scene a triangle outline around the disc flashes twice, two times, in time with the tune, before the
  lines grow.  Found: it is the original's (the recording: magenta, 474.04 and 474.28 s, then 477.88 and 478.12 s, 3 of its frames each, i.e. ticks about
  9982 and 9994, 10174 and 10186, 6 ticks on each); our ball never draws it (konCePCja shows none at those ticks).  Its shape, in the window's points
  (MX, MY = 144, 104): apex (143.5, -23.5), base 174 from 15.75 to 271.25; the disc touches it inside.  The apex is 23.5 lines above our window: the
  window's part can be drawn in the lines' plane (the disc stands still then), the apex needs sprites or is cut.  Plan: add it.
  2026-12-15: sprites can (ASiC: then add it): the ball uses none, the Plus shows them over the border, Y may be negative (its high byte
  0xFF).  The apex, 24 lines by 32 pixels: 4 sprites, magnified x2 across, x1 down, the lines' magenta; the rest in the lines' plane, put
  in and taken out at the flashes' ticks.  IN PROGRESS.
  2026-12-15: done in the emulator (`ball.py` triangle / trlists, `ball.asm` bltri, bltrp, trrom): in both screens from 9940 to 10196, its
  pens hidden; the interrupt makes pens 1 and 3 and the sprites' pen 1 magenta for 6 ticks at 9982, 9994, 10174, 10186 (seen as the
  pictures of those ticks are).  The work runs in the upper ROM after its lists (page 28): the ball's code had 99 bytes left.  The tip's
  four sprites (Y -24 and -8) are not seen in konCePCja: it counts sprite lines from the picture's first and takes all above as line 0.
  Whether the ASIC shows a sprite above the picture, and with which Y: `sprtop_test.cpr` (HW-139).
  2026-12-15: HW-139: no sprite outside the picture on the ASIC either; HW-140 the flashes clean and in time, the corner cut.  Now from
  9940 to 10196 the window is 3 rows taller at the top (R6 31, R12/R13 108 words back: the last rows of the 2 K, empty then), the frame
  stepped three rows higher as at the end (a frame three rows shorter; back: three longer), the tip's sprites in those rows.  To free the
  room, `blgen` (run once at the start) went to the triangle's page.  The point is about 4 lines above konCePCja's picture, 40 above the
  normal screen's top; in the original 12 lines below its picture's top: our whole scene sits about 15 lines higher.  HW-141.

- MUSIC UNDER THE VOICES (ASiC, 2026-12-14) - DONE (closed 2026-12-25). Was TO BE HEARD (HW-117): now that they are in the centre, channels A and C need not be muted.  `build/voices.cpr`
  (`tools/build_vector.sh voices`): SOFT, MED, FULL.  Under the first REVOLUTION the module has four slow rows; there the bass goes round (gen.py, ON).

- "SID VOICE" (ASiC, 2026-12-14) - DECIDED: on subtune 1's melody, in the demo (HW-116: "much better than plain PSG").  Also on subtune 3's, with the buzzing bass (HW-118 pending).
  How it came about: first on the bass, 2026-12-14, heard: nice, but hardly noticed on the bass; now on the main melody
  with the C64's own widths, 15 to 71 % (HW-116).  In the emulator the pitch is exact, as loud as the plain one, 0.12 ms a frame more.  A second voice (melody and bass) is
  possible: the DMA has a channel left, about 0.1 ms more.  What follows is about the bass: the Atari ST's
  trick, a volume switched on and off for a pulse of any width, done by the sound DMA's second channel instead of the CPU.  Measured in the emulator:
  - CPU: 0.06 ms a frame more on average (0.81 to 0.87 or 0.88), 0.11 at the worst; a Z80 count without wait states.  DMA: 5 instructions a wave, 35 to 155 waves a second.
  - Sound (the bass alone, 12 s): as loud within 1 dB; about 4 dB more an octave above the note, 1 dB more in the middle.  A fuller bass, not a different one.  Widths
    move in steps of a scan line; pitch at most 9 cents off.  Where the bass jumps an octave (every 4th frame) the old wave is finished first: 3 to 4 % fewer waves.
  - Part 1 with it on: the opening, the flight, the change of block pass; 648 frames of sky without a late colour.  [ending] says DIVERGED at tick 10967: a
    moment between two of the model's, its edges a pixel off, the picture itself is clean; the test's limit would have to be looked at.
  - It steps aside where a sample needs the same AY channel.  `SIDV` in `poc/music/music.inc`, `sid=` in `poc/sid2ay/convert.py`.

## Closed 2026-12-25 (were in progress)

- PART 2'S TUNE (ASiC, 2026-12-13) - DONE (closed 2026-12-25). Was BUILT, to be heard on the GX4000 (HW-84): Checknobankh on the AY alone (the version with
  sampled drums is dropped), put into the module's order and time (`poc/music/gen.py part2`, REMIX), since the scenes keep the
  Amiga's time.  What the module says comes as samples: "HUMANOID" at ticks 3370 and 7819, "REVOLUTION" at 6453 and 12591.  The AY
  file had a piece of the tune's loop at its end (from frame 11640): cut.  The module ends at 12844.  That sample 5 is "HUMANOID"
  is inferred, nobody has confirmed it by ear yet.
- SID2AY (ASiC, 2026-12-12) - DONE (closed 2026-12-25). Was IN PROGRESS (subtune 3 first): a SID > AY converter for subtunes 1 and 3 of
  `Desert_Dream.sid` (Fanta, 2007; not in this repository), the C64 conversion of the Amiga
  modules; samples from the modules where the AY falls short.  Known so far,
  with `poc/sid2ay/sidlog.py` (runs the C64 player, logs the SID a frame):
  - the player is plain 50 Hz code; subtune 1 = `dsrtdrmt1.mod`, 3 =
    `dsrtdrm3.mod` (two parts, the second from frame 9227), 2 = Checknobankh;
  - subtune 3 keeps the module's time throughout (a constant +9 frames gives
    1962 of 2053 note moments); subtune 1 + 260 frames up to 2:42, + 660 to 684
    after it, + 445 at the end;
  - subtune 1 plays the module's samples 17-20 on $D418 from 2:51 (every third
    byte, a write each third line): taken from the module;
  - no AY counterpart: pulse widths, the filter (always on voice 1, the
    bass), sync + ring (voice 2 of subtune 3, a third of the time), noise on
    two or three voices at once (10-12 % of the frames; the AY has one).
  Plan: 1. AY alone, both tunes (SID envelopes -> AY volumes), to the stream
  `poc/music` plays; 2. drums from the modules at 15K, not amplified, timed by the module;
  3. only if wanted, a sampled bass on the module's own notes (not on pitches
  derived from the AY: that was out of tune, HW-6).  Judged by ear in one cart.
  2026-12-12: subtune 3, first attempt, not usable (HW-9: channel B out of tune).
  Second attempt: AY+BUZZ+PAD chosen (HW-13); the pad's noise cleaned, its
  loudness +8 dB (HW-16); the buzz BUZZ1 (HW-18).  Subtune 1
  converted too: `build/tunes.xpr` has both, plain bass (HW-19); its trill and loop point changed,
  HW-24 to HW-26 pending.

## Done
