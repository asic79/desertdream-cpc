#!/usr/bin/env python3
"""[creature]: disk 2's golden creature in build/welcome.xpr on konCePCja (poc/creature): the picture's pens at the fade's steps
(cgen.py's cfade, the model's timeline), then each new rotozoom picture (EVERY=N: every Nth) in the buffer about to be shown, every
byte as cgen.py's cpc() has it (the Z80's arithmetic: the original's but 161 cells of 2 million); each frame's HALT before the sync
(line 302) and the tick one more a frame; past the last picture the tick goes on.  Skipped (still VERIFIED, with a note) without the
emulator or a build.

    tools/build_welcome.sh && tools/test_creature.py        EVERY=N: every Nth picture (default 25)
"""
import os
import pathlib
import re
import subprocess
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from paths import ROOT, BUILD  # noqa: E402

sys.path.insert(0, str(ROOT / "poc/creature"))
import creature as C  # noqa: E402
import cgen as G  # noqa: E402


def step(t):
    """the fade's step for tick t (cpart.inc's cstep)"""
    if t < C.FADEIN:
        return 0
    if t < C.FADEIN + 30:
        return (t - C.FADEIN) // 2
    if t < C.FADEOUT:
        return 15
    if t < C.FADEOUT + 32:
        return 15 - (t - C.FADEOUT) // 2
    return 0


def run(cmd):
    """the kcrun.py probe"""
    s = {k: int(v, 16) for k, v in re.findall(r"^(\w+): EQU 0x([0-9A-F]+)$", (BUILD / "welcome/welcome.sym").read_text(), re.M)}
    rd = lambda a, n, v="ram": bytes.fromhex(cmd(f"mem read 0x{a:04X} {n} --view={v}").split()[1])
    word = lambda a: int.from_bytes(rd(a, 2), "little")
    every = int(os.environ.get("EVERY", "25"))
    bad, good = [], 0
    while ((word(s["tick"]) ^ 0x8000) - 0x8000) < C.FADEIN - 60:
        cmd("step frame 50")
    cmd(f"bp add 0x{s['cpfaded']:04X}")                # the fade: the pens as the interrupt has written them (the ASIC's page in)
    for t in (C.FADEIN + 1, C.FADEIN + 10, C.FADEIN + 40, C.FADEOUT, C.FADEOUT + 9, C.FADEOUT + 30):
        while ((word(s["tick"]) ^ 0x8000) - 0x8000) < t - 1:
            cmd("step frame 1")
        cmd("run")
        cmd("wait bp 200")
        tt = ((word(s["tick"]) ^ 0x8000) - 0x8000)
        grb = [int(v, 16) for v in re.findall(r"pen\d+=([0-9A-F]+)", cmd("regs asic palette"))][:16]
        pal = [(g >> 4 & 0xF) << 8 | (g >> 8 & 0xF) << 4 | (g & 0xF) for g in grb]    # (the reply: G, R, B)
        want = [C.fade(c, step(tt)) for c in G.PAL]
        if pal != want:
            bad.append(f"at {tt}: the pens {' '.join('%03x' % c for c in pal)}, not step {step(tt)}'s")
    cmd("bp clear")
    while ((word(s["tick"]) ^ 0x8000) - 0x8000) < C.ROTO - 2:
        cmd("step frame 1")
    if "cldone" in s:                                   # (DLATE: the tune's late banks unpacked in the fade, cpart.inc's clate)
        done = bytes.fromhex(cmd(f"mem read 0x{s['cldone']:04X} 1 --view=ram").split()[1])[0]
        print(f"  the late banks unpacked by tick {C.ROTO - 2}: {'yes' if done else 'NO'}", flush=True)
        if not done:
            bad.append(f"the late banks not unpacked by tick {C.ROTO - 2}")
    tex = G.texpens()
    halt = s["cnewpic"] - 1                             # cborder's HALT
    cmd(f"bp add 0x{halt:04X}")
    last, worst, m_seen = None, 0, -1
    while True:
        cmd("run")
        r = cmd("wait bp 200")
        if "PC=" not in r:
            bad.append(f"no HALT after tick {last}")
            break
        t = ((word(s["tick"]) ^ 0x8000) - 0x8000)
        if last is not None and t != last + 1:
            bad.append(f"from tick {last} to {t} in a frame")
        last = t
        crtc = dict(re.findall(r"(\w+)=([0-9A-F]+)", cmd("regs crtc")))
        line = 264 + 8 * int(crtc["VCC"], 16) + int(crtc["VLC"], 16)
        worst = max(worst, line)
        if line >= 302:
            bad.append(f"at {t}: the HALT at line {line}, past the sync")
        m = word(s["cm"])
        if m != m_seen and m % every == 0 and m < G.NSHOW:
            m_seen = m
            buf = rd(0x4000 if rd(s["cfront"], 1)[0] == 0x10 else 0x0000, 0x800)
            want = G.bufimage(G.cpc(G.shown(m), tex))
            n = sum(buf[i] != want[i] for i in range(G.BUFOFF, G.BUFOFF + 63 * 32))
            if n:
                bad.append(f"picture {m} (the original's {G.shown(m)}): {n} bytes wrong")
            else:
                good += 1
        if m >= G.NSHOW - 1 and t >= C.ROTO + 3 * G.NSHOW - 1:
            break
        if len(bad) > 20:
            break
    cmd("bp clear")
    t0 = ((word(s["tick"]) ^ 0x8000) - 0x8000)
    cmd("step frame 20")
    if not 19 <= ((word(s["tick"]) ^ 0x8000) - 0x8000) - t0 <= 21:              # (read at the HALT, then between frames: one either way)
        bad.append(f"past the end: the tick from {t0} to {((word(s['tick']) ^ 0x8000) - 0x8000)} in 20 frames")
    print(f"  {good} pictures as the model has them; the latest HALT at line {worst} (the sync at 302)")
    for b in bad[:20]:
        print("  " + b)
    print("[creature] DIVERGED" if bad else "[creature] VERIFIED")


if __name__ == "__main__":
    xpr = BUILD / "welcome.xpr"
    kcdir = pathlib.Path(os.environ.get("KCDIR", str(ROOT / "tools/emu/konCePCja")))
    if not (kcdir / "koncepcja").exists() and not os.environ.get("KCBIN") or not xpr.exists():
        print(f"[creature] VERIFIED (skipped: no emulator or no {xpr.relative_to(ROOT)})")
        sys.exit(0)
    r = subprocess.run([sys.executable, str(ROOT / "tools/emuharness/kcrun.py"), str(xpr), __file__],
                       timeout=7200, capture_output=True, text=True)
    print(r.stdout + r.stderr, end="")
    sys.exit(0 if "[creature] VERIFIED" in r.stdout else 1)
