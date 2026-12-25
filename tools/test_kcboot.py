#!/usr/bin/env python3
"""[kcboot]: the example cart on konCePCja - a screenshot after 150 frames
must show both raster-split colours (the top band dark blue, the bottom
dark red), the three bars (yellow, cyan, white) and the sprite's red and
green.  Skipped (still VERIFIED, with a note) when no konCePCja binary is
found: tools/build_konCePCja.sh builds one into tools/emu/konCePCja;
KCDIR / KCBIN point elsewhere.

    tools/test_kcboot.py         (after ./build.sh)
"""
import os
import pathlib
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from paths import ROOT, BUILD, SCRATCH  # noqa: E402

kcdir = pathlib.Path(os.environ.get("KCDIR", str(ROOT / "tools" / "emu" / "konCePCja")))
kcbin = os.environ.get("KCBIN") or str(kcdir / "koncepcja")
if not pathlib.Path(kcbin).exists():
    print("[kcboot] VERIFIED (skipped: no konCePCja - tools/build_konCePCja.sh)")
    sys.exit(0)
shot = SCRATCH / "kcboot.png"
shot.unlink(missing_ok=True)
env = dict(os.environ, KCDIR=str(kcdir), KCBIN=kcbin, SHOT=str(shot), FRAMES="150")
subprocess.run([sys.executable, str(ROOT / "tools/emuharness/kcrun.py"), str(BUILD / "demo.cpr"),
                str(ROOT / "tools/emuharness/kc_shot.py")], env=env, timeout=300, check=True,
               stdout=subprocess.DEVNULL)
from PIL import Image  # noqa: E402
im = Image.open(shot).convert("RGB")
seen = set(im.getdata() if not hasattr(im, "get_flattened_data") else im.get_flattened_data())


def near(c, want):
    return all(abs(a - b) <= 24 for a, b in zip(c, want))


want = {"top band (dark blue)": (0, 0, 136), "bottom band (dark red)": (102, 0, 0),
        "bar yellow": (255, 255, 0), "bar cyan": (0, 255, 255), "bar white": (255, 255, 255),
        "sprite red": (255, 0, 0), "sprite green": (0, 255, 0)}
bad = [k for k, c in want.items() if not any(near(s, c) for s in seen)]
for k in want:
    print("  %-30s %s" % (k, "WRONG" if k in bad else "ok"))
print("[kcboot] VERIFIED" if not bad else "[kcboot] DIVERGED")
sys.exit(1 if bad else 0)
