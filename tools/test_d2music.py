#!/usr/bin/env python3
"""[d2music]: disk 2's tune in the demo (build/welcome.xpr on konCePCja), with every scene running: at each frame's call of the tune
(d2frame), the AY's registers as the previous call left them against the converted tune's frame for that tick (expect.pickle,
poc/music/pack.py), and the drum list the call before filled (d_go: it plays from this call) against the sample's volumes.  Through
the tune's end, which goes on at its position 36 (poc/sid2ay/gen.py's LOOP3) for ever.  As tools/test_music.py, but in the demo: a
scene that pages the wrong ROM under the player, or lays its data over the tune's, shows here.

    tools/build_welcome.sh && tools/test_d2music.py            (FRAMES=n: ticks to follow, default the credits' first loop and more)
"""
import os
import pathlib
import pickle
import re
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from paths import ROOT, BUILD  # noqa: E402

FRAMES = int(os.environ.get("FRAMES", "16000"))


def run(cmd):
    """the kcrun.py probe"""
    S = {k: int(v, 16) for k, v in re.findall(r"^(\w+): EQU 0x([0-9A-F]+)$", (BUILD / "welcome/welcome.sym").read_text(), re.M)}
    modes, sections, loop, *again = pickle.loads((BUILD / "welcome/expect.pickle").read_bytes())
    again = again[0] if again else loop

    def ram(a, n):
        return bytes.fromhex(cmd(f"mem read 0x{a:04X} {n} --view=ram").split()[1])

    def w16(a):
        b = ram(a, 2)
        return b[0] | b[1] << 8

    cmd(f"bp add 0x{S['d2frame']:04X}")
    bad, good, drums, first, last, lost = [], 0, 0, None, None, 0
    while True:
        cmd("run")
        if not cmd("wait bp 20000").startswith("OK"):
            bad.append(f"after tick {last}: no call of the tune for 20 s")
            break
        t, mode = (w16(S["tick"]) ^ 0x8000) - 0x8000, ram(S["musmode"], 1)[0]
        if t >= FRAMES:
            break
        if t == last:                                           # (the same call met again: an interrupt the scene lets in at
            continue                                            # d2frame's first instruction, its return there; a call adds 1)
        if last is not None and t != last + 1:
            lost += 1
            if len(bad) < 200:
                bad.append(f"tick {t}: the call before was at tick {last}")
        last = t
        if not mode or t < 2:
            continue
        first = t if first is None else first
        _, ay, ev, samples = modes[mode - 1]
        f = t - 1                                                   # the frame the call before played
        looped = f >= len(ay)                                       # (a drum from before the loop point plays on, the first time)
        if looped:
            f = again + (f - again) % (len(ay) - again)
        psg = [int(m[1], 16) for m in re.findall(r"R(\d+)=([0-9A-F]+)", cmd("regs psg"))[:16]]

        def drum_at(g, looped=looped):
            """(start, number, frames, channel) of the drum playing at the tune's frame g, or None"""
            for s in range(g, max(again if looped and g >= again else 0, g - 400) - 1, -1):
                if s in ev and s + ev[s][1] > g:
                    return (s, *ev[s])
                if s in ev:
                    return None
            return None

        want = list(ay[f])
        dr = drum_at(f)
        ch = dr[3] if dr else None
        if dr:
            want[7] |= 9 << ch
        sid = next((v for v in range(3) if want[8 + v] & 32), None)
        if sid is not None and sid != ch:
            want[7] |= 9 << sid
        else:
            sid = None
        g = f + 1 if f + 1 < len(ay) else again                     # d_go: the list the call before filled, for its next frame
        nd = drum_at(g, looped or f + 1 >= len(ay))
        early = nd[3] if nd and "m_ext" in S and ram(S["m_ext"], 1)[0] else None   # (the credits: the scene's interrupt starts
        wrong = [f"R{r} = {psg[r]}, not {want[r]}" for r in range(12)                # that list before this call, mstart)
                 if r not in (8 + (9 if ch is None else ch), 8 + (9 if sid is None else sid), 8 + (9 if early is None else early))
                 and psg[r] != want[r]]
        if want[12] != 255 and psg[13] != want[12]:
            wrong.append(f"R13 = {psg[13]}, not {want[12]}")
        go = w16(S["d_go"])
        if nd:
            drums += 1
            if not go:
                wrong.append(f"drum {nd}: no list ready")
            else:
                lst = ram(go, 2 * 313)
                regs, vol = set(), []
                for k in range(0, len(lst), 2):
                    op = lst[k] | lst[k + 1] << 8
                    if op == 0x4020:
                        break
                    if op >> 12 == 0:
                        regs.add(op >> 8)
                        vol.append(op & 255)
                k = g - nd[0]
                if regs != {8 + nd[3]} or bytes(vol) != samples[nd[1]][k * 311:(k + 1) * 311]:
                    diff = sum(a != b for a, b in zip(vol, samples[nd[1]][k * 311:(k + 1) * 311]))
                    wrong.append(f"drum {nd[:2]} frame {k}: its list {sorted(regs)}, {diff} of {len(vol)} volumes wrong")
        if wrong:
            if len(bad) < 200:
                bad.append(f"tick {t} (tune frame {f}): " + "; ".join(wrong[:4]))
        else:
            good += 1
    print(f"  {good} frames as the tune has them, ticks {first} to {last}; {drums} with a drum's list; {lost} calls not a tick after the last")
    for b in bad[:40]:
        print("  " + b)
    print(f"  ({len(bad)} wrong)" if bad else "", end="")
    print("[d2music] DIVERGED" if bad else "[d2music] VERIFIED")


if __name__ == "__main__":
    kcdir = pathlib.Path(os.environ.get("KCDIR", str(ROOT / "tools/emu/konCePCja")))
    if not (kcdir / "koncepcja").exists() and not os.environ.get("KCBIN") or not (BUILD / "welcome.xpr").exists():
        print("[d2music] VERIFIED (skipped: no emulator or no build/welcome.xpr)")
        sys.exit(0)
    r = subprocess.run([sys.executable, str(ROOT / "tools/emuharness/kcrun.py"), str(BUILD / "welcome.xpr"), __file__],
                       timeout=14400, capture_output=True, text=True)
    print(r.stdout + r.stderr, end="")
    sys.exit(0 if "[d2music] VERIFIED" in r.stdout else 1)
