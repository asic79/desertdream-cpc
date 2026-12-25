# CPC Plus / GX4000 hardware notes

Facts this template's code relies on, each settled on a real GX4000 (photos
of the test carts in `tools/emutests/`, built with
`tools/build_emutest.sh NAME`) or in the emulators where noted.  Real
hardware is the truth; when an emulator disagrees, write a test cart, take a
photo, and record the result here and in `HWTESTS.md`.

## Memory and paging

- **Cartridge**: up to 32 pages of 16 KB (`.cpr`: a RIFF "AMS!" file, one
  `cbNN` chunk a page - `tools/mkcpr.py`).  Page 0 boots at 0x0000.
- **Beyond 512 KB (`.xpr`, PicoGX only)**: three 512 KB blocks; a read of
  cart page 0 at 0x3FFF / 0x3FFE / 0x3FFD selects block 0 / 1 / 2 (0x3FFC is
  reserved).  The whole cart flips at once, page 0 included; RMR2 and the
  upper ROM selection stay.  So: the same kernel in pages 0, 32 and 64, and
  no code or data at 0x3FFC-0x3FFF of page 0.  The read may be done from
  RAM or from ROM (`xpr_switch_test.asm`: GX4000 + PicoGX, HW-1; konCePCja).
- **ASIC unlock**: 17 bytes to port 0xBCxx (`asic_unlock`, `src/plus_lib.inc`).
- **RMR2** (written through the Gate Array port 0x7Fxx once unlocked):
  `0b101LLPPP` - PPP the cart page (0-7) for the lower ROM, LL where:
  00 = 0x0000, 01 = 0x4000, 10 = 0x8000, 11 = 0x0000 **and** the ASIC
  register page at 0x4000-0x7FFF.  `0xB8` = page 0 at 0x0000 + ASIC page.
- **Upper ROM**: port 0xDFxx, `0x80 + page` (0-31) selects any cart page for
  0xC000-0xFFFF while the Gate Array's upper ROM is enabled (mode byte bit 3
  clear, e.g. 0x81 for mode 1).  Reads only - writes land in the RAM under it.
- **RAM configurations** (128 KB machines): Gate Array `0xC0 + n`.  A stock
  GX4000 has 64 KB; a 6128 Plus 128 KB.
- **Power-on RAM is not zero**: scattered set bits.  Never read RAM you have
  not written (`poweron_ram.asm`; konCePCja `-O system.ram_fill=sparse:<seed>`
  models it).

## ASIC register page (at 0x4000 with RMR2 LL = 11)

