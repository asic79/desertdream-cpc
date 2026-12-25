"""probe: part1.xpr, PC and IM/interrupt state every 400 instructions from tick A to B (env), tick from intro.sym; 1500 samples."""
import os, re, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
B1 = ROOT / "build/part1"
def syms(f):
    return {k: int(v, 16) for k, v in re.findall(r"^(\w+): EQU 0x([0-9A-F]+)$", (B1 / f).read_text(), re.M)}
S = syms("intro.sym")
near = sorted({(v, f"{k}") for f in ("egypt.sym", "flight.sym", "rtcode.sym") for k, v in syms(f).items() if not k.isupper()})
A, B = int(os.environ.get("A", "4180")), int(os.environ.get("B", "4192"))


def name(pc):
    best = None
    for v, k in near:
        if v > pc:
            break
        best = (k, pc - v)
    return f"{best[0]}+{best[1]:X}" if best else f"{pc:04X}"


def run(cmd):
    def tick():
        b = bytes.fromhex(cmd(f"mem read 0x{S['tick']:04X} 2 --view=ram").split()[1])
        return b[0] | b[1] << 8
    def go_to(t):
        for _ in range(400):
            n = tick()
            if n >= t:
                return
            cmd(f"step frame {max(1, min(50, t - n))}")
    # the long way, as test_part1: section 2's credits (sect) then on
    go_to(30)
    cmd(f"mem write 0x{S['sect']:04X} 01")
    cmd(f"mem write 0x{S['pad_new']:04X} 02")
    cmd("step frame 30")
    go_to(A - 1)
    print("  PROBE at", tick(), flush=True)
    for n in range(16):
        cmd("step frame 1")
        v = bytes.fromhex(cmd(f"mem read 0x{S['vtime']:04X} 1 --view=ram").split()[1])[0]
        g = cmd("regs")
        print("  PROBE frame", tick(), "vtime", v, cmd("regs crtc")[3:120], re.search(r"PC=\w+", g)[0], re.search(r"IM=\w+", g)[0], flush=True)
    print("[probe_p1] done", flush=True)
