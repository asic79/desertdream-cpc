"""SID registers (sidlog.py) -> AY registers, a frame at a time.

Each voice becomes the AY channel of the same number.  The volume is the SID's
envelope generator (simulated), times the waveform's loudness, times what the
filter leaves.  What the AY has not:
- sync / ring modulation: a resonance sweeping over the bass note, this tune's
  stand-in for the module's pad.  Left out (a tone in its place is a beep held
  through the tune, HW-9); the pad itself can play there, as a sample;
- a drum's falling tone: on the SID it ends on a soft low triangle, the same
  notes in every key.  As an AY square that is a note out of tune -> a thump:
  THUMP, falling without a stop and gone in six frames;
- noise at several pitches: one generator, the loudest voice sets it;
- pulse widths: only their loudness.
buzz=True plays the bass notes of voice 1 with the hardware envelope.
"""
import math

CLK = 985248
AY = 1_000_000
DAC = [0, .0100, .0145, .0211, .0307, .0455, .0645, .1074, .1266, .2050, .2922, .3728, .4925, .6353, .8056, 1]
RATE = [9, 32, 63, 95, 149, 220, 267, 313, 392, 977, 1954, 3126, 3907, 11720, 19532, 31251]   # cycles a step
FRAME = 312 * 63
THUMP = ((400, 1), (480, .9), (560, .75), (640, .55), (720, .35), (800, .2))     # period, loudness


class Env:
    def __init__(self):
        self.level, self.state, self.rest = 0, "r", 0

    def run(self, ad, sr, cycles):
        """-> the mean level over the time"""
        t, area = -self.rest, 0.0
        while True:
            if self.state == "a":
                p = RATE[ad >> 4]
            else:
                lv = self.level
                if lv == 0 or (self.state == "d" and lv <= (sr >> 4) * 17):
                    area += max(0, cycles - t) * lv
                    self.rest = 0
                    return area / cycles
                k = 1 if lv > 93 else 2 if lv > 54 else 4 if lv > 26 else 8 if lv > 14 else 16 if lv > 6 else 30
                p = RATE[ad & 15 if self.state == "d" else sr & 15] * k
            if t + p > cycles:
                area += (cycles - max(0, t)) * self.level
                self.rest = cycles - t
                return area / cycles
            area += (t + p - max(0, t)) * self.level if t + p > 0 else 0
            t += p
            self.level += 1 if self.state == "a" else -1
            if self.state == "a" and self.level >= 255:
                self.level, self.state = 255, "d"


def hz(z, v):
    return (z[7 * v] | z[7 * v + 1] << 8) * CLK / (1 << 24)


def notes(fr, hits):
    """per voice the notes: [start, end, is a drum]"""
    out = []
    for v in range(3):
        on = [i for i, h in enumerate(hits) if h >> v & 1]
        res = []
        for a, b in zip(on, on[1:] + [len(fr)]):
            body = [(fr[i][7 * v + 4], hz(fr[i], v)) for i in range(a, b) if not fr[i][7 * v + 4] & 8 and fr[i][7 * v + 4] & 0xF0 and fr[i][7 * v + 4] & 1 or i <= a + 5 and i > a]
            noise = sum(1 for c, _ in body if c & 0x80)
            tone = [f for c, f in body if c & 0x70 and not c & 0x80][:4]
            fall = len(tone) >= 3 and tone[0] > tone[1] * 1.3 and tone[1] > tone[2] * 1.3
            fall |= noise and len(tone) >= 2 and 1.5 < tone[0] / max(1, tone[1]) < 1.7     # a kick cut short
            res.append([a, b, bool(fall) or (noise >= 2 and noise * 2 > len(body))])
        out.append(res)
    return out


def sweeps(fr, hits):
    """per voice the frames of notes with sync and ring modulation"""
    out = []
    for v, ns in enumerate(notes(fr, hits)):
        q = set()
        for a, b, _ in ns:
            if any(fr[i][7 * v + 4] & 6 and fr[i][7 * v + 4] & 0x10 for i in range(a, b)):
                q.update(range(a, b))
        out.append(q)
    return out


def levels(fr, hits, v):
    """a voice's envelope, 0..1, frame by frame"""
    e, out, o = Env(), [], 7 * v
    for z, hit in zip(fr, hits):
        if hit >> v & 1 or (z[o + 4] & 1 and e.state == "r"):
            e.state = "a"
        elif not z[o + 4] & 1:
            e.state = "r"
        out.append(e.run(z[o + 5], z[o + 6], FRAME) / 255 * (z[24] & 15) / 15)
    return out


