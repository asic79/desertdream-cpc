#!/usr/bin/env python3
"""[tunepages]: part 1's tune is in each block only as far as that block plays it (docs/SCENES.md, option 1 of the room for disk 2).
Packs subtune 1 again as the build does, finds for each block the stream pages its ticks run through and the sample pages
of the parts that sound in them (and, but in the final cart, each section's first frames, for the pad's skips), and compares that with tools/tunepages.txt, which the build reads, and with build/part1.xpr:
each kept page as the tune has it, each other one not the tune's.  python3 tools/test_tunepages.py [--write]"""
import pathlib
import struct
import sys
import tempfile

R = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(R / "poc/sid2ay"), str(R / "poc/music")]
sys.dont_write_bytecode = True
import gen  # noqa: E402
import pack  # noqa: E402

BLOCKS = [(0, 4181), (4181, 9809), (9809, 12583)]       # the ticks each block plays: intro.asm's NEXTAT, blast.py's NEXT, the tune's end
# A skip with the pad seeks in the block it is pressed in, which plays the section's first frames until it hands over to the block
# whose it is; egypt and the ending play on from there without a seek.  So every block has each section's first frames too (none
# starts with a sample: its stream page), but where the block has its own data (build_part1.sh: the medal, the cog), as it always had.
SKIP = 60
OWN = {2: {12, 13}}
LIST = R / "tools/tunepages.txt"


def needed():
    got, orig = {}, pack.write

    def spy(out, first, modes, sections, loop, mod, **kw):
        got.update(first=first, modes=modes, loop=loop, mod=mod, sections=sections, raw=kw.get("raw"), blocks=kw.get("blocks", ()), ram=kw.get("ram"))
        return orig(out, first, modes, sections, loop, mod, **kw)
    pack.write = spy
    out = pathlib.Path(tempfile.mkdtemp())
    gen.tune1(out, 12)
    pack.write = orig
    modes, mod, first, loop = got["modes"], got["mod"], got["first"], got["loop"]
    sections = got["sections"]
    use = {}                                            # the same parts and places as pack.write
    for _, _, dr, _ in modes:
        for _, s, p, n, _ in dr:
            a, b = (s[1], 0) if isinstance(s, tuple) else pack.lengths(mod, s, p)[:2]
            use[s, p] = max(use.get((s, p), (0,))[0], min(n, a + b)), a, b
    number, parts = {}, []
    for (s, p), (n, a, b) in sorted(use.items(), key=str):
        number[s, p] = {}
        for i, j in ((0, min(a, n)), (a, n)):
            for k in range(i, j, pack.PART):
                number[s, p][k] = len(parts)
                parts.append((s, p, k, min(pack.PART, j - k), n))
    # when each part plays
    plays = [[] for _ in parts]
    for _, _, dr, _ in modes:
        for f, s, p, n, ch in dr:
            _, a, b = use[s, p]
            at = k = 0
            while at < n and k < a + b:
                q = number[s, p][k]; m = min(parts[q][3], n - at)
                plays[q].append((f + at, f + at + m))
                at, k = at + m, k + m
                if b and k == a + b:
                    k = a
    raw = got["raw"]                                    # (packed as pack.write packs them, laid as it lays them)
    packed = [raw is not None and all(b <= lo or a >= hi for a, b in plays[q] for lo, hi in raw) for q in range(len(parts))]
    ay = modes[0][1]
    nz = int((out / "dramz.txt").read_text().split()[0]) if (out / "dramz.txt").exists() else 0   # (the extra RAM's packed banks: block 0's, at the start)
    inram = [bool(raw is not None and packed[q] and got.get("ram") is not None and plays[q]
                  and all(any(lo <= a and z <= hi for lo, hi in got["ram"]) for a, z in plays[q])) for q in range(len(parts))]
    rest = [q for q in range(len(parts)) if not inram[q]]
    gr = pack.groups({q: v for q, v in enumerate(plays) if v}, len(parts), got.get("blocks", ()))
    room, w0 = pack.place_parts([parts[q] for q in rest], [packed[q] for q in rest], [gr[q] for q in rest])
    where = {q: w for q, w in zip(rest, w0)}
    streampages = len(list(out.glob("page*.bin"))) - len(room) - nz
    sp = [(out / f"page{first + k}.bin").read_bytes() for k in range(streampages)]
    frame, fpage, k, i, cnt, back = 0, {}, 0, 0, 0, None       # as music.inc plays it: a reference (0xFFFD) runs records elsewhere
    while True:
        mask = struct.unpack("<H", sp[k][i:i + 2])[0]
        if mask == 0xFFFF:
            k, i = k + 1, 0
            continue
        if mask == 0xFFFE:
            break
        if mask == 0xFFFD:
            pg, ad, cnt = sp[k][i + 2], sp[k][i + 3] | sp[k][i + 4] << 8, sp[k][i + 5]
            back = k, i + 6
            k, i = pg - 0x80 - first, ad - 0xC000
            continue
        fpage[frame] = {k} | ({back[0]} if cnt else set())
        frame += 1
        i += 2 + bin(mask & 0x1FFF).count("1") + (1 if mask & 0x4000 else 0) + (3 if mask & 0x2000 else 0)
        if cnt:
            cnt -= 1
            if not cnt:
                k, i = back
    assert frame == len(ay) - loop, (frame, len(ay), loop)
    keep, final = [], []
    for b, (t0, t1) in enumerate(BLOCKS):
        for out_, spans in ((keep, [(t0, t1)] + [(c, c + SKIP) for c in sections]), (final, [(t0, t1)])):
            s = {first + q for u0, u1 in spans for f in range(max(u0, loop), min(u1, len(ay))) for q in fpage[f - loop]}
            s |= {first + streampages + where[q][0] for q in where if any(a < u1 and z > u0 for a, z in plays[q] for u0, u1 in spans)}
            if b == 0:
                s |= {first + streampages + len(room) + k for k in range(nz)}
            out_.append(sorted(s - OWN.get(b, set())))
    return keep, final, [(out / f"page{first + k}.bin").read_bytes() for k in range(streampages + len(room) + nz)], first


