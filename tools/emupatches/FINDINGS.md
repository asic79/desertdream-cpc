# Emulator findings

Every place found where konCePCja (or AceDL) differs from the GX4000, or from each other: one entry each, for patches to
upstream konCePCja (https://github.com/ikari-pl/konCePCja).  ASiC's rule (2026-12-16): log all of them, AceDL's too.
Status: OPEN (not yet a patch), LOCAL (a local patch or test option), PR (upstream pull request), MERGED.

## konCePCja

### K1. The sound DMA holds the CPU (PR: upstream issue #246, PR #247; on the fork's master)
**Fixed (2026-12-17).**  The DMA reads its lists beside the CPU (no BUSRQ) and claims the AY bus with a new line,
`Bus.ay_dma`, between the CPU's I/O cycles on the PPI (the rule below, now the emulator's own).  The option
`asic.dma_cpu_free` is gone from the fork and the local tree: the default is the GX4000's.  Upstream lost 271 of 17377
loop passes over ten frames with a LOAD every other line; with the fix none.  The dmastall cart draws its stripe straight,
as AceDL and the GX4000.  The demo's checks (welcome, bars, wipe, stars) pass without the option, Faithful tier.
GX4000, HW-146 (`tools/emutests/dmastall_test.asm`): the sound DMA takes no measurable time from the CPU - a straight
stripe on every line.  konCePCja upstream holds the CPU 1 us a line; local patch 0036 (issue #241, branch
`fix/dma-burst-timing`, not pushed) ~9 us a LOAD: both draw scattered dashes.  The local option `asic.dma_cpu_free=1`
(asic.cpp: the bus kept only for the list fetches) draws the stripe as the GX4000 does, within ~2 us.  0036's INT timing
(HW-142) stands; the CPU hold must go.  Issue #241's pull request to be changed to match.  AceDL agrees with the GX4000
(the stripe straight, `cache/work/ace/dmastall.png`, 2026-12-16).
Correction (2026-12-16): the option still requested the bus for the list fetches, so a loop timed by counting lost
1 us on lines where a channel fetched (disk 2's bars: a 64 us step measured 65 at the CRTC; AceDL 64 every time, as
HW-146).  Now the option reads the list's words straight from RAM (`mem_peek_ram`, `asic_set_dma_mem`) with no bus
request at all: every step 64 us, the CRTC character the same each line.  Upstream: the DMA's RAM reads belong in the
video's memory slots, not the CPU's.

**0036 withdrawn (2026-12-16).**  0036 made each DMA step hold the CPU (1 us a list byte, ~7 us an AY write), read from HW-142's
late INTs.  HW-146 then showed the GX4000's DMA takes no CPU time at all: HW-142's delay is the DMA's own, not the CPU's.  With
0036, disk 1's part 1 failed `[part1]` (lines without their colours from tick 8505, frames lost from 8193) and `[zoom]` (15 to 21
pictures a second); without it, and with 0035 alone, `[part1]` VERIFIED (part 1 is unchanged, byte for byte, since the last
commit).  The patch is not in this repository.  What upstream needs instead: the DMA's INT later than now (the
delay in HW-142), with no CPU time taken.

**The free-DMA option and the AY (2026-12-16).**  With `asic.dma_cpu_free=1` the CPU runs through the DMA's AY writes.  A CPU read
of the AY (the pad: select register 14, read) that fell between the DMA's select of its register and its re-select read the
DMA's register (a volume, 0): every button down, part 1's skip, the demo back to its start (tick 1425, found by a watchpoint on
`pad_new`).  Now the DMA's AY write waits while the CPU has an I/O cycle on the PPI.  How a GX4000 keeps the two apart is not
known; this is the model's choice.

### K2. The "Plus vectored interrupt bug" is not modelled (OPEN; LOCAL test option; upstream issue #260)
GX4000, HW-150/151: an IM 2 program with only the raster vector (+6) set crashed within seconds; with +4 set as well it
runs (HW-152).  konCePCja's asic_ack names the bug but always gives 6.  Local option `asic.raster_vector_bug=1` gives 4
on every raster acknowledge (the worst case).  Still to learn: when the real ASIC gives 4 (how often, on what condition),
so the emulator can do it as the chip does.