def buzzes(fr, hits, how, voices=(0,), held=False):
    """the frames played by the AY's envelope, {frame: voice}.  how: 1 = a low pulse,
    frame by frame; 2 = whole notes or not at all, none with the SID's sawtooth in it;
    3 = those too.  voices: where the bass may be, the first that has one gets the
    envelope.  held: a note sounds on after its gate, and
    buzzes only if it is heard for 3 frames.  -> and the short tails after
    them that stay silent, {(frame, voice)}"""
    on, tail = {}, set()
    for v in voices:
        o, lev = 7 * v + 4, levels(fr, hits, v)
        for a, b, drum in notes(fr, hits)[v]:
            if drum:
                continue
            w = {i: fr[i][o] >> 4 & 7 for i in range(a, b) if fr[i][o] & 0x70 and not fr[i][o] & 0x88}
            if how == 1:
                on.update((i, v) for i in w if w[i] in (4, 5) and hz(fr[i], v) < 140 and (fr[i][o] & 1 or w[i] == 5))
                continue
            q = [i for i in w if held or fr[i][o] & 1 or w[i] == 5]
            gate = max([i for i in q if fr[i][o] & 1], default=a)
            if not held and sum(1 for i in w if i > gate) < 4:  # let go: a frame or two, too short to hear as a note
                q = [i for i in q if i <= gate]
            if len(q) < 2 or any(hz(fr[i], v) >= 180 or w[i] not in ((4, 5), (2, 4, 5))[how == 3] for i in q):
                continue
            if any(i in on for i in q) or held and sum(lev[i] > .2 for i in q) < 3:
                continue
            on.update((i, v) for i in q)
            rest = [i for i in w if i > q[-1]]
            if len(rest) < 4:
                tail.update((i, v) for i in rest)
    return on, tail


def punches(fr, hits):
    """a bass note that starts as a kick (a click, 165 and 131 Hz, then its own pitch):
    {(frame, voice): the note's own pitch} for those first frames"""
    out = {}
    for v, ns in enumerate(notes(fr, hits)):
        o = 7 * v + 4
        for a, b, drum in ns:
            w = [i for i in range(a, b) if fr[i][o] & 0x70 and not fr[i][o] & 0x88]
            f = [hz(fr[i], v) for i in w]
            if not drum and len(f) > 4 and fr[a + 1][o] & 0x80 and 155 < f[0] < 175 and f[2] < 100:
                out.update(((i, v), f[2]) for i, x in zip(w[:2], f) if x > f[2] * 1.3)
    return out


def filter_gain(z, v, f, noise):
    if not z[23] >> v & 1 or not z[24] & 0x70:
        return 1.0
    fc = 30 + 6.1 * (z[22] << 3 | z[21] & 7)            # the 8580's, about
    if noise:
        band = f * 8
        return min(1.0, math.sqrt(fc / band)) if band else 0
    if not z[24] & 0x10:
        return 0.8
    a = b = 0
    for n in range(1, 24, 2):
        a += 1 / n ** 2
        b += 1 / n ** 2 / (1 + (n * f / fc) ** 4)
    return math.sqrt(b / a)


