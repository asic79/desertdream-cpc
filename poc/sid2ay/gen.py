#!/usr/bin/env python3
"""Subtunes 1 and 3 of Desert_Dream.sid on the AY, for the test carts
(tools/build_vector.sh tune1 | tune3): with a buzzing bass, and the module's own
samples where the SID does what the AY cannot.  Versions: which notes buzz
(convert.buzzes).  gen.py OUT FIRST 1|3, as poc/music/gen.py."""
import pathlib
import sys

sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(HERE.parent / "music"), str(HERE.parent / "cart")]
import convert  # noqa: E402
import sidlog  # noqa: E402
import pack  # noqa: E402

SID, MOD = ROOT / "amiga/music/Desert_Dream.sid", ROOT / "amiga/music/dsrtdrm3.mod"
SECTIONS = [0, 1209, 2409, 4815, 6005, 7200, 9231, 11520]
PLAIN3 = range(7160, 9231), range(11520, 99999)     # S6 and S8: the buzz covers the melody (HW-18); S6 from 7160, not 7200:
                                                    # the 40 buzz frames before it came in at full scale after the bass's swell
                                                    # and then dropped to the square (the rotozoom, ASiC, 2026-12-21)
# disk 2's ticks where scenes copy the drum volumes themselves, timed (bars, wipe, starfield, logo: music.inc's BARSDMA): the samples
# played there stay one volume a byte, the rest are packed two to a byte (pack.py's raw)
RAW3 = [(0, 4800), (10700, 11800)]
LOOP3 = 1280                                        # the module's end jumps back to its position 36 (module ticks 13057 to 14337):
                                                    # the stream's end goes on 1280 frames back, for ever, under the credits
PAD_DB = 8                                          # the sweet spot on hardware (HW-16)
PAD = 11                                            # the module's sample under the SID's sweeps
PART2 = 9210                                        # (module ticks) the SID's second part starts 5 frames late
# The demo's pictures follow the module (disk 2's ticks: the module's frames); the SID plays each of its notes 9 frames after the
# module's, and from its second part (its frame 9227) 14.  So subtune 3 on the cart starts at the SID's frame 9 and leaves out 5
# of the still frames before that part: the cart's frame t plays the SID's sid3(t), each note on the module's tick.
SIDLAG3, SIDCUT3 = 9, 9222                          # (the SID's frames 9222 to 9226 left out: all voices released, held)


RAM3 = [(4868, 10 ** 6)]                       # 128 KB: disk 2's packed samples from the balls on in the extra RAM, for good,
RAMPG3 = [7, 8, 9]                             # unpacked by the starfield and the cube (stars.asm's sidle) from block 1's pages 7 to 9
LATE3 = (6745, 9000)                           # single cart (DLATE=1): the parts played only from 9000 on into the banks free from 6745
LATEPG3 = [8, 9]                               # (the creature's wait unpacks them: cpart.inc) from block 2's pages 8, 9
RAM1 = [(7700, 8600)]                          # 128 KB: the samples played only here in the extra RAM (unpacked at the start)
BLOCKS1 = [4181]                               # disk 1's blocks from the second: their ticks (intro.asm's NEXTAT): pages of their own; egypt and the ending one physical block in the single cart: no break at 9809


def sid3(t):
    """the SID's frame the cart plays at tick t (subtune 3)"""
    t += SIDLAG3
    return t if t < SIDCUT3 else t + 5


def cart3(f):
    """the cart's tick of the SID's frame f (subtune 3; inside the cut: the frame after it)"""
    return max(0, f - SIDLAG3 if f < SIDCUT3 else max(SIDCUT3 - SIDLAG3, f - SIDLAG3 - 5))


