#!/usr/bin/env python3
"""Checknobankh, the AY version, for the player (music.inc): gen.py OUT FIRST
writes OUT/mtables.inc and the pages from FIRST on (pack.py).  On the AY alone:
the sampled drums tried with it were the second choice (docs/HWTESTS.md, HW-6).
gen.py OUT FIRST part2: for the demo's part 2, put into the module's order and time, from its tick 0 on, and with what the
module says: "HUMANOID" and "REVOLUTION".
"""
import math
import pathlib
import struct
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import pack  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
YM = ROOT / "cache/ref/dsrtdrm2-ay.ym6"             # amiga/music/dsrtdrm2-ay.ym unpacked (LHA)
MOD = ROOT / "amiga/music/dsrtdrm2.mod"
START, LOOP = 1860, 18                              # the PoC begins where the drums come in


def load_ym():
    if not YM.exists():
        import subprocess
        YM.parent.mkdir(parents=True, exist_ok=True)
        YM.write_bytes(subprocess.run(["7z", "x", "-so", str(ROOT / "amiga/music/dsrtdrm2-ay.ym")], check=True, capture_output=True).stdout)
    d = YM.read_bytes()
    n, = struct.unpack(">I", d[12:16])
    assert d[:4] == b"YM6!" and struct.unpack(">IHIHIH", d[16:34])[:4] == (1, 0, 2000000, 50)
    p = 34
    for _ in range(3):
        p = d.index(b"\0", p) + 1
    regs = [d[p + r * n:p + (r + 1) * n] for r in range(16)]
    out = []
    for f in range(n):
        v = [r[f] for r in regs[:14]]
        tone = [v[2 * c] | v[2 * c + 1] << 8 for c in range(3)]
        ay = []                                     # a 2 MHz chip's periods for 1 MHz
        for c in range(3):
            t = (tone[c] + 1) // 2
            ay += [t & 255, t >> 8]
        env = v[11] | v[12] << 8
        e = max(1, (env + 1) // 2) if env else 0
        assert e < 256
        ay += [(v[6] + 1) // 2, v[7] & 0x3F, v[8] & 31, v[9] & 31, v[10] & 31, e, v[13]]
        out.append(ay)
    return out


# ---- part 2.  The scenes keep the module's time, so the tune must too: module ticks, 0 = its start
LAST = 12844                                        # its end
SECTIONS2 = [0, 583, 1430, 3050, 4940, 6330, 9950, 12180]         # to listen from
# The AY version is another arrangement: a pattern less before the breakdown (the module's 15 and 6 are nearly the same), one less of
# two equal ones near the end, no slower rows where "REVOLUTION" is said, 13 frames more in the opening.  (It was recorded in an
# emulator: from 11640 on it is the tune from its start again.)  From tick, to AY frame:
REMIX = [(0, 18), (1498, 1529), (3802, 3449), (6442, 6089), (6523, 6137), (11131, 10361), (12283, 11513)]
# The module has four slow rows here, 81 ticks for 48.  Stretched like that the AY seemed to drag behind the voice (HW-95): it keeps its speed,
# is silent while REVOLUTION is said, and goes on so that it is in time again.  From, to, AY frame:
BREAK = [(6442, 6453, 6089), (6453, 6497, None), (6497, 6523, 6111)]
# ... or it plays on: its bass goes round under the voice; the beat that is three frames short is where the voice begins
ON = [(6442, 6453, 6089), (6453, 6463, 6103), (6463, 6487, 6089), (6487, 6497, 6089), (6497, 6523, 6111)]
OVER, KICKS = 11640, [(12423, 14), (12441, 13), (12459, 11)]        # then silence, but for the module's last kicks: tick, volume
# What is said.  Each voice is sung on one note, by a machine: at the module's periods HUMANOID (404) on 79.25 Hz, D#2 + 32 cents, REVOLUTION (170) on
# 65.9, then 73.63, C2 and D2.  The module is in D, the AY version in E: a tone higher, and so must they be (HW-95): to F2 and E2 of the AY.
MAN, REV = 404 * 79.25 / 87.31, 170 * 73.63 / 82.41                     # their periods here
VOICES = [(3370, 1, MAN), (6453, 2, REV), (7819, 3, MAN), (12591, 2, REV)]      # tick, sound, period
LOUDER = 12                                         # dB, what would go over the top is pressed together: HW-84, HW-95
UNDER = 7                                           # so many of the AY's steps (3 dB each) less for the music meanwhile
MED = 3                                             # the one chosen on the hardware (HW-117): only so many less, and the music never silent


def louder(x):
    """the voice near full scale all along: LOUDER, above the knee softly bent"""
    g, knee = 10 ** (LOUDER / 20) * 127 / max(map(abs, x)), 64
    return [math.copysign(v if v < knee else knee + (126 - knee) * math.tanh((v - knee) / (126 - knee)), s) for s in x for v in [abs(s) * g]]


def under(ay, f, n, by=UNDER):
    """the music lower from frame f on, for n frames"""
    for i in range(f, f + n) if by else ():
        v = ay[i]
        for c in (8, 9, 10):
            v[c] = max(0, (13 if v[c] > 15 else v[c]) - by)         # (an envelope: its channel's tone instead)


def centre(ay, c, f, n):
    """what is on channel B changes places with channel c, from frame f on, for n frames: the voices are in the middle (HW-100)"""
    for v in ay[f:f + n]:
        v[2], v[3], v[2 * c], v[2 * c + 1] = v[2 * c], v[2 * c + 1], v[2], v[3]
        v[9], v[8 + c] = v[8 + c], v[9]
        b, o = v[7] >> 1 & 9, v[7] >> c & 9
        v[7] = v[7] & ~(9 << 1 | 9 << c) | b << c | o << 1


def voices(mod):
    """1: "HUMANOID" (sample 5).  2: "REVOLUTION" (sample 6), that begins lower, at 190 / 170 of its period, and slides up to 170 in its second row.
    3: 1 as the module has it the second time, each row's volume going down (there from 64 to 24, here only to 40: it was lost)"""
    man, rev = pack.sample(mod, 5), pack.sample(mod, 6)
    out, at, rate = [], 0.0, pack.PAL / REV
    while at < len(rev) - 1:
        k = int(at)
        out.append(rev[k] + (rev[k + 1] - rev[k]) * (at - k))
        t = len(out) / rate * 50
        at += 170 / (190 if t < 12 else 174 if t < 13 else 170)
    tick = pack.PAL / MAN / 50
    man, out = louder(man), louder(out)
    return {1: man, 2: out, 3: [v * (1 - int(i / tick) % 6 / 13) for i, v in enumerate(man)]}


def source(t, gap=BREAK):
    """the AY frame for the module's tick t, or None"""
    for a, b, f in gap:
        if a <= t < b:
            return None if f is None else f + t - a
    a, f = [r for r in REMIX if r[0] <= t][-1]
    return f + t - a if f + t - a < OVER else None


def remix(ay, gap=BREAK):
    """-> the tune in the module's time, tick 0 at LOOP"""
    shapes, now = [], 0                             # the envelope's shape in each frame
    for v in ay:
        now = v[12] if v[12] != 255 else now
        shapes.append(now)
    out, before = [list(v) for v in ay[:LOOP]], LOOP - 1
    for t in range(LAST):
        f = source(t, gap)
        if f is None:
            v = out[-1][:8] + [0, 0, 0] + out[-1][11:12] + [255]
            for at, vol in KICKS:
                if at <= t < at + 6:
                    k = ay[REMIX[-1][1] + t - at]   # (the AY version's own)
                    v = k[:2] + v[2:6] + [k[6], 0x3F & ~(k[7] & 9 ^ 9), vol, 0, 0, v[11], 255]
        else:
            v = list(ay[f])
            if f == before:
                v[12] = 255                         # (held: the envelope does not start again)
            elif f != before + 1 and v[12] == 255 and shapes[f] != shapes[before]:
                v[12] = shapes[f]
            before = f
        out.append(v)
    return out


def notes(mod):
    """the module's: [(tick, channel, sample, period)]"""
    order, t, speed, pos, row, now, out = mod[952:952 + mod[950]], 0, 6, 0, 0, [0] * 4, []
    while pos < len(order):
        to, more = None, 1
        for c in range(4):
            a, b, x, y = mod[1084 + order[pos] * 1024 + row * 16 + c * 4:][:4]
            s, p, e = a & 0xF0 | x >> 4, (a & 15) << 8 | b, x & 15
            speed = y if e == 15 and 0 < y < 32 else speed
            more = 1 + (y & 15) if e == 14 and y >> 4 == 14 else more       # (a row held for so many more)
            to = (pos + 1, (y >> 4) * 10 + (y & 15)) if e == 13 else (y, 0) if e == 11 else to
            now[c] = s or now[c]
            if p and e not in (3, 5):
                out.append((t, c, now[c], p))
        t += speed * more
        if to and to[0] <= pos:
            break
        pos, row = to or ((pos, row + 1) if row < 63 else (pos + 1, 0))
    return out


def sung(sounds, by=UNDER, gap=BREAK):
    """the tune and what is said in it; the music `by` steps lower meanwhile"""
    ay, said = remix(load_ym(), gap), []
    for t, s, p in VOICES:                          # instead of the channel that is quietest meanwhile, but in the middle
        f, n = t + LOOP, pack.lengths(sounds, s, p)[0]
        c = min(range(3), key=lambda c: sum(16 if v[8 + c] > 15 else v[8 + c] for v in ay[f:f + n]))
        if c != 1:
            centre(ay, c, f, n)
        said.append((f, s, p, n, 1))
        under(ay, f, n, by)
    print("  said:", [(f - LOOP, s, n, "ABC"[c]) for f, s, _, n, c in said])
    return ay, said


def part2(out, first):
    sounds = voices(MOD.read_bytes())
    pack.write(out, first, [("AY", *sung(sounds, MED, ON), 0)], [s + LOOP for s in SECTIONS2], LOOP, sounds, raw=[], share=True)


def compare(out, first):
    """the music under the voices: as in the demo, less low, not lower at all and never silent; each section just before a voice"""
    sounds = voices(MOD.read_bytes())
    kinds = [("SOFT", UNDER, BREAK), ("MED", MED, ON), ("FULL", 0, ON)]
    pack.write(out, first, [(name, *sung(sounds, by, gap), 0) for name, by, gap in kinds], [t + LOOP - 150 for t, _, _ in VOICES], LOOP, sounds, raw=[])


if __name__ == "__main__" and sys.argv[3:] == ["part2"]:
    part2(pathlib.Path(sys.argv[1]), int(sys.argv[2]))
elif __name__ == "__main__" and sys.argv[3:] == ["voices"]:
    compare(pathlib.Path(sys.argv[1]), int(sys.argv[2]))
elif __name__ == "__main__":
    pack.write(pathlib.Path(sys.argv[1]), int(sys.argv[2]), [("AY", load_ym(), [], 0)], [START, LOOP], LOOP, MOD.read_bytes())
