"""probe: at tick A (12418): d_go's list (volumes), d_page, d_src, d_pk, ramcfg, garom; ends itself."""
import os, re, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
S = {k: int(v, 16) for k, v in re.findall(r"^(\w+): EQU 0x([0-9A-F]+)$", (ROOT / "build/welcome/welcome.sym").read_text(), re.M)}
A = int(os.environ.get("A", "12418"))


def run(cmd):
    rd = lambda a, n: bytes.fromhex(cmd(f"mem read 0x{a:04X} {n} --view=ram").split()[1])
    tick = lambda: int.from_bytes(rd(S["tick"], 2), "little")
    for _ in range(800):
        t = tick()
        if t >= A:
            break
        cmd(f"step frame {max(1, min(50, A - t))}")
    if os.environ.get("LATER"):
        cmd(f"step {os.environ['LATER']}")
    go = int.from_bytes(rd(S["d_go"], 2), "little")
    lst = rd(go, 626) if go else b""
    ops = [lst[k] | lst[k + 1] << 8 for k in range(0, len(lst), 2)]
    vol = []
    for op in ops:
        if op == 0x4020:
            break
        if op >> 12 == 0:
            vol.append(op & 255)
    print("  PROBE tick", tick(), "d_go", hex(go), "n", len(vol), "vols", vol, flush=True)
    print("  PROBE raw", lst.hex(), flush=True)
    for k in ("d_page", "d_pk", "ramcfg", "garom", "uppage", "musmode"):
        if k in S:
            print("  PROBE", k, rd(S[k], 1).hex(), flush=True)
    print("  PROBE d_src", rd(S["d_src"], 2)[::-1].hex(), flush=True)
    print("[probe_drum] done", flush=True)
