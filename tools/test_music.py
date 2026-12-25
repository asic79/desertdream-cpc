#!/usr/bin/env python3
"""[music]: the music player (poc/music/music.inc) in a Z80 emulator, with the
cart's paging, the PPI + AY and the sound DMA modelled.  For each version of
the tune in the cart: every frame from the start through the loop, the chip's
registers against the converted tune, the volumes the DMA lists send against
the samples and on which channel; then a jump to each section.  Also the time
the interrupt takes (T-states / 4: rough, no wait states).

    tools/build_vector.sh && tools/test_music.py [vector|tune1|tune3]
    tools/build_part1.sh && tools/test_music.py part2
"""
import pathlib
import pickle
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from paths import BUILD  # noqa: E402
import z80  # noqa: E402

PART2 = sys.argv[1:] == ["part2"]                       # in the .xpr's third block, its page 7 (poc/picture)
OUT = BUILD / ("part1" if PART2 else sys.argv[1] if len(sys.argv) > 1 else "vector")
S = {k: int(v, 16) for k, v in re.findall(r"^([\w.]+): EQU 0x([0-9A-Fa-f]+)", (OUT / ("picture.sym" if PART2 else "vector.sym")).read_text(), re.M)}
PAGES = [(OUT / f"block2_{i}.bin").read_bytes().ljust(0x4000, b"\0") if (OUT / f"block2_{i}.bin").exists() else bytes(0x4000) for i in range(32)] if PART2 else [
    (OUT / f"page{i}.bin").read_bytes().ljust(0x4000, b"\0") for i in range(len(list(OUT.glob("page*.bin"))))]
MODES, SECTIONS, LOOP, *AGAIN = pickle.loads((OUT / ("tune2/expect.pickle" if PART2 else "expect.pickle")).read_bytes())
AGAIN = AGAIN[0] if AGAIN else LOOP                     # where the tune's end goes on from (subtune 3: its position 36)
m = z80.Z80Machine()
m.set_memory_block(0, PAGES[7 * PART2] + bytes(0xC000))
psg, port = [0] * 16, {"a": 0, "sel": 0, "page": 0, "up": False, "ink": 0}
END = 0x30


BANKS = {c: bytearray((OUT / f"dram{c - 0xC4}.bin").read_bytes().ljust(0x4000, b"\0")) if (OUT / f"dram{c - 0xC4}.bin").exists()
         else bytearray(0x4000) for c in range(0xC4, 0xC8)}     # 128 KB: the extra RAM's banks as the start fills them (pack.py's ram)
BANKS[0xC0] = None
ramcfg = [0xC0]


def out(addr, v):
    hi = addr >> 8
    if hi == 0x7F and v & 0xC0 == 0xC0:                 # the RAM's configuration: an extra bank at 0x4000 (0xC4 to 0xC7), or none
        new = v if 0xC4 <= v <= 0xC7 else 0xC0
        if new != ramcfg[0]:
            BANKS[ramcfg[0]] = bytearray(m.memory[0x4000:0x8000])
            m.set_memory_block(0x4000, bytes(BANKS[new]))
            ramcfg[0] = new
        return
    if hi == 0xDF:
        port["page"] = v & 0x1F
    elif hi == 0x7F and v & 0xC0 == 0x80 and not v & 0x20:
        port["up"] = not v & 8
    elif hi == 0xF4:
        port["a"] = v
    elif hi == 0xF6 and v & 0xC0 == 0xC0:
        port["sel"] = port["a"]
    elif hi == 0xF6 and v & 0xC0 == 0x80:
        psg[port["sel"]] = port["a"]
    if hi in (0xDF, 0x7F) and port["up"]:
        m.set_memory_block(0xC000, PAGES[port["page"]])


m.set_output_callback(out)
m.set_input_callback(lambda a: 0xFF)


def call(a):
    m.sp = 0xBEF0
    m.memory[0xBEF0:0xBEF2] = END.to_bytes(2, "little")
    m.pc = S[a]
    m.set_breakpoint(END)
    t = 0
    while m.pc != END:
        m.ticks_to_stop = 60000
        m.run()
        t += 60000 - max(0, m.ticks_to_stop)
        if t > 2_000_000:
            sys.exit(f"[music] DIVERGED ({a}: no return, PC {m.pc:04X})")
    return t // 4


