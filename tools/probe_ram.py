"""probe: at the welcome's tick A, dump the RAM 0x4000-0xFFFF to DUMP; ends itself."""
import os, re, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
p = {k: int(v, 16) for k, v in re.findall(r"^([\w.]+): EQU 0x([0-9A-F]+)$", pathlib.Path(os.environ["SYM"]).read_text(), re.M)}
A = int(os.environ.get("A", "300"))


def run(cmd):
    word = lambda a: int.from_bytes(bytes.fromhex(cmd(f"mem read 0x{a:04X} 2 --view=ram").split()[1]), "little")
    tick = lambda: (word(p["tick"]) ^ 0x8000) - 0x8000
    for _ in range(100):
        if tick() >= A - 30:
            break
        cmd("step frame 25")
    for _ in range(60):
        if tick() >= A:
            break
        cmd("step frame 1")
    print("  PROBE tick", tick(), flush=True)
    out = bytearray()
    for a in range(0x4000, 0x10000, 0x400):
        out += bytes.fromhex(cmd(f"mem read 0x{a:04X} 1024 --view=ram").split()[1])
    pathlib.Path(os.environ["DUMP"]).write_bytes(bytes(out))
    print("[probe_ram] done", len(out), flush=True)
