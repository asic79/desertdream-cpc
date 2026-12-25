"""probe: at disk 2's tick A (9100), the extra RAM's banks 6 and 7 (configs 0xC6, 0xC7 at 0x4000) against OUT's dlate6/7.bin; ends itself."""
import os, re, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = pathlib.Path(os.environ.get("OUT", str(ROOT / "build/welcome")))
p = {k: int(v, 16) for k, v in re.findall(r"^([\w.]+): EQU 0x([0-9A-F]+)$", (OUT / "welcome.sym").read_text(), re.M)}
A = int(os.environ.get("A", "9100"))


def run(cmd):
    word = lambda a: int.from_bytes(bytes.fromhex(cmd(f"mem read 0x{a:04X} 2 --view=ram").split()[1]), "little")
    tick = lambda: (word(p["tick"]) ^ 0x8000) - 0x8000
    for _ in range(400):
        if tick() >= A - 30:
            break
        cmd("step frame 25")
    print("  PROBE tick", tick(), flush=True)
    for j in (2, 3):
        want = (OUT / f"dlate{j}.bin").read_bytes()
        got = bytearray()
        for a in range(0, len(want), 0x400):
            n = min(0x400, len(want) - a)
            got += bytes.fromhex(cmd(f"mem read 0x{0x4000 + a:04X} {n} --bank={4 + j}").split()[1])
        bad = sum(1 for x, y in zip(got, want) if x != y)
        print(f"  PROBE bank {4 + j}: {len(want)} bytes, {bad} wrong", flush=True)
    print("[probe_bank] done", flush=True)
