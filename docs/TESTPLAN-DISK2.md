# Test plan: disk 2's bars and starfield (2026-12-16)

**Closed (ASiC, 2026-12-25): every item below is done; the single cart plays the whole demo end to end on the GX4000
(2026-12-24).**

The rule (ASiC, 2026-12-16): no hardware run unless the evidence shows it is required and a hard blocker.  Everything
below is decided from the hardware results already recorded, the code, konCePCja and AceDL.  A further emulator only
with a written justification first.

## 1. Facts (hardware, recorded)

| id | fact | source |
|----|------|--------|
| F1 | IM 2 starfield, raster vector at +6 only: crashed within seconds (white: before or at the first IM 2 interrupt; orange: after pictures were drawn) | HW-150, HW-151 |
| F2 | The bars before HW-152 had BTAB+4 unset too, took ~254 channel 2 interrupts and 1 raster interrupt a frame for 23 s, and never crashed | HW-148..151 (the bars ran each time) |
| F3 | With +4 set as +6 (HW-152 fix) no crash; but from ~5 s into the stars the frame handler (sframe: the tune, then the rest) runs 3 to 5 times a frame, the music races (beat 480 ms -> ~190 ms, uneven), the stars never finish | HW-152, HW-153 (border timeline, audio) |
| F4 | The sound DMA takes no measurable CPU time | HW-146 |
| F5 | Channel 2's INT comes 2 to 11 us later than konCePCja (before 0036) had it, moving with the tune's DMA | HW-142 |
| F6 | The bars: late colour at the left end of the wide lines | HW-143 |
| F7 | The OSSC loses sync between the bars and the stars (3.5 s dark and silent), the stars' screen is offset; a garbage frame and a music pause between the scroller and the bars | HW-152, HW-153 |

## 2. Emulator facts

| id | fact |
|----|------|
| E1 | konCePCja and AceDL: the frame handler runs exactly once a frame in the stars; neither shows F3 |
| E2 | AceDL agrees with F4 (dmastall stripe straight); konCePCja needs `asic.dma_cpu_free=1` |
| E3 | AceDL: the bars' line interrupt sometimes comes after the NOP slide that waits for it, so the frame ends early and the tune runs 4-5 times a frame in the bars; konCePCja: never (FINDINGS A2) |
| E4 | AceDL: the stars fall behind from early on with 10-28 % of each frame idle: the main loop waits for the screen to change (once a frame) |

## 3. The question that blocked (closed 2026-12-25): what makes the frame handler run more than once a frame on the GX4000 (F3)?

