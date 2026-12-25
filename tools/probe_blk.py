"""probe: page 0's 0x3FFB (the block) as read at ticks TICKS; ends itself."""
import os, re, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
S = {k: int(v, 16) for k, v in re.findall(r"^(\w+): EQU 0x([0-9A-F]+)$", (ROOT / "build/welcome/welcome.sym").read_text(), re.M)}


def run(cmd):
    tick = lambda: int.from_bytes(bytes.fromhex(cmd(f"mem read 0x{S['tick']:04X} 2 --view=ram").split()[1]), "little")
    for T in [int(t) for t in os.environ.get("TICKS", "3000 6000 9000 11000 12000 13040").split()]:
        for _ in range(800):
            t = tick()
            if t >= T:
                break
            cmd(f"step frame {max(1, min(50, T - t))}")
        print("  PROBE", tick(), "block", cmd("mem read 0x3FFB 1 --view=read"), flush=True)
    print("[probe_blk] done", flush=True)
