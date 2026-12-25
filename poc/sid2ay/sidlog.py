#!/usr/bin/env python3
"""Run a C64 tune's own player (RSID / PSID, one play call a frame) in a small
6502 emulator and log the SID's 25 registers, frame by frame.

  frames(path, song, n) -> n x 25 bytes, and the number of gate restarts seen
  sidlog.py FILE SONG [FRAMES]    a summary (SONG from 1)
"""
import hashlib
import os
import pathlib
import pickle
import struct
import sys

CACHE = pathlib.Path(__file__).resolve().parents[2] / "cache/sidlog"
MODES = {}


def _ops():
    t = {}
    def add(name, **k):
        for mode, op in k.items():
            t[op] = (name, mode)
    for n, b in (("ora", 0x00), ("and", 0x20), ("eor", 0x40), ("adc", 0x60), ("sta", 0x80), ("lda", 0xA0), ("cmp", 0xC0), ("sbc", 0xE0)):
        for m, o in (("izx", 1), ("zp", 5), ("imm", 9), ("abs", 0xD), ("izy", 0x11), ("zpx", 0x15), ("aby", 0x19), ("abx", 0x1D)):
            if not (n == "sta" and m == "imm"):
                t[b + o] = (n, m)
    for n, b in (("asl", 0x00), ("rol", 0x20), ("lsr", 0x40), ("ror", 0x60)):
        for m, o in (("zp", 6), ("acc", 0xA), ("abs", 0xE), ("zpx", 0x16), ("abx", 0x1E)):
            t[b + o] = (n, m)
    for n, b in (("dec", 0xC0), ("inc", 0xE0)):
        for m, o in (("zp", 6), ("abs", 0xE), ("zpx", 0x16), ("abx", 0x1E)):
            t[b + o] = (n, m)
    add("stx", zp=0x86, zpy=0x96, abs=0x8E)
    add("sty", zp=0x84, zpx=0x94, abs=0x8C)
    add("ldx", imm=0xA2, zp=0xA6, zpy=0xB6, abs=0xAE, aby=0xBE)
    add("ldy", imm=0xA0, zp=0xA4, zpx=0xB4, abs=0xAC, abx=0xBC)
    add("cpx", imm=0xE0, zp=0xE4, abs=0xEC)
    add("cpy", imm=0xC0, zp=0xC4, abs=0xCC)
    add("bit", zp=0x24, abs=0x2C)
    for o, f in ((0x10, "bpl"), (0x30, "bmi"), (0x50, "bvc"), (0x70, "bvs"), (0x90, "bcc"), (0xB0, "bcs"), (0xD0, "bne"), (0xF0, "beq")):
        t[o] = (f, "rel")
    for o, f in ((0x18, "clc"), (0x38, "sec"), (0x58, "cli"), (0x78, "sei"), (0xB8, "clv"), (0xD8, "cld"), (0xF8, "sed"), (0xEA, "nop"),
                 (0xAA, "tax"), (0x8A, "txa"), (0xA8, "tay"), (0x98, "tya"), (0xBA, "tsx"), (0x9A, "txs"), (0xE8, "inx"), (0xCA, "dex"),
                 (0xC8, "iny"), (0x88, "dey"), (0x48, "pha"), (0x68, "pla"), (0x08, "php"), (0x28, "plp"), (0x60, "rts"), (0x40, "rti")):
        t[o] = (f, "imp")
    t[0x20], t[0x4C], t[0x6C] = ("jsr", "abs"), ("jmp", "abs"), ("jmp", "ind")
    return t


OPS = _ops()


