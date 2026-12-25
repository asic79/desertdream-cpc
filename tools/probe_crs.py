"""probe: ticks A to B (13035-13050): the beam (CRTC VCC/RA, the ASIC's line) at crstep1's entry and at d2frame's; ends itself."""
import os, re, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
S = {k: int(v, 16) for k, v in re.findall(r"^(\w+): EQU 0x([0-9A-F]+)$", (ROOT / "build/welcome/welcome.sym").read_text(), re.M)}
A, B = int(os.environ.get("A", "13035")), int(os.environ.get("B", "13050"))


def run(cmd):
    rd = lambda a, n: bytes.fromhex(cmd(f"mem read 0x{a:04X} {n} --view=ram").split()[1])
    tick = lambda: int.from_bytes(rd(S["tick"], 2), "little")
    for _ in range(800):
        t = tick()
        if t >= A:
            break
        cmd(f"step frame {max(1, min(50, A - t))}")
    first = True
    for _ in range(3 * (B - A + 2)):
        cmd("bp clear")
        cmd(f"bp add 0x{S[os.environ.get('AT', 'crstep1')]:04X}")
        cmd("run")
        r = cmd("wait bp 3000")
        c = cmd("regs crtc").replace("\n", " ")
        vcc = re.search(r"VCC\D*(\d+)", c)
        ra = re.search(r"\bRA\D*(\d+)", c)
        ln = re.search(r"(?:line|VLC|scanline)\D*(\d+)", c, re.I)
        if first:
            print("  PROBE crtc text:", c[:300], flush=True)
            first = False
        f = dict(re.findall(r"(\w+)=([0-9A-F]+)", c))
        print(f"  PROBE {tick()} R4 {f.get('R4')} VCC {f.get('VCC')} VLC {f.get('VLC')} SL {f.get('SL')} HCC {f.get('HCC')}", flush=True)
        if tick() > B:
            break
    cmd("bp clear")
    print("[probe_crs] done", flush=True)
