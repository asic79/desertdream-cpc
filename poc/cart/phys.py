#!/usr/bin/env python3
"""A disk's pages where the single cart's map puts them (poc/cart/pmap.py, $CARTMAP), for tools/mkcpr.py.

    python3 poc/cart/phys.py DISK OUT [FILLS...] -- I:FILE ...   -> prints J:FILE ... (the cart's pages, 32 x block + page)

I is the disk's own page (32 x its block + page), FILE its image (/dev/null: none); "PJ:FILE" a page given at the cart's J.
Pages the map puts at one cart page are laid over each other: each byte is one page's or zero in the others (else the map is
wrong: an error).  FILLS: files of fillers (gen.py's opfill.txt, bgen.py's bxfill.txt), each line "block page offset file" (the
cart's block and page; the file in OUT), laid where the bytes are zero.  The merged pages are OUT/cartJ.bin."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import pmap  # noqa: E402


def main(argv):
    disk, out = int(argv[1]), pathlib.Path(argv[2])
    k = argv.index("--")
    fills, args = argv[3:k], argv[k + 1:]
    srcs = {}
    for a in args:
        i, f = a.split(":", 1)
        if f == "/dev/null":
            continue
        if i[0] == "P":
            j = int(i[1:])
        else:
            b, n = divmod(int(i), 32)
            j = 32 * pmap.blk(disk, b) + pmap.pg(disk, b, n)
        srcs.setdefault(j, []).append(f)
    img = {}
    for j, fs in srcs.items():
        if len(fs) == 1:
            continue
        m = bytearray(0x4000)
        for f in fs:
            d = pathlib.Path(f).read_bytes().ljust(0x4000, b"\0")
            for x, v in enumerate(d):
                if v and m[x] != v:
                    assert m[x] == 0, f"cart page {j}: {fs} meet at 0x{x:04X}"
                    m[x] = v
        img[j] = m
    for fl in fills:
        fl = pathlib.Path(fl)
        if not fl.exists():
            continue
        for ln in fl.read_text().split("\n"):
            if not ln:
                continue
            b, pg, at, f = ln.split()
            j, at = 32 * int(b) + int(pg), int(at)
            if j not in img:
                img[j] = bytearray(pathlib.Path(srcs[j][0]).read_bytes().ljust(0x4000, b"\0")) if j in srcs else bytearray(0x4000)
            d = (out / f).read_bytes()
            assert at + len(d) <= 0x4000 and not any(img[j][at:at + len(d)]), (fl.name, b, pg, at, f)
            img[j][at:at + len(d)] = d
    phys = {j: fs[0] for j, fs in srcs.items()}
    for j, d in img.items():
        q = out / f"cart{j}.bin"
        q.write_bytes(bytes(d))
        phys[j] = str(q)
    print(" ".join(f"{j}:{f}" for j, f in sorted(phys.items())))


if __name__ == "__main__":
    main(sys.argv)