Every way into sframe: IM 2 slots +6 and +4 hold `fstub` between the band and the next frame; slot +0 is slate
(channel 2's INT), +2 is never set.  Channel 0/1's lists (drums, SID voice) carry no INT (test_music checks every list).
The lists are not in the stars' screens (lists 0x8B00-0x9FFF; screens 0x4000-0x7FFF, 0xC000-0xFFFF).

Candidate models of the ASIC's acknowledge, each to be put in konCePCja as a test option and run against F1, F2, F3:

| model | what the ASIC does | F1 | F2 | F3 |
|-------|--------------------|----|----|----|
| M1 | a raster acknowledge drives 4 now and then (konCePCja's comment) | yes | only if rare | no: +4 = +6 now |
| M2 | a channel 2 acknowledge drives a wrong vector now and then | yes | no: the bars would crash | yes |
| M3 | with two requests pending at the acknowledge (raster and channel 2), the vector names one and the other is served | yes | yes: in the bars the two are never pending together | yes: the served one's handler is skipped, the other runs twice |

A model is accepted only if the old carts in konCePCja with it reproduce F1 (crash, the colour's step), F2 (the bars
survive 23 s) and F3 (3-5 frame handlers a frame, the stars never finishing) - all three.  If none does, the
question stays open and a hardware test is considered (then with its justification).

### Result (2026-12-16, `cache/work/stars/models.sh`, `cache/work/models/result.txt`; konCePCja with `asic.dma_cpu_free=1`)

Carts from one source: `old` (`-DNOVEC4`: +4 unset, as HW-150) and `new` (`-DSMEAS`: byte for byte HW-153's).

| model | old: stars crash (F1) | old: bars survive (F2) | new: frame handler 3-5 x a frame (F3) |
|-------|------------------------|------------------------|----------------------------------------|
| 0 none | no | yes | no |
| 1 raster -> 4 always | (crashed in the bars) | NO: restart at tick 1218 | no |
| 2 ch2 -> 4, 1 in 200 | (crashed in the bars) | NO: restart at tick 1218 | no (the bars' tick +10 %) |
| 3, 4 two pending -> 4 | no | yes | no: konCePCja never has a raster and a DMA request pending together (0 events) |

No model reproduces F1-F3, so the question stays open.  M1 can only be rare (< 1 in ~1150 raster acknowledges, F2); M2 as
modelled is ruled out by F2.  A hardware test is not needed, because the fix below holds under every model.

## 4. The fix does not depend on the answer

Revised: the starfield has ONE interrupt source.  Slate (the next frame's screen) moves from channel 2's INT (~line 290)
to a raster interrupt at line 255 (PRI's last line); channel 2 is not used.  The chain: sframe (170) -> slate (255) ->
the band's handlers in the next frame (or SFLINE) -> ... .  Every IM 2 slot (+0, +2, +4, +6) holds the handler in force:
with one source the vector cannot name a wrong one, and two requests can never be pending together (M3/M4 impossible).
The sound DMA (channels 0, 1) raises no interrupt (test_music checks every list).  sframe also runs only once a frame
(a flag armed when PRI is set to SFLINE).  Cost: slate decides 35 lines earlier.
Acceptance: test_stars VERIFIED, and the tick exactly +1 a frame and the stars finishing in konCePCja under models 0-4
(rates 1 and 200), and in AceDL.

(The dispatcher by DCSR status, the first idea, is dropped: it would rely on what the DCSR's bit 7 reports, which no
hardware result shows.)

The bars: every slot filled (+2 too), and a guard: the frame's end runs only after the last line (a line count), never
because the slide ran out (E3, F6).

## 5. The rest, each with its check

| item | check (emulators) |
|------|-------------------|
| The stars' pacing (E4): the main loop never waits a frame for a screen | AceDL SMEAS timeline: idle only once all pictures are on time; konCePCja the same; test_stars VERIFIED in both |
| The frame shape the same in the scroller, the bars and the stars (F7, the OSSC) | each scene's CRTC R0-R9 + VSYNC position read from both emulators per frame across the changes: identical totals, VSYNC at the same line |
| The scroller-to-bars change: no garbage frame, the tune never stops (F7) | frame-by-frame screenshots and the tune's tick across the change in both emulators |
| The tune's speed | tick advances exactly 1 a frame in every scene, in both emulators, with every model M1-M3 |
| Regression | check.sh ALL GREEN; test_welcome, test_bars, test_stars VERIFIED |

- **F7, the scroller to the bars (2026-12-17): not seen with the current cart.**  konCePCja (Faithful), ticks 1197 to 1236
  frame by frame: the tick +1 every frame (no pause in the tune), purple, then the bars' first lines from the top.  AceDL
  (a 50 fps recording, every frame from the scroller's last letters to the bars): the same, no bar across the middle.  The
  tune's pause was the bars' setup starting a frame late (fixed, section 7); the black and white bar came with the older
  cart.  To be looked at in the next normal run of the demo, no test of its own.
- **The stars in AceDL (2026-12-17): on time.**  Ticks 2374 to 3742: never more than one picture behind (FINDINGS K3).

## 6. Hardware

None planned.  The demo cart goes to the GX4000 only as the next normal run of the demo, after section 4 and 5 pass.

## 7. Results so far (2026-12-16)

- **One interrupt source (section 4): PASS.**  `cache/work/models/fix.xpr` under models 0-4 (rates 200 and 1): the tick
  exactly 1 a frame, the stars to their last picture (686), every time - but model 2 at rate 1 (every channel 2
  acknowledge wrong), where the bars break; F2 shows the GX4000 does not do that.  AceDL: the same, the stars finish.
- **The OSSC (F7), bars to stars: cause found and fixed.**  `KONCPC_VSYNC_LOG`: every frame 312 lines but one of 56 at
  the change: bborder played the tune (up to 3.5 ms) and sexit copied 311 volumes (3.1 ms) before waiting for the
  VSYNC that switches the CRTC back, so that frame's VSYNC had passed and the bars' 56-line border frame ran once more.
  Now the CRTC is switched first, the tune and the copy after: every frame 312 lines (`cache/work/models/vsync2.log`).
  The scroller to the bars: every frame 312 lines already (F7's garbage frame there is something else: open).
- **The stars' time (E4): the cause measured.**  AceDL, breakpoints at sdraw and smain (`cache/work/ace/t4.py`): a
  picture takes 29-33 ms, but 38-39.8 ms of the 39.9 ms window where text 1's band and the tune's sampled drums
  overlap (ticks ~2690-2740).  The frame interrupt: 1.19 ms a frame without the drums, 3.65 ms with them (the drum
  list fill: 311 x 7 us); the band's handlers 0.66 ms, its safe drawing ~0.35 ms a frame.  So no margin there: 5
  pictures late in AceDL, 8 in konCePCja.  Ways to gain the time (to be decided with ASiC): the drum fill by
  POP (~0.9 ms a picture), the mirrors' addresses in the tables (~3.9 ms a picture, +2 pages of cart: block 1 has 1
  free), fewer stars, the drums at half rate.
- **Checks on this build:** test_stars VERIFIED, test_welcome VERIFIED (1057 pictures).  test_bars DIVERGED as before
  these changes (from tick 1247 with patch 0036's CPU hold, the known HW-143 case); with `asic.dma_cpu_free=1` (the
  GX4000's DMA, HW-146) it fails differently: from the bars' frame ~127, 125+ lines wrong a frame - the bars' timing
  was calibrated against the CPU hold.  The bars' rework (section 4's last paragraph) is next and is checked with
  `asic.dma_cpu_free=1` in konCePCja and in AceDL.
- **The stars' time: fixed (ASiC's go-ahead, 2026-12-16).**  Each mirror's address is now in the tables (gen.py: a star
  and its mirror, a word each): 3 us less a star drawn and 3 erased, ~3.9 ms a picture.  Room: B's tables in pages 1 to
  3 (the lower ROM: 0 to 7 only), A's in 4, 5 and 30, the counts in 6, the texts in 31 (block 1 had 30 and 31 free; the
  tune is not trimmed).  konCePCja (`asic.dma_cpu_free=1`), ticks 2300 to 3500, twice: never late, the tick +1 every
  frame (`cache/work/stars/probe52.py`).  The drum fill by POP gains only ~0.5 ms: not done.
- **One line shown a character late (frames 2742, 2892, 3042, 3192, 3492): konCePCja's, FINDINGS K4.**  The screen memory
  is right; with `KONCPC_TIER=faithful` the frames are right.  So the stars' checks run with `KONCPC_TIER=faithful`.
- **The next frame's split is now written by slate (line 255, in the border)**, not by sframe while the stars show.
- **The bars: a late line interrupt no longer ends the frame.**  Each line's handler counts the lines (IYL, 254 runs);
  only the last takes the timed slide to the frame's end, the others wait in a NOP slide a line long (no jitter), and
  without an interrupt the frame ends all the same (AceDL's short REPEAT, A1).  In AceDL the old cart restarted or
  crashed in the bars (frame 1243 or 2000, by code placement): the slide ran out (A2).
- **The bars: counted lines, one raster sync a frame (section 4's last paragraph, done).**  Channel 2 is gone.  The raster
  interrupt at line 310 (line 255 before the first frame) is the only interrupt; every IM 2 slot holds its handler.  Each line
  is a 64 us step from BTC = 44 us into it (CRTC character 52): the next line's colour lands at characters 56 to 58, between
  the line's last pixel (~46) and the next's first (~66), with no interrupt in its timing: HW-143's late colours (the INT 2 to
  11 us late, HW-142) cannot happen.  Measured: konCePCja (after the K1 correction) and AceDL both 64 us a step.  The setup
  starts at 1211 (it takes 4.7 frames and was a frame late: the first frame's tune was lost, the tick stood still once).
  konCePCja (`KONCPC_TIER=faithful`, `asic.dma_cpu_free=1`): test_bars VERIFIED, all 960 frames, none lost.
- **The emulator corrected (2026-12-16, evening).**  Patch 0036 (the DMA's steps holding the CPU) is withdrawn: HW-146 showed
  the GX4000's DMA takes no CPU time, and with 0036 disk 1's part 1 failed `[part1]` and `[zoom]`.  The free-DMA option
  (0037) let the DMA's AY write fall inside the CPU's pad read (every button down: part 1 restarted at tick 1425); its AY
  writes now wait for the CPU's I/O cycles on the PPI (unit test AsicDmaCpuFree.AyWriteWaitsForTheCpusPpiCycle, which fails
  without the change).  On the emulator now in `tools/emu/konCePCja` (the committed patches, 0035, 0037): `check.sh` ALL
  GREEN, 41 checks, disk 1 and disk 2 (`[welcome]`, `[bars]`, `[stars]` with the GX4000 settings); `[part1]` VERIFIED with
  the free-DMA option too; konCePCja's unit tests 2706 passed, none failed.  The disk 2 results above stand on it.
