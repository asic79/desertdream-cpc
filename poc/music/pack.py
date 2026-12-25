"""Packs tunes for music.inc: write(out, first, modes, sections, loop, mod).

modes: (name, frames of 13 registers, drums [frame, sample, period, frames,
channel], dB: how much louder its looped samples are, a number or {sample: dB}).
A drum's sample may be (sample, frames): held for that long, fading; or
(sample, frames, loudness): played once, quieter.  Modes that
differ in the dB alone share a stream.  Stream, a frame: a mask (2 bytes, low first), then a byte per set
bit: bits 0-10 = R0-R10, 11 = R11, 12 = R13, 13 = a sample (3 bytes: number,
frames, AY channel); 14 = a pulse's lines (music.inc, SIDV), before the sample's bytes; a frame has them as a 14th number.  Mask 0xFFFF: next page; 0xFFFE: the tune again.  A drum
longer than a page is two numbers, one after the other.
"""
import bisect
import math
import pickle
import struct

# the AY's volume steps (measured, of full scale)
DAC = [0, .0100, .0145, .0211, .0307, .0455, .0645, .1074, .1266, .2050, .2922, .3728, .4925, .6353, .8056, 1]
PER = 311                                           # samples a frame; the line left over restarts the list
LINES = 312
MID = [(a + b) / 2 for a, b in zip(DAC, DAC[1:])]      # from one step to the next
PAL = 3546895
PART = 0x4000 // PER                                # frames a page holds
FONT = "0123456789 FPSMINDLVETAYRUBKO+Z"


def sample(mod, n):
    """a module's, or {number: the sound} of one's own"""
    if isinstance(mod, dict):
        return mod[n]
    o = 1084 + (max(mod[952:1080]) + 1) * 1024
    for i in range(1, 32):
        length = struct.unpack(">H", mod[20 + 30 * (i - 1) + 22:][:2])[0] * 2
        if i == n:
            return [b - 256 if b > 127 else b for b in mod[o:o + length]]
        o += length


def looped(mod, n):
    """where a sample loops: (start, length), or None"""
    if isinstance(mod, dict):
        return None
    o = 20 + 30 * (n - 1)
    a, b = (w * 2 for w in struct.unpack(">2H", mod[o + 26:o + 30]))
    return (a, b) if b > 2 else None


def lengths(mod, s, p):
    """a sample at a period -> (frames of its start, frames of its loop, loops in
    that).  The loop is bent to whole frames, under 1 % (17 cents).  A short start
    (under 10 frames) is left out: straight into the loop."""
    rate, lp = PAL / p, looped(mod, s)
    if not lp:
        return math.ceil(len(sample(mod, s)) / rate * 50.08), 0, 0
    f = lp[1] / rate * 50.08
    m = next((m for m in range(1, 9) if f * m >= 1 and abs(round(f * m) / (f * m) - 1) < .01), 8)
    start = round(lp[0] / rate * 50.08)
    return start if start >= 10 else 0, max(1, round(f * m)), m


def resample(src, at, cut):
    """the sound at the places `at`, band limited (a windowed sinc)"""
    out = []
    for t in at:
        k, y, g = int(t), 0, 0
        for j in range(k - 11, k + 13):
            u = t - j
            z = math.pi * u * cut
            h = (math.sin(z) / z if z else 1) * (.5 + .5 * math.cos(math.pi * u / 13))
            y += src(j) * h
            g += h
        out.append(y / g)
    return out


