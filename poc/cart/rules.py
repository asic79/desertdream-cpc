"""What the code needs of the cart's page numbers (poc/cart/pmap.py's map), disk by disk: (block, page) logical, as the disk's
own build lays it out.

FIXED  {(b, n): cart page}       the kernel's page 0 (disk 2: the PicoGX's switch reads page 0, in every block)
LOW    {(b, n)}                  through the lower ROM (RMR2 selects pages 0 to 7)
SAME   [[(b, n), (b2, n2)], ...] one cart page for both (one code reads them in either block: their blocks in two cart blocks)
RUNS   [[(b, n), (b, n + 1), ...], ...]  pages the code steps through by + 1: in a row in the cart too
MIN    {(b, n): k}               at cart page k or after
TAIL   {(b, n)}                  read as zeros past its data, to the page's end: nothing else there
ZERO   {(b, n): [(lo, hi)]}      bytes lo to hi - 1 of the page read as zeros: nothing else there"""

D2 = dict(
    FIXED={(0, 0): 0, (1, 0): 0, (2, 0): 0},
    LOW={(0, 6),                                            # the wipe (welcome.asm's W6PAGE: its RMR2)
         (1, 1), (1, 2), (1, 3),                            # the starfield's B tables (stars.asm, gen.py's PAGES)
         (2, 1), (2, 2), (2, 3),                            # the tunnel's rings (tgen.py's RINGPG: RMR2_LO0 + page)
         (2, 7)},                                           # the creature's texture at 0x8000 (cpart.inc: 0xB0 + PG2_7)
    SAME=[[(1, n), (2, n)] for n in (1, 2, 3, 4, 5, 6, 30)],   # the starfield's tables: the cube's part reads them (stars.asm)
    RUNS=[[(0, n) for n in (1, 2, 3)],                     # the bars' runs, raw frames (bars.asm's bnextp: inc a)
          [(0, n) for n in (7, 8, 9)],                     # the tune's records (pack.py: the next page at 0xFFFF)
          [(0, n) for n in (17, 18, 19)]],                 # its samples (pack.py: DRUMPG + the part's page)
    MIN={(0, 17): 8},                                       # (pack.py's ram_rel: DRUMPG + 6 bits = 0xC4 + the bank, up to 3: from 0x88)
    TAIL={(1, 6)},                                          # the starfield's bands, its last (stars.asm's SBOFF, 3 bytes a frame): zeros
                                                            # past them = no band, to the scene's end
)

# disk 1 (2026-12-23): all through the map but block 2's fixed pages: block 0 (intro.asm, ship.asm, earth.asm/py, blocks.inc), its tune
# (pmap.tpg: sid2ay subtune 1, pack.py), block 1 (egypt.asm, flight.py, far.py, melon.py, ramtext.py: the desert, the flight, the
# melon), block 2's 2, 4, 5, 6 (ending.py/asm: the setups, the melon's stream; cube.py; tunnel.py) and part 2's generators' pages
TUNE1 = {0: (12, 19, 20), 1: (13, 14), 2: (14, 16, 17, 18)}   # the final cart's keeps (tools/tunepages.txt)
MOVE2 = (2, 4, 5, 6)                                         # block 2's pages that move (the rest where they are)
D1 = dict(
    FIXED={(2, n): n for n in range(32) if n not in TUNE1[2] + MOVE2},
    LOW={(0, 0), (0, 1), (0, 3), (0, 4),                    # the kernel; the ship, the Earth, the ship flying (SHIPPAGE...: RMR2)
         (1, 0), (1, 1), (1, 6),                            # the desert's kernel, the flight, the melon (FLYPAGE, MELCODE; texts)
         (2, 0), (2, 1), (2, 3), (2, 7)},                   # the ending's kernel, its flight and ship (engines), part 2's (P_ASIC)
    SAME=[[(1, 14), (2, 14)],                               # the tune's page 14 in both
          [(0, 13), (1, 13)]],                              # page 13's first frame: block 0's interrupt plays it before the switch
    RUNS=[[(0, 7), (0, 8)],                                 # the Earth's disc (EPAGE + n)
          [(0, 9), (0, 10), (0, 11)],                       # its zoom's rows (ZPAGE + n)
          [(0, 12), (1, 13), (1, 14)],                      # the tune's records (pack.py: the next page at 0xFFFF)
          [(2, 16), (2, 17), (2, 18), (0, 19), (0, 20)],    # its samples (DRUMPG + the part's page)
          [(1, 7), (1, 8)],                                 # the far ship (farpg + 1)
          [(1, 10), (1, 11)],                               # the melon's stream (m_mpage + 1)
          [(2, 5), (2, 6)]],                                # the ending's (ending.py's PAGE)
    ZERO={(2, 12): [(0x3F80, 0x3FC0)]},                     # the medal's black around it (medal.asm's MDNIL)
)
