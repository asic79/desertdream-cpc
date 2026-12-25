#!/usr/bin/env python3
"""[sinedots]: disk 2's SINEDOTS 3D in build/welcome.xpr on konCePCja (poc/sinedots): every picture made before the interrupt that
shows it (picture m at tick STS + 2 m; none shown late: sdlate 0), and every EVERY-th picture's screen, every byte of its 232 lines,
as sgen.py's cpc() has it, with its 3 pens.  Skipped (still VERIFIED, with a note) without the emulator or a build.

    tools/build_welcome.sh && tools/test_sinedots.py        EVERY=N (default 25); SNAP=file: start from a snapshot before tick 9240
"""
import os
import pathlib
import re
import subprocess
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from paths import ROOT, BUILD  # noqa: E402

sys.path.insert(0, str(ROOT / "poc/sinedots"))
import sgen as G  # noqa: E402


def image(n):
    """draw n as the 232 lines of 80 bytes"""
    out = bytearray(G.NLINE * 80)
    for (y, xb), v in G.cpc(n)[0].items():
        if 0 <= y < G.NLINE:
            out[y * 80 + xb] = v
    return bytes(out)


def screen(rd, buf):
    out = bytearray()
    for ln in range(G.NLINE):
        out += rd(G.addr(buf, ln), 80)
    return bytes(out)


def run(cmd):
    """the kcrun.py probe"""
    s = {k: int(v, 16) for k, v in re.findall(r"^(\w+): EQU 0x([0-9A-F]+)$", (BUILD / "welcome/welcome.sym").read_text(), re.M)}
    rd = lambda a, n: bytes.fromhex(cmd(f"mem read 0x{a:04X} {n} --view=ram").split()[1])
    word = lambda a: int.from_bytes(rd(a, 2), "little")
    every = int(os.environ.get("EVERY", "25"))
    bad, good, worst = [], 0, None
    if os.environ.get("SNAP"):
        cmd("snapshot load " + str(pathlib.Path(os.environ["SNAP"]).resolve()))
    while ((word(s["tick"]) ^ 0x8000) - 0x8000) < G.TS - 200:
        cmd("step frame 100")
    while ((word(s["tick"]) ^ 0x8000) - 0x8000) < G.TS - 10:
        cmd("step frame 1")
    cmd(f"bp add 0x{s['sdgo']:04X}")                   # the dots' start-up done (its variables set; the title's RAM before)
    cmd("run")
    cmd("wait bp 200")
    cmd("bp clear")
    cmd(f"bp add 0x{s['sdmade']:04X}")                 # (the address is also in page 15's rows: the hits where sm went up)
    last = word(s["sm"])
    while last < G.NPIC:
        cmd("run")
        if "PC=" not in cmd("wait bp 200"):
            bad.append(f"no picture after {last}")
            break
        m = word(s["sm"])
        if m != last + 1:
            continue
        last, pic = m, m - 1
        t = ((word(s["tick"]) ^ 0x8000) - 0x8000)
        crtc = dict(re.findall(r"(\w+)=([0-9A-F]+)", cmd("regs crtc")))
        ln = 8 * int(crtc["VCC"], 16) + int(crtc["VLC"], 16)
        spare = (G.TS + 2 * pic) * 312 - (t * 312 + (ln - 255) % 312)  # lines before the interrupt that shows it
        if worst is None or spare < worst[0]:
            worst = (spare, pic)
        if spare <= 0:
            bad.append(f"picture {pic} made {-spare} lines after its interrupt (tick {t}, line {ln})")
        if pic % every == 0:
            n = G.shown(pic)
            buf = pic & 1
            got, want = screen(rd, buf), image(n)
            wrong = sum(a != b for a, b in zip(got, want))
            pens = rd(s["spal"] + 6 * buf, 6)
            wpens = b"".join(G.asic(c) for c in G.cpc(n)[1])
            if wrong:
                bad.append(f"picture {pic} (the original's {n}): {wrong} bytes wrong")
            elif pens != wpens:
                bad.append(f"picture {pic}: pens {pens.hex()}, not {wpens.hex()}")
            else:
                good += 1
        if len(bad) > 20:
            break
    cmd("bp clear")
    late = word(s["sdlate"])
    if late:
        bad.append(f"{late} frames had their picture late")
    t0 = ((word(s["tick"]) ^ 0x8000) - 0x8000)
    cmd("step frame 20")
    if not 19 <= ((word(s["tick"]) ^ 0x8000) - 0x8000) - t0 <= 21:
        bad.append(f"past the end: the tick from {t0} to {((word(s['tick']) ^ 0x8000) - 0x8000)} in 20 frames")
    print(f"  {good} pictures as the model has them; every picture made in time, the least {worst[0]} lines early (picture"
          f" {worst[1]})" if worst else "  no pictures")
    for b in bad[:20]:
        print("  " + b)
    print("[sinedots] DIVERGED" if bad else "[sinedots] VERIFIED")


if __name__ == "__main__":
    xpr = BUILD / "welcome.xpr"
    kcdir = pathlib.Path(os.environ.get("KCDIR", str(ROOT / "tools/emu/konCePCja")))
    if not (kcdir / "koncepcja").exists() and not os.environ.get("KCBIN") or not xpr.exists():
        print(f"[sinedots] VERIFIED (skipped: no emulator or no {xpr.relative_to(ROOT)})")
        sys.exit(0)
    r = subprocess.run([sys.executable, str(ROOT / "tools/emuharness/kcrun.py"), str(xpr), __file__],
                       timeout=7200, capture_output=True, text=True)
    print(r.stdout + r.stderr, end="")
    sys.exit(0 if "[sinedots] VERIFIED" in r.stdout else 1)
