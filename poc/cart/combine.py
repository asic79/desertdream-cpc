#!/usr/bin/env python3
"""The single cart from both disks' builds with one map (poc/cart/cart.py's): each build's .xpr has its pages at the cart's places
(tools/build_part1.sh, tools/build_welcome.sh with $CARTMAP); laid over each other, a byte from one or the same in both.

    python3 poc/cart/combine.py PART1.xpr WELCOME.xpr OUT.xpr"""
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from xprpages import pages  # noqa: E402


def main(a, b, out):
    pa, pb = pages(a), pages(b)
    o = pathlib.Path(out).with_suffix("")
    o.mkdir(parents=True, exist_ok=True)
    args = []
    for j in range(96):
        x = (pa[j] if j < len(pa) else b"").ljust(0x4000, b"\0")
        y = (pb[j] if j < len(pb) else b"").ljust(0x4000, b"\0")
        m = bytearray(x)
        for i, v in enumerate(y):
            if v and m[i] != v:
                assert m[i] == 0, f"cart page {j} (block {j // 32}, page {j % 32}): the disks meet at 0x{i:04X}"
                m[i] = v
        f = o / f"c{j}.bin"
        f.write_bytes(bytes(m))
        args.append(f"{j}:{f}")
    subprocess.run([sys.executable, str(HERE.parents[1] / "tools/mkcpr.py"), out, *args], check=True)


if __name__ == "__main__":
    main(*sys.argv[1:4])