def held(mod, s, p, db=0, fade=0):
    """a held sound: its start, then its loop, as frames of volumes for the DMA, with no
    hiss of its own.  At the lines' true times (line 312 repeats the one before).  Half
    the sample's swing, as a full scale one gets, and db; around the centre with the
    least error: low, where the AY's steps are fine, rare peaks clipped.  The nearest
    step each: carrying the error on only adds hiss when the steps are this coarse.
    fade: that many frames in all, the last two thirds down to 1/30."""
    d, (a, n) = sample(mod, s), looped(mod, s)
    start, frames, m = lengths(mod, s, p)
    mean, step = sum(d[a:a + n]) / n, n * m / (frames * LINES)
    first = a / (start * LINES) if start else 0
    at = [(f * LINES + r) * first for f in range(start) for r in range(PER)]
    for f in range(max(frames, fade - start)):
        at += [a + (f * LINES + r) * step for r in range(PER)]
    low = 0 if start else a                             # (without its start: the loop's end before the loop)
    x = resample(lambda j: d[j if low <= j < a + n else a + (j - a) % n] if j >= 0 or not start else 0, at, min(1, 1 / step))
    x = [(v - mean) / 256 * 10 ** (db / 20) for v in x]
    if fade:
        x = x[:fade * PER]
        x = [v * 30 ** -max(0, (i / len(x) - 1 / 3) * 1.5) for i, v in enumerate(x)]

    def steps(x, rms):
        def go(centre):
            res = [bisect.bisect(MID, v + centre) for v in x]
            e = [DAC[k] - v for k, v in zip(res, x)]
            m = sum(e) / len(e)
            return sum((v - m) ** 2 for v in e), res
        return min(go(rms * c / 10) for c in range(10, 31))[1]
    size = PER * 4 if fade else len(x)                  # (a fade: the centre goes down with it)
    return bytes(k for i in range(0, len(x), size) for k in steps(x[i:i + size], math.sqrt(sum(v * v for v in x[i:i + size]) / size)))


def stream(src, rate, frames):
    """one sample played once -> `frames` x PER volumes; the centre follows the
    envelope (quiet parts sit low, where the AY's steps are fine)"""
    step, n = rate / (LINES * 50.08), len(src)
    x = resample(lambda j: src[j] if 0 <= j < n else 0, [(f * LINES + r) * step for f in range(frames) for r in range(PER)], min(1, 1 / step))
    x, total = [v / 128 for v in x], frames * PER
    win = PER // 4
    peak = [max(map(abs, x[i:i + win])) for i in range(0, total, win)]
    e, res = 0, []
    for i in range(total):
        j = i // win
        env = max(peak[max(0, j - 1):j + 2])
        e += (env - e) * (0.2 if env > e else 0.01)
        res.append(bisect.bisect(MID, (x[i] + e) / 2 * min(1, (total - i) / 30)))
    return bytes(res)


