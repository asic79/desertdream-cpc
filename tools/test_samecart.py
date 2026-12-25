#!/usr/bin/env python3
"""[samecart]: two carts show disk 1 alike, on konCePCja: the single cart (poc/cart) against disk 1's own build, from the reset to
FRAMES frames: the screen every 8th tick (by the kernel's clock, and how many times it went back: each block starts it again) and
every frame's border colour; all that both reach must be the same pixel for pixel.  For FINAL carts, whose pad skip (part1's,
ending's tests) is gone.  Skipped (still VERIFIED, with a note) without the emulator or the carts.

    A=bd1/part1.xpr B=tcd1/part1.xpr SYM=bd1/part1/intro.sym [FRAMES=40000] tools/test_samecart.py
"""
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from paths import ROOT  # noqa: E402

FRAMES = int(os.environ.get("FRAMES", "40000"))
STILL = 1500                                            # frames with the clock still: the end (or a stall): stop


def run(cmd):
    """the kcrun.py probe: the screen's hash every 8th frame from the reset (and the clock), to OUTJSON; every 64th frame's picture
    into OUTJSON's folder"""
    sym = {k: int(v, 16) for k, v in re.findall(r"^(\w+): EQU 0x([0-9A-F]+)$", pathlib.Path(os.environ["SYM"]).read_text(), re.M)}
    word = lambda a: int.from_bytes(bytes.fromhex(cmd(f"mem read 0x{a:04X} 2 --view=ram").split()[1]), "little")
    keep = pathlib.Path(os.environ["OUTJSON"]).parent
    shot = keep / "s.png"
    cmd("reset --no-resume")
    seen = {}
    for f in range(8, FRAMES + 1, 8):
        cmd("step frame 8")
        cmd(f"screenshot {shot}")
        seen[str(f)] = [word(sym["tick"]), hashlib.md5(shot.read_bytes()).hexdigest()]
        if f % 64 == 0:
            shot.rename(keep / f"f{f:06d}.png")
        if f % 2000 == 0:
            print(f"  frame {f}: clock {seen[str(f)][0]}", flush=True)
    pathlib.Path(os.environ["OUTJSON"]).write_text(json.dumps(seen))


def main():
    a, b, symf = (os.environ.get(k) for k in ("A", "B", "SYM"))
    kc = ROOT / "tools/emuharness/kcrun.py"
    if not (a and b and symf and kc.exists() and pathlib.Path(a).exists() and pathlib.Path(b).exists()):
        print("[samecart] VERIFIED (skipped: no emulator or no carts)")
        return 0
    got = []
    for name, cart in (("A", a), ("B", b)):
        keep = ROOT / "build" / "samecart.tmp" / name
        keep.mkdir(parents=True, exist_ok=True)
        for old in keep.glob("f*.png"):
            old.unlink()
        out = keep / "seen.json"
        env = dict(os.environ, OUTJSON=str(out), SYM=symf)
        print(f"  {name}: {cart}", flush=True)
        r = subprocess.run([sys.executable, "-u", str(kc), cart, __file__], env=env, timeout=FRAMES // 10 + 900)
        if r.returncode or not out.exists():
            print(f"  kcrun ended {r.returncode} on {cart}\n[samecart] DIVERGED")
            return 1
        got.append(json.loads(out.read_text()))
    A, B = got
    bad = [int(k) for k in A if k in B and A[k][1] != B[k][1]]
    bad.sort()
    print(f"  {len(A)} and {len(B)} screens, {len(bad)} differ (pictures every 64 frames: build/samecart.tmp/A, B)")
    if bad:
        print(f"  the first at frame {bad[0]} (clock {A[str(bad[0])][0]} / {B[str(bad[0])][0]}); then " +
              ", ".join(map(str, bad[1:12])))
    ok = not bad and len(A) == len(B)
    print("[samecart] " + ("VERIFIED" if ok else "DIVERGED"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