def pages(xpr):
    x, out, i = xpr.read_bytes(), [], 12
    while i + 8 <= len(x):
        n = struct.unpack("<I", x[i + 4:i + 8])[0]
        if n == 16384:
            out.append(x[i + 8:i + 8 + n])
        i += 8 + n + (n & 1)
    return out


def main():
    keep, final, tune, first = needed()
    text = "".join(f"{b} {' '.join(map(str, k))}\n" for b, k in enumerate(keep))
    text += "".join(f"final {b} {' '.join(map(str, k))}\n" for b, k in enumerate(final))
    if "--write" in sys.argv:
        LIST.write_text("# the pages of part 1's tune each block keeps: block, pages; \"final\": the final cart's, without the pad's skips"
                        " (FINAL=1 tools/build_part1.sh; tools/test_tunepages.py --write)\n" + text)
    bad = []
    if LIST.read_text().split("\n", 1)[1] != text:
        bad.append(f"{LIST.name} is not what the tune needs: {keep}")
    xpr = R / "build/part1.xpr"
    if xpr.exists():
        cart = pages(xpr)
        for b, k in enumerate(keep):
            for n in range(first, first + len(tune)):
                p = cart[32 * b + n]
                t = tune[n - first].rstrip(b"\0")       # (the tune's bytes first: a block may add its own after them, as the
                if n in k and p[:len(t)] != t:          # ending's records in block 2's page 18 and the texts in block 1's 14)
                    bad.append(f"block {b} page {n}: not the tune's")
                if n not in k and n not in OWN.get(b, ()) and tune[n - first].strip(b"\0") and p.rstrip(b"\0") == tune[n - first].rstrip(b"\0"):
                    bad.append(f"block {b} page {n}: the tune's, not needed there")
    for b, k in enumerate(keep):
        print(f"  block {b}, ticks {BLOCKS[b][0]} to {BLOCKS[b][1]}: pages {k}; the final cart's {final[b]}")
    for m in bad:
        print("  " + m)
    print("[tunepages] " + ("DIVERGED" if bad else "VERIFIED"))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
