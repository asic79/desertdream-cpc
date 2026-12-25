"""probe: the starfield's idle work near its late frames (ticks A to B, env): at each sidle and sdpic entry the tick, the CRTC's line;
prints as it goes, ends itself (each wait 20 s at most, 1500 hits at most).
    python3 tools/emuharness/kcrun.py build/welcome.xpr tools/probe_sidle.py"""
import os, re, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
S = {k: int(v, 16) for k, v in re.findall(r"^(\w+): EQU 0x([0-9A-F]+)$", (ROOT / "build/welcome/welcome.sym").read_text(), re.M)}
A, B = int(os.environ.get("A", "3725")), int(os.environ.get("B", "3742"))


def run(cmd):
    def tick():
        b = bytes.fromhex(cmd(f"mem read 0x{S['tick']:04X} 2 --view=ram").split()[1])
        return b[0] | b[1] << 8
    while tick() < A - 2:
        cmd("step frame 50" if tick() < A - 60 else "step frame 1")
    cmd(f"bp add 0x{S['sidle']:04X}")
    cmd(f"bp add 0x{S['sdpic']:04X}")
    for n in range(1500):
        cmd("run")
        r = cmd("wait bp 20000")
        if not r.startswith("OK"):
            print("  PROBE no breakpoint for 20 s:", r[:80], flush=True)
            break
        pc = int(re.search(r"PC=([0-9A-F]{4})", r)[1], 16)
        c = cmd("regs crtc")
        v = re.search(r"VCC=([0-9A-F]+) VLC=([0-9A-F]+) HCC=([0-9A-F]+)", c)
        t = tick()
        print(f"  PROBE tick {t} {'sidle' if pc == S['sidle'] else 'sdpic'} VCC {v[1]} VLC {v[2]} HCC {v[3]}" if v else f"  PROBE tick {t} pc {pc:04X} {c[:60]}", flush=True)
        if t > B:
            break
    print("[probe_sidle] done", flush=True)
