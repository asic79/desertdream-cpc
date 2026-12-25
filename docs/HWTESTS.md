# Hardware tests

Checks only real hardware can settle, numbered HW-1, HW-2 ... and taken in
bundles: one trip, the carts listed with their checksums, the run order,
each entry saying what to do, what to look at, and what each outcome means.
Flag only hardware-sensitive changes (timing, the PSG / PPI, the ASIC,
banking, interrupts, power-on RAM, an emulator disagreement, the eye / ear).

How to ask: one plain action and one plain question per check; say what every number and name means; never let ASiC count or keep track of
settings.  (ASiC's words about HW-88, HW-89 and HW-92: confusing and annoying.)

## Last bundle: done (ASiC, 2026-12-25)

Every test in this file is done: the single cart plays the whole demo end to end on the GX4000 (2026-12-24).

The RC, in `cache/work/rc2/` (`README.txt` the run sheet): the single 1.5 MB cart when built.  (Its two test carts were
run on 2026-12-21: HW-154, HW-155 below.)

Earlier: in `cache/work/hw153/` (its `README.txt` is the run sheet; `welcome.sym` its symbols).

`welcome.xpr` (md5 cf2224604d5705676f9bc9491bb4d778): HW-152's cart built with `SMEAS` (stars.asm): the border is the frame's timeline - black
waiting, blue a picture made ready, green drawing, yellow the tune (d2frame), red the rest of the frame's interrupt,
orange slate.  No `SLAG`.  Still `SDIAG`.
- HW-153 (done, 2026-12-25) a video with sound from the bars' end to a minute after the stars stop: the colours' shares are read from it,
  against AceDL's (`cache/work/ace/meas.mkv`: 10-28 % black while drawing, the tune 17 % then 5.5 %) and konCePCja's.

## Results

- HW-154 (2026-12-21) `dmarom_test.cpr`: GREEN.  The sound DMA reads its list from RAM, not from a cart page the CPU has
  mapped over it: AceDL right, konCePCja wrong (FINDINGS K9, local patch 0039).  The creature scene's music is safe.
- HW-155 (2026-12-21) `sprwrite_test.cpr`: black specks in the white, drifting upwards.  A CPU write to sprite RAM costs the
  display a pixel: AceDL right, konCePCja wrong (FINDINGS A8 -> K10, local patch 0040, upstream issue #253).  The
  rainbow cube's specks are real: its writer must keep off a sprite while the beam shows it.
  Fixed 2026-12-21: the cube's changes as a list, played below the grid (poc/rainbow/README.md, "The writer"); konCePCja
  with 0040 and AceDL: every frame of the cube as the model.
- HW-152 (2026-12-16) `cache/work/hw152/`: RED.  The starfield
  appears (the crash is gone) but is broken: late from its first picture (the edge red throughout), the screen offset,
  the OSSC losing sync on the way in (dark and silent 24.6-28.1 s of the video, then the OSSC's own label), the music's
  speed inconsistent (ASiC).  AceDL shows the same lateness; konCePCja does not (`tools/emupatches/FINDINGS.md` K3, A2).
- HW-150, HW-151 (2026-12-16) `cache/work/hw150/` (ASiC's report): both crashed after the bars, the OSSC losing sync.
  HW-150 (the switch from page 0): white, the last step "all made ready" (so at the first IM 2 interrupt, or just before).
  HW-151 (the switch from RAM): garbage and noise for some seconds, then orange (pictures had been drawn).  So the block
  switch works either way; the crash comes with the starfield's IM 2.  Cause: the "Plus vectored interrupt bug" (a raster
  interrupt acknowledged as vector 4, channel 0's, now and then; konCePCja's asic_ack names it and models the intended 6):
  vector 4 was never set.  The starfield takes about 8 raster interrupts a frame, the bars about 1.
  Also seen: where the scroller changes to the bars, one frame of a black and white bar across the middle out to both
  borders, and the music pauses with it; the bars' late colour at the left (HW-143) still there.
- HW-141, HW-146 to HW-149 (2026-12-16) `cache/work/hw148/` (ASiC's report, a photo and a video):
  - HW-146 GREEN: the red stripe is straight, from about line 3 to line 198 of the ruler's 200 (the test's 196 lines, from the
    interrupt at line 1).  So the sound DMA takes no measurable time from the CPU, not even a microsecond a line: konCePCja
    (1 us a line upstream, about 9 us a LOAD with patch 0036) draws the same cart as scattered dashes.  0036's CPU hold is wrong; its
    INT timing (HW-142) stands.
  - HW-148, HW-149, HW-147 NOT RUN: after the bars the cart started again from its page 0, in block 1 (the WELCOME scroller with
    garbage letters, its star); konCePCja runs on into the starfield.  The bars' late colour at the left (HW-143) is still there.
  - HW-141 GREEN: the triangle's top point whole, the OSSC keeps its picture.  After the triangle, one frame shows two halves of
    the ball left and right of the centre; it goes without leaving anything and the scene runs on to the spikes.
- HW-142 to HW-145 (2026-12-15) `dmaint_test.cpr` md5 ab48d70ee3f4811b5e98c6c54d285988, `welcome.xpr` md5 1bb1c1533c2078d4649d5b407cba4f99
  (ASiC's report, photo and video):
  - HW-142: the red stripe's edge, against the ruler: about 18.7 us into the picture on lines 152 to 199 (channel 2 alone), about
    27.9 us on lines 21 to 151 (channel 0's LOAD on the line too).  konCePCja: 16.5 and 17.5.  So a DMA INT comes about 2 us later
    than konCePCja has it, and a LOAD run by another channel first adds about 9.2 us (konCePCja 1).  konCePCja issue #241; the
    model patched locally (`fix/dma-burst-timing`), its pull request after HW-146.
  - HW-143 RED: the bars' wide lines show their colour change 8 to 18 us into the line, at the left (the video): HW-142's lateness.
  - HW-144, HW-145 GREEN: the OSSC keeps its sync; the music plays through the bars without a glitch.
  - After the bars the GX4000 crashed: black, no sync, only a reset helps.  Found in konCePCja too (tick 2359): the drums' DMA
    switch wrote the DCSR without the bars' channel 2, which stopped, and the border waited for its INT for ever.  Fixed in
    `music.inc` (HW-147).
- HW-1 (2026-12-12) `build/xpr_switch_test.xpr` on a PicoGX in a GX4000:
  GREEN (ASiC's report).  The three 512 KB blocks switch, with the switching
  read done from RAM and from ROM, so a kernel mirrored in pages 0, 32 and 64
  can switch blocks in place.
- HW-2 (2026-12-12) the first `build/desert.cpr` on a GX4000: the background
  bands are clean (RDELAY 7 holds on hardware); detail and speed accepted
  (ASiC's report).
- HW-3 (2026-12-12) the white captions of `build/desert.cpr`: closed by the
  ASiC, nothing to report.
- HW-4 (2026-12-12) `build/vector.cpr` at RDELAY 9: JITTER on the right side of
  the bands; no stray pixels in the fills; live 3D and stored polygons look
  about equally fast, so live 3D it is.  By cycle count the first colour byte
  went out 46 us into the handler, against 47 and 54 in the clean HW-2 cart.
- HW-5 (2026-12-12) the colour bands: no jitter at INK55, now the default.
- HW-6 (2026-12-12) the music: this tune plays on the AY alone, the best of the
  three.  Second: the sampled drums at 15K; even at LV3 somewhat quiet (LV4
  was tried and removed, HW-10).  The sampled bass was entirely out of tune: dropped.  15K or 8K
  made hardly any difference in speed: samples always at 15K.
- HW-7 (2026-12-12) about 6-7 fps on a GX4000.
- HW-8 (2026-12-12) tune and scene come round without a problem.
- HW-9 (2026-12-12) subtune 3, first attempt: NOT USABLE, channel B holds an out of
  tune tone throughout.  Two causes: the SID's sync / ring sweeps played as a held
  tone, and the tail of the SID's kick (E3, G#2, C2 in every key) as a loud square.
  Of the versions AY+BUZZ is the best.
- HW-10 (2026-12-12) samples: the hardware's full range (LV3), no software
  amplification; LV4 removed.
- HW-11 (2026-12-12) by section: covered by HW-9.
- HW-12 (2026-12-12) channel B: nothing said of wrong notes any more.
- HW-13 (2026-12-12) AY+BUZZ+PAD it is; but the pad has so much static noise that it
  is hard to hear.  Measured: the noise only 2 dB under the pad.  Three causes, all in
  the conversion: centred where the AY's steps are coarsest, error feedback, the
  nearest source byte as resampling.  Now 10.6 dB at the same loudness, the hiss over
  3.5 kHz 12-15 dB lower.
- HW-14 (2026-12-12) the pad: cleaner, but rather quiet.  A few dB of amplification
  wanted for it, as an exception to HW-10.
- HW-15 (2026-12-12) the buzz by the envelope alone (and kept on over the SID's
  sawtooth): glitches along the song.  Reverted to envelope + square.
- HW-16 (2026-12-12) the pad: +8 dB is the sweet spot.  The ballpark wherever a quiet
  sample needs soft amplification.
- HW-17 (2026-12-12) envelope + square: the buzz comes and goes, destructive
  interference (measured: 0.03 to 0.34 rms from note to note, the AY cannot start the
  two together); worse than the glitches of the envelope alone (HW-15).  All else
  plays correctly.  The glitches' likely cause: one- and two-frame buzzes, notes that
  change from buzz to square, 1195 of them.
- HW-18 (2026-12-12) T3: BUZZ1 (each frame the SID plays a low pulse on voice 1).  The
  others are gone.  In S6 and S8 it covers the melody: off there (HW-26).
- HW-19 (2026-12-12) T1: the PLAIN bass, no buzz.
- HW-20 (2026-12-12) T1, the samples: loudness and noise pass.
- HW-21 (2026-12-12) T1: the two notes before the missiles harsh, a slower alternation
  wanted (HW-24); at the loop the intro's crash twice: the log ran 88 frames into the
  SID's own second pass.  Both changed.
- HW-22 (2026-12-12) the change of tune: pass.
- HW-23 (2026-12-12) `raster_phase.asm` (photographed on the GX4000):
  the edges at whole characters, band 1 at 3 (the second line after the programmed
  one).  The raster interrupt comes ~47 us after the programmed line's start: as its
  HSYNC begins (R2 = 46).  konCePCja had it at the line's start; with it moved, bands 1,
  2 and 4-10 are the photo's interrupt by interrupt, half a character left of it; band 3
  (EX (SP),HL) up to 3 characters off.  So HW-4's jitter was the ink written in the last
  seven characters of the line (US 46 = character 33 on), and INK55 falls in the border.
- HW-24 (2026-12-13) T1's two-note trill: TRILL6 the best of 6, 5 and 8, but all of them
  "an ambulance".  Next: HW-28.
- HW-25, HW-26, HW-27 (2026-12-13): pass.  One crash at the loop; subtune 3 without the buzz
  in S6 and S8; subtune 1 on the module's timeline: the letters' run, the speech, the drums.
- HW-28 (2026-12-13) T1's two notes before the missiles: neither the notes held on the AY nor
  the module's samples ("not good at all"): TRILL6 stays, the only version.
- HW-29 (2026-12-13) the eyes flicker as they blink: the sprites were off while the next picture
  was loaded, over the top of the next frame.  Changed, HW-32.
- HW-30, HW-31 (2026-12-13) the letters, the credits, the sky: good, the letters' about 10
  pictures a second accepted.  No cap: the aim stays 50 Hz wherever the hardware allows.
- HW-33 (2026-12-13) the stereo: ASiC's own wiring is crossed, the GX4000 is as expected: A left,
  B both, C right.
- HW-34 (2026-12-13) the ship, faster: "excellent".
- (2026-12-13) konCePCja with patch 0025 sounds like the GX4000 (ASiC's ear).
- HW-35 (2026-12-13) the sky's edges in `build/intro.cpr`: the jitter is gone (ASiC's report).
- HW-36 (2026-12-13) the Earth: rises evenly, the captions' small line (sprites) fades together
  with the names (ASiC's report).  The stars grew wider as mode 0 came: see HW-37.
- HW-32, HW-37 to HW-40 (2026-12-13) `build/intro.cpr`, md5 6af9563693cbe0cf8e92b8ca8af29515, on the
  PicoGX in the GX4000: all passed (ASiC's report).
  - HW-40: a cart of 32 pages, 512 KB, loads.
  - HW-32: the eyes, in their place.
  - HW-37: the changes of mode, the stars, the ship's seven flat greys: acceptable.
  - HW-38: the flight past the Earth leaves nothing behind.
  - HW-39: the zoom, the white, the fade to all black; the pad's sections work after it.
- HW-41 to HW-43 (2026-12-13) `build/part1.xpr`, md5 04a54698e8f60aa0961289f85f588475 (ASiC's report):
  - HW-41: passed, the change of block.
  - HW-42: the speed is acceptable.  The dots on the pyramids while a text is there are seen: HW-45.
  - HW-43: failed, the ship far off jitters a lot and is very slow: HW-44.
  - Seen besides: stray pixels at the Earth's edge, stray lines left of LAXITY's Y: HW-46.
- HW-44 to HW-46 (2026-12-13) `build/part1.xpr`, md5 8814c75447df66b437cad59ec79597cc (ASiC's report):
  - HW-44: the ship far off glides much better.
  - HW-45: the quiet dots look a bit better; but a pattern that comes and goes with the text does
    not look good: all the time, then (HW-47).  Should that not do, mode 0 is an idea.
  - HW-46: one pixel left on the Earth, at the left close to the top: HW-48.
- HW-47 to HW-51 (2026-12-13) `build/part1.xpr`, md5 a33235cc6aa3398cb84413376f485264 (ASiC's report):
  - HW-47 PASSED: nothing changes on the pyramids as a text comes or goes.
  - HW-48 PASSED: no pixel stands out from the Earth's edge.
  - HW-49 PASSED: the melon sits firmly on the ship, the ship's grey dots do not disturb.
  - HW-50: the melon glides, no flicker, no tearing, no colour jumps, the tune does not stumble.
    But the melon's launch and the impact on the pyramid are not in time with the music.
  - HW-51 PASSED: cuts and fade are clean.
- HW-52, HW-53 (2026-12-13) `build/part1.xpr`, md5 3ee6372fdec7a19d2a4b47adc5b0baec (ASiC's report):
  - HW-52: the launch is in time with the music; the impact is not (the blast came 47 ticks after the white
    began, as in the original): HW-55.
  - HW-53 PASSED: no word is cut off.
  - Seen besides: the ship has not landed when the scene changes; it should come down faster and level off: HW-54.
- HW-54 to HW-56 (2026-12-13) `build/part1.xpr`, md5 eb8bc96108c2e8469be84122ee953bd6: PASSED (ASiC's report):
  the ship's landing, without a flicker; the impact on the tune's blast; the flight a tenth slower, its cuts.
- HW-57 to HW-68 (2026-12-13) `build/part1.xpr`, md5 818161d7be7b96a622fa548bfdc36ecc: PASSED (ASiC's report), all of
  part 1: the blast over the whole screen and its fades, the change to the third block, the flashes on the music, the
  door, the ship near (5 to 6 pictures a second at its largest: fine, the dotted greys too), the missiles, the chase, the
  last fade, the tune coming round, the pad.
  HW-57's note: ASiC's OSSC loses the sync for about a second when the screen gets its other shape for the
  blast, and again on the way back; it does so at every change of resolution, whatever the source.  Other scalers and
  CRTs: not tried.
- HW-69 to HW-81 (2026-12-13) `build/part1.xpr` md5 0ee9ac99f529929fa0b167fa6e1ea438, four scenes of part 2 (ASiC's report):
  - HW-69 to HW-72 the picture: stable, sprites in place, fades clean, the tune in time: passed.
  - HW-75, HW-76 the poem: even, no seam: passed.
  - HW-77 the board's speed: good enough.  But the box is close to the upper end of the screen and clipped a bit: centre it.
  - HW-78 the board's edges and flash: passed.
  - HW-79 the zooming text: FAILED, garbage, above all when large.
  - HW-80 its speed: good enough.
  - HW-81 the OSSC keeps its sync.
  - HW-73 the tune: the AY alone; the version with drums is dropped.
  - HW-74 "REVOLUTION": loud and clear, but at the wrong times; to be timed by ear against the module.  The module also has a
    "HUMANOID" voice: wanted too.
- HW-82 to HW-97 (2026-12-14) `tunnel-rings5.xpr` md5 e532ef2fe7772c8bb9f4b0f7fa27e7ca, `tunnel-rings4.xpr`, `tunnel-rings3.xpr`, `hw88.xpr`, `hw92.cpr` (ASiC's report):
  - HW-82 the zooming text: the garbage is gone (the split's time was the reason); jittery at times: faster, or an even, limited rate.
  - HW-83 the board: centred, whole, clean: passed.
  - HW-84 "HUMANOID": the right word, hardly to be heard: louder.
  - HW-85 to HW-87 the cube: bar, dots, text, syncs and speed passed.  Its text shall give the real number of dots, so in every scene.
  - HW-88 the emulator's limits are taken as they are.  HW-89: 1024 dots at 25 pictures a second look better than 448 at 50.
  - HW-90, HW-91 the dot objects: smooth, clean, 448 dots are enough.
  - HW-93, HW-94 the curves: passed.
  - HW-95 the flash passed, "REVOLUTION" in time; but the music swamps it and it is not in tune with the melody: tune it to the AY, louder, or the
    music off meanwhile.
  - HW-96 the tunnel: passed, the syncs hold.  HW-97: 4 rings are the best.
  - HW-92 five photos: 8 red bands at R1 = 44, 4 at R1 = 40, also with R2 = 48, and 4 in test 2: the ASIC decides at
    the end of the display (R1), as AceDL has it; konCePCja's 28 (the line's end) is wrong.  Geometry 4 and test 3 were not among the photos.
- HW-111 to HW-116 (2026-12-14) `demo.xpr` md5 835fae94ea0adb39113dfe4554e8d8f0, `melody.cpr` (ASiC's report): the discs are fine, the text zooms evenly, no garbage before
  the cube, the voices sound much better in the centre, the launch's low notes much nicer.  HW-116: SID is much better than PLAIN: it replaces it.
  Wanted: the music not muted under the voices (HW-117); subtune 3 with the SID melody and the buzzing bass (HW-118).
- HW-98 to HW-110 (2026-12-14) `demo.xpr` md5 1fc38238f3acbb17174b415d9f8b22f1, `bass.cpr`, `stripes.cpr`, `edges.cpr`, `bars.cpr`, `table.cpr` (ASiC's report;
  photos and videos):
  - HW-98 no black rectangle any more; HW-101, HW-102, HW-106, HW-107: passed.
  - HW-99 even but for the smallest part, a bit jerky there: the size read wrong from the recording (85 flat, a jump at each end).  Garbage for a few frames before the cube:
    its code was copied over the interrupts' lists.  Both changed: HW-112, HW-113.
  - HW-100 loud, clear, in tune, the speed stays.  Wanted: in the centre channel: HW-114.
  - HW-105 even; but the upper third shows the window's top a second time: the split at line 55 is also line 311, the frame's last (docs/CPC-PLUS-NOTES.md).  HW-111.
  - HW-103 the SID bass sounds nice but is hardly noticed.  Wanted: the effect on the melody (HW-116), and longer staccato notes at the melon's launch (HW-115).
  - HW-104 nine stripes: LOOP goes back to the instruction after REPEAT (patch 0028 right), and REPEAT 9 means nine passes, not konCePCja's ten (patch 0032).  The
    strobing was the cart's own: its loop took longer than a frame, so it drew in every second one.
  - HW-108 green at the left, yellow at the top, white at the bottom, no magenta: patch 0029 is right, Y up to 279 is not negative.
  - HW-109 all 25 bars as long as in konCePCja with patch 0031.  The ends lie 3.1 characters after the wide mark, AceDL 3.0, konCePCja 2.5: a palette
    write through the ASIC's page shows about half a character too early there (no patch yet).
  - HW-110 red and yellow: patch 0030 is right.  What the registers read back: patch 0033.
- HW-117 to HW-122 (2026-12-14) `demo.xpr` md5 4faa075261ac4b58950eeaf976f2b576, `voices.cpr`, `tune3.cpr` (ASiC's report):
  - HW-117 MED is the best of the three: part 2's tune has it now.  HW-118: SID sounds better: subtune 3 keeps it.
  - HW-119 the SID melody's volume climbs in small jumps where it fades in, heard only in quiet parts as the intro: the AY's steps are 3 dB.  Left as it is
    (finer steps would need the voice to swing between two levels: converter, data, player).
  - HW-120 once, on the first run, the OSSC lost its sync just before the medal; not on the second.  The medal's first interrupt can be the discs' own, late, in
    any line: then both steps of the change of shape fell in one frame and a sync came too early.  Now the change waits a frame.
  - HW-121 jagged edges while the cog is edge on (thinner than a pixel of mode 0: it fell apart into steps, at 9488 it was gone): now at least three pixels.
    It seemed not to turn while it grinds past: in the burst its pictures are so far apart that the teeth came where the others were; now a third of a tooth each,
    three pictures in 18 ticks.
  - HW-122 the ball and its lines in time; but it was gone about a second before it slides off the screen: the window ended 32 lines above the screen's
    end.  From tick 12048 on it has 256 lines, its rows 64 bytes.
  - Crash, every time the demo plays from the pyramids into the ship's landing (not when skipped to it): the interrupt's flip of a pyramid's
    picture switched the upper ROM off in the middle of the far ship's reading from it.  The flip now takes only the mode (`poc/intro/kernel.inc`).
  - The pyramid's tip over the skyline during the text: the original cuts it in the same way: as it is.
  - Wanted: REVOLUTION in the middle (it was 14 pixels left); the Kefrens box faster (no room for it: see the board's README).
- HW-123 to HW-131 (2026-12-15) `demo.xpr` md5 28a39ace71b50e5367f097f3527748a0, `welcome.xpr`, `rlal_test.cpr` md5 20833d34e1c3569056eb31bb65aeb45d (ASiC's report):
  - HW-123, HW-125: the demo runs to its end without a crash, and the OSSC keeps its sync throughout, the medal included, but for the overscan
    pyramid (the blast, 9401 to 9809): it loses it as the screen goes into that shape and again as it leaves it.  The shape moves the
    horizontal sync by 4 us (R2 46 to 50) and the vertical one by 5 rows.
  - HW-129: the star's light is garbled below it: the kernel of disk 2 never cleared the sprites' pixels, random at power-on (zero in the
    emulators); the star's sprites fill only their top 8 lines.  `d2start` clears all 16 now.
  - HW-130: the line-by-line rows work on the GX4000: every line its own row and colour.  Two faults of the test itself: the colours jumped every
    3.5 s (the stripes did not repeat with the zigzag, so at its wrap they jumped), and after a few rounds the plain frames showed black dashes
    (they kept the screen address the last line left, at times the test's tables).  Both fixed: md5 cdc9b2f18cac70ecc5b78fe690100fd4.
  - HW-131: the TV keeps its picture.  The OSSC lost its sync again and again on the first run only, not in the next few: not yet understood.
  - HW-124 REVOLUTION is in the middle; HW-126 the cog much better; HW-127 the ball sinks off the screen as it should; HW-128 the music's level spot on
    (ASiC's report, a little later).  Seen too: a triangle's outline flashing about the ball before its lines: the original's, ours lacks it (BOARD).
  - The overscan pyramid (the blast): ASiC's choice, 2026-12-15: in the normal screen, 320 x 200, less risky.
  - Wanted: TARGHAN, the AY tune's composer, under the music's credits (done: under FANTA); 2 to 3 s of black before the cat's eyes, for a
    scaler to lock on (done: 2.5 s, at power-on only).
- HW-132 to HW-140 (2026-12-15) `demo.xpr` md5 22e9bb20fa5e1150238b48445cb3f18e, `welcome.xpr` md5 fede920f86b9b8d0a4f6983957c603e4,
  `sprtop_test.cpr` md5 0bafaee036e18a8095d5cf9d91ed6047, `rlal_test.cpr` md5 cdc9b2f18cac70ecc5b78fe690100fd4 (ASiC's report):
  - HW-132 GREEN: the black at power-on, the cat's eyes seen from their first moment.  HW-133 GREEN: TARGHAN looks right.
  - HW-138 GREEN: the OSSC keeps its picture about the pyramid in the normal screen.
  - HW-134 GREEN: the star clean (sprite RAM cleared at the start of disk 2).
  - HW-135 to HW-137 GREEN: `rlal_test.cpr` "seems ok now": the line-by-line rows, the plain frames and the changes between them.
  - HW-140: the triangle's flashes clean and in time with the music; but its top corner cut off at the window's top.  ASiC: place the
    corner above, keeping the screen's size.
  - HW-139: neither the red bar nor the green: the ASIC shows no sprite outside the picture (konCePCja agrees).  So the corner is shown by
    making the window 24 lines taller at the top while the triangle is in, those lines black (the frame's step that keeps the syncs' times,
    as the medal's and the ball's end): its sprites there.

