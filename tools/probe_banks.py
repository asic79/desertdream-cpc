"""probe: the extra RAM's 4 banks dumped (cache/work/banks/T_b.bin) at the ticks TICKS (env); ends itself."""
import os, re, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
S = {k: int(v, 16) for k, v in re.findall(r"^(\w+): EQU 0x([0-9A-F]+)$", (ROOT / "build/welcome/welcome.sym").read_text(), re.M)}
OUT = ROOT.parent / "banks"
OUT.mkdir(exist_ok=True)
TICKS = [int(t) for t in os.environ.get("TICKS", "5000 9000 10700 11500 12400").split()]


def run(cmd):
    def tick():
        b = bytes.fromhex(cmd(f"mem read 0x{S['tick']:04X} 2 --view=ram").split()[1])
        return b[0] | b[1] << 8
    for T in TICKS:
        for _ in range(800):
            t = tick()
            if t >= T:
                break
            cmd(f"step frame {max(1, min(50, T - t))}")
        for b in range(4, 8):
            data = b"".join(bytes.fromhex(cmd(f"mem read 0x{0x4000 + o:04X} 1024 --bank={b}").split()[1]) for o in range(0, 16384, 1024))
            (OUT / f"{T}_{b}.bin").write_bytes(data)
        print(f"  PROBE {tick()} dumped", flush=True)
    print("[probe_banks] done", flush=True)
