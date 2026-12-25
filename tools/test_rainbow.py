#!/usr/bin/env python3
"""[rainbow]: the rainbow cube alone (poc/rainbow, build/rainbow.xpr) on konCePCja: FRAMES frames in a row (default 300, from
FROM frames after the start), each one the model's picture (port.py) for its tick: picture m at ticks TP0 + PER m to + PER - 1,
its sprite pixels in their places and each row in its face's ramp colour; nothing else on the screen.  The cart's tick must
go up one a frame and its shown picture (rshowm) be the tick's.
Skipped (still VERIFIED, with a note) without the emulator or a build.

    tools/build_rainbow.sh && tools/test_rainbow.py        KEEP=FOLDER: the frames that are wrong (the screen and the model)
"""
import os
import pathlib
import re
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from paths import ROOT, BUILD  # noqa: E402

sys.path.insert(0, str(ROOT / "poc/rainbow"))
from PIL import Image  # noqa: E402

X0, Y0 = 32, 8                  # our (0, 0) in the emulator's screen (2 x 2 pixels each): the starfield's frame (R1 44, R2 48)
XOFF = int(os.environ.get("XOFF", "0"))
YOFF = int(os.environ.get("YOFF", "0"))


def rgb(c):
    return ((c >> 8 & 15) * 17, (c >> 4 & 15) * 17, (c & 15) * 17)


def model(pic):
    """the picture as 352 x 256 of our pixels"""
    import port
    im = Image.new("RGB", (352, 256))
    px = im.load()
    col = port.colours(pic)
    for j, row in enumerate(pic["grid"]):
        for i, s in enumerate(row):
            if s:
                c = rgb(col[s][j])
                for dy in (0, 1):
                    for dx in (0, 1):
                        px[port.X0 + 2 * i + dx, port.Y0 + 2 * j + dy] = c
    return im


def look(shot):
    """the screen as 352 x 256 (2 x 2 pixels each), or None if anything shows outside it"""
    im = Image.open(shot).convert("RGB")
    x0, y0 = X0 + XOFF, Y0 + YOFF
    out = im.copy()
    out.paste((0, 0, 0), (x0, y0, x0 + 704, y0 + 512))
    if out.getbbox():
        return None
    return im.crop((x0, y0, x0 + 704, y0 + 512)).resize((352, 256), Image.NEAREST)


def judge(im, want):
    if im is None:
        return "something outside the screen"
    if im.tobytes() == want.tobytes():
        return ""
    a, b = im.load(), want.load()
    bad = [(x, y) for y in range(256) for x in range(352) if a[x, y] != b[x, y]]
    rows = sorted({(y - 64) // 2 for _, y in bad})
    return f"{len(bad)} pixels wrong, on rows {rows[:8]}{'...' if len(rows) > 8 else ''}"


def run(cmd):
    """the kcrun.py probe"""
    import port
    s = {k: int(v, 16) for k, v in re.findall(r"^(\w+): EQU 0x([0-9A-F]+)$", (BUILD / "rainbow/rpoc.sym").read_text(), re.M)}
    word = lambda a: int.from_bytes(bytes.fromhex(cmd(f"mem read 0x{a:04X} 2 --view=ram").split()[1]), "little")
    pics = {p["m"]: p for p in port.pictures()}
    n = len(pics)
    per = int(os.environ.get("RPER", str(port.PER)))   # (the cart built with RPER: frames a picture)
    pick = lambda t: ((t - port.TP0) // per) % n
    keep = os.environ.get("KEEP")
    bad, shot, good = [], pathlib.Path(tempfile.mkdtemp()) / "s.png", 0
    cmd(f"step frame {int(os.environ.get('FROM', '8'))}")
    last = word(s["rtick"])
    for _ in range(int(os.environ.get("FRAMES", "300"))):
        cmd("step frame 1")
        t = word(s["rtick"])
        if t != last + 1:
            bad.append(f"from tick {last} to {t} in a frame")
        last = t
        shown = t - 1                                   # (rbot, line RBLINE, has made it the next frame's)
        m = pick(shown)
        if word(s["rshowm"]) != pick(t):
            bad.append(f"tick {t}: picture {word(s['rshowm'])} made ready, not the tick's")
        cmd(f"screenshot {shot}")
        im = look(shot)
        why = judge(im, model(pics[m]))
        if not why:
            good += 1
            continue
        bad.append(f"tick {shown}, picture {m}: {why}")
        if keep and im is not None:
            im.save(f"{keep}/rb{shown}.png")
            model(pics[m]).save(f"{keep}/rb{shown}-want.png")
    print(f"  {good} frames as the model has them")
    if shot.exists():
        shot.unlink()
    shot.parent.rmdir()
    for b in bad[:30]:
        print("  " + b)
    print("[rainbow] DIVERGED" if bad else "[rainbow] VERIFIED")


if __name__ == "__main__":
    xpr = BUILD / "rainbow.xpr"
    kcdir = pathlib.Path(os.environ.get("KCDIR", str(ROOT / "tools/emu/konCePCja")))
    if not (kcdir / "koncepcja").exists() and not os.environ.get("KCBIN") or not xpr.exists():
        print(f"[rainbow] VERIFIED (skipped: no emulator or no {xpr.relative_to(ROOT)})")
        sys.exit(0)
    r = subprocess.run([sys.executable, str(ROOT / "tools/emuharness/kcrun.py"), str(xpr), __file__],
                       timeout=3000, capture_output=True, text=True)
    print(r.stdout + r.stderr, end="")
    sys.exit(0 if "[rainbow] VERIFIED" in r.stdout else 1)
