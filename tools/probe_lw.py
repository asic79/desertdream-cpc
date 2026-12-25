"""probe: writes to the drum list's volume ADDR (0x9B4A) from tick A (13056): tick, PC, HL, DE, the bytes the CPU reads at HL-1; GA state; ends itself."""
import os, re, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
S = {k: int(v, 16) for k, v in re.findall(r"^(\w+): EQU 0x([0-9A-F]+)$", (ROOT / "build/welcome/welcome.sym").read_text(), re.M)}
A, ADDR = int(os.environ.get("A", "13056")), int(os.environ.get("ADDR", "0x9B4A"), 16)


def run(cmd):
    tick = lambda: int.from_bytes(bytes.fromhex(cmd(f"mem read 0x{S['tick']:04X} 2 --view=ram").split()[1]), "little")
    for _ in range(800):
        t = tick()
        if t >= A:
            break
        cmd(f"step frame {max(1, min(50, A - t))}")
    print("  PROBE at", tick(), cmd(f"wp add 0x{ADDR:04X} 1 w")[:40], flush=True)
    for n in range(8):
        cmd("run")
        r = cmd(f"wait bp {os.environ.get('WAITMS', '3000')}")
        if not r.startswith("OK"):
            print("  PROBE none", r[:50], flush=True)
            break
        g = cmd("regs")
        f = dict(re.findall(r"(\w+)=([0-9A-F]+)", g))
        hl = int(f.get("HL", "0"), 16)
        print(f"  PROBE {tick()} {r[:40]} HL={f.get('HL')} DE={f.get('DE')} SP={f.get('SP')} list={cmd(f'mem read 0x{ADDR:04X} 1 --view=ram')}"
              f" src(read)={cmd(f'mem read 0x{(hl - 1) & 0xFFFF:04X} 4 --view=read')} ga={cmd('regs ga')[:160]}", flush=True)
    cmd("wp clear")
    print("[probe_lw] done", flush=True)
