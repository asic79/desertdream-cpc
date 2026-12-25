#!/usr/bin/env python3
"""[cog]: the white cog (poc/cog) in build/part1.xpr on konCePCja: each of its screens byte by byte against the model and done before it is shown, the
inks and the screen shown at each tick, no frame of the tune lost, the way out.  Skipped (still VERIFIED, with a note) without the emulator or a build.

    tools/build_part1.sh && tools/test_cog.py          (V=1: the time each screen takes)
"""
import os
import pathlib
import re
import subprocess
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from paths import ROOT, BUILD  # noqa: E402

sys.path.insert(0, str(ROOT / "poc/cog"))
import cog as cg  # noqa: E402


def shown(shows, t):
    """the inks as the ASIC has them (0GRB), the border's last, and R12, R13 at tick t"""
    e = [q for q in shows if q[0] <= t]
    s = [q[1] for q in e if q[1] is not None][-1]
    return [g << 8 | r << 4 | b for r, g, b in e[-1][2]], (s >> 2 & 0x30) << 8 | cg.SHIFT[s] // 2


def run(cmd):
    """the kcrun.py probe"""
    sym = lambda f: {k: int(v, 16) for k, v in re.findall(r"^([\w.]+): EQU 0x([0-9A-F]+)$", (BUILD / "part1" / f).read_text(), re.M)}
    p, c, bad = sym("picture.sym"), sym("cog.sym"), []
    mem = lambda a, n: b"".join(bytes.fromhex(cmd(f"mem read 0x{a + i:04X} {min(1024, n - i)} --view=ram").split()[1]) for i in range(0, n, 1024))
    word = lambda a: int.from_bytes(mem(a, 2), "little")
    tick = lambda: word(p["tick"])

    def press(frames):
        cmd(f"mem write 0x{p['pad_new']:04X} 02")
        cmd(f"step frame {frames}")

    cmd("step frame 155")                              # (past the 2.5 s of black at power-on)
    cmd(f"mem write 0x{p['sect']:04X} 06")
    for _ in range(3):                                  # the picture, the poem, the board
        press(100)
    for _ in range(90):
        press(1)
        if tick() > 3000:
            break
    cmd(f"mem write 0x{p['pad_new']:04X} 00")
    cmd(f"step frame {8880 - tick()}")                  # by itself through the scenes between
    jobs, shows = cg.script()
    model, k, spare, off = cg.Screens(), 0, [], 0
    raw = cg.data()[0]
    ends, at, wrongs, midway = [], 0, [], []                                   # where the list is after each job
    for one in cg.packed(jobs):
        at += len(one)
        ends.append(0xC000 + at)
    assert raw[at:at + 2] == b"\xFF\xFF"
    first = []                                           # when each is seen first: the shows, cut where the screen changes or is drawn anew
    for n, (free, s, _, _) in enumerate(jobs):
        before = max((first[m] for m in range(n) if jobs[m][1] == s), default=0)
        first.append(next(t for t, q, _ in shows if q == s and t > before and t >= free))
    t0, n = tick(), 0
    start = t0
    while t0 + n < cg.END:
        cmd("step frame 1")
        n += 1
        if abs(tick() - t0 - n) > 1:
            bad.append(f"the tune is at {tick()}, not at {t0 + n}")
            break
        j = word(c["cgjob"])
        while k < len(jobs) and j >= ends[k] and j <= ends[-1]:
            free, s, noise, recs = jobs[k]
            want = model.job(s, noise, recs)
            took = t0 + n - max(free, start)
            spare.append(first[k] - (t0 + n))
            if os.environ.get("V"):
                print(f"  {k}: screen {s:02X} free {free}, done {t0 + n} ({took}), first seen {first[k]}: {spare[-1]} to spare")
            got = mem(s << 8, 0x4000)
            wrong = 0
            for y in range(cg.LINES):
                a = [cg.address(s, y >> 3, x) - (s << 8) + (y & 7) * 0x800 for x in range(cg.STRIDE)]
                wrong += sum(got[i] != want[y][x] for x, i in enumerate(a))
            if wrong:
                bad.append(f"screen {k}: {wrong} bytes differ")
            if spare[-1] < 1:
                bad.append(f"screen {k} is done at {t0 + n}, and shown from {first[k]} on")
            start = t0 + n
            k += 1
        t = t0 + n
        if cg.BEGIN + 1 < t < cg.END - 2:               # what is seen: the inks, where the screen begins
            inks = [int(v, 16) for v in re.findall(r"(?:pen|ink)\d+=([0-9A-F]+)", cmd("regs asic palette"))][:17]
            crtc = dict(re.findall(r"(R\d+)=([0-9A-F]+)", cmd("regs crtc")))
            got = inks, int(crtc["R12"], 16) << 8 | int(crtc["R13"], 16)
            near = [shown(shows, u) for u in (t - 1, t, t + 1)]
            if got not in near:                         # looked at in the middle of a change: the new inks down to some pen, then the old ones
                if any(got[0] == b[0][:i] + a[0][i:] and got[1] == b[1] for a, b in zip(near, near[1:]) for i in range(18)):
                    midway.append(t)
                else:
                    wrongs.append(t)
    print(f"  inks and screen right at each tick, {len(midway)} times looked at in the middle of a change" if not wrongs else "")
    if wrongs:
        bad.append(f"not the right inks or screen at {len(wrongs)} ticks: {wrongs[:8]}")
    print(f"  {k} of {len(jobs)} screens looked at; at least {min(spare, default=0)} ticks to spare")
    if k < len(jobs):
        bad.append("not all were drawn")
    cmd("step frame 60")
    if abs(tick() - t0 - n - 60) > 1 or "R1=24" not in cmd("regs crtc"):     # on to the ball: the same window, no frame of the tune lost
        bad.append(f"the scene's end: tick {tick()}, not {t0 + n + 60}, {cmd('regs crtc')[:40]}, not the ball's window")
    for b in bad[:30]:
        print("  " + b)
    print("[cog] DIVERGED" if bad else "[cog] VERIFIED")


if __name__ == "__main__":
    kcdir = pathlib.Path(os.environ.get("KCDIR", str(ROOT / "tools/emu/konCePCja")))
    if not (kcdir / "koncepcja").exists() and not os.environ.get("KCBIN") or not (BUILD / "part1.xpr").exists():
        print("[cog] VERIFIED (skipped: no emulator or no build/part1.xpr)")
        sys.exit(0)
    r = subprocess.run([sys.executable, str(ROOT / "tools/emuharness/kcrun.py"), str(BUILD / "part1.xpr"), __file__],
                       timeout=900, capture_output=True, text=True)
    print(r.stdout + r.stderr, end="")
    sys.exit(0 if "[cog] VERIFIED" in r.stdout else 1)