def convert(fr, hits, buzz=0, mute=None, voices=(0,), held=False, square=(), sid=0):
    """-> frames of [R0..R10, R11, R13 (255 = leave it), a pulse's lines], as poc/music streams them;
    buzz: see buzzes(), 0 = none; mute(frame, voice) silences a voice;
    square: frame ranges where the bass is a plain square all the same;
    sid: a voice as pulses by the sound DMA (SIDV in poc/music/music.inc: the volume + 32, and the
    lines that are high): the bass, 1 with the SID's own widths, 2 from 50 to 15 % and back, 1.3 s; 3 the
    melody, the third voice's, else the second's, its own widths"""
    low, tail = buzzes(fr, hits, buzz, voices, held) if buzz else ({}, ())
    low = {i: v for i, v in low.items() if not any(i in r for r in square)}
    punch = punches(fr, hits) if held else {}
    env = [Env() for _ in range(3)]
    isdrum, sweep = [set() for _ in range(3)], sweeps(fr, hits)
    for v, ns in enumerate(notes(fr, hits)):
        for a, b, d in ns:
            if d:
                isdrum[v].update(range(a, b))
    regs, out, fall = [0] * 11 + [0, 255, 4], [], [0] * 3
    buzzing = None
    for i, z in enumerate(fr):
        tone, noise, vol, npitch = [False] * 3, [False] * 3, [0] * 3, []
        shape, now = 255, None
        for v in range(3):
            o = 7 * v
            c, f, e = z[o + 4], punch.get((i, v)) or hz(z, v), env[v]
            if hits[i] >> v & 1:
                e.state = "a"
            elif c & 1 and e.state == "r":
                e.state = "a"
            elif not c & 1:
                e.state = "r"
            lev = e.run(z[o + 5], z[o + 6], FRAME) / 255 * (z[24] & 15) / 15
            if hits[i] >> v & 1:
                fall[v] = 0
            if c & 8 or not c & 0xF0 or f < 16 or lev < .008 or i in sweep[v] or (i, v) in tail or (mute and mute(i, v)):
                continue
            if c & 0x80:
                amp = lev * .75 * filter_gain(z, v, f, True)
                amp *= min(1, f * 16 / (AY / 16 / 31))  # a rumble lower than the AY's lowest: not a hiss
                noise[v] = True
                npitch.append((amp, max(1, min(31, round(AY / 16 / (f * 16))))))
            else:
                w = c >> 4 & 7
                d = ((z[o + 2] | z[o + 3] << 8) & 0xFFF) / 4096
                amp = {1: .62, 2: .62, 3: .5, 4: max(.35, 2 * math.sqrt(max(0, d * (1 - d)))), 5: .7, 6: .6, 7: .5}[w]
                amp *= lev * filter_gain(z, v, f, False)
                period = max(1, min(4095, round(AY / 16 / f)))
                if i in isdrum[v]:
                    if fall[v] == len(THUMP):
                        continue
                    period, loud = THUMP[fall[v]]
                    amp, fall[v] = lev * loud, fall[v] + 1
                tone[v] = True
                if low.get(i) == v and lev <= .2 and held:
                    continue
                if low.get(i) == v and lev > .2:
                    now = v
                    regs[11] = round(AY / 256 / f)
                    period = regs[11] * 16              # (the square's, silent)
                    if buzzing != v or hits[i - 1] >> v & 1 or i and fr[i - 1][o + 4] & 0x80:
                        shape = 8
                regs[2 * v], regs[2 * v + 1] = period & 255, period >> 8
            vol[v] = min(range(16), key=lambda k: abs(DAC[k] - amp))
        if npitch:
            regs[6] = max(npitch)[1]
        mix = 0
        for v in range(3):
            on = vol[v] > 0 or now == v
            # a buzz is the envelope alone: the square starts at random against it and
            # cancels another part of it each note, up to 20 dB (HW-17)
            heard = tone[v] and on and now != v
            mix |= (0 if heard else 1 << v) | (0 if noise[v] and on else 8 << v)
            regs[8 + v] = vol[v]
        if now is not None:
            regs[8 + now] = 16
        buzzing = now
        regs[7], regs[12] = mix, shape
        for v in (2, 1) if sid == 3 else (1, 2, 0) if sid else ():          # (the bass is the second voice's, then the third's, then the first's)
            o, f, n = 7 * v, punch.get((i, v)) or hz(z, v), regs[2 * v] | regs[2 * v + 1] << 8
            if not (tone[v] and not noise[v] and vol[v] and z[o + 4] >> 4 & 7 in (2, 4, 5) and (f < 180) != (sid == 3)) or i in isdrum[v]:
                continue
            d = ((z[o + 2] | z[o + 3] << 8) & 0xFFF) / 4096
            if sid == 2:
                d = .325 + .175 * math.cos(2 * math.pi * i / 65)
            lines = n >> 2
            regs[13] = max(min(4, lines // 4), min(255, lines - 6, round(lines * d)))
            regs[8 + v] |= 32
            break
        out.append(list(regs))
    return out


def mod_events(m):
    """a module's notes: (tick, channel, sample, period), and its length"""
    order = m[952:952 + m[950]]
    speed, t, i, row, ev = 6, 0, 0, 0, []
    while i < len(order):
        ni, nr, hold = i, row + 1, 0
        for k in range(4):
            a, b, c, e = m[1084 + order[i] * 1024 + row * 16 + k * 4:][:4]
            s, p = a & 0xF0 | c >> 4, (a & 15) << 8 | b
            if c & 15 == 15 and 0 < e < 32:
                speed = e
            if c & 15 == 14 and e >> 4 == 14:           # the row lasts longer
                hold = hold or e & 15
            if c & 15 == 13:
                ni, nr = i + 1, (e >> 4) * 10 + (e & 15)
            if c & 15 == 11:
                ni, nr = len(order) if e <= i else e, 0
            if p:
                ev.append((t, k, s, p))
        t += speed * (1 + hold)
        i, row = ni, nr
        if row > 63:
            i, row = i + 1, 0
    return ev, t