class Cpu:
    def __init__(self):
        self.m, self.a, self.x, self.y, self.s = bytearray(65536), 0, 0, 0, 0xFF
        self.c = self.z = self.n = self.v = self.i = 0
        self.writes, self.count = [], 0

    def rd(self, a):
        return self.m[a & 0xFFFF]

    def wr(self, a, v):
        a &= 0xFFFF
        self.m[a] = v
        if 0xD400 <= a < 0xD419:
            self.writes.append((a - 0xD400, v))

    def push(self, v):
        self.m[0x100 + self.s] = v
        self.s = self.s - 1 & 255

    def pop(self):
        self.s = self.s + 1 & 255
        return self.m[0x100 + self.s]

    def nz(self, v):
        self.n, self.z = v >> 7, v == 0
        return v

    def step(self):
        pc, m = self.pc, self.m
        op = m[pc]
        if op not in OPS:
            raise RuntimeError(f"opcode {op:02X} at {pc:04X}")
        n, mode = OPS[op]
        b1 = m[pc + 1 & 0xFFFF]
        w = b1 | m[pc + 2 & 0xFFFF] << 8
        size = 1 if mode in ("imp", "acc") else 3 if mode in ("abs", "abx", "aby", "ind") else 2
        pc += size
        a = None
        if mode == "imm":
            a = pc - 1
        elif mode == "zp":
            a = b1
        elif mode in ("zpx", "zpy"):
            a = b1 + (self.x if mode == "zpx" else self.y) & 255
        elif mode == "abs":
            a = w
        elif mode in ("abx", "aby"):
            a = w + (self.x if mode == "abx" else self.y) & 0xFFFF
        elif mode == "izx":
            z = b1 + self.x & 255
            a = m[z] | m[z + 1 & 255] << 8
        elif mode == "izy":
            a = (m[b1] | m[b1 + 1 & 255] << 8) + self.y & 0xFFFF
        elif mode == "ind":
            a = m[w] | m[w & 0xFF00 | w + 1 & 255] << 8
        if n in ("lda", "ldx", "ldy"):
            setattr(self, n[2], self.nz(self.rd(a)))
        elif n in ("sta", "stx", "sty"):
            self.wr(a, getattr(self, n[2]))
        elif n in ("ora", "and", "eor"):
            v = self.rd(a)
            self.a = self.nz(self.a | v if n == "ora" else self.a & v if n == "and" else self.a ^ v)
        elif n in ("adc", "sbc"):
            v = self.rd(a) ^ (255 if n == "sbc" else 0)
            r = self.a + v + self.c
            self.v = (self.a ^ r) & (v ^ r) & 128 and 1
            self.c = r >> 8
            self.a = self.nz(r & 255)
        elif n in ("cmp", "cpx", "cpy"):
            r = {"cmp": self.a, "cpx": self.x, "cpy": self.y}[n] - self.rd(a)
            self.c = int(r >= 0)
            self.nz(r & 255)
        elif n in ("asl", "rol", "lsr", "ror"):
            v = self.a if mode == "acc" else self.rd(a)
            if n in ("asl", "rol"):
                r = v << 1 | (self.c if n == "rol" else 0)
                self.c = r >> 8
            else:
                r = v >> 1 | (self.c << 7 if n == "ror" else 0)
                self.c = v & 1
            r = self.nz(r & 255)
            if mode == "acc":
                self.a = r
            else:
                self.wr(a, r)
        elif n in ("inc", "dec"):
            self.wr(a, self.nz(self.rd(a) + (1 if n == "inc" else -1) & 255))
        elif n == "bit":
            v = self.rd(a)
            self.n, self.v, self.z = v >> 7, v >> 6 & 1, not v & self.a
        elif mode == "rel":
            f, want = {"bpl": (self.n, 0), "bmi": (self.n, 1), "bvc": (self.v, 0), "bvs": (self.v, 1), "bcc": (self.c, 0),
                       "bcs": (self.c, 1), "bne": (self.z, 0), "beq": (self.z, 1)}[n]
            if bool(f) == bool(want):
                pc += b1 - 256 if b1 > 127 else b1
        elif n in ("clc", "sec"):
            self.c = int(n == "sec")
        elif n in ("sei", "cli"):
            self.i = int(n == "sei")
        elif n == "clv":
            self.v = 0
        elif n == "sed":
            raise RuntimeError("decimal mode")
        elif n in ("tax", "tay"):
            setattr(self, n[2], self.nz(self.a))
        elif n in ("txa", "tya"):
            self.a = self.nz(getattr(self, n[1]))
        elif n == "tsx":
            self.x = self.nz(self.s)
        elif n == "txs":
            self.s = self.x
        elif n in ("inx", "iny", "dex", "dey"):
            setattr(self, n[2], self.nz(getattr(self, n[2]) + (1 if n[0] == "i" else -1) & 255))
        elif n == "pha":
            self.push(self.a)
        elif n == "pla":
            self.a = self.nz(self.pop())
        elif n == "php":
            self.push(self.n << 7 | bool(self.v) << 6 | 0x30 | self.i << 2 | bool(self.z) << 1 | self.c)
        elif n in ("plp", "rti"):
            p = self.pop()
            self.n, self.v, self.i, self.z, self.c = p >> 7, p >> 6 & 1, p >> 2 & 1, p >> 1 & 1, p & 1
            if n == "rti":
                pc = self.pop()
                pc |= self.pop() << 8
        elif n == "jsr":
            self.push(pc - 1 >> 8)
            self.push(pc - 1 & 255)
            pc = a
        elif n == "jmp":
            pc = a
        elif n == "rts":
            pc = self.pop()
            pc = (pc | self.pop() << 8) + 1
        self.pc = pc & 0xFFFF
        self.count += 1


def frames(path, song, count):
    """(half a minute of 6502: kept in cache/sidlog under a hash of the tune, this file and
    the arguments, so a change of any of them runs it again)"""
    key = hashlib.sha256(repr((song, count, sys.version_info[:2])).encode())
    for p in (path, __file__):
        key.update(hashlib.sha256(pathlib.Path(p).read_bytes()).digest())
    kept = CACHE / f"{key.hexdigest()}.pickle"
    try:
        out, retrig, frames.digi, frames.parts = pickle.loads(kept.read_bytes())
    except (OSError, EOFError, ValueError, pickle.UnpicklingError):
        out, retrig = play_it(path, song, count)
        CACHE.mkdir(parents=True, exist_ok=True)
        tmp = kept.with_suffix(f".{os.getpid()}")       # whole or not at all
        tmp.write_bytes(pickle.dumps((out, retrig, frames.digi, frames.parts)))
        tmp.replace(kept)
    return out, retrig


