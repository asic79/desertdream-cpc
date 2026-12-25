# Emulator patches

The emulators live in `tools/emu/` (git-ignored: ~3 GB of third-party source
and binaries).  Our fixes went upstream as issues and pull requests; this folder keeps
the record of what was found (FINDINGS.md) and the options they added.

## konCePCja (upstream https://github.com/ikari-pl/konCePCja)

    tools/build_konCePCja.sh          (clones our fork, https://github.com/asic79/konCePCja,
                                       at the commit the project was checked with, builds it)

Since 2026-12-24 the demo is checked with the fork's master: upstream master plus our fixes still in review, one commit each
(PR #255 sprite-RAM writes lose the shown pixel, #257 the sound DMA reads RAM, #259 sprite Y is the CRTC frame line, #264 a fast
batch exit leaves its last cell to the per-cycle tier, #265 breakpoints keep the fast tier).  The fork's KNOWN-LIMITATIONS.md
says what still differs from a GX4000.  Every earlier patch of ours (0001-0035, 0039, 0040) is merged upstream; the local
test aids (0037, 0038, 0041) are no longer used.  The patch files themselves are not in this repository; the fixes are upstream.
FINDINGS.md lists every discrepancy found, with its issue and pull request.

### Options from our patches, all upstream now (`-O section.key=value`)

- `system.ram_fill=0|<byte>|aa55|rand:<seed>` (0008): RAM contents at power-on.
  Default 0 (konCePCja's own behaviour).  Use a non-zero fill to catch code
  that reads RAM it never wrote.  NOTE: before 0014 the fill never reached
  the CPU (it ran on zeroed RAM whatever the option said) - konCePCja runs
  with ram_fill before 0014 tested zero RAM only.
- ram_fill reaches the CPU (0014): the fill is copied into the sub-cycle
  machine's own RAM (base 64K + expansion) at reset and when the machine is
  built.  Tested with `tools/emutests/poweron_ram.asm` (fills 0, 0xFF, aa55,
  rand:7 on the fast and faithful tiers).
- PicoGX write mode (0015): a command sequence's own reads (#133C, #25C4,
  the command) are not stored - held, and stored only if the sequence
  breaks.  Matches the real device: the timing cart's save from konCePCja
  is byte-identical to the owner's GX4000 + PicoGX .SAV.
- PicoGX busy (0016): after the stop that commits a write the device takes
  no command for `system.picogx_busy_ms` (default 100; frames of 20 ms) and
  serves the ROM - a real PicoGX ignored a READ issued straight after the
  commit.  The true duration is unmeasured.  Memory blob v3.
- Watchpoint stops finish their instruction (0017): a watch / I/O hit used
  to stop mid-instruction - memory without the write that stopped it, PC
  already past the instruction, an LDIR's BC / DE stale.  Checked with six
  store forms on both tiers (tools/emutests/wp_test.asm).
- `system.ram_fill=sparse:<seed>[:<per mille>]` (0018): scattered set bits
  (default 2% of bits), the power-on RAM photographed on a GX4000 (docs/CPC-PLUS-NOTES.md).
- Palette page timing (0019): a palette write through the ASIC page lands
  one T-state after an ink OUT would (the fast path had them equal).
- Tests only (0020, 0021): DCSR bit 7 read after the acknowledge (latched
  there, per the ASIC specification); the soft-scroll edge shows the
  prefetched character, not palette entry 0.
- Lint only (0022, 0023): clang-tidy / clang-format for the PicoGX and
  ram_fill code (no behaviour change).
- `asic.dma_psg_restore=0|1` (0009, default 1 since 0012): after each DMA LOAD
  the ASIC latches the CPU's PSG register again.  A GX4000 does (docs/CPC-PLUS-NOTES.md;
  `tools/emutests/psg_latch_dma.asm`); 0 restores konCePCja's old behaviour,
  under which a keyboard read during DMA music read phantom keys.
- DMA PAUSE length (0012): the line a pause runs out on fetches the next
  instruction - a LOAD + PAUSE 37 + INT step is 39 lines, as a GX4000 shows
  (`tools/emutests/dma_step_photo.asm`; before: 40).
- Snapshots (0010): `.SNA` files carry a `KCDV` chunk after the RAM dump -
  konCePCja's whole-board device state (Plus ASIC, sprites, DMA, lock, RMR2,
  cartridge mapping).  A Plus cartridge restores exactly (tested: identical
  RAM and frame CRC 500 frames after a reload).  Other emulators skip it.
- `CPC+` chunk (0011): the standard Plus chunk too (cpcwiki / cpctech SNA
  layout, as libretro-cap32 implements it), written before `KCDV`; read when
  a file has no `KCDV` (e.g. from another emulator).  Tested: konCePCja
  resumes a CPC+-only file on the same pass and frame; AceDL opens it (with
  the cartridge) and resumes with the same picture.
- Palette at the pixel (0013): a Plus palette or ink write shows from the
  pixel it lands on (4 pixels into the character on screen for an ink OUT),
  not from the next character - the stepped edges a GX4000 shows.  Both run tiers agree;
  a program writing its inks in the border renders exactly as before.
