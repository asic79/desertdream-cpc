"""probe: from tick A (12416) the next tvbank: every instruction till its ret (4000 at most); PCs outside tvnib's loop printed."""
import os, re, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
S = {k: int(v, 16) for k, v in re.findall(r"^(\w+): EQU 0x([0-9A-F]+)$", (ROOT / "build/welcome/welcome.sym").read_text(), re.M)}
A = int(os.environ.get("A", "12416"))
near = sorted((v, k) for k, v in S.items() if not k.isupper())


def name(pc):
    best = None
    for v, k in near:
        if v > pc:
            break
        best = (k, pc - v)
    return f"{best[0]}+{best[1]:X}" if best else "?"


def run(cmd):
    rd = lambda a, n: bytes.fromhex(cmd(f"mem read 0x{a:04X} {n} --view=ram").split()[1])
    tick = lambda: int.from_bytes(rd(S["tick"], 2), "little")
    for _ in range(800):
        t = tick()
        if t >= A:
            break
        cmd(f"step frame {max(1, min(50, A - t))}")
    cmd(f"bp add 0x{S['tvbank']:04X}")
    cmd("run")
    print("  PROBE bp", cmd("wait bp 20000")[:60], "tick", tick(), flush=True)
    cmd("bp clear")
    lo, hi = S["tvnib"], S["tvnib"] + 0x200
    for n in range(4000):
        g = cmd("regs")
        pc = int(re.search(r"PC=([0-9A-F]{4})", g)[1], 16)
        if not lo <= pc < hi:
            print(f"  PROBE {n} {pc:04X} {name(pc)} " + " ".join(re.findall(r"\b(?:HL|DE|SP|IX)=\w+", g)), flush=True)
        if n > 3 and pc == S["irqend"] + 999:
            break
        r = cmd("step 1")
        if n > 10 and lo <= pc < hi and False:
            pass
        if pc == S["tvbank"] + 0 and n > 5:
            break
        if n > 20 and not (lo <= pc < hi) and pc < S["tvbank"] - 0x100:
            pass
        if "ret" in r and False:
            break
        if n > 5 and pc > S["tvbank"] + 8 and pc < S["tvbank"] + 0x14:
            print("  PROBE tvbank tail reached", flush=True)
            break
    print("[probe_tvb] done", flush=True)
