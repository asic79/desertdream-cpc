"""probe: part1.xpr, each interrupt (isr) and frame part from tick A to B: tick, CRTC line, rptr, the PRI it set; 400 hits, 20 s a wait."""
import os, re, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
B1 = ROOT / "build/part1"
def syms(f):
    return {k: int(v, 16) for k, v in re.findall(r"^(\w+): EQU 0x([0-9A-F]+)$", (B1 / f).read_text(), re.M)}
S, E = syms("intro.sym"), syms("egypt.sym")
A, B = int(os.environ.get("A", "4181")), int(os.environ.get("B", "4184"))


def run(cmd):
    def w(a, n=2):
        b = bytes.fromhex(cmd(f"mem read 0x{a:04X} {n} --view=ram").split()[1])
        return b[0] | (b[1] << 8 if n == 2 else 0)
    def go_to(t):
        for _ in range(400):
            n = w(S["tick"])
            if n >= t:
                return
            cmd(f"step frame {max(1, min(50, t - n))}")
    go_to(30)
    cmd(f"mem write 0x{S['sect']:04X} 01")
    cmd(f"mem write 0x{S['pad_new']:04X} 02")
    cmd("step frame 30")
    go_to(A)
    cmd(f"bp add 0x{E['isr']:04X}")
    cmd(f"bp add 0x{E['frame']:04X}")
    cmd(f"bp add 0x{E['iret']:04X}")
    for n in range(400):
        cmd("run")
        r = cmd("wait bp 20000")
        if not r.startswith("OK"):
            print("  PROBE no hit for 20 s", r[:60], flush=True)
            break
        pc = int(re.search(r"PC=([0-9A-F]{4})", r)[1], 16)
        c = re.search(r"VCC=([0-9A-F]+) VLC=([0-9A-F]+) HCC=([0-9A-F]+)", cmd("regs crtc"))
        line = int(c[1], 16) * 8 + int(c[2], 16)
        t = w(S["tick"])
        print(f"  PROBE {t} {'isr' if pc == E['isr'] else 'frame' if pc == E['frame'] else 'iret'} line {line} hcc {c[3]} rptr {w(E['rptr']):04X} lowoff {w(E['LOWOFF'], 1)}", flush=True)
        if t > B:
            break
    print("[probe_p1irq] done", flush=True)