def play_it(path, song, count):
    d = open(path, "rb").read()
    off, load, init, play = struct.unpack(">4H", d[6:14])
    body = d[off:]
    if not load:
        load, body = body[0] | body[1] << 8, body[2:]
    c = Cpu()
    c.m[load:load + len(body)] = body
    c.m[1] = 0x37

    def call(pc):
        c.pc, n = pc, c.count
        c.push(0xFF), c.push(0xEF)
        while c.pc != 0xFFF0:
            c.step()
            if c.count - n > 3_000_000:
                raise RuntimeError(f"no return, PC {c.pc:04X}")
    # the start-up code may go on in the background (this tune's subtune 3 waits
    # there for a song's end and starts the next), so it runs between the calls
    c.a, c.s, c.pc, c.i = song - 1, 0xFF, init, 1
    c.push(0xFF), c.push(0xEF)
    regs, out, retrig, cyc, c.parts, c.digi = [0] * 25, [], [], 0, [], {}
    line, hit, started = 0, 0, False
    while len(out) < count:
        # on to the next raster interrupt; a frame is logged each time line 0
        # passes.  An interrupt every few lines is a sample played on $D418.
        want = c.m[0xD012] | (c.m[0xD011] & 0x80) << 1
        if want > 311:                                  # (its two bytes half set: no new frame)
            want = line + 1
        if not play and started and want > line:
            line = want
        else:
            line = want if started and not play else 0
            if started:
                out.append(bytes(regs))
                retrig.append(hit)
                hit = 0
        started, n = True, c.count
        while c.pc != 0xFFF0 and (c.count - n < 4000 or c.i):
            c.step()
            if c.count - n > 3_000_000:
                raise RuntimeError(f"no end, PC {c.pc:04X}")
            if c.pc == 0x1000:
                c.parts.append(len(out))                # a song of this file starts
        for r, v in c.writes:
            regs[r] = v
        c.writes, n, main = [], c.count, (c.a, c.x, c.y, c.s, c.pc, c.c, c.z, c.n, c.v, c.i)
        if play:
            call(play)
        else:
            c.push(0xFF), c.push(0xF0), c.push(0x20)
            c.pc = c.m[0xFFFE] | c.m[0xFFFF] << 8
            while c.pc != 0xFFF0:
                c.step()
        c.a, c.x, c.y, c.s, c.pc, c.c, c.z, c.n, c.v, c.i = main
        cyc = max(cyc, c.count - n)
        for r, v in c.writes:
            if r == 24 and len(c.writes) < 4:
                c.digi.setdefault(len(out), []).append(v & 15)
            if r in (4, 11, 18) and regs[r] & 1 == 0 and v & 1:
                hit |= 1 << r // 7                      # the gate opened within the frame
            regs[r] = v
    frames.digi = c.digi
    frames.parts = c.parts
    return out, retrig


if __name__ == "__main__":
    import collections
    song, n = int(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 12000
    fr, hits = frames(sys.argv[1], song, n)
    print(f"song {song}: {n} frames, parts from {frames.parts}")
    W = {1: "tri", 2: "saw", 4: "pulse", 8: "noise"}
    for v in range(3):
        o, w, hz, pw, ad = 7 * v, collections.Counter(), [], set(), collections.Counter()
        syn = ring = test = 0
        for f, h in zip(fr, hits):
            c = f[o + 4]
            w["+".join(W[b] for b in W if c >> 4 & b) or "none"] += 1
            syn += c >> 1 & 1
            ring += c >> 2 & 1 and c >> 4 & 1
            test += c >> 3 & 1
            if c >> 4 & 7:
                hz.append((f[o] | f[o + 1] << 8) * 985248 / 16777216)
            if c & 0x40:
                pw.add((f[o + 2] | f[o + 3] << 8) & 0xFFF)
            if h >> v & 1:
                ad[f"{f[o + 5]:02x}{f[o + 6]:02x}"] += 1
        hz.sort()
        print(f" voice {v + 1}: {dict(w.most_common())}; sync {syn} ring {ring} test {test}; notes {sum(ad.values())}; "
              f"Hz {[round(hz[len(hz) * q // 100]) for q in (0, 5, 50, 95, 99)] if hz else None}; {len(pw)} pulse widths; ADSR {ad.most_common(6)}")
    filt = collections.Counter((f[23] & 7, f[24] >> 4 & 7) for f in fr)
    print(" filter (voices, mode):", filt.most_common(6), "volume", collections.Counter(f[24] & 15 for f in fr).most_common(3),
          "cutoffs", len({f[22] << 3 | f[21] & 7 for f in fr}))