def w16(a):
    return m.memory[a] | m.memory[a + 1] << 8


def dma(ch):
    """what the list of a started channel writes: (register, volumes), its lines"""
    a, reg, vol, lines = w16(0x6C00 + 4 * ch), set(), [], 0
    while True:
        op = w16(a)
        a += 2
        if op == 0x4020:
            return reg, vol, lines
        if op >> 12 == 0:
            reg.add(op >> 8)
            vol.append(op & 255)
        elif op != 0x4000:
            return {"bad op %04X" % op}, vol, lines
        lines += 1
        if lines > 312:
            return {"no STOP"}, vol, lines


def start(mode, sect):
    m.memory[S["musmode"]], m.memory[S["sect"]] = mode + 1, sect
    call("seek")


sids = [0]


def follow(mode, f, count):
    """play `count` frames from f on -> what went wrong, drum frames, the times"""
    _, ay, ev, samples = MODES[mode]
    bad, nd, times, drum = [], 0, [], None
    for _ in range(count):
        times.append(call("music"))
        if f in ev and f > LOOP and times[1:]:
            drum = [f, *ev[f]]
        if drum and f >= drum[0] + drum[2]:
            drum = None
        want, en, ch = list(ay[f]), m.memory[0x6C0F], drum[3] if drum else None
        if drum:
            want[7] |= 9 << ch
            nd += 1
        sid = next((v for v in range(3) if want[8 + v] & 32), None)     # a voice by the DMA (SIDV in music.inc)
        if sid is not None and sid != ch:
            want[7] |= 9 << sid
            en -= 2
            L, period = S["SIDL"], want[2 * sid] | want[2 * sid + 1] << 8
            high = [1 + (w16(L + 4 + 8 * k) - 0x1000) for k in range(4)]
            low = [1 + (k == 3) + (w16(L + 8 + 8 * k) - 0x1000) for k in range(4)]
            if set(high) != {want[13]} or sum(high + low) != period or max(low) - min(low) > 1 or min(low) < 2 \
                    or any(w16(L + 2 + 8 * k) != (8 + sid) << 8 | want[8 + sid] & 15 or w16(L + 6 + 8 * k) != (8 + sid) << 8 for k in range(4)) \
                    or w16(0x6C04) != L or w16(L + 34) != 0x4001:
                bad.append(f"frame {f}: the pulse's list: {high} + {low}")
            sids[0] += 1
        else:
            sid = None
        for r in range(12):
            if r not in (8 + (9 if ch is None else ch), 8 + (9 if sid is None else sid)) and psg[r] != want[r]:
                bad.append(f"frame {f}: R{r} = {psg[r]}, not {want[r]}")
        if want[12] != 255 and psg[13] != want[12]:
            bad.append(f"frame {f}: R13 = {psg[13]}, not {want[12]}")
        if en != (1 if drum else 0):
            bad.append(f"frame {f}: DMA {en}, drum {drum}")
        elif drum:
            reg, vol, lines = dma(0)
            k = f - drum[0]
            if reg != {8 + ch} or bytes(vol) != samples[drum[1]][k * 311:(k + 1) * 311] or lines > 311:
                bad.append(f"frame {f}: the list of drum {drum}: {reg}")
        if f + 1 < len(ay):
            f += 1
        else:
            f, drum = AGAIN, None
    return bad, nd, times


def main():
    wrong = []
    m.memory[S["musmode"]] = 0
    call("music_init")
    for i, (name, ay, _, _) in enumerate(MODES):
        start(i, 0)
        sids[0] = 0
        bad, nd, times = follow(i, SECTIONS[0], len(ay) - SECTIONS[0] + 300 + (len(ay) - AGAIN if AGAIN != LOOP else 0))
        print(f"  {name}: {len(times)} frames, {nd} with samples, {len(bad)} wrong; {sum(times) // len(times)} us a frame, at most {max(times)}" +
              (f"; a voice by the DMA in {sids[0]}" if sids[0] else ""))
        for j, f in enumerate(SECTIONS):
            start(i, j)
            bad += follow(i, f, 200)[0]
        wrong += [f"{name}, {b}" for b in bad]
    for b in wrong[:6]:
        print("  " + b)
    print("[music] VERIFIED" if not wrong else "[music] DIVERGED")


if __name__ == "__main__":
    main()
