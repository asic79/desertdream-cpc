# Notes for a konCePCja patch: when the ASIC looks at the split registers

DONE, 2026-12-14: the GX4000 shows 4 8 4 red bands (HW-92), as AceDL: the ASIC decides as the display ends (R1).  It is
`0027-crtc-plus-split-decided-at-the-end-of-the-display.patch`, upstream pull request #225.  With it the cart gives 4 8 4 4 / 4 8 4 4 / 27 23 27 27 in all three
tiers.  The decision is made with the last displayed character (HCC = R1 - 1 on entry), one earlier than the sketch below.  Not measured on a GX4000: test 3, geometry 4,
R1 = 0, R1 > R0.  What follows are the notes from before.

## What is wrong

konCePCja reads SPLT (&6801) and SSA (&6802-3) at the line's end, so a split written anywhere in line N still works on N+1.  AceDL stops
accepting it much earlier.  Our zooming text was right on konCePCja and garbage on the GX4000 (HW-79): the emulator hid the fault.

## Measured

`tools/emutests/split_phase.asm`: 31 bands, the write one character (1 us) further right in each, from character 36 to 66 of line N.  Red = the split
happened.  The characters are counted so that konCePCja's known deadline, the line's end (63 is the last in time), fits; its 28 bands give 36 for band 0.

| Geometry | konCePCja, tests 1 and 2 | AceDL, tests 1 and 2 | AceDL's last character in time |
|---|---|---|---|
| 1: R1 40, R2 46, R3 8E | 28 | 4 | 39 |
| 2: R1 44 | 28 | 8 | 43 |
| 3: R2 48 | 28 | 4 | 39 |
| 4: R3 86 | 28 | 4 | 39 |
| R1 48 (a variant) | - | 12 | 47 |
| R1 32, 36 (variants) | 28 (R1 32) | 0 | before 36 |

- Test 1 writes SPLT, test 2 SSA's high byte, test 3 takes a ready split away (SPLT := 0): there the red bands are the rest, 31 - n, in both emulators.
- So **AceDL decides as HCC reaches R1, the end of the display**, and takes line and address at the same moment.  Not at the HSYNC: R2 and R3 do not
  matter.  (We had noted "at the HSYNC" after the zoom's sweep.  That sweep had 30 us right and 36 us wrong with R1 = 38, which fits R1 as well.)
- R2 = 50 with a 14 wide HSYNC confuses AceDL's line count (irregular bands): not usable here.

It is AceDL's model, not yet a fact of the hardware.  What the GX4000 has said so far: a split takes effect on the line after the programmed one
(`split_line_photo`), it may be armed again within a frame (`split2_test`), and HW-79 failed with the write about 31 to 37 characters into the line, R1 = 38, and
a loop that drifted late.  That agrees with a deadline at R1 but does not prove it.

## The patch

All in `src/hw/crtc.cpp`; three places.  Sketch, not compiled:

1. `crtc_char`: the decision, before HCC moves on.

       if (c->hcc == c->reg[1]) latch_split(c);

   `latch_split` is today's `snapshot_split`, and keeps its result only if SPLT is this line: `plus_split = line != 0 && line == c->scanline`, `split_addr_snap = addr`.
2. `crtc_newscanline`: no `snapshot_split` any more; `split_here = c->plus_split; c->plus_split = false;` at the top, before the returns for the
   vertical adjust.  `crtc_newframe` clears it too instead of taking a snapshot.  A restarted frame still wins over a split.
3. `crtc_advance_view` (Fast tier): its closed-form span jumps over characters.  It has to stop before HCC == R1, as it does for R2, whenever the ASIC is
   there; otherwise the Fast tier never latches.  `n = min(n, R1 - HCC)` if HCC <= R1; at HCC == R1 the per-character step is taken.

To be careful about:

- The fields exist already: keep `split_sl_snap` (unused) so that the state blob of the snapshots' KCDV chunk keeps its layout, as 0024 did.
- The Fast tier needs no new stop in `crtc_irq_horizon_chars`: a write to the ASIC's page always catches up first (`fsb_mem_write`: j + 1 characters, then the write).
  The same order must come out in the per-cycle tiers; one character off shows as 3 or 5 bands instead of 4.
- R1 = 0, or R1 > R0: HCC never equals R1 at the usual place, or never at all.  Not measured, neither in AceDL; leave it without a split and say so.
- R1 written within the line moves the moment.  Not measured.
- The soft scroll register (&6804) is read live and is another question: leave it alone.
- 0024 has to be in (upstream #218, open): the cart's raster interrupt counts from the HSYNC.  So the pull request depends on #218.

## Checks before it goes anywhere

1. The cart on the patched build: 4 8 4 4 / 4 8 4 4 / 27 23 27 27 (or what the GX4000 says), the same in the fast, wake and faithful tiers (`tier set`).
2. New tests in `test/hw`: in `video_test.cpp`, beside `PlusSplitScreenSwapsDisplayBase`, SPLT written at HCC R1 - 1 (splits) and R1 (does not), the same for SSA, and with
   a second R1; in `crtc_test.cpp`, `AdvanceViewMatchesPerCycleTickCharForChar` with the ASIC and a split armed.
3. Existing: `split_line_photo`, `split2_test`, `plus_cart_boot_test`; our `./check.sh`.
4. The zoom with its old delay, `-DZDELAY=36`: must now show garbage in konCePCja too.

## On the GX4000

`build/split_phase.cpr` (`tools/build_emutest.sh split_phase`), md5 9201f555714025151eda7702b88f9e64, HW-92 in docs/HWTESTS.md.  Count the red bands from the top; left / right the test (white pips), up / down the
geometry (yellow pips).  Tests 1 and 2:

| Geometry 1 2 3 4 | The ASIC decides | Then |
|---|---|---|
| 4 8 4 4 | at the end of the display, as AceDL | the patch as above |
| about 10 10 12 10 | at the HSYNC | `hcc == reg[2]`, the HSYNC's rise, in place of R1 |
| 28 28 28 28 | at the line's end | konCePCja is right; no patch, HW-79 had another cause |
| 4 4 4 4, or another equal number | at a fixed character | that number |

- 3 or 5 for 4, and so on, the same in all geometries: an offset of a character; take the hardware's.
- Test 2 different from test 1: line and address are taken at different moments; then two latches.
- Test 3 should show 31 less test 1's number.  If not, the comparison is not a single moment.
- A band that flickers is the edge itself: note which.
