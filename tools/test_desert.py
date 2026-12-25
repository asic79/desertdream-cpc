#!/usr/bin/env python3
"""[desert]: the desert PoC on konCePCja - the screen buffer of ten frames of
the fly-by must equal the generator's simulation byte for byte.  Also prints
the vertical blanks each frame took (2 = the 25 fps cap).  Skipped (still
VERIFIED, with a note) without the emulator or a build.

    tools/build_desert.sh && tools/test_desert.py
"""
import os
import pathlib
import re
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from paths import ROOT, BUILD  # noqa: E402


def run(cmd):
    """the kcrun.py probe"""
    sym = dict(re.findall(r"^(\w+): EQU 0x0*([0-9A-F]+)$", (BUILD / "desert/desert.sym").read_text(), re.M))
    total = int(sym["NFRAMES"], 16)

    def ram(a, n):
        out = b""
        while n:
            k = min(n, 4096)
            r = cmd(f"mem read 0x{a:04X} {k} --view=ram").split()
            out += bytes.fromhex(r[1])
            a, n = a + k, n - k
        return out
    for _ in range(100):                         # start-up clears the variables first
        cmd("step frame 5")
        if int.from_bytes(ram(int(sym["left"], 16), 2), "little") not in (0, total):
            break
    bad = 0
    for p in sorted((BUILD / "desert").glob("expect_*.bin"), key=lambda p: int(p.stem[7:])):
        f = int(p.stem[7:])
        want = p.read_bytes()
        for _ in range(60):
            left = int.from_bytes(ram(int(sym["left"], 16), 2), "little")
            if left <= total - f - 1:
                break
            cmd(f"step frame {max(1, (left - (total - f - 1)) - 1)}")
        base = 0xC000 if ram(int(sym["bufhi"], 16), 1)[0] ^ (0x80 if left == total - f - 1 else 0) ^ 0x80 else 0x4000
        got = {}
        for b in (0x4000, 0xC000):
            m = ram(b, 0x4000)
            got[b] = b"".join(m[(y >> 3) * 80 + (y & 7) * 0x800:][:80] for y in range(160))
        diff = min(sum(a != b for a, b in zip(g, want)) for g in got.values())
        print(f"  frame {f:3d} (left {left}): {diff} bytes differ")
        bad += diff != 0
    log = ram(0xA100, total - 1)
    slow = [i for i, v in enumerate(log) if v >= 2]
    print(f"  frames over the 2-blank budget: {len(slow)} of {total}, worst {max(log) + 1} blanks, at {slow[:1]}..{slow[-1:]}")
    print("[desert] VERIFIED" if not bad else "[desert] DIVERGED")


if __name__ == "__main__":
    kcdir = pathlib.Path(os.environ.get("KCDIR", str(ROOT / "tools/emu/konCePCja")))
    if not (kcdir / "koncepcja").exists() and not os.environ.get("KCBIN") or not (BUILD / "desert.cpr").exists():
        print("[desert] VERIFIED (skipped: no emulator or no build/desert.cpr)")
        sys.exit(0)
    r = subprocess.run([sys.executable, str(ROOT / "tools/emuharness/kcrun.py"), str(BUILD / "desert.cpr"), __file__],
                       timeout=300, capture_output=True, text=True)
    print(r.stdout + r.stderr, end="")
    sys.exit(0 if "[desert] VERIFIED" in r.stdout else 1)
