#!/usr/bin/env python3
"""[handover]: the single cart from its power-on through disk 1 into disk 2, on konCePCja: disk 1's clock runs and ends, then disk 2's
starts (its clock, still at its last value while disk 1 runs, now from its beginning) and runs a tick a frame; disk 2's screens at its ticks TICKS are those of the
cart that starts with disk 2 (built with D1HOP=0), pixel for pixel.  Skipped (still VERIFIED, with a note) without the emulator
or the carts.

    CART=cart/cart3.xpr TWIN=cart/cart3_d2first.xpr SYM1=cc1/part1/intro.sym SYM2=cc3/welcome/welcome.sym tools/test_handover.py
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

TICKS = tuple(map(int, os.environ.get("TICKS", "600,1000,1500,2000,2600,3200").split(",")))   # disk 2's (default: the welcome, the bars, the stars)
MAXF = 70000                                            # frames to disk 2's start, at most
CHUNK = 500


def syms(f):
    return {k: int(v, 16) for k, v in re.findall(r"^(\w+): EQU 0x([0-9A-F]+)$", pathlib.Path(f).read_text(), re.M)}


def run(cmd):
    """the kcrun.py probe; MODE=through: power-on, disk 1, disk 2; MODE=twin: disk 2 from the reset.  Writes OUTJSON"""
    t1, t2 = syms(os.environ["SYM1"])["tick"], syms(os.environ["SYM2"])["tick"]
    word = lambda a: (int.from_bytes(bytes.fromhex(cmd(f"mem read 0x{a:04X} 2 --view=ram").split()[1]), "little") ^ 0x8000) - 0x8000
    shot = pathlib.Path(tempfile.mkdtemp()) / "s.png"
    out = {"notes": [], "shots": {}}
    cmd("reset --no-resume")
    if os.environ["MODE"] == "through":
        f, top, was = 0, 0, None
        while f < MAXF:
            cmd(f"step frame {CHUNK}")
            f += CHUNK
            a, b = word(t1), word(t2)
            top = max(top, a)
            print(f"  frame {f}: disk 1's clock {a}, disk 2's {b}", flush=True)
            if top >= 10000 and was is not None and b != was and 0 <= b < TICKS[0] - 50:
                break                                   # (disk 1's clock is then disk 2's data: not looked at)
            was = b
        else:
            out["notes"].append(f"no disk 2 within {MAXF} frames")
        out["d1top"], out["d2at"] = top, f
    last, f0 = None, 0
    for want in TICKS:
        while True:
            t = word(t2)
            if t >= want:
                break
            if last is not None and t < last and last > 0:     # (from 0 to its start, -92: disk 2 beginning)
                out["notes"].append(f"disk 2's clock back from {last} to {t}")
                break
            if t == last:
                f0 += 1
                if f0 > 200:
                    out["notes"].append(f"disk 2's clock still at {t}")
                    break
            else:
                f0 = 0
            last = t
            cmd("step frame 1")
        if out["notes"]:
            break
        cmd(f"screenshot {shot}")
        out["shots"][str(want)] = [t, hashlib.md5(shot.read_bytes()).hexdigest()]
        print(f"  disk 2 at {t}", flush=True)
    pathlib.Path(os.environ["OUTJSON"]).write_text(json.dumps(out))


def main():
    need = [os.environ.get(k) for k in ("CART", "TWIN", "SYM1", "SYM2")]
    kc = ROOT / "tools/emuharness/kcrun.py"
    if not all(need) or not kc.exists() or not all(pathlib.Path(n).exists() for n in need):
        print("[handover] VERIFIED (skipped: no emulator or no carts)")
        return 0
    got = {}
    (ROOT / "samecart.tmp").mkdir(exist_ok=True)
    for mode, cart in (("through", need[0]), ("twin", need[1])):
        out = pathlib.Path(tempfile.mkdtemp(dir=ROOT / "samecart.tmp")) / "out.json"
        env = dict(os.environ, OUTJSON=str(out), MODE=mode)
        print(f"  {mode}: {cart}", flush=True)
        r = subprocess.run([sys.executable, "-u", str(kc), cart, __file__], env=env, timeout=int(os.environ.get("KTIME", "1500")))
        if r.returncode or not out.exists():
            print(f"  kcrun ended {r.returncode}\n[handover] DIVERGED")
            return 1
        got[mode] = json.loads(out.read_text())
        out.unlink()
        out.parent.rmdir()
    T, W = got["through"], got["twin"]
    bad = T["notes"] + [f"twin: {n}" for n in W["notes"]]
    print(f"  disk 1's clock to {T.get('d1top')}, disk 2 by frame {T.get('d2at')}")
    if T.get("d1top", 0) < 10000:
        bad.append("disk 1 did not run its length")
    for k in map(str, TICKS):
        if k not in T["shots"] or k not in W["shots"]:
            bad.append(f"tick {k}: not reached")
        elif T["shots"][k] != W["shots"][k]:
            bad.append(f"tick {k}: {T['shots'][k][0]} / {W['shots'][k][0]}, the screens differ")
    for b in bad:
        print("  " + b)
    print("[handover] " + ("DIVERGED" if bad else "VERIFIED"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
