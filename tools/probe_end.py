"""probe: the end (disk 1) as test_theend.py reaches it; at tick A (env, 12396): the CRTC, the ASIC's split and scroll; ends itself."""
import os, re, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "poc/theend"))
import theend as te
p = {k: int(v, 16) for k, v in re.findall(r"^([\w.]+): EQU 0x([0-9A-F]+)$", (ROOT / "build/part1/picture.sym").read_text(), re.M)}
A = int(os.environ.get("A", "12396"))


def run(cmd):
    word = lambda a, n=2: int.from_bytes(bytes.fromhex(cmd(f"mem read 0x{a:04X} {n} --view=ram").split()[1]), "little")
    tick = lambda: word(p["tick"])
    cmd("step frame 155")
    cmd(f"mem write 0x{p['sect']:04X} 06")
    for _ in range(20):
        cmd(f"mem write 0x{p['pad_new']:04X} 02")
        cmd("step frame 60")
        if tick() >= te.BEGIN:
            break
    print("  PROBE at", tick(), "BEGIN", te.BEGIN, flush=True)
    for _ in range(400):
        t = tick()
        if t >= A:
            break
        cmd(f"step frame {max(1, min(50, A - t))}")
    print("  PROBE tick", tick(), flush=True)
    print("  PROBE crtc", cmd("regs crtc")[:600].replace("\n", " | "), flush=True)
    print("  PROBE asic", cmd("regs asic")[:600].replace("\n", " | "), flush=True)
    print("[probe_end] done", flush=True)
