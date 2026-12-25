"""probe: disk 2 joined (welcome.xpr): at the welcome's tick A (env, signed): the CRTC, the gate array, the ASIC; ends itself."""
import os, re, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
p = {k: int(v, 16) for k, v in re.findall(r"^([\w.]+): EQU 0x([0-9A-F]+)$", (ROOT / os.environ.get("SYM", "build/welcome/welcome.sym")).read_text(), re.M)}
A = int(os.environ.get("A", "56"))


def run(cmd):
    word = lambda a: int.from_bytes(bytes.fromhex(cmd(f"mem read 0x{a:04X} 2 --view=ram").split()[1]), "little")
    tick = lambda: (word(p["tick"]) ^ 0x8000) - 0x8000
    cmd("step frame 20")
    for _ in range(300):
        t = tick()
        if A <= t < A + 50 and t > -100:
            break
        cmd("step frame 1")
    print("  PROBE tick", tick(), flush=True)
    print("  PROBE crtc", cmd("regs crtc")[:400].replace("\n", " | "), flush=True)
    print("  PROBE ga", cmd("regs ga")[:400].replace("\n", " | "), flush=True)
    print("  PROBE asic", cmd("regs asic")[:200].replace("\n", " | "), flush=True)
    print("[probe_join] done", flush=True)


_run = run


def run(cmd):
    _run(cmd)
    out = bytearray()
    for a in range(0xC000, 0x10000, 0x400):
        out += bytes.fromhex(cmd(f"mem read 0x{a:04X} 1024 --view=ram").split()[1])
    pathlib.Path(os.environ.get("DUMP", "cache/work/bank3.bin")).write_bytes(bytes(out))
    print("  PROBE dumped", len(out), flush=True)


_run2 = run


def run(cmd):
    _run2(cmd)
    for k in range(int(os.environ.get("SHOTS", "0"))):
        f = f"cache/work/keep_op/shot{k}.png"
        cmd(f"screenshot {f}")
        print("  PROBE shot", k, "tick", (int.from_bytes(bytes.fromhex(cmd(f"mem read 0x{p['tick']:04X} 2 --view=ram").split()[1]), "little") ^ 0x8000) - 0x8000, flush=True)
        cmd("step frame 1")
