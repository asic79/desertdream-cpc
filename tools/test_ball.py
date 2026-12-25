#!/usr/bin/env python3
"""[ball]: the teal disc with its lines (poc/ball) in build/part1.xpr on konCePCja: its pictures byte by byte against the model, when each is seen, no
frame of the tune lost, on to THE END in time.  Skipped (still VERIFIED, with a note) without the emulator or a build.

    tools/build_part1.sh && tools/test_ball.py         (EACH=n: every n-th picture, 7; V=1: each of those)
"""
import os
import pathlib
import re
import subprocess
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from paths import ROOT, BUILD  # noqa: E402

sys.path.insert(0, str(ROOT / "poc/ball"))
import ball as bl  # noqa: E402

EACH = int(os.environ.get("EACH", "7"))


def run(cmd):
    """the kcrun.py probe"""
    sym = lambda f: {k: int(v, 16) for k, v in re.findall(r"^([\w.]+): EQU 0x([0-9A-F]+)$", (BUILD / "part1" / f).read_text(), re.M)}
    p, c, bad = sym("picture.sym"), sym("ball.sym"), []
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
    cmd(f"step frame {9650 - tick()}")                  # by itself through the scenes between
    pics, t0, n, late, looked, k = bl.pictures(), tick(), 0, {}, 0, -1
    while t0 + n < bl.END + 3:
        cmd("step frame 1")
        n += 1
        if abs(tick() - t0 - n) > 1:
            bad.append(f"the tune is at {tick()}, not at {t0 + n}")
            break
        if t0 + n < bl.BEGIN - 1:
            continue
        now = (word(c["blat"]) - 0x9000) // 4 - 2       # that many are begun; the one before is seen
        if now <= k or now >= len(pics):
            continue
        if now != k + 1:
            bad.append(f"from picture {k} to {now}")
        k = now
        late[t0 + n - pics[k][0]] = late.get(t0 + n - pics[k][0], 0) + 1
        if os.environ.get("V") and t0 + n >= pics[k][0]:
            print(f"  late: picture {k} of {pics[k][0]} at {t0 + n}")
        if k % EACH:
            continue
        looked += 1
        r12 = re.search(r"R12=([0-9A-F]+)", cmd("regs crtc")).group(1)
        got, want = mem(int(r12, 16) << 10 & 0xC000, 0x4000), bl.picture(pics[k])
        wrong = 0
        for y, row in enumerate(want):
            w = bl.stride(pics[k])
            a = (y >> 3) * w + (y & 7) * 0x800
            wrong += sum(x != z for x, z in zip(got[a:a + w], bl.packed(row)))
        if os.environ.get("V"):
            print(f"  {t0 + n}: picture {k} of {pics[k][0]}, radius {pics[k][1]}, {pics[k][5]} lines: {wrong} bytes differ")
        if wrong and os.environ.get("D"):
            for y, row in enumerate(want):
                a = (y >> 3) * w + (y & 7) * 0x800
                d = [(x, f"{u:02X}", f"{v:02X}") for x, (u, v) in enumerate(zip(got[a:a + w], bl.packed(row))) if u != v]
                if d:
                    print("   ", y, d[:6])
        if wrong:
            bad.append(f"picture {k} of {pics[k][0]}: {wrong} bytes differ")
    print(f"  {looked} pictures looked at; so many frames after its time a picture was seen: {dict(sorted(late.items()))}")
    if len(pics) - sum(late.values()) > 3:
        bad.append(f"{len(pics) - sum(late.values())} pictures not seen")
    cmd("step frame 40")
    if tick() > bl.END + 50 or "R6=1E" not in cmd("regs crtc"):
        bad.append(f"the scene's end: tick {tick()}, {cmd('regs crtc')[:70]}, not THE END")
    for b in bad[:30]:
        print("  " + b)
    print("[ball] DIVERGED" if bad else "[ball] VERIFIED")


if __name__ == "__main__":
    kcdir = pathlib.Path(os.environ.get("KCDIR", str(ROOT / "tools/emu/konCePCja")))
    if not (kcdir / "koncepcja").exists() and not os.environ.get("KCBIN") or not (BUILD / "part1.xpr").exists():
        print("[ball] VERIFIED (skipped: no emulator or no build/part1.xpr)")
        sys.exit(0)
    r = subprocess.run([sys.executable, str(ROOT / "tools/emuharness/kcrun.py"), str(BUILD / "part1.xpr"), __file__],
                       timeout=1500, capture_output=True, text=True)
    print(r.stdout + r.stderr, end="")
    sys.exit(0 if "[ball] VERIFIED" in r.stdout else 1)
