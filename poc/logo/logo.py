"""logo.py: the model of disk 2's KEFRENS logo, from the original's code (FS-UAE state dd9/2, code at 0x40000; the state before,
dd9/1, has its starting values): a still picture, 320 x 239, 5 bitplanes from 0x40996 (interleaved, 40 bytes a plane's line),
its window from line 0x31.  Each frame (the CPU's wait returns at line 0; the copper sets the colours at line 12, after the
frame's first step):
  - fade in: colours 1 to 31 start at 0xFFF; 2 steps a frame (each channel 1 nearer the target), and every 5 frames, after its
    steps, all 31 white again, 3 times; then white once more and 2 frames of 2 steps;
  - hold: 216 frames of 1 step;
  - fade out: 16 times 3 frames, then 1 step to black (shown at once) and BPLCON1 + 0x11 (the picture 1 pixel right: seen the
    next frame, the copper sets it before line 12); after the 16th the bitplanes go off (that frame already black).
The copper writes the colours (from line 12, a MOVE each 8 CPU cycles) while the frame's first step still runs: a colour shows
the step only if the step's last write to it (the 68000's cycles, counted: last_write()) comes first.  So in the fade in, when
nearly every channel moves, colours 24 to 31 show it a frame late; in the hold, as the channels reach their targets, the step
runs faster and fewer are late.  X, the copper's lead, from the recording (every fade frame of disk2.mkv, 236.6 to 242.3 s:
all as the model for X from 5295 to 5325; its frames 2 apart, so each check counts).
frames() lists each frame's (31 colours, shift) as shown, from the first (all white)."""
X = 5310                                     # colour c shows the step if its last write is before X + 8 c cycles


def last_write(p, t):
    """cycles from the step's start (0x40222's first) to each colour's last write (None: not written)"""
    out = []
    s = 0
    for c, tt in zip(p, t):
        w = None
        a, b = (c >> 8) & 15, (tt >> 8) & 15            # red: move.b, cmp.b, beq, bcs, subq/addq.b -1(a0), bra
        if a > b:
            w = s + 48; s += 58
        elif a < b:
            w = s + 50; s += 50
        else:
            s += 26
        a, b = (c >> 4) & 15, (tt >> 4) & 15            # green: move.b, asr.b #4 twice, cmp.b, sub.b/add.b d3,(a0)
        if a > b:
            w = s + 76; s += 86
        elif a < b:
            w = s + 78; s += 78
        else:
            s += 58
        a, b = c & 15, tt & 15                          # blue: moveq, move.w, and.b twice, cmp.b, subq/addq.b
        if a > b:
            w = s + 60; s += 70
        elif a < b:
            w = s + 62; s += 62
        else:
            s += 38
        out.append(w)
        s += 18                                         # adda.w, dbra
    return out
import pathlib
HERE = pathlib.Path(__file__).resolve().parent
TARGET = [0x0AAA, 0x0DA7, 0x0B75, 0x0A64, 0x0953, 0x0742, 0x0631, 0x0070, 0x0060, 0x08AA, 0x0799, 0x0688, 0x0577, 0x0466,
          0x0355, 0x0244, 0x0133, 0x0111, 0x0022, 0x0333, 0x0444, 0x0555, 0x0666, 0x0777, 0x0888, 0x0999, 0x0EEE, 0x0CCC,
          0x0FF0, 0x0222, 0x0FF0]


def step(p, tg):
    out = []
    for c, t in zip(p, tg):
        n = 0
        for s in (8, 4, 0):
            a, b = (c >> s) & 15, (t >> s) & 15
            n |= (a + (a < b) - (a > b)) << s
        out.append(n)
    return out


def shown(before, after, target):
    lw = last_write(before, target)
    return [a if w is None or w < X + 8 * (i + 1) else b for i, (b, a, w) in enumerate(zip(before, after, lw))]


def frames():
    """[(colours 1 to 31, shift 0 to 15)] a frame, from the first shown (the list's first frame: all white)"""
    out = []
    p = [0xFFF] * 31
    sh = 0
    out.append((p, sh))                      # the frame the list starts: no step yet
    c1, c2 = 5, 3
    while True:                              # 40024
        q = step(p, TARGET); out.append((shown(p, q, TARGET), sh)); p = step(q, TARGET)
        c1 -= 1
        if c1:
            continue
        c1 = 5; p = [0xFFF] * 31; c2 -= 1
        if c2 <= 0:
            break
    p = [0xFFF] * 31                         # 4004c
    for _ in range(2):
        q = step(p, TARGET); out.append((shown(p, q, TARGET), sh)); p = step(q, TARGET)
    for _ in range(216):
        q = step(p, TARGET); out.append((shown(p, q, TARGET), sh)); p = q
    black = [0] * 31
    for i in range(16):
        out.append((p, sh)); out.append((p, sh))
        q = step(p, black)
        if i == 15:
            break                            # bitplanes off in this frame: black
        out.append((shown(p, q, black), sh)); p = q; sh += 1
    return out


if __name__ == "__main__":
    f = frames()
    print(len(f), "frames")