| Address | What |
|---|---|
| 0x4000-0x4FFF | sprite pixels: 16 sprites x 16 x 16, one byte a pixel, only the low nibble kept (pen 0-15, 0 = transparent) |
| 0x6000 + 8n | sprite n: X word (mode-2 pixels, 640 across), Y word (scan lines), +4 magnification (0 = off) |
| 0x6400 | inks 0-15, 2 bytes each: low = red << 4 \| blue, high = green (12-bit) |
| 0x6420 | border ink |
| 0x6422 | sprite pens 1-15 |
| 0x6800 | PRI: the programmable raster interrupt line (0 = off: the Gate Array's 300 Hz interrupts) |
| 0x6801 | split-screen line; 0x6802-0x6803 the split's start address (high, low) |
| 0x6804 | soft scroll |
| 0x6805 | IVR; bit 0 = 0: DMA interrupts are cleared by the acknowledge |
| 0x6C00 / 04 / 08 | DMA channels 0-2: list address (low, high), +2 prescaler |
| 0x6C0F | DCSR: DMA control / status |

**IM 2: set the raster interrupt's vector at +4 as well as +6.**  A real ASIC now and then acknowledges a raster interrupt
with channel 0's vector (the "Plus vectored interrupt bug"): with +4 unset the starfield crashed within seconds on a GX4000
(HW-150, HW-151).  konCePCja gives 6 always; `asic.raster_vector_bug=1` (a local test option) gives 4 always.
The sound DMA takes no measurable time from the CPU (HW-146): konCePCja agrees since its PR #247 (on the fork and the local build).

Sprite magnification byte: `(X << 2) | Y`, each 1 = x1, 2 = x2, 3 = x4
(`sprite_test.asm`).  At X x2 one sprite pixel is one mode-1 pixel.

## Timing (GX4000 photos)

- **Raster interrupt**: raised as HSYNC begins on the programmed line N (~47 us
  after its start, R2 = 46; `raster_phase.asm`, HW-23).  An ink written 55-64 us into
  the handler is hidden, from 43 us on it shows at the right end of line N + 1.  An
  earlier photo (`ink_test.asm`) was read as "at the line's START, no step": wrong, or
  at least not what ten bands show.
- **Split screen**: takes effect on the line AFTER the programmed one
  (`split_line_photo.asm`).
- **Soft scroll**: the strip uncovered at the left shows the last character
  the CRTC fetched before the display (not ink 0); "extend border" covers
  16 pixels; a scroll of 15 moves 15 pixels (`hscroll_test.asm`,
  `hscroll2_test.asm`).
- **A palette write** shows from the pixel it lands on, not from the next
  character (`z80_timing.asm`'s stepped edges).
- **DMA**: a LOAD + PAUSE 37 + INT step lasts 39 lines (`dma_step_photo.asm`).
  The sound DMA does **not** change the PSG register the CPU selected
  (`psg_latch_dma.asm`) - a keyboard read during DMA music is safe.
  A channel's INT comes late on the GX4000 (`dmaint_test.asm`, HW-142): an IM 2 handler started from HALT writes about 2 us
  later than konCePCja had it with one channel's instruction on the line, and about 9.2 us later again when another channel
  runs a LOAD first (konCePCja: 1 us).  So a DMA INT's time in the line moves with the tune.  Whether the DMA also stops the
  CPU for that time: `dmastall_test.asm` (HW-146).  konCePCja is patched locally to match (issue #241), the CPU held.
- **Z80 timing**: counted on a GX4000, 200 scan lines of each instruction
  kind gave 708, 255, 220, 304, 193, 193, 375, 193, 375, 173 - the
  documented CPC timings to within one (`z80_count.asm`).

## Input

PSG register 14 through the PPI (`src/kbd.inc`), rows 0-9, active low.  A
GX4000 has no keyboard: pad 1 is row 9, pad 2 row 6 (bit 0 up, 1 down,
2 left, 3 right, 4 fire 2, 5 fire 1).

## Several splits a frame: how late may the next be written?

A split for line N (it shows on N+1) has to be in SPLT and SSA before line N's display ends: the ASIC decides when HCC reaches R1, whatever R2 is (a GX4000, HW-92:
`tools/emutests/split_phase.asm`, R1 40 and 44; AceDL the same; konCePCja with patch 0027).  Later writes are garbage, as in HW-79.

## The sound DMA's REPEAT and LOOP

LOOP goes back to the instruction after REPEAT, and REPEAT n means n passes (a GX4000, HW-104: nine stripes for REPEAT 9; AceDL the same; konCePCja with patches 0028, 0032).

## The split line has 8 bits

A split line n is line n + 256 too.  With 312 lines, SPLT = 55 is also line 311, the frame's last, and a split there wins over R12 / R13: the next frame begins at SSA
(a GX4000, HW-105; konCePCja with patch 0034; AceDL not).  So keep SPLT off from line 256 on if it is 55 (or n + 256 is the last line); other lines do no harm, the
start address is read again after them (the last scene's 34, the board's 23).

## What the registers read back (a GX4000, HW-110)

Sprites, bytes 0 to 3: X low; X high, 2 bits; Y low; Y high, 00 or FF.  Bytes 4 to 7: the same four again, not the magnification.  Palette: green's upper four bits 0.
0x6800 to 0x6807: nothing that makes sense, not what was written.  0x6808 to 0x680F (analogue inputs, nothing there): 3F 3F 3F 3F 3F 00 3F 00.  0x6C00 to 0x6C0F: the
DMA's status all over.  To write, a sprite's bytes 5 to 7 are its magnification again.

## Emulators

- **konCePCja, upstream main with our fixes merged** (`tools/build_konCePCja.sh`):
  the reference - every fact above holds on it, the raster interrupt since our
  patch 0024 (merged upstream).  Unpatched 6.6.0 differs:
  the split one line early, the soft-scroll strip ink 0, a palette write
  per character, a DMA pause one line long, the DMA moving the PSG
  selection.  Driven headless from Python: `tools/emuharness/kcrun.py`.
- **AceDL**: a good second opinion; its raster interrupt comes at the HSYNC, as the
  GX4000's; its soft scroll of 15 moves 14 pixels.
  For anything that writes the split late in a line, ask it and not konCePCja.
- **MAME** (`tools/build_mame.sh`): logic regressions only - several Plus
  details differ from the hardware (it reports one interrupt cause at a
  time; reads through the upper ROM window can return screen RAM).
- **The PicoGX** (a GX4000 save device): needs time between commands -
  it loads its file at power-on and writes the SD card at a stop; never
  issue a command straight after another (`picogx_timing.asm`).

## Sound in the emulator

konCePCja mixes the AY's 16 volumes as a straight line (`subcycle/machine.cpp`,
`accumulate_audio_bulk`), a real AY's steps are about logarithmic.  Its recordings
show timing and pitch, not the noise or the loudness of 4-bit samples, nor the
balance of the voices: calculate those with the table in `poc/music/pack.py`, and
judge them on a GX4000.
