#!/usr/bin/env python3
"""The whole demo from the single cart's power-on as a video master, on konCePCja: every machine frame (50 a second, the machine's
own picture, no window) and its sound.  Then tools/encode_video.sh makes the upload file.

    tools/record_video.py                 (after RELEASE=1 tools/build_cart.sh)

FRAMES=N: a trial, the first N frames only.  CART (release/desert-dream.xpr) must be byte for byte build/cart/cart.xpr, whose symbols give the clocks.  The run goes through
disk 1 into disk 2 and stops at disk 2's tick END (15243: one whole pass of the credits, 1750 steps of 2 ticks from 11743).  Out, in OUTDIR (build/video):
master.mkv (FFV1, RGB, 768 x 272: the machine's frame, each line once), sound.wav (44.1 kHz, 16 bits, stereo: the rate konCePCja records at headless), frames.txt.
Progress a line a chunk; a clock that stands for two chunks, or MAXF frames, ends the run (exit 3).
"""
import os
import pathlib
import re
import shutil
import subprocess
import sys

sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "emuharness"))
from paths import ROOT  # noqa: E402

CART = pathlib.Path(os.environ.get("CART", ROOT / "release" / "desert-dream.xpr")).resolve()
BUILT = ROOT / "build" / "cart"
OUT = pathlib.Path(os.environ.get("OUTDIR", ROOT / "build" / "video")).resolve()
END = int(os.environ.get("END", "15243"))
CHUNK = 250
MAXF = 90000
FRAMES = int(os.environ.get("FRAMES", "0"))                  # a trial: stop after this many frames


def syms(f):
    return {k: int(v, 16) for k, v in re.findall(r"^(\w+): EQU 0x([0-9A-F]+)$", pathlib.Path(f).read_text(), re.M)}


def run(cmd):
    t1 = syms(BUILT / "c1" / "part1" / "intro.sym")["tick"]
    t2 = syms(BUILT / "c2" / "welcome" / "welcome.sym")["tick"]

    def word(a):
        rep = cmd(f"mem read 0x{a:04X} 2 --view=ram")
        return (int.from_bytes(bytes.fromhex(rep.split()[1]), "little") ^ 0x8000) - 0x8000

    tmp = OUT / "chunk"
    ff = subprocess.Popen(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "image2pipe", "-c:v", "png", "-framerate", "50",
                           "-i", "-", "-vf", "scale=768:272:flags=neighbor", "-c:v", "ffv1", "-level", "3", "-slices", "4",
                           "-pix_fmt", "bgr0", str(OUT / "master.mkv")], stdin=subprocess.PIPE)
    print(cmd("reset --no-resume"), flush=True)
    print(cmd(f"record wav start {OUT / 'sound.wav'}"), flush=True)
    f, top, was, d2, still, last = 0, 0, None, None, 0, None
    while f < MAXF:
        n = CHUNK
        if FRAMES:
            n = min(CHUNK, FRAMES - f)
        elif d2 is not None:
            n = min(CHUNK, END - word(t2))
        if n <= 0:
            break
        shutil.rmtree(tmp, ignore_errors=True)
        tmp.mkdir()
        rep = cmd(f"frames dump {tmp}/f%04d.png {n}", first=600)
        files = sorted(tmp.glob("f*.png"))
        if not rep.startswith("OK") or len(files) != n:
            print(f"record: the dump of {n} frames at frame {f} answered {rep[:200]!r} with {len(files)} files", flush=True)
            raise SystemExit(3)
        for p in files:
            ff.stdin.write(p.read_bytes())
        f += n
        a, b = word(t1), word(t2)
        top = max(top, a)
        if d2 is None and top >= 10000 and was is not None and b != was and 0 <= b < 550:
            d2 = f
            print(f"  disk 2 from about frame {f}", flush=True)
        was = b
        clock = (a, b)
        still = still + 1 if clock == last else 0
        last = clock
        print(f"  frame {f}: disk 1's clock {a}, disk 2's {b}", flush=True)
        if still >= 2:
            print("record: STALL the clocks stood for two chunks", flush=True)
            raise SystemExit(3)
    else:
        print(f"record: STALL no end within {MAXF} frames", flush=True)
        raise SystemExit(3)
    print(cmd("record wav stop"), flush=True)
    shutil.rmtree(tmp, ignore_errors=True)
    ff.stdin.close()
    if ff.wait() != 0:
        raise SystemExit("record: ffmpeg failed")
    (OUT / "frames.txt").write_text(f"frames {f}\ndisk2 {d2}\nend {END}\n")
    print(f"record: {f} frames ({f / 50:.1f} s), disk 2 from about {d2}: {OUT / 'master.mkv'}, {OUT / 'sound.wav'}", flush=True)


def main():
    if not (BUILT / "cart.xpr").exists() or CART.read_bytes() != (BUILT / "cart.xpr").read_bytes():
        raise SystemExit(f"record: {CART} is not build/cart/cart.xpr: build it first (RELEASE=1 tools/build_cart.sh)")
    OUT.mkdir(parents=True, exist_ok=True)
    os.environ.pop("KCWATCH", None)
    os.environ.setdefault("KCEXTRA", "")
    os.environ["KCEXTRA"] += " -O sound.enabled=1 -O sound.playback_rate=2 -O sound.bits=1 -O sound.stereo=1"
    import kcrun
    kcrun.main(str(CART), __file__)


if __name__ == "__main__":
    main()
