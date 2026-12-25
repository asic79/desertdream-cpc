#!/usr/bin/env python3
"""The wipe's raster version: when is the ASIC's soft scroll taken for a line?  (tools/emutests/lineraster_test.asm)

For each D, the cart writes a new scroll D us into each of 150 lines' 64 us (timed from the raster interrupt); a screenshot
in konCePCja (headless, faithful tier) and in AceDL (private display :78, its web API) gives each screen line's scroll along
it.  Per D and emulator: the line n = 0's write shows on (from the pattern's top), how many lines end on a wrong value, and
the lines whose scroll changes part-way (where: us into the window).  AceDL keeps only even scrolls (FINDINGS).

    tools/test_lineraster.py [D ...]        (default 0 3 ... 48 49)        work files in cache/work/lineraster
"""
import base64, json, os, pathlib, socket, subprocess, sys, time
from PIL import Image

TOP = pathlib.Path(__file__).resolve().parents[1]
W = TOP / "cache/work/lineraster"
NL = 150
PY = str(TOP / ".venv/bin/python") if (TOP / ".venv/bin/python").exists() else sys.executable


def build(d):
    raw, cpr = W / f"sw{d}.bin", W / f"sw{d}.cpr"
    subprocess.run([str(TOP / "tools/sjasmplus"), "--nologo", f"-DSWEEP={d}", f"--raw={raw}",
                    str(TOP / "tools/emutests/lineraster_test.asm")], check=True, stdout=subprocess.DEVNULL)
    subprocess.run([PY, str(TOP / "tools/mkcpr.py"), str(cpr), str(raw)], check=True, stdout=subprocess.DEVNULL)
    return cpr


def kc(cart, png):
    probe = W / "kcprobe.py"
    probe.write_text(f"def run(cmd):\n    cmd('step frame 60')\n    cmd('screenshot {png}')\n")
    env = dict(os.environ, KONCPC_TIER="faithful")
    subprocess.run([PY, str(TOP / "tools/emuharness/kcrun.py"), str(cart), str(probe)], check=True, env=env,
                   stdout=subprocess.DEVNULL, timeout=300)


def ace(cart, png, port=6789):
    xvfb = TOP / "cache/work/xv/usr/bin/Xvfb"
    xvfb = str(xvfb) if xvfb.exists() else "Xvfb"
    home = W / "acehome"
    home.mkdir(exist_ok=True)
    x = subprocess.Popen([xvfb, ":78", "-screen", "0", "1600x1200x24", "-nolisten", "tcp"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    a = None
    try:
        time.sleep(1)
        env = {k: v for k, v in os.environ.items() if k != "WAYLAND_DISPLAY"}
        env.update(DISPLAY=":78", SDL_VIDEODRIVER="x11", SDL_AUDIODRIVER="dummy", HOME=str(home))
        a = subprocess.Popen(["./AceDL", "-skipConfigFile", "-focusBug", "-crtc", "3", "-ram", "64", "-alone", "-win", "main",
                              "0x0", "-enable_webapi", "-web_port", str(port), str(cart)],
                             cwd=TOP / "tools/emu/AceDL", env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        def q(obj):
            s = socket.create_connection(("127.0.0.1", port), timeout=5)
            s.sendall(json.dumps(obj).encode())
            s.shutdown(socket.SHUT_WR)
            out = b""
            while (b := s.recv(65536)):
                out += b
            s.close()
            return out

        for _ in range(60):
            time.sleep(0.3)
            try:
                q({"cmd": "getStatus"})
                break
            except OSError:
                pass
        else:
            raise SystemExit("AceDL did not start")
        time.sleep(3)
        r = json.loads(q({"cmd": "getScreen"}))
        png.write_bytes(base64.b64decode(r["data"]))
    finally:
        for p in (a, x):
            if p:
                p.terminate()
                p.wait(10)


def read(png):
    """each pattern line: its pen 1 runs' starts as (x, scroll) - x in mode 2 pixels from the window's left (16 a us), the
    scroll (mode 2 pixels) from the run's phase"""
    im = Image.open(png).convert("RGB")
    w, h = im.size
    px = im.load()
    red = lambda c: c[0] > 150 and c[1] < 110 and c[2] < 110          # noqa: E731
    lines = []
    for y in range(0, h, 2):
        starts = [x for x in range(1, w) if red(px[x, y]) and not red(px[x - 1, y])]
        if len(starts) >= 6:
            lines.append(starts)
    x0 = lines[0][0] - 32                                               # the top line (scroll 0): its first run at 16 mode 1 px
    return [[(x - x0, (x - x0) % 64 - 32 & 63) for x in st] for st in lines]


def judge(lines, mask):
    """(the line that shows n = 0's write, how many lines end on a wrong scroll, the latest us a line's scroll changes at)"""
    want = [(3 * n) & mask for n in range(NL)] + [0]
    end = [l[-1][1] for l in lines]                                     # each line's scroll at its right end
    first = next(i for i, v in enumerate(end) if v) - 1
    got = end[first:first + NL + 1]
    wrong = sum(g != e for g, e in zip(got, want))
    at = []
    for l in lines[first:first + NL + 1]:
        ch = [x for (x, v), (_, u) in zip(l[1:], l) if v != u]
        if ch:
            at.append(ch[-1] / 16)
    return first, wrong, (f"{len(at)} lines, at {min(at):.1f}-{max(at):.1f} us" if at else "none")


def main():
    W.mkdir(parents=True, exist_ok=True)
    ds = [int(a) for a in sys.argv[1:]] or list(range(0, 49, 3)) + [49]       # (49: the loop's last free us)
    print(" D us | konCePCja: n=0 line, wrong, changed part-way (us into the window) | AceDL: the same")
    for d in ds:
        cart = build(d)
        res = []
        for name, run, mask in (("kc", kc, 15), ("ace", ace, 14)):     # (AceDL: even scrolls only)
            png = W / f"sw{d}-{name}.png"
            if not png.exists() or png.stat().st_mtime < cart.stat().st_mtime:
                run(cart, png)
            res.append(judge(read(png), mask))
        f = lambda r: f"{r[0]:3d} {r[1]:4d} {r[2]:28s}"                  # noqa: E731
        print(f"{d:5d} | {f(res[0])} | {f(res[1])}", flush=True)


if __name__ == "__main__":
    main()