def pads(fr, hits, mod):
    """the module's pad where the SID sweeps: [frame, sample, period, frames, voice]"""
    ev, _ = convert.mod_events(mod)
    at = {}
    for t, _, s, p in ev:
        if s == PAD:
            f = cart3(t + (10 if t < PART2 else 15))
            at[f] = min(p, at.get(f, 9999))             # two at once: the upper one
    out, sweep = [], convert.sweeps(fr, hits)
    for v, q in enumerate(sweep):
        i = 0
        while i < len(fr):
            if i not in q:
                i += 1
                continue
            j = i                                       # a passage: gaps under 8 frames stay in
            while j < len(fr) and any(k in q for k in range(j, j + 8)):
                j += 1
            for f in sorted({i} | {f for f in at if i + 2 < f < j}):
                note = [g for g in at if g <= f + 2]
                end = min([g for g in at if g > f + 2] + [j])
                if note and end - f > 3:
                    out.append([f, PAD, at[max(note)], end - f, v])
            i = j
    return sorted(out)


def tune3(out, first):
    mod = MOD.read_bytes()
    _, length = convert.mod_events(mod)
    length += 9
    fr, hits = sidlog.frames(SID, 3, sid3(length - 1) + 1)
    keep = [sid3(t) for t in range(length)]
    fr, hits = [fr[f] for f in keep], [hits[f] for f in keep]
    pad = pads(fr, hits, mod)
    plain = [range(cart3(r.start), cart3(r.stop)) for r in PLAIN3]
    sect = [cart3(f) for f in SECTIONS]
    pack.write(out, first, [("SID", convert.convert(fr, hits, 1, square=plain, sid=3), pad, PAD_DB),
                            ("PLAIN", convert.convert(fr, hits, 1, square=plain), pad, PAD_DB)], sect, 0, mod, length - LOOP3,
               raw=RAW3, stream_pages=[5, 5], ram=RAM3, ram_pages=RAMPG3, ram_rel=True,
               cart=tuple((lambda n, b=b: __import__("pmap").pg(2, b, n)) for b in (0, 1, 2)),   # (disk 2: the tune block 0's, RAMPG3 1's, LATEPG3 2's)
               **(dict(late=LATE3, late_pages=LATEPG3) if __import__("os").environ.get("DLATE") == "1" else {}))
    print(f"  subtune 3: {length} frames; the pad {len(pad)} times, {sum(p[3] for p in pad)} frames")


# subtune 1 = dsrtdrmt1.mod, on the module's timeline, which the demo's pictures follow
# but for its pauses (PAUSES):
# the SID plays the run of the KEFRENS letters slower and a second time backwards,
# breaks its speech up differently and leaves out a 320 tick pattern before the crash
MOD1 = ROOT / "amiga/music/dsrtdrmt1.mod"
LOOP1 = 0
TRILL = range(10452, 11112)                         # (the SID's frames) two voices, each on two notes in turn, 4 frames a note
RUN, AFTER, SPEECH, BREAK, DRUMS, CRASH, END = 321, 366, 8260, 8578, 11167, 11807, 12654    # (the module stops there)
# The demo's own player holds a row with a pause (EEx) for x rows, ProTracker for x + 1: a row
# less at each, or the launch of the melon comes 61 frames before its crash.  Frames of the
# module left out, (where, how many): three pauses before the speech (18, but the recording's
# clock, 50 for the Amiga's 49.92 frames, is 11 ahead by there), nine in it, two later on
PAUSES = [(8253, 7), (8506, 54), (9318, 5), (10841, 6)]


def ours(t):
    """a frame of the module's timeline on the demo's"""
    return t - sum(min(max(t - a, 0), n) for a, n in PAUSES)


LENGTH1 = ours(END)
SECTIONS1 = [ours(t) for t in (0, 366, 1138, 4722, 7602, BREAK, 9323, 10847)]
# the module's held sounds where the SID rings, at its notes: the bridge's chords (C, F, E,
# C); the crash the tune ends in, fading
HELD1 = [(7712, 9, 428, 50, 0), (7762, 9, 320, 160, 0), (7922, 9, 339, 160, 0), (8082, 9, 428, 171, 0),
         (ours(CRASH) + 1, (12, 260), 640, 260, 1)]
DB1 = {9: -4, 11: 2, 12: -6}                        # all about as loud as subtune 3's pad, the crash more


