"""probe: N bytes at ADDR (RAM) at the ticks TICKS; ends itself."""
import os, re, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
S = {k: int(v, 16) for k, v in re.findall(r"^(\w+): EQU 0x([0-9A-F]+)$", (ROOT / "build/welcome/welcome.sym").read_text(), re.M)}
ADDR, N = int(os.environ.get("ADDR", "0x9CE8"), 16), int(os.environ.get("N", "16"))


def run(cmd):
    tick = lambda: int.from_bytes(bytes.fromhex(cmd(f"mem read 0x{S['tick']:04X} 2 --view=ram").split()[1]), "little")
    for T in [int(t) for t in os.environ.get("TICKS", "300 2000 4000 6000 8000 9000 11000 13000").split()]:
        for _ in range(800):
            t = tick()
            if t >= T:
                break
            cmd(f"step frame {max(1, min(50, T - t))}")
        print("  PROBE", tick(), cmd(f"mem read 0x{ADDR:04X} {N} --view=ram"), flush=True)
    print("[probe_mem] done", flush=True)