### K3. The starfield's timing: konCePCja is faster than the GX4000 (OPEN, being measured)
HW-152: the stars were late from their first picture and the music's speed wandered; konCePCja (also with K1's option)
keeps up until much later.  AceDL shows the same as the GX4000 (A2).  Cause being looked for.
2026-12-17: the current welcome.xpr (one interrupt source, the mirrors' addresses in the tables) in AceDL: over ticks 2374
to 3742 (1096 samples) the starfield is never more than one picture behind.  So the cart now keeps up where AceDL, as
the GX4000 did, fell behind; the emulators' own speed difference is still unexplained (to be seen at the next normal
run of the demo on the GX4000).

### K4. The batched rendering shows part of a line one character late (CAUSE FOUND 2026-12-24: K13; gone in upstream master for these cases)
welcome.xpr's starfield (screen B at MA 0x3C00, mode 1, R1 = 44), `asic.dma_cpu_free=1`: at frame 3492 line 188 is shown
8 pixels (one character) to the right from somewhere after its first character to its end; at 2742 the same pushes a
star into the right border (line 188).  The screen memory holds the line exactly as it should (read through IPC at the
same frame), and no CRTC, Gate Array or ASIC register is written on that line.  With `KONCPC_TIER=faithful` both
frames are right; `KONCPC_TIER=fast` shows the fault again.  So the batched cell path (`crtc_advance_view` /
`video_batch_cells`) and the per-tick path disagree about the Plus's one-character display delay (`pre0`/`pre1`,
`fetch0`) when a line changes from one to the other.  The lines concerned are in the character row that crosses the
CRTC address wrap (row 23: 0x3FFF to 0x0000, or 0x1FFF to 0x2000 in screen A) - perhaps what makes the switch.  Not
yet tried without `asic.dma_cpu_free`.  Not reproduced (2026-12-16) by `tools/emutests/k4wrap_test.asm` (a still mode 1
screen from MA 0x3C00, R1 = 44, a raster interrupt writing an ink on line 188): fast and faithful draw it the same, so the
fault needs more than the wrap; no upstream issue until a small cart shows it.  To do upstream: a unit test (a Plus line whose row crosses the wrap, a tick
step in the middle, the two paths compared), then the fix.
2026-12-19 (welcome.xpr with the tune on the module's ticks): the same at 2733, 2763, 2787, ... (a line of 184 to 193, from
some point on 8 pixels right; the tune's busy frames, every 6th).  Screen RAM right (IPC); `KONCPC_TIER=wake` and `faithful`
right, `fast` wrong (ticks 2720-2800); AceDL right on every frame 2689-2808 (`cache/work/sfix/aceshots.py`, its screen at the
stars' line 255).  A correction to the above: the line does have writes, Gate Array ones: `OUT (C),C` at 0x7F81 with 0x81
(mode 1, the ROMs: the same mode), from the tune and the drawing (watchpoints, `cache/work/sfix/wp.py`: line 187 at HCC 0x0B
and 0x32).  Such a write goes through `Machine::fs_io_write_event` (`fs_advance_chars` / `fs_render_below`, the `ga_early`
path) in the middle of the batched line: the likely switch.  The next small cart: k4wrap_test.asm plus `OUT (C),C` 0x81 to the
Gate Array in the middle of line 188.  Our checks (`tools/test_stars.py`, `tools/test_rbwel.py`) run in the wake tier.

### K5. Is the soft scroll taken once a line, or at once? konCePCja and AceDL differ (OPEN, 2026-12-16)
`tools/test_lineraster.py` (cart `lineraster_test.asm -DSWEEP=D`): a new scroll written D us into each of 150 lines' 64 us
(from the raster interrupt).  konCePCja takes it once a line: for every D from 0 to 49 the write shows whole on the same line,
never part-way.  AceDL takes it at once, in 4 us (two-character) steps: a write landing in the window changes the line from
there on (D 0 to 30: 10 to 38 us into the window), one past the window's end shows from the next line.  The two agree only
for a write after the window's end (D 33 to 49 here; same line in both).  The GX4000's way is not known (no hardware
check yet: the wipe writes its scrolls in that common time, so it does not depend on the answer).
A sprite's X does the same (`tools/test_sprline.py`, cart `sprline_test.asm -DSWEEP=D`, 2026-12-17): konCePCja shows each
write whole from the next line for every D; AceDL takes it at once, so a write landing before the beam reaches the sprite
changes that line (D 0 to 12 there: lines cut, the old X on the left and the new on the right).  From D 20 on (the write
after the beam has passed the sprite) both show every write whole from the next line.  Both clip a sprite at the
display's right edge (it does not show over the border).  The wipe's wedges write the sprite's X in the right border,
after the line's last pixel, so do not depend on the difference.

### K6. A split under a vertical soft scroll shows the row after the split's address (upstream #244, PR #245, 2026-12-17)
The starfield's band (`poc/stars/stars.asm`): a split at line top + 1 to the text (SSA), the vertical scroll v = (8 - (top + 1))
& 7 written in line top, so the text's line 0 comes first.  konCePCja's `apply_vscroll` (crtc.cpp) carries into the next row
(MA + R1) when RA + v passes R9, also on the split's row: the line shows SSA + R1's data, so the code had SSA one row back
(SIMG - 44) for v not 0.  The GX4000 does not: HW-152's video (built that way) shows the band's empty row first and the
text's last line cut off, the text about 10 lines under the band's edge (konCePCja 2).  AceDL shows the same as the GX4000.
With SSA = SIMG for every v, AceDL shows the text right at all nine band positions caught while it opens (each v), and
konCePCja one row early (`tools/test_stars.py` at 2600: 71 lines wrong from line 79).  So on the split's row (at least)
the real chip does not carry, or the split's address stands for the scrolled row.

The rule (2026-12-17), from `tools/emutests/vscroll_test.asm` (`tools/test_vscroll.py`): every line says its row and RA by
its colours; four cases (a scroll changed at RA 0 and RA 4 without a split, a split starting at RA 0 and RA 3, scrolls 3, 5,
7).  AceDL follows one rule in all four, every line: the ASIC counts its own row.  A line shows RA (CRTC RA + v) mod (R9 + 1)
of that row; the row moves on only when a shown line was RA R9, and the CRTC's own row change is taken back; the frame top
and a split start the count again.  So with v constant it is the same as the carry, but a scroll changed within a row shows
that row's lines again (v up: RA 4 + 5 shows RA 1 of the same row) or skips them, and a split's row starts at its address.
Both take a write in the same line.  konCePCja carried by RA + v per line: 68 to 131 lines off in three of the cases.
Patch (konCePCja `src/hw/crtc.cpp`): the scroll taken at each line's start (`vs_line`), the row count `vs_rows` (on when the
line that ends showed R9, back at the CRTC's row step, 0 at the frame top, the split, and with the ASIC off); the fetch
adds `vs_rows * R1`.  The four cases then match AceDL line for line; unit test `Video.PlusVscrollChangedInARowKeepsTheRow`;
`Video.PlusVscrollOffsetsFetchRa` now checks a row after the first (the scroll is taken at a line's start).  Unit suite
2696 pass (the M4 network tests left out: SIGPIPE here, with or without the patch).  With it `[stars]` passes (it also
showed a fault of ours: the 3-line band's bottom pens a line early at tick 3569, HD2 0 -> 61).  Branch
`pr/plus-vscroll-row-count` (one commit on upstream master, worktree cache/work/kc-vscroll): issue #244, PR #245, and on
asic79/konCePCja master.  The two new bytes sit in the struct's padding (its size and layout unchanged).  On upstream
master alone each scroll write shows a line early (its raster interrupt fires a line early: PR #218).

### K7. A sprite's Y is counted from the monitor frame's first line, not the CRTC frame's (LOCAL option; upstream issue #258, PR #259)
Disk 2's credits (`poc/credits`) run two CRTC frames a picture: A (184 lines) and B.  The square (16 sprites) placed in A
showed again 184 lines lower in AceDL (`cache/work/ace/d2/t15235.png`: orange from 6 to 87 and from 374 to 455, the
ASiC's report of 2026-12-20), never in konCePCja.  AceDL compares a sprite's Y with the CRTC frame's line (VCC x (R9 + 1)
+ RA), as the CPC wiki has it (the ASIC page: the Y from VCC and VLC; "Sprites Multiplexing": a screen split shows a
sprite in each part).  konCePCja (video.cpp `plus_refresh_line`) counts from the monitor frame's first displayed line
(`first_active_row`).  Local option `asic.sprite_y_crtc=1` (video.cpp `plus_cull`): the CRTC's `frame_line`, the cull
remade when it changes (at HCC 0).  The GX4000 not asked; the credits now give each frame its own Y (crcls), right under
the CRTC rule.  Upstream (2026-12-21): issue #258, PR #259 (the rule as the only one, unit test
`Video.PlusSpriteYIsTheCrtcFrameLine`; branch pr/plus-sprite-y-crtc-frame, worktree cache/work/kc-k7); the GX4000 still not asked.

### K11. Under 150 Hz konCePCja's sound is louder than AceDL's (OPEN, observed 2026-12-21)
Disk 2's tune over the creature (ticks 6785 to 8510; the bass a plain square at 41 to 49 Hz on A and C): the same registers
(`[d2music]`), recorded in both (konCePCja `record wav`, AceDL by the SDL disk driver).  The band from 30 to 150 Hz is 4 to 6 dB
lower in AceDL, the whole sound only slightly.  ASiC heard the bass weak on the GX4000 as in AceDL.  Likely an output filter
(the GX4000's audio out has a coupling capacitor: a high-pass) that AceDL models and konCePCja does not; not yet measured on the
hardware.  Data in cache/work/rzbass (kc.wav, ace-before.raw, acelog-before.json).

### Local test aids in konCePCja (not for upstream as they are)
- `asic.raster_vector_bug=1..4` (+ `asic.vector_bug_rate=N`): the candidate models of the vectored interrupt bug
  (docs/TESTPLAN-DISK2.md section 3).  Upstream could take the model the evidence selects.
- `asic.sprite_y_crtc=1`: K7's CRTC rule for the sprites' Y.
- `KONCPC_VSYNC_LOG=<file>`: one line per VSYNC with the HSYNCs since the last - a frame's length as a monitor (the
  OSSC) sees it.  Could become an IPC query upstream.

### K8. One mode 2 line shown 2 bytes (one CRTC character) to the right, in one frame (CAUSE FOUND 2026-12-24: K13; gone in upstream master for these cases)

Credits (welcome.xpr), tick 14390: line 257 (B's CRTC frame, VCC 11, RA 1, vertical soft scroll 3) shows its own bytes one
character to the right, in that frame only.  It came with a change elsewhere in the part's code (crpart.inc's square at the
A/B join); in both builds RAM was the same at lines 255 and 274, the CRTC registers and the SSCR the same on that line, and the
same instructions ran during it (no write to the screen or a register).  AceDL shows the frame right.  Not narrowed further:
likely the line renderer's batches (K4's tier) reading a state a step apart.  `cache/work/chk/` (stprobe.py, putprobe.py).
2026-12-23, again: disk 2's opening (by18, the rectangle kept full screen from tick 22), the frame of tick 43: line 49 shows
pen 0 past the screen's right edge, 16 pixels into the border, as if one character to the right; no CRTC OUT and no ASIC palette
write from tick 41 to 45 (`cache/work/probes/crtcw.py`: iobp on BCxx/BDxx, wp on 0x6800 and 0x6420).  AceDL, stopped at
each frame's line 255 (`cache/work/probes/acestop.py`), shows every frame from 20 to 53 right.  test_opening's "something
outside the screen" at 43 is this.

### K13. A Fast batch that ends inside the display paints its last cell twice (2026-12-24; upstream issue #262, PR #264)
K4 and K8 had one cause.  The Fast tier's batch hands the board back to the per-cycle path at master 16k + 2, 6, 10 or 14 of the
last character k the CRTC advanced, but the per-cycle video paints cell k at 16k + 15: the batch painted it, the per-cycle loop
painted it again one beam column to the right, and the rest of that line moved one character right (`cache/work/k4`: a snapshot
before disk 2's opening tick 43, fast against faithful; a temporary per-cell DISPEN print showed the per-cycle line one cell long).
Our checks' binary (tools/emu/konCePCja, a8539a8 plus local changes) is 20 upstream commits behind master; master's #218 already
moved the DMA enable exit (the one the opening, the credits and the starfield hit) onto a character boundary, so master draws
those frames right.  Still wrong in master: a serial write and the frame-length guard.  Fix: the exit paints only the cells a
per-cycle run has painted by the handover master, and video_batch_hold_cell moves the beam for the last one; unit test
`SerialPairMachine.FastMatchesWakeWhenAWriteEndsABatchInTheDisplay` fails without it (frame 8, row 74).  Suite 2641 pass.
Worktree cache/work/kc-k7, commit 31437b3.

### K14. One breakpoint makes konCePCja ~22 times slower (reported by another project; 2026-12-24; upstream issue #263, PR #265, depends on #264)
The 6128+ system cartridge's menu, unpaced (`cache/work/bpspeed/probe.py`): 1176 frames/s with nothing armed, 54.5 with one
breakpoint that is never reached, 55 with a watchpoint (the demo cart: 70 against 55, its DMA frames run per-cycle anyway).
Auto dropped to Wake while any breakpoint was set, and an armed probe also stops Wake's µs chunks: every master cycle alone.
Patch (stacked on K13): the Fast batch checks at each instruction boundary whether the next instruction's opcode fetches (DD/FD
prefixes, the opcode, the byte after CB/ED) reach an exec breakpoint and hands over just before; the per-cycle remainder latches
the hit as before.  Auto drops to Wake only for watchpoints, I/O breakpoints and IPC memory events.  With one breakpoint: 1088
frames/s.  Unit test `SubcycleMachine.FastStopsAtBreakpointsWhereWakeDoes` (40 stops, same master cycle, registers and frame;
fails with the check off); the IPC harness's 24 debugger tests pass headless; the demo's tune routine: six stops identical in
fast and wake (`cache/work/bpspeed/stop.py`).  Watchpoints stay slow (they match accesses inside instructions).  Commit 3543e27.

### K9. The sound DMA reads its list through the CPU's memory map, ROM included (FIXED locally 0039; GX4000 HW-154; upstream issue #256, PR #257)

konCePCja fetched DMA opcodes with mem_peek_cpu: a cart page the CPU maps over the list's address (RMR2) is what the DMA
runs.  AceDL reads RAM.  `tools/emutests/dmarom_test.asm`: a list in RAM at 0xB300 (LOAD R0 0x55) and another in cart page 0
at the same address (LOAD R0 0xAA), page 0 mapped at 0x8000 while channel 0 runs; the border shows the AY's R0 read back.
AceDL green (RAM), konCePCja red (ROM); 0039 (mem_peek_ram) makes it green.  Found by test_d2music: the creature maps its
texture page at 0x8000 during its frame, over the SID list at 0xB300, and konCePCja's DMA ran the texture's bytes (LOAD R0 0,
channel A's tone gone wrong from tick 6983).  GX4000 (HW-154, 2026-12-21): green, RAM.  Upstream master has the same
fault (memory.cpp: `out->dma.data = mem_read(...)`, through the ROM overlays): issue #256, PR #257 (2026-12-21; test
`Memory.DmaFetchPortIgnoresRomOverlays`).

### K10. A CPU write to sprite RAM costs the display a pixel; konCePCja shows the sprite whole (FIXED locally 0040, 2026-12-21; upstream issue #253, PR #255)

GX4000 HW-155 and AceDL: specks in a sprite the CPU rewrites while it is shown.  AceDL's rule, from variants of
sprwrite_test (`cache/work/spr2/`: spr2 writes to sprite 15 only, spr3 one byte of it, spr4 red paper, spr5 sprite 15 two
pixels right, spr6 reads): only the sprite written loses pixels, wherever the byte is; the lost pixels are transparent
(the paper shows); one line high, mode 2 pixels 4 to 7 of the character (the microsecond) the write lands in, whatever the
sprite's own pixel grid.  Reads speck too in AceDL but only in every other microsecond (rule not found; not asked of a
GX4000; not modelled).  0040: the ASIC counts sprite-RAM writes and keeps the sprite; the character painted next makes that
sprite transparent in its pixels 4 to 7 (both tiers apply a write before its microsecond's character).  konCePCja now
matches AceDL on spr3/spr4/spr5 (same place, width, count).  Upstream: issue #253, PR #255 (2026-12-21; branch pr/plus-sprite-ram-write-speck, worktree cache/work/kc-spr253, two tests in
test/hw/video_test.cpp).

### K15. In the Wake tier, a check stopping at breakpoints sees other timing than a run without stops (2026-12-24; open, not reported)

Found when the checks moved to the fork's master (upstream + #255-#265).  `[sinedots]` stops at `sdmade` for each picture.  Without
stops (step frame 1, `cache/work/probes/sdtier.py`), on the old local binary, on the new one in Fast and in Wake alike, frame for
frame the same: the scene's picture 0 is made at tick 9258 (its slot 9251), the scene catching up by picture 10.  With the
breakpoint: new binary, Fast (where #265 keeps a breakpoint run): picture 0 at tick 9258, as without stops; new binary pinned to
Wake: pictures 0-5 on time, 6 and 7 late by 405 and 101 lines; old binary (breakpoints there forced Wake): every picture on time.
So stopping and resuming in Wake moves the program against the frame clock; the Fast run agrees with the run without stops.
To do: find where a Wake stop/resume gains or loses time (a small cart: a breakpoint in a loop counting lines between two
interrupts), then report upstream.  Meanwhile checks that time things at breakpoints should run in Fast (the default since #265).

### K16. Mode 0 under a soft scroll of 2, 6, 10 or 14 (half a mode 0 pixel): garbage on the GX4000, a clean shift in konCePCja and AceDL (2026-12-24; the fix confirmed on the GX4000; no test cart yet, not reported)

The KEFRENS logo's fade-out slid its mode 0 picture one original pixel a step: soft scroll 2 a step (bit 7 on, R13 a word back
from 8).  On ASiC's GX4000 (OSSC to an OLED; the credits' mode 2 there perfectly sharp) the picture "glitches, visible garbage"
exactly from the slide's first step.  Both emulators show every step as the model (test_logo; AceDL grabs
`cache/work/logo/acefade.py`, every frame of the fade the same as konCePCja's but for which fade step was grabbed).  No other scene
scrolls mode 0 but by whole pixels (the WELCOME band: 4 a step), and the soft scroll's hardware tests were mode 1 (hscroll_test,
hscroll2_test).  Fixed in the demo: whole mode 0 pixels (lgen.frames: the shift even).  To do: a test cart, mode 0 bands under
scrolls 0 to 15, photographed, to see what the ASIC does with half pixels, then tell both emulators.

## AceDL

### A11. AceDL's DMA takes the Z80's cycles (dmaBusRequest); a GX4000's takes none (K1, PR #247) (2026-12-23, corrected 2026-12-24)

AceDL's status bar (Lines:, recorded at 50 fps, `cache/work/ossc/rec.sh`) showed frames of 313/311 in disk 2's floor and 286/311
at the logo's switch to the credits; konCePCja (`KONCPC_VSYNC_LOG`) every frame 312.  AceDL's single steps
(`cache/work/probes/acestep.py`): its Z80 slowed in frames where the DMA ran, so the floor's border writes (R4 33, ~6 us before
line 265's end) came 3 to 6 us late, and the credits' 6 ms copy ended past A's line 48 before PRI 48 was written (no interrupt
in that frame: konCePCja compares PRI at HSYNC, equal only, as AceDL; the copy was simply faster there).  A GX4000 takes no CPU
time for the DMA (K1), so konCePCja is right here.  The demo was given margin anyway (by23: the floor's writes 9 us earlier, the
credits' first interrupt at line 144); by25 passed on ASiC's GX4000 with the OSSC in sync.  Do not trust AceDL's timing of
code that runs while the DMA does.

### A1. The sound DMA's REPEAT makes one pass less (known; GX4000 HW-104 sides with konCePCja + 0028/0032)
`tools/emutests/dma_repeat.asm`: AceDL 9 stripes for REPEAT 9 - see CPC-PLUS-NOTES.md.

### A3. The starfield in AceDL: never short of time, yet late (2026-12-16; to compare with HW-153)
The SMEAS cart (`cache/work/hw153/`, border = the frame's timeline) in AceDL: 10-28 % of each frame waiting while the
stars draw, the tune 17 % (3.5 ms a frame) early on, then 5.5 %.  So the lateness there is the main loop waiting for the
screen to change (once a frame), not the CPU's time.  konCePCja to be measured the same way.

### A2. Channel 2's line interrupts come later than in konCePCja (OPEN, being measured, 2026-12-16)
In AceDL (`-ram 64`, `cache/work/ace/run.sh`) welcome.xpr's frame tick runs ~5x too fast in the bars and ~10 % too fast in
the starfield; the scroller (IM 1) is exact.  Breakpoints on d2frame (`cache/work/ace/t3.py`): in the bars, `bborder`
runs it 4 to 5 times a frame, 1.6 to 7 ms apart - the line interrupt came after the NOP slide that waits for it (BSLIDE +
6 us after EI), so the code fell into the frame's end.  konCePCja's INT time fits the slide.  Which of the two has the
GX4000's time: the GX4000 shows the music's speed wandering (HW-152) and the bars' late colours (HW-143), as AceDL would.
To measure: the INT's time in the line, AceDL against konCePCja (+0036) against HW-142's photos.  (The bars are a cart
fault either way: a late interrupt must not end the frame.)

### A4. The soft scroll keeps only even values (2026-12-16)
`tools/test_lineraster.py`: AceDL shows scrolls 0, 2, ... 14 mode 2 pixels only (an odd value as the even one below); the
GX4000 moves a scroll of 15 by 15 (`hscroll2_test.asm`), konCePCja by 15.  (The notes' "its scroll of 15 moves 14 pixels".)
So AceDL cannot place an edge to the mode 2 pixel; anything that does looks one pixel off there, not a cart fault.

### A5. The raster interrupt's line: rows x 8 + RA in AceDL, lines from the frame's top in konCePCja (OPEN, 2026-12-19)
Disk 2's floor (`poc/floor`) first waited for PRI 33 in a frame of 1-line rows (R9 0, R4 33, lines 265 to 298).
konCePCja fires at the frame's 34th line (its `frame_line`, the CRTC's scanline count).  AceDL never fires: PRI 8 fires
there at row 1 (line 266), and not at row 33 (264, no 8-bit wrap).  So AceDL compares PRI with VCC x 8 + RA; konCePCja
with the lines since the frame's top.  Both are the same with 8-line rows (every scene before the floor), different
otherwise.  The GX4000 not yet asked (no cart burning, ASiC's rule of 2026-12-16).  The floor no longer depends on it:
its sync is channel 2's INT (a PAUSE 33 list started at line 265), which both put in line 299 (AceDL 2 us later, as
HW-142's GX4000).  Probe: `cache/work/floor/ace/pri.py` (on builds with the PRI sync, before the DMA one).

### A6. R6: blanks at VCC = R6 in AceDL, at VCC >= R6 in konCePCja; the INT up to 9 us late with the pad's DMA (OPEN, 2026-12-20)
Disk 2's logo (`poc/logo`) runs three CRTC frames a picture, the last of 1-line rows.  konCePCja's display enable is
`vcc < R6` (crtc.cpp), checked every row: R6 0 written inside a frame blanks it from its next row.  AceDL acts as if it
blanks only on reaching VCC = R6: written past that row, it shows on.  The logo now writes R6 0 in line 247 (a black line)
and 30 at line 7, right under both.  Also: channel 2's INT (PAUSE, INT) came 9 us late at ticks 11465 and 11478 (with the
pad's channel 0 playing), against 0 to 2 elsewhere and in konCePCja.  An R9 write placed 2 us into line 248 then missed
the line's decision, and AceDL's CRTC stayed a row out from then on (picture A black).  The cart now writes R9 and R4
~30 us from any line end; 250 frames probed on rows (`cache/work/logo/aceprobe2.py`).  The GX4000 not asked: which of
the two R6 rules is right does not matter to the cart now.
2026-12-20: the same 9 us in the floor (ticks 10809 to 11456, ASiC saw the floor flash), where no drum plays: in frames
where the SID voice's channel 1 writes the AY on the sync's line (every 160 ticks the same gaps: 15, 17, 20, 28), channel 2's
INT came 9 us late and the next 9 us early (`cache/work/ace/fprobe.txt`); the floor's pens have ~7 us to spare.  So AceDL
serves the channels in turn, 0, 1, 2, a LOAD taking ~9 us.  The floor now syncs on channel 0 (the drums', idle there): 664
frames, every sync one frame apart (+-1 cycle) at the same HCC.  konCePCja: no difference between the channels' INTs.  A GX4000
not asked; a cart for it: a LOAD on channel 1 and an INT on channel 2 on the same line, an INT on channel 0 as the reference.
konCePCja also: channel 2 enabled from off (DCSR) after its address is written started its list a line apart from a channel
re-pointed while running (the logo's first frame, ltr); the floor now leaves channel 2 as it was before (its last frame).

### A7. A sprite whose Y wrapped (above the frame's top) is not drawn on the CRTC frame's line 0 (OPEN, 2026-12-20)
Disk 2's credits, the square's row across the join of A and B (its Y in B: -1 to -15, a 9-bit wrap): AceDL draws the row from B's
line 1 on, never on line 0, whether its Y was written 35 or 50 us before that line (`cache/work/ace/d3`, ticks 14896 to 14950:
the square's orange has a gap one line high at the join); a row whose Y in B is 0 is drawn on line 0.  konCePCja (0029, HW-108's
GX4000: a sprite above the top shows) draws line 0.  HW-108 could not tell one line.  The GX4000 not asked.

### Notes on using AceDL (not faults)
- Its default memory is 128 KB.  `-ram 64` is accepted, but the status bar still says "Ram 128KB" (with
  `-skipConfigFile`, 2026-12-16): it does not take effect (2026-12-23: disk 2's sound, its samples in banks 4-7, the same
  at -ram 64 and -ram 128, ticks 11300 to 13150, `cache/work/padrec`).
- `-enable_webapi -web_port N`: plain JSON over TCP (not HTTP): `{"cmd":"getStatus"}`,
  `{"cmd":"readMemory","memType":"ram","address":A,"size":N}`, `{"cmd":"setBreakpoint","breakpointType":"exec","address":A}`,
  `continue`, `{"cmd":"getScreen"}` (a PNG, base64: the whole display, 766x544).  Client: `cache/work/ace/ace.py`;
  `tools/test_lineraster.py` starts it on its own.

### A8. A CPU write to sprite RAM blacks out the sprite pixel being shown (AceDL RIGHT: GX4000 HW-155; see K10)

`tools/emutests/sprwrite_test.asm` (`tools/build_emutest.sh sprwrite_test`): the 16 sprites all pen 1 (white), x4 / y2, the CPU
rewriting every sprite byte with the same value for ever.  AceDL shows black specks in the white, in vertical runs (one per
write: half a magnified pixel wide, a line high), in most frames (`cache/work/ace/sw/`).  konCePCja: none.  The rainbow cube's
writer (poc/rainbow) rewrites rows during the display, so AceDL shows such specks in its faces in about one frame in eight
(ASiC saw them).  GX4000 (HW-155, 2026-12-21): black specks, drifting upwards.  So the hardware loses the pixel and
konCePCja is the one wrong: K10.


### A9. The ASIC's sprites, their places and inks at power-on: 0 in konCePCja, not in AceDL (2026-12-21; not a fault either way)

Disk 2's opening (`poc/opening`) first wrote only what differs from all-0 at its start.  konCePCja showed every frame as the
model; AceDL showed the band sprites' pen 1 as 0x088 (not 0x000) and a sprite never set at the screen's left.  The GX4000's
ASIC RAM at power-on is not known to be cleared, so the cart now clears the sprite RAM, the sprite registers and the palette
itself; then AceDL agrees, every frame.

### A10. A DMA channel's INT cleared in DCSR still interrupts the Z80 once interrupts are on again (OPEN, 2026-12-23)

Disk 2's floor, last frame: channels 0 and 2 ran the same list (PAUSE, INT, STOP), both INTs on line 298.  AceDL served
channel 2's ~9 us after channel 0's (A6's turns), while the handler (the logo's ltr) ran with interrupts off; ltr wrote DCSR
(both flags cleared: DCSR read 0x17 before, 0x06 after), yet AceDL kept the Z80's request (the Gate Array's intPending 1)
and ltr's EI, 18 lines on, took it at once: the logo's first frame two lines early, its CRTC frames lost from then on (the
garbled logo and the tune too fast ASiC saw, 2026-12-23).  konCePCja drops the request with the flag.  The ASIC's DMA
interrupt should follow its DCSR flags (cleared by the write); a GX4000 not asked.  The cart no longer depends on it: channel
2's list in that frame is a twin with a NOP for the INT (`poc/floor/fpart.inc`, FDLIST + 6).  Probe:
`cache/work/probes/acelogo2.py` (exec breakpoints, CRTC counters, DUMP=n for AceDL's whole state).