def speech():
    """samples 17-20, each cut off and said again at volume 16 (the last at 8 too)"""
    out, t = [], ours(SPEECH)
    for s in (17, 18, 19, 20):
        for n, vol in ((24, 64), (30, 16), (36, 8))[:3 if s == 20 else 2]:
            out.append((t, s if vol == 64 else (s, n, vol / 64), 285, n, 0))
            t += n
    return out


def amiga(fr, hits):
    """the SID's frames on the module's timeline, less its PAUSES"""
    at = [4 + t if t < 20 else 3 + t for t in range(RUN)]
    at += [324 + i for i in range(AFTER - RUN)]         # (the run: below)
    at += [t + 260 for t in range(AFTER, SPEECH)]
    at += [8496 + i % 24 for i in range(BREAK - SPEECH)]    # the chord holds under the speech
    at += [t + 264 for t in range(BREAK, DRUMS)]
    at += [*range(11431, 11751)] * 2
    at += [min(11751 + i, len(fr) - 1) for i in range(END - CRASH)]
    out, hit = [bytearray(fr[i]) for i in at], [hits[i] for i in at]
    # seven notes, one a letter, 6 frames each: the SID's second run has all seven, upwards
    for t in range(RUN, AFTER):
        k = min((t - RUN) // 6, 6)
        i = t - RUN - 6 * k
        src = 618 - 8 * k + i
        out[t][:14] = fr[src][:14]
        hit[t] = hits[src] & 3 | hits[at[t]] & 4
        if not i:                                       # its first frame still has the note before
            for v in (0, 7):
                out[t][v:v + 2] = out[t - 1][v:v + 2]
    assert len(out) == END
    keep = [t for t in range(len(out)) if not any(a <= t < a + n for a, n in PAUSES)]
    return [type(fr[0])(out[t]) for t in keep], [hit[t] for t in keep]


def slower(fr, frames, n, voices=(1, 2)):
    """the trill with n frames a note for its 4: each note's own frames, the last held"""
    out, a = [bytearray(z) for z in fr], frames[0]
    for i in frames:
        k, at = divmod(i - a, n)
        for v in voices:
            out[i][7 * v:7 * v + 2] = bytes(fr[a + 4 * k + min(at, 3)][7 * v:7 * v + 2])
    return [type(z)(o) for z, o in zip(fr, out)]


def launch(ay, fr, hits):
    """the fast low notes from the melon's launch to the rising sound: the SID has each for 3 of its 5 frames, the AY had 2, under two
    drums' noise.  Here 4, and the noise two steps (6 dB) lower (HW-103)"""
    a = ours(BREAK)
    for s, e, _ in convert.notes(fr, hits)[0]:
        if not a <= s < ours(9058) or e - s != 5:
            continue
        for i, vol in zip(range(s + 1, e), (13, 15, 14, 13)):
            r = ay[i]
            r[:2] = ay[s + 2][:2]
            r[7], r[8] = r[7] & ~1, vol
    for i in range(a + 5, ours(9058)):
        for v in (1, 2):
            if ay[i][7] >> v & 1:
                ay[i][8 + v] = max(0, ay[i][8 + v] - 2)
    return ay


def tune1(out, first):
    mod = MOD1.read_bytes()
    fr, hits = sidlog.frames(SID, 1, 12292)    # (there it starts again)
    drums = sorted(HELD1 + speech(), key=lambda d: d[0])
    ours_ = amiga(slower(fr, TRILL, 6), hits)
    # the melody as pulses by the sound DMA (HW-116)
    pack.write(out, first, [("T1", launch(convert.convert(*ours_, 0, None, (), True, sid=3), *ours_), drums, DB1)], SECTIONS1, LOOP1, mod, raw=[], stream_pages=4,
               blocks=BLOCKS1, ram=RAM1, cart=(__import__("pmap").tpg,) * 3)   # (disk 1: its tune's pages, the cart's)
    print(f"  subtune 1: {LENGTH1} frames")


if __name__ == "__main__":
    {"1": tune1, "3": tune3}[sys.argv[3]](pathlib.Path(sys.argv[1]), int(sys.argv[2]))
