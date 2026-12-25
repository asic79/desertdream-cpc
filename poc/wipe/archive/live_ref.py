"""Reference of the live wipe kernel: per row, the regions between the old span and the new, written as pairs (push) and edge
bytes; checks the result against gen.lines (the model) and estimates the Z80's time a picture."""
import pathlib, pickle, sys
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import stored_gen as gen                # (its strip(), SWEEP, the pens, lines())
# the spans of the even pictures, as live_gen.py OUT writes them (OUT/wspans.pickle): live_ref.py SPANS [STEP]
spans = pickle.load(open(sys.argv[1], 'rb'))
STEP = int(sys.argv[2]) if len(sys.argv) > 2 else 2
BGB = {0: gen.PEN2, 1: gen.PEN3, 2: gen.PEN0, 3: gen.PEN0}

def eff(k):
    out = []
    for s in range(256):
        j = gen.strip(s)
        if j < 2 and k >= gen.SWEEP[j]: out.append('skip')
        elif j == 2 and k >= gen.SWEEP[2]: out.append((0, 351))
        else: out.append(spans[k - k % 2][s] if k % 2 == 0 else None)
    return out

def val(b, sp, bg):
    v = 0
    for q in range(4):
        x = 4 * b + q
        band = sp is not None and sp[0] <= x <= sp[1]
        pen = 1 if band else {gen.PEN0: 0, gen.PEN2: 2, gen.PEN3: 3}[bg]
        v |= (pen & 1) << (7 - q) | (pen >> 1) << (3 - q)
    return v

# cost model (us): a row visited 14, a changed row's compare 12, a region's setup 18, a pair 2 (push, 4 us / 2 bytes), an odd byte 4,
# an edge byte 7
C_ROW, C_CHG, C_REG, C_PAIR, C_ODD, C_EDGE, C_DEC = 14, 12, 18, 4, 4, 7, 9
scr = [[bytes([BGB[gen.strip(s)]]) * 88 for s in range(256)] for _ in (0, 1)]
old = [[None] * 256 for _ in (0, 1)]
worst = (0,)
for i, k in enumerate(range(0, 100, STEP)):
    sc, ol = scr[i & 1], old[i & 1]
    new = eff(k)
    t = 0
    s0 = min([s for s in range(256) if new[s] not in (None, 'skip')] + [255])
    t += C_DEC * 2 * sum(1 for s in range(256) if new[s] not in (None, 'skip'))
    for s in range(256):
        n, o = new[s], ol[s]
        if n == 'skip':
            continue
        if n is None and o is None:
            continue
        t += C_ROW
        if n == o:
            continue
        t += C_CHG
        bg = BGB[gen.strip(s)]
        regs = []
        if o is None: regs.append((n[0], n[1]))
        elif n is None: regs.append((o[0], o[1]))
        else:
            L, R, L_, R_ = n[0], n[1], o[0], o[1]
            if L < L_: regs.append((L, min(L_ - 1, R)))
            elif L > L_: regs.append((L_, min(L - 1, R_)))
            if R > R_: regs.append((max(R_ + 1, L), R))
            elif R < R_: regs.append((max(R + 1, L_), R_))
        row = bytearray(sc[s])
        for x0, x1 in regs:
            t += C_REG
            b0, b1 = x0 >> 2, x1 >> 2
            f0 = b0 if x0 & 3 == 0 else b0 + 1
            f1 = b1 if x1 & 3 == 3 else b1 - 1
            for b in (b0, b1):
                if (b < f0 or b > f1):
                    row[b] = val(b, n, bg); t += C_EDGE
            if f1 >= f0:
                cnt = f1 - f0 + 1
                t += C_PAIR * (cnt // 2) + C_ODD * (cnt & 1)
                for b in range(f0, f1 + 1):
                    row[b] = val(b, n, bg)
        sc[s] = bytes(row)
        ol[s] = n
    # check
    want = gen.lines(k)
    for s in range(256):
        if want[s] is None: continue
        assert sc[s] == want[s], (k, s)
    worst = max(worst, (t, k))
    if k == 16: print("k16 parts", t)
print('step', STEP, 'all pictures equal the model; worst estimate', worst)
