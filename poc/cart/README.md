# The single cart

The whole demo, disk 1 and disk 2, in one 1.5 MB cart: 96 pages of 16 KB, 3 PicoGX blocks of 32. `tools/build_cart.sh` makes it
(`build/cart/cart.xpr`).

- **Groups.** Cart block 0 holds disk 1's block 0 and disk 2's block 1; cart block 1, disk 1's blocks 1 and 2; cart block 2,
  disk 2's blocks 0 and 2. Each disk's code reads its pages through `pmap.inc` (`pmap.py inc`), made from `map.json`.
- **Sharing.** Pages are made of 256-byte pieces. Two pages can share a cart page where their pieces don't meet. Only pages a rule
  ties together (`rules.py` SAME) may share pieces whose bytes agree, because pages that happen to match in a build alone can
  differ once the map moves a kernel.
- **Fillers.** The opening's tick blocks (any block: it switches with interrupts off) and the balls' lists (blocks with disk 2's
  kernel at page 0) are placed in the holes the fixed pages leave.
- **Start.** Disk 2's page 0 starts the cart. In cart block 0 it hops to disk 1's kernel (`D1HOP`, page `D1KPG`). Disk 1's end
  (`picture.asm` gostub) reads block `D2BLK` and jumps to 0, which starts disk 2 (`d2start` reads disk 2's block 0 first).

Files:

- `rules.py`: what may move: pages fixed by code, lower-ROM pages, runs, ties, minimum pages; and zeros that code reads
  (TAIL: a page past its data, ZERO: byte ranges), which no filler may take: they are data.
- `cart.py`: the layout solver. `cart.py D1.xpr D2DIR OUTDIR [SEED] [TRIES]` writes `map.json`, `opplace.json`,
  `bxplace.json` and `layout.txt`.
- `pmap.py`: each disk's pages in the cart (`inc`, `pg`, `tpg`, `blk`).
- `phys.py`: one build's pages as cart pages (shared pages, fill files).
- `combine.py`: both builds laid into one xpr, asserting every byte agrees.
- `hop.asm`: page 0 for a disk-1-only cart whose kernel was moved.

Tests: disk 2's on `cart_d2first.xpr` (`test2`); disk 1's on the cart (`test1`). part1's and ending's tests drive the pad skip,
which FINAL carts leave out, so `tools/test_samecart.py` compares disk 1 with its own FINAL build screen by screen.
`tools/test_handover.py` runs from power-on through disk 1 into disk 2.
