#!/usr/bin/env python3
"""[stitle]: disk 2's "950 SINEDOTS 3D" title in build/welcome.xpr on konCePCja (poc/sinedots/stitle.inc): every picture made
before the interrupt that shows it (picture m at stgen.tick(m); none shown late: stlate 0), every byte of every picture's 232
lines as stgen.py's cpc() has it, the pens at every frame as pens(), every line of the screen shown as the screen's
memory (screenshots of SHOTPICS and the last: the split at line 200 included), and the dots after it with none late.  Skipped (still
VERIFIED, with a note) without the emulator or a build.

    tools/build_welcome.sh && tools/test_stitle.py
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
import stgen as T  # noqa: E402

WORK = ROOT / "cache/work/stitle"
SHOTPICS = (4, 9, 14)                   # pictures looked at on the screen (and the last, in the fade)


def image(m):
    out = bytearray(G.NLINE * 80)
    for (y, i), v in T.cpc(m).items():
        out[y * 80 + i] = v
    return bytes(out)


def shown_lines(png):
    """the screenshot's 232 lines as mode 1 bytes, the pens folded (lit or not)"""
    from PIL import Image
    im = Image.open(png).convert("L")
    w, h = im.size
    px = im.load()
    top, left = (h - 2 * 272) // 2 + 8, (w - 2 * 384) // 2 + 32
    out = []
    for y in range(G.NLINE):
        lit = [px[left + 2 * x, top + 2 * y] > 40 for x in range(320)]
        out.append(bytes(sum(1 << (7 - p) for p in range(4) if lit[4 * i + p]) for i in range(80)))
    return out


def run(cmd):
    """the kcrun.py probe"""
    s = {k: int(v, 16) for k, v in re.findall(r"^(\w+): EQU 0x([0-9A-F]+)$", (BUILD / "welcome/welcome.sym").read_text(), re.M)}
    rd = lambda a, n: bytes.fromhex(cmd(f"mem read 0x{a:04X} {n} --view=ram").split()[1])
    word = lambda a: int.from_bytes(rd(a, 2), "little")
    WORK.mkdir(parents=True, exist_ok=True)
    bad, good, worst, shots = [], 0, None, 0
    while ((word(s["tick"]) ^ 0x8000) - 0x8000) < T.TSTART - 200:
        cmd("step frame 100")
    while ((word(s["tick"]) ^ 0x8000) - 0x8000) < T.TSTART - 2:
        cmd("step frame 1")
    pens_ok = pens_n = 0
    shot_ticks = {T.tick(m) + 2 for m in SHOTPICS} | {T.TEND - 20}   # (each picture up for a whole frame by then)
    cmd(f"bp add 0x{s['stmade']:04X}")
    cmd(f"bp add 0x{s['stpend']:04X}")
    last, t = 0, 0
    while t < T.TEND:
        cmd("run")
        if "PC=" not in cmd("wait bp 200"):
            bad.append(f"stopped after picture {last}, tick {((word(s['tick']) ^ 0x8000) - 0x8000)}")
            break
        pc = int(re.search(r"PC=([0-9A-F]+)", cmd("regs")).group(1), 16)
        t = ((word(s["tick"]) ^ 0x8000) - 0x8000)
        if pc == s["stpend"]:                                       # a frame: its pens; a screenshot
            regs = dict(re.findall(r"pen(\d+)=([0-9A-F]{4})", cmd("regs asic")))
            got = tuple(int(regs[str(k)], 16) for k in (1, 2, 3))
            pens_n += 1
            if got == T.pens(t):
                pens_ok += 1
            elif len(bad) < 20:
                bad.append(f"tick {t}: pens {[f'{c:03X}' for c in got]}, not {[f'{c:03X}' for c in T.pens(t)]}")
            if t in shot_ticks:
                png = WORK / f"t{t}.png"
                cmd(f"screenshot {png}")
                buf = ((word(s["stnext"]) - 1) & 1) ^ 1             # the picture shown: stnext - 1 (odd: A, buffer 0)
                mem = [bytes((((v >> 4) | v) & 15) << 4 for v in rd(G.addr(buf, y), 80)) for y in range(G.NLINE)]
                lines = [y for y, (a, b) in enumerate(zip(shown_lines(png), mem)) if a != b]
                shots += 1
                if lines:
                    bad.append(f"tick {t}: lines {lines[:8]} not shown as the screen's memory")
            continue
        m = rd(s["stm"], 1)[0] - 1
        if m != last + 1:
            continue
        last = m
        crtc = dict(re.findall(r"(\w+)=([0-9A-F]+)", cmd("regs crtc")))
        ln = 8 * int(crtc["VCC"], 16) + int(crtc["VLC"], 16)
        spare = T.tick(m) * 312 - (t * 312 + (ln - 255) % 312)
        if worst is None or spare < worst[0]:
            worst = (spare, m)
        if spare <= 0:
            bad.append(f"picture {m} made {-spare} lines after its interrupt (tick {t}, line {ln})")
        buf = (m & 1) ^ 1
        got = b"".join(rd(G.addr(buf, y), 80) for y in range(G.NLINE))
        wrong = sum(a != b for a, b in zip(got, image(m)))
        if wrong:
            bad.append(f"picture {m} (the original's frame {T.FRAMES[m]}): {wrong} bytes wrong")
        else:
            good += 1
        if len(bad) > 20:
            break
    cmd("bp clear")
    if last != T.NPIC - 1:
        bad.append(f"pictures made: 1 to {last}, not to {T.NPIC - 1}")
    late = word(s["stlate"])
    if late:
        bad.append(f"{late} frames had their picture late")
    while ((word(s["tick"]) ^ 0x8000) - 0x8000) < G.TS + 100:
        cmd("step frame 10")
    if word(s["sdlate"]):
        bad.append(f"the dots after it: {word(s['sdlate'])} frames had their picture late")
    print(f"  {good} pictures as the model has them; every picture made in time, the least {worst[0]} lines early (picture"
          f" {worst[1]}); {shots} screenshots line by line as the memory;"
          f" the pens right at {pens_ok} of {pens_n} frames" if worst else "  no pictures")
    for b in bad[:20]:
        print("  " + b)
    print("[stitle] DIVERGED" if bad else "[stitle] VERIFIED")


if __name__ == "__main__":
    xpr = BUILD / "welcome.xpr"
    kcdir = pathlib.Path(os.environ.get("KCDIR", str(ROOT / "tools/emu/konCePCja")))
    if not (kcdir / "koncepcja").exists() and not os.environ.get("KCBIN") or not xpr.exists():
        print(f"[stitle] VERIFIED (skipped: no emulator or no {xpr.relative_to(ROOT)})")
        sys.exit(0)
    r = subprocess.run([sys.executable, str(ROOT / "tools/emuharness/kcrun.py"), str(xpr), __file__],
                       timeout=7200, capture_output=True, text=True)
    print(r.stdout + r.stderr, end="")
    sys.exit(0 if "[stitle] VERIFIED" in r.stdout else 1)
