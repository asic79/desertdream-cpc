"""probe: the tune call that starts at tick A (11288, from fb_t0): its PC every STEP (20) instructions till fb_t0+3; counts by symbol; ends itself."""
import os, re, pathlib, collections
ROOT = pathlib.Path(__file__).resolve().parents[1]
S = {k: int(v, 16) for k, v in re.findall(r"^(\w+): EQU 0x([0-9A-F]+)$", (ROOT / "build/welcome/welcome.sym").read_text(), re.M)}
A, STEP = int(os.environ.get("A", "11288")), int(os.environ.get("STEP", "20"))
near = sorted((v, k) for k, v in S.items() if not k.isupper())


def name(pc):
    best = "?"
    for v, k in near:
        if v > pc:
            break
        best = k
    return best


def run(cmd):
    tick = lambda: int.from_bytes(bytes.fromhex(cmd(f"mem read 0x{S['tick']:04X} 2 --view=ram").split()[1]), "little")
    for _ in range(800):
        t = tick()
        if t >= A - 1:
            break
        cmd(f"step frame {max(1, min(50, A - 1 - t))}")
    cmd(f"bp add 0x{S['d2frame']:04X}")
    for _ in range(5):
        cmd("run")
        cmd("wait bp 20000")
        if tick() >= A:
            break
    print("  PROBE start tick", tick(), flush=True)
    cmd("bp clear")
    end = S["fb_t0"] + 3
    cnt = collections.Counter()
    for n in range(600):
        g = cmd("regs")
        pc = int(re.search(r"PC=([0-9A-F]{4})", g)[1], 16)
        if end <= pc < end + 0x180:
            break
        cnt[name(pc)] += 1
        cmd(f"step {STEP}")
    print("  PROBE samples", n, sorted(cnt.items(), key=lambda x: -x[1])[:25], flush=True)
    print("[probe_prof] done", flush=True)
