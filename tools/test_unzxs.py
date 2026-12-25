#!/usr/bin/env python3
"""[unzxs]: the resumable decoder (src/unzxs.inc), assembled alone: zsinit, then zstep calls of N bytes each until it says done,
unpacks tools/zxpack.py's streams (the cases of test_unzxp.py, and the bars' banks if built) byte-identical, never writes past the
output, keeps IX, and gives each call at most N bytes; for N = 1, 7, 256, 4096.  Also: T-states per byte, the slowest call.

    tools/test_unzxs.py
"""
import os, pathlib, random, subprocess, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from paths import ROOT  # noqa: E402
import z80                     # noqa: E402
import zxpack                  # noqa: E402

ORG, SRC, DST, ZSV, RET = 0x0100, 0xC000, 0x4000, 0x0F00, 0x0000


def assemble():
    with tempfile.TemporaryDirectory(dir=ROOT / "cache") as d:
        asm, out = pathlib.Path(d) / "t.asm", pathlib.Path(d) / "t.bin"
        asm.write_text("        org 0x%04X\nZSV equ 0x%04X\n        jp zsinit\n        jp zstep\n        include \"%s\"\n" % (ORG, ZSV, ROOT / "src" / "unzxs.inc"))
        subprocess.run([os.environ.get("SJASMPLUS", str(ROOT / "tools" / "sjasmplus")), "--nologo", "--raw=%s" % out, str(asm)],
                       check=True, stdout=subprocess.DEVNULL)
        return out.read_bytes()


def call(m, pc, **r):
    m.sp = 0xBFFE
    m.set_memory_block(0xBFFE, bytes([RET & 0xFF, RET >> 8]))
    for k, v in r.items():
        setattr(m, k, v)
    m.pc = pc
    t0 = 50_000_000
    m.ticks_to_stop = t0
    while m.pc != RET and m.ticks_to_stop > 0:
        m.run()
    assert m.pc == RET, "no return"
    return t0 - m.ticks_to_stop


def main():
    code = assemble()
    rnd = random.Random(7)
    words = [b"the ", b"cart ", b"plus ", b"sprite ", b"raster ", b"asic ", b"page ", b"\n"]
    cases = [("text-like %d" % k, b"".join(rnd.choice(words) for _ in range(800 + 300 * k))) for k in range(4)]
    cases += [("sparse", bytes(rnd.choice((0, 0, 0, 0, 0xFF, rnd.randrange(256))) for _ in range(6000)))]
    cases += [("one byte", b"\x5a"), ("zeros 3000", bytes(3000)), ("random 2000", bytes(rnd.randrange(256) for _ in range(2000))),
              ("pattern", bytes((i * 7) & 0x1F for i in range(5000)))]
    bars = pathlib.Path(os.environ.get("BARSDIR", str(ROOT / "build/welcome")))
    if (bars / "bars0.bin").exists():                       # the bars' banks as runs.py packs them (zxpack's decode gives them back)
        sys.path.insert(0, str(ROOT / "poc/bars"))
        txt = (bars / "bzjobs.inc").read_text().split()
        pgs = [bytes((bars / f"bars{k}.bin").read_bytes()) for k in range(8) if (bars / f"bars{k}.bin").exists()]
        ent = [(int(txt[i + 1].split("+")[1]), int(txt[i + 3], 16)) for i in range(len(txt)) if txt[i] == "defb" and "BPG0+" in txt[i + 1]]
        for k, (pg, ad) in enumerate(ent):
            st = pgs[pg][ad - 0xC000:]
            cases.append((f"bars bank {k}", zxpack.decode(st)))
    ok, worst, bw = True, 0, {}
    for name, data in cases:
        packed = zxpack.encode(data)
        for n in ((1, 7, 256, 4096) if not name.startswith("bars") else (128, 256)):
            if n == 1 and len(data) > 3000:
                continue
            m = z80.Z80Machine()
            m.set_memory_block(ORG, code)
            m.set_memory_block(SRC, packed)
            m.set_memory_block(RET, bytes([0x76]))
            m.set_breakpoint(RET)
            m.set_memory_block(DST, bytes([0xEE]) * (len(data) + 16))
            call(m, ORG, hl=SRC, de=DST)
            calls, done, tt = 0, False, 0
            while not done and calls < 200000:
                before = bytes(m.memory[DST:DST + len(data)])
                t = call(m, ORG + 3, bc=n, ix=0x1234)
                tt += t
                worst = max(worst, t) if n == 256 else worst
                if name.startswith("bars"):
                    bw[n] = max(bw.get(n, 0), t)
                after = bytes(m.memory[DST:DST + len(data)])
                changed = sum(a != b for a, b in zip(before, after))
                done = bool(m.f & 0x40)
                if m.ix != 0x1234 or changed > n:
                    ok = False; print(f"  {name}, {n}: IX or more than {n} bytes in a call"); break
                calls += 1
            out = bytes(m.memory[DST:DST + len(data)])
            if out != data or m.memory[DST + len(data)] != 0xEE or not done:
                ok = False
                print(f"  {name}, {n} a call: wrong ({sum(a != b for a, b in zip(out, data))} bytes, past: {m.memory[DST + len(data)] != 0xEE}, done {done})")
    print("  the bars' banks: the slowest call", bw)
    print(f"  {len(cases)} cases x 4 call sizes; the slowest call of 256 bytes: {worst} T-states")
    print("[unzxs] VERIFIED" if ok else "[unzxs] DIVERGED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
