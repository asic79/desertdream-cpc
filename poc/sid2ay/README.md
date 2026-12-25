# SID to AY

`Desert_Dream.sid` (not in this repository), the C64 conversion of the demo's modules, for the
CPC's AY: subtune 3 (= `dsrtdrm3.mod`, 4:46) and subtune 1 (= `dsrtdrmt1.mod`, 4:13).
`tools/build_vector.sh tunes` -> `build/tunes.xpr`, both (docs/HWTESTS.md); `tune1`,
`tune3` -> a .cpr each.

- `sidlog.py`: runs the C64's own player in a small 6502 emulator, logs the SID's
  registers a frame.
- `convert.py`: the AY's registers from them: the SID's envelopes simulated, times the
  waveform's loudness, times what the filter leaves.
- The buzz: the bass by the AY's hardware envelope (up to 25 cents off, its steps are
  coarse), whole notes at a time, on whichever voice has the bass.  The envelope alone:
  with the square of the same channel the two cancel at random (HW-17).
- The versions now: subtune 3 as chosen (BUZZ1), without the buzz in
  S6 and S8, or with it throughout; subtune 1 without a buzz, its two-note
  trill before the missiles at 6 frames a note (the SID: 4, harsh).  Tried there and
  turned down by ear (HW-28): the notes held on the AY, the module's own samples.
- Left out: the sync / ring sweeps; the module's own held sounds play there, sampled,
  at the module's notes.  Changed: a kick's falling tone is a short thump without a
  note of its own.  Both were out of tune as AY squares (HW-9).
- `gen.py`: the versions, where which sample plays, how loud.  A quiet sample: + 8 dB
  (HW-16).  Subtune 1's speech (samples 17-20) is the module's, the SID has it too.
- Subtune 1 follows the module's timeline, not the SID's (`gen.amiga`): the demo's pictures
  do too.  The SID plays the run of the KEFRENS letters slower and again backwards (5.2 s
  more), each part of the speech once (the module: cut off and repeated, quieter), and
  leaves out 320 ticks before the last crash.  Elsewhere the two agree tick for tick.
- Its pauses are the demo's (`PAUSES`): a row with EEx lasts x rows in the demo's own player, x + 1
  in ProTracker.  Measured on cache/ref/desert-dream-amiga.mkv, tick = (seconds - 37.28) * 50 +
  321, with the Amiga's 49.92 frames a second: from the cut past Kefren to the melon's launch 1226
  ticks, to the flash at 246 s 2262, to the last crash 962; so calculated 1226, 2262, 961.5, with
  the module's own pauses 1298, 2273, 961.5.  Now the launch is on the crash (8517), the
  blast on the end of the rising sound (8997).
- The melody (the third voice, pulse and sawtooth from 180 Hz on) is a pulse of the SID's own width by the sound DMA in both tunes (poc/music, `SIDV`); subtune 3's bass still buzzes.
- The player and the data format: `poc/music`.
- The fast low notes from the melon's launch on (`gen.launch`): heard 4 of their 5 frames instead of 2, the drums' noise 6 dB lower (HW-103).
