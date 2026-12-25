#!/usr/bin/env python3
"""How many dots at 50 and at 25 pictures a second: build/dots.xpr (tools/build_dots.sh) on konCePCja, every setting measured.

    tools/bench_dots.py [PNG-FOLDER]
"""
import os
import pathlib
import re
import subprocess
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from paths import ROOT, BUILD  # noqa: E402

WAYS = [("live, symmetric", 64, 16), ("live, any points", 16, 32), ("stored", 256, 6)]


def run(cmd):
    """the kcrun.py probe"""
    sym = {k: int(v, 16) for k, v in re.findall(r"^(\w+): EQU 0x([0-9A-F]+)$", (BUILD / "dots/dots.sym").read_text(), re.M)}
    word = lambda n, k=2: int.from_bytes(bytes.fromhex(cmd(f"mem read 0x{sym[n]:04X} {k} --view=ram").split()[1]), "little")
    put = lambda n, v: cmd(f"mem write 0x{sym[n]:04X} {v:02X}")
    out = os.environ.get("SHOTS")
    cmd("step frame 120")
    for cap in (1, 2):
        for way, (name, unit, most) in enumerate(WAYS):
            best = None
            for n in range(1, most + 1):
                put("domode", way), put("docap", cap), put("don", n), put("donew", 1)
                cmd("step frame 30")
                p, i, t = word("dopics"), word("doidle"), word("tick")
                cmd("step frame 36")
                q, j, u = word("dopics"), word("doidle"), word("tick")
                pics = (q - p) % 65536
                free = (j - i) % 65536 * 10 / 1000 / max(pics, 1)
                print(f"  {50 // cap} Hz, {name}: {n * unit} dots: {pics / .72:.0f} pictures a second, {free:.1f} ms free a picture, {u - t} ticks")
                if pics >= 36 // cap:
                    best = n * unit
                elif pics < 20 // cap:
                    break
                if out and n in (4, 8, 12, 16, 24):
                    cmd(f"screenshot {out}/dots{way}_{cap}_{n}.png")
            print(f"== {50 // cap} Hz, {name}: {best} dots")


if __name__ == "__main__":
    r = subprocess.run([sys.executable, str(ROOT / "tools/emuharness/kcrun.py"), str(BUILD / "dots.xpr"), __file__],
                       timeout=900, capture_output=True, text=True)
    print(r.stdout + r.stderr, end="")
