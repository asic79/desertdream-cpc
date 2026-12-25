"""probe: the starfield's idle work near its late frames (ticks A to B, env): at each sidle and sdpic entry the tick, the CRTC's line;
prints as it goes, ends itself (each wait 20 s at most, 1500 hits at most).
    python3 tools/emuharness/kcrun.py build/welcome.xpr tools/probe_mus.py"""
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
    cmd(f"bp add 0x{S['d2frame']:04X}")
    cmd(f"bp add 0x{S['irqend']:04X}")
    if os.environ.get("RETBP"):
        cmd(f"bp add 0x{S[os.environ['RETBP']] + int(os.environ.get('RETOFF', '0')):04X}")
    for n in range(1500):
        cmd("run")
        r = cmd("wait bp 20000")
        if not r.startswith("OK"):
            print("  PROBE no breakpoint for 20 s:", r[:80], flush=True)
            break
        pc = int(re.search(r"PC=([0-9A-F]{4})", r)[1], 16)
        g = cmd("regs")
        c = cmd("regs crtc")
        v = re.search(r"VCC=([0-9A-F]+) VLC=([0-9A-F]+) HCC=([0-9A-F]+)", c)
        t = tick()
        sp = int(re.search(r"SP=([0-9A-F]{4})", g)[1], 16) if "SP=" in g else 0
        ret = bytes.fromhex(cmd(f"mem read 0x{sp:04X} 2 --view=ram").split()[1])
        rv = ret[0] | ret[1] << 8
        who = min(((rv - v2, k) for k, v2 in S.items() if v2 <= rv and not k.isupper()), default=(0, "?"))
        print(f"  PROBE tick {t} {'d2frame' if pc == S['d2frame'] else 'irqend' if pc == S['irqend'] else 'ret'} VCC {v[1]} VLC {v[2]} HCC {v[3]} from {who[1]}+{who[0]:X}" if v else f"  PROBE tick {t} pc {pc:04X} {c[:60]}", flush=True)
        if t > B:
            break
    print("[probe_mus] done", flush=True)