def nibbles(d):
    """a part's volumes, two to a byte: each frame's 311 as 156 bytes, volumes 2i and 2i + 1 in byte i's low and high nibble (the
    frame's last in the low nibble of its last byte); music.inc's dnib / tvolp unpack them"""
    out = bytearray()
    for f in range(0, len(d), PER):
        v = d[f:f + PER]
        assert len(v) == PER and max(v) < 16
        out += bytes(v[2 * i] | v[2 * i + 1] << 4 for i in range(PER // 2)) + bytes([v[-1]])
    return bytes(out)


PKD = PER // 2 + 1                                  # a packed frame's bytes


MINRUN = 4                                          # a reference: a run of at least so many records


def lay_records(recs, mark, page0, breaks=()):
    """the records (frame, bytes, a mark: a place the player is put at) into pages (0xFFFF: on in the next); a run of >= MINRUN
    records the same as an unbroken run of records laid before -> a reference (music.inc): mask 0xFFFD, the page, the address, the
    count: the player plays them there and comes back.  Marks are laid as they are, never inside a run.  breaks: frames that start a
    page of their own (a block of the cart from there: it needs no page before it), with no reference to a record before them."""
    pages, lits, L, sid = [bytearray()], {}, [], 0
    breaks = sorted(breaks)

    def put(b):
        if len(pages[-1]) + len(b) + 2 > 0x4000:
            pages[-1] += b"\xff\xff"
            pages.append(bytearray())
        at = (page0 + len(pages) - 1, 0xC000 + len(pages[-1]))
        pages[-1] += b
        return at
    i = 0
    while i < len(recs):
        f, rec, mk = recs[i]
        if breaks and f >= breaks[0]:
            breaks.pop(0)
            if pages[-1]:
                pages[-1] += b"\xff\xff"
                pages.append(bytearray())
            lits = {}
        best = 0, None
        for j in ([] if mk else lits.get(rec, [])[-64:]):
            k = 0
            while (i + k < len(recs) and j + k < len(L) and L[j + k][3] == L[j][3] and L[j + k][0] == recs[i + k][1]
                   and (k == 0 or not recs[i + k][2]) and k < 255 and not (breaks and recs[i + k][0] >= breaks[0])):
                k += 1
            if k > best[0]:
                best = k, j
        k, j = best
        if k >= MINRUN and sum(len(recs[i + q][1]) for q in range(k)) > 6:
            put(struct.pack("<HBHB", 0xFFFD, L[j][1], L[j][2], k))
            i += k
            sid += 1
        else:
            at = put(rec)
            if mk:
                mark[f] = at
            lits.setdefault(rec, []).append(len(L))
            L.append((rec, at[0], at[1], sid))
            i += 1
    return pages


def groups(played, nparts, blocks):
    """each sample part's block (blocks: the frames each block from the second starts at; by the part's first play), or all 0"""
    return [sum(1 for b in blocks if min(played.get(i, [(0, 0)]))[0] >= b) for i in range(nparts)]


def place_parts(parts, packed, group=None, start=None):
    """the sample parts, first fit, as they come, a page holding one group's (block's) only: ([each page's bytes], [(page, offset)])
    (tools/test_tunepages.py too)"""
    room, where, owner = [], [], []
    group = group or [0] * len(parts)
    if start is not None:                           # (share: page 0 is the records' last, its first `start` bytes theirs)
        room, owner = [start], [group[0] if group else 0]
    for (s, p, a, n, _), k, g in zip(parts, packed, group):
        size = n * (PKD if k else PER)
        j = next((j for j, r in enumerate(room) if r + size <= 0x4000 and owner[j] == g), None)
        if j is None:
            j = len(room)
            room.append(0)
            owner.append(g)
        where.append((j, room[j]))
        room[j] += size
    return room, where


def write(out, first, modes, sections, loop, mod, again=None, raw=None, stream_pages=None, blocks=(), ram=None, ram_pages=None, ram_rel=False, share=False, late=None, late_pages=None, cart=None):
    """loop: the stream's first frame; again: where its end goes on from (default loop).  raw: None, every sample part as it is;
    else a list of (from, to) frames: the parts played in none of them are packed two volumes to a byte (nibbles: the display
    code of some scenes copies the volumes itself, at a set time a volume, so their parts stay as they are)"""
    # cart (the single cart, poc/cart/pmap.py): (the tune's block's, ram_pages' block's, late_pages' block's) page -> the cart's page;
    # without, the disk's own cart's
    ct, cr, cl = cart or (lambda n: n,) * 3
    again = loop if again is None else again
    files, t = [], ["; generated by poc/music/pack.py"]
    # the samples wanted, each as long as its longest use
    use = {}
    for _, _, dr, _ in modes:
        for _, s, p, n, _ in dr:
            a, b = (s[1], 0) if isinstance(s, tuple) else lengths(mod, s, p)[:2]
            use[s, p] = max(use.get((s, p), (0,))[0], min(n, a + b)), a, b
    number, parts = {}, []
    for (s, p), (n, a, b) in sorted(use.items(), key=str):
        number[s, p] = {}                               # its first frame -> the part
        for i, j in ((0, min(a, n)), (a, n)):
            for k in range(i, j, PART):
                number[s, p][k] = len(parts)
                parts.append((s, p, k, min(PART, j - k), n))
    marks, evs = [], []
    for name, ay, dr, _ in modes:
        ev = {}
        for f, s, p, n, ch in dr:
            _, a, b = use[s, p]
            at = k = 0
            while at < n and k < a + b:
                m = min(parts[number[s, p][k]][3], n - at)
                ev[f + at] = (number[s, p][k], m, ch)
                at, k = at + m, k + m
                if b and k == a + b:
                    k = a                               # the loop again
        same = next((j for j in range(len(evs)) if evs[j] == ev and modes[j][1] == ay), None)
        evs.append(ev)
        if same is not None:
            marks.append(marks[same])
            continue
        recs, mark, prev, shape = [], {}, None, 0
        for f, v in enumerate(ay):
            if f < loop:
                continue
            full, mask, body = prev is None or f in sections or f == again, 0, b""
            for b in range(13):
                w = v[b]
                if b == 12:
                    shape = w if w != 255 else shape
                    w = shape
                if full or (b < 12 and w != prev[b]) or (b == 12 and v[b] != 255):
                    mask |= 1 << b
                    body += bytes([w])
            if len(v) > 13 and (full or v[13] != prev[13]):
                mask |= 1 << 14
                body += bytes(v[13:14])
            if f + 1 in ev:                         # a frame ahead: the list is filled first
                mask |= 1 << 13
                body += bytes(ev[f + 1])
            recs.append((f, struct.pack("<H", mask) + body, f == loop or f == again or f in sections))
            prev = v
        pages = lay_records(recs, mark, 0x80 + ct(first + len(files)), blocks)   # (a stream's pages in a row in the cart too)
        pages[-1] += b"\xfe\xff"
        if isinstance(stream_pages, list):          # (each stream as many pages as it was: the layouts after it stay)
            want = stream_pages.pop(0)
            assert len(pages) <= want, (name, len(pages), want)
            pages += [b""] * (want - len(pages))
        files += [bytes(p) for p in pages]
        marks.append(mark)
        print(f"  {name}: {len(ay)} frames, {sum(map(len, pages))} bytes, {len(pages)} pages")
    if stream_pages and not isinstance(stream_pages, list):   # (the samples where they were: the layouts after them stay)
        assert len(files) <= stream_pages, (len(files), stream_pages)
        files += [b""] * (stream_pages - len(files))
    t += [f"NMODES equ {len(modes) + 1}", f"NSECT equ {len(sections)}", "; a mode: where its tune loops to, then the sections", "m_tab:"]
    for mark in marks:
        t += ["        defb %d\n        defw %d" % mark[f] for f in [again] + sections]
    # the samples, first fit, as they come; packed ones flagged by 0x40 in the page
    played = {}
    for ev in evs:
        for f, (k, m, _) in ev.items():
            played.setdefault(k, []).append((f, f + m))
    packed = [raw is not None and all(b <= lo or a >= hi for a, b in played.get(i, []) for lo, hi in raw) for i in range(len(parts))]
    # 128 KB (2026-12-22): ram, a list of (from, to) frames: the packed parts played only in them are in the extra RAM's banks
    # (0x4000: music.inc's 0x80 in the page, the bank in its low bits), unpacked there at the start from zxpack streams in the
    # pages after the samples' (DRAMZ, dramz)
    inram = [ram is not None and k and bool(played.get(i)) and all(any(lo <= a and b <= hi for lo, hi in ram) for a, b in played[i])
             for i, k in enumerate(packed)]
    bank, rwhere = [], {}
    for i in range(len(parts)):                     # (first fit into the 4 banks; what does not fit stays in the cart)
        if inram[i]:
            size = parts[i][3] * PKD
            j = next((j for j, r in enumerate(bank) if r + size <= 0x4000), None)
            if j is None and len(bank) < 4:
                j = len(bank)
                bank.append(0)
            if j is None:
                inram[i] = False
                continue
            rwhere[i] = (j, bank[j])
            bank[j] += size
    # late (single cart, 2026-12-23): (UNPACK0, LATE0): the parts played only from LATE0 on go into the banks whose parts are all over
    # by UNPACK0 (raw ones too: the tune's stub reads a bank raw or packed), unpacked there meanwhile (dlate.inc's jobs) from zxpack
    # streams in late_pages (another block's: dlatezN.bin, dlate.txt)
    lwhere, lbank = {}, {}
    if late is not None:
        u0, l0 = late
        free = [j for j in range(len(bank)) if all(max(b for _, b in played[i]) <= u0 for i, (jj, _) in rwhere.items() if jj == j)]
        for i in range(len(parts)):
            if inram[i] or not played.get(i) or min(a for a, _ in played[i]) < l0:
                continue
            size = parts[i][3] * (PKD if packed[i] else PER)
            j = next((j for j in free if lbank.get(j, 0) + size <= 0x4000), None)
            if j is None:
                continue
            lwhere[i] = (j, lbank.get(j, 0))
            lbank[j] = lbank.get(j, 0) + size
    rest = [i for i in range(len(parts)) if not inram[i] and i not in lwhere]
    gr = groups(played, len(parts), blocks)
    # share (single cart): the samples from the room after the records' last page on (one loudness, no blocks: that page once)
    share = share and bool(files) and not blocks and len({m[3] if not isinstance(m[3], dict) else id(m[3]) for m in modes}) == 1
    shared = files.pop() if share else None
    room, w0 = place_parts([parts[i] for i in rest], [packed[i] for i in rest], [gr[i] for i in rest],
                           start=(len(shared) + 7 & ~7) if share else None)
    where = [None] * len(parts)
    for i, w in zip(rest, w0):
        where[i] = w
    dpg = 0x80 + ct(first + len(files))             # (the samples' pages in a row in the cart too)
    # an extra bank's part: 0x80 + the bank (music.inc's, no TSTUBON); ram_rel (TSTUBON): DRUMPG + the low 6 bits = 0xC4 + the bank
    enc = (lambda j: 0x40 | (0xC4 + j - dpg)) if ram_rel else (lambda j: 0xC0 | j)
    assert not ram_rel or all(0 <= 0xC4 + j - dpg < 64 for j, _ in rwhere.values()), dpg
    t += [f"DRUMPG equ {dpg}", "drum_at:          ; page (+ 0x40: packed; in the extra RAM: 0x80 + its bank, or ram_rel's), address"]
    assert all(0 <= 0xC4 + j - dpg < 64 for j, _ in lwhere.values()), dpg
    t += ["        defb %d\n        defw %d" % ((enc(rwhere[i][0]), 0x4000 + rwhere[i][1]) if inram[i] else
                                               ((0x40 if packed[i] else 0) | (0xC4 + lwhere[i][0] - dpg), 0x4000 + lwhere[i][1])
                                               if i in lwhere else
                                               (where[i][0] | (0x40 if packed[i] else 0), 0xC000 + where[i][1])) for i in range(len(parts))]
    louder = []
    for m in modes:
        louder += [m[3]] if m[3] not in louder else []
    books = []
    for db in louder:                               # the same pages again for each loudness
        whole = {}
        for s, p, _, _, n in parts:
            if (s, p) not in whole:
                k = s[0] if isinstance(s, tuple) else s
                gain = db.get(k, 0) if isinstance(db, dict) else db
                if k != s and len(s) == 3:
                    whole[s, p] = stream([v * s[2] for v in sample(mod, k)], PAL / p, n)
                elif k != s:
                    whole[s, p] = held(mod, k, p, gain, s[1])
                else:
                    whole[s, p] = held(mod, s, p, gain) if looped(mod, s) else stream(sample(mod, s), PAL / p, n)
        books.append([whole[s, p][a * PER:(a + n) * PER] for s, p, a, n, _ in parts])
        pg = [bytearray(r) for r in room]
        if shared is not None:
            pg[0][:len(shared)] = shared
        for i, (w, d, k) in enumerate(zip(where, books[-1], packed)):
            if w is None:
                continue
            j, o = w
            d = nibbles(d) if k else d
            pg[j][o:o + len(d)] = d
        if bank and db is louder[0]:
            assert len(louder) == 1, "the extra RAM's samples: one loudness"
            rb = [bytearray(r) for r in bank]
            for i, (j, o) in rwhere.items():
                d = nibbles(books[-1][i])
                rb[j][o:o + len(d)] = d
        if lwhere and db is louder[0]:
            assert len(louder) == 1, "the extra RAM's samples: one loudness"
            lb = {j: bytearray(n) for j, n in lbank.items()}
            for i, (j, o) in lwhere.items():
                d = nibbles(books[-1][i]) if packed[i] else books[-1][i]
                lb[j][o:o + len(d)] = d
        end = [0] * len(room)                       # (a page's packed part at its end: shorter, the room after it free)
        if shared is not None:
            end[0] = len(shared)
        for w, (_, _, _, n, _), k in zip(where, parts, packed):
            if w is None:
                continue
            j, o = w
            end[j] = max(end[j], o + n * (PKD if k else PER))
        pg = [x[:e] for x, e in zip(pg, end)]
        files += [bytes(x) for x in pg]
    t += ["; how many pages further a mode's samples are", "drum_pg: defb " + ",".join(str(louder.index(m[3]) * len(room)) for m in modes)]
    zs = []
    if bank:                                        # the extra RAM's banks packed, into pages after the samples'
        import pathlib, sys
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent.parent / "tools"))
        import zxpack
        zpg, cur = [], bytearray()
        base = len(files)
        def pgno(k):
            return cr(ram_pages[k]) if ram_pages else ct(first + base + k)
        for k, b in enumerate(rb):
            (out / f"dram{k}.bin").write_bytes(bytes(b))
            z = zxpack.encode(bytes(b))
            if len(cur) + len(z) > 0x4000:
                zpg.append(bytes(cur))
                cur = bytearray()
            zs.append((0x80 + pgno(len(zpg)), 0xC000 + len(cur)))
            cur += z
        zpg.append(bytes(cur))
        if ram_pages:                               # (pages of another block: dramzN.bin, the build lays them; ram_pages[n] its page)
            assert len(zpg) <= len(ram_pages), (len(zpg), ram_pages)
            for k, z in enumerate(zpg):
                (out / f"dramz{k}.bin").write_bytes(z)
            (out / "dramz.txt").write_text("0\n" + " ".join(str(ram_pages[k]) for k in range(len(zpg))) + "\n")
        else:
            files += zpg
            (out / "dramz.txt").write_text(f"{len(zpg)}\n")
    else:
        (out / "dramz.txt").write_text("0\n")
    lz = []
    if lwhere:                                      # the late banks packed, into late_pages (another block's)
        import pathlib, sys
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent.parent / "tools"))
        import zxpack
        zpg, cur = [], bytearray()
        for j in sorted(lb):
            (out / f"dlate{j}.bin").write_bytes(bytes(lb[j]))
            z = zxpack.encode(bytes(lb[j]))
            if len(cur) + len(z) > 0x4000:
                zpg.append(bytes(cur))
                cur = bytearray()
            lz.append((0x80 + cl(late_pages[len(zpg)]), 0xC000 + len(cur), 0xC4 + j))
            cur += z
        zpg.append(bytes(cur))
        assert len(zpg) <= len(late_pages), (len(zpg), late_pages)
        for k, z in enumerate(zpg):
            (out / f"dlatez{k}.bin").write_bytes(z)
        (out / "dlate.txt").write_text(" ".join(str(late_pages[k]) for k in range(len(zpg))) + "\n")
    elif late is not None:
        (out / "dlate.txt").write_text("\n")
    if late is not None:
        (out / "dlate.inc").write_text("\n".join(["; generated by poc/music/pack.py", f"DLATEN equ {len(lz)}",
            "dlate:            ; the late banks (pack.py's late): the page, the address of each packed, its RAM configuration"]
            + ["        defb %d\n        defw %d\n        defb %d" % a for a in lz]) + "\n")
    z = ["; generated by poc/music/pack.py", f"DRAMN equ {len(zs)}",
         "dramz:            ; the extra RAM's banks: the page, the address of each packed, its RAM configuration (0xC4 + the bank)"]
    z += ["        defb %d\n        defw %d\n        defb %d" % (*a, 0xC4 + k) for k, a in enumerate(zs)]
    (out / "dramz.inc").write_text("\n".join(z) + "\n")
    expect = [(m[0], m[1], ev, books[louder.index(m[3])]) for m, ev in zip(modes, evs)]
    t.append("t_mode:")
    for name in ["OFF"] + [m[0] for m in modes]:
        t.append("        defb " + ",".join(str(FONT.index(c)) for c in (" " + name).ljust(14)) + ",0xFF,0")
    (out / "mtables.inc").write_text("\n".join(t) + "\n")
    for i, p in enumerate(files):
        (out / f"page{first + i}.bin").write_bytes(p)
    (out / "expect.pickle").write_bytes(pickle.dumps((expect, sections, loop, again)))
    import os
    if os.environ.get("PARTS"):                     # (a list of the parts: size, packed, when played)
        for i, pt in enumerate(parts):
            print(f"    part {i}: {pt[3] * (PKD if packed[i] else PER)} bytes, packed {int(packed[i])}, played {played.get(i)}")
    print(f"  {len(parts)} sample parts ({sum(packed)} packed, {sum(inram)} in the extra RAM: {bank}), {sum(room)} bytes a loudness;"
          f" {len(files)} pages in all")
