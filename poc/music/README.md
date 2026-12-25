# Music player

- `music.inc`: once a frame in the interrupt: the AY's changed registers, and
  sampled drums by the sound DMA (15.6 kHz, one LOAD a scan line, on any of the three
  channels; the CPU only refills the lists).  About 0.6 ms a frame, 2-3 ms while a
  sample plays.
- `pack.py`: any tune as AY registers a frame -> the player's streams, with sections
  and several versions; the samples as they come, not amplified (LV3; a loop by
  a mode's dB, decided for the pad of subtune 3), one-shot
  or looped (a quiet loop is centred on the AY's fine steps, without error feedback:
  else it hisses, HW-13).
- `gen.py`: "Checknobankh", the music of the demo's part 2 (after the desert), from
  `dsrtdrm2-ay.ym` (Targhan's AY version, not in this repository); heard over the desert in `build/vector.cpr`.  On the AY
  alone, decided on a GX4000 (docs/HWTESTS.md, HW-6).
- `tools/test_music.py [vector|tune1|tune3]`: every frame of every version.
- Not to repeat: a sampled bass at pitches derived from the AY's tone periods was
  entirely out of tune.  A bass would need the notes of the module itself.
- Part 2's voices (`gen.py`, HW-84, HW-95): each is sung on one note by a machine, in the module's key, D; the AY version is in E.  So they are played a tone higher, HUMANOID on F2,
  REVOLUTION on D2 and E2; 12 dB louder with a soft limit; the music 3 of the AY's steps lower meanwhile (HW-117 chose that of three), and never silent: where the module
  has four slow rows under the first REVOLUTION, the AY is not stretched, its bass goes round under the voice and it goes on in time.
- `MUSWAS`: the mixer and volumes are written only when they change (part 2): about 0.07 ms a frame less.
  The voices are on channel B, in the middle (HW-100); what the tune has there changes places with the quietest channel meanwhile.
- `SIDV`: a voice of pulses by the second DMA channel, the Atari ST's "SID voice": REPEAT, 4 x (LOAD volume, PAUSE, LOAD 0, PAUSE), LOOP: four waves, some a scan line
  longer, so the pitch is exact.  Chosen for the melody of subtunes 1 and 3 (HW-116), with the SID's own widths, which the stream has in its bit 14; 0.04 to 0.12 ms a frame more.
  Its list lies in channel C's drum lists, that channel can have no samples then; or where `SIDLIST` says.  Figures of the bass, tried first, in docs/BOARD.md.
- `tools/build_vector.sh voices` -> `build/voices.cpr`: part 2's voices with the music at three levels under them (HW-117).
