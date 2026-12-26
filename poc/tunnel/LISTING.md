# The wire tunnel: a walk through the listing

`tunnel.asm` routine by routine, with the generated code that `tunnel.py` writes for it. `README.md` says what the scene is and
why it is fast; this file says where each part lives, what goes in and out of each routine, and how the pieces call each other.
The scene runs in disk 1's part 2, ticks 6520 to 7760 of that part's tune.

The sources do not build without the original's data (`MISSING.md`: `path.py`'s `ACROSS` and `DOWN` are left out), so there
is no `tunnel.lst` to quote. Sizes below are the limits the listing asserts, not measured byte counts. Timings are the ones
measured and recorded in the repository (see "Time").

## Files

| File | What it is |
|---|---|
| `tunnel.asm` | the Z80 side: three pieces of code, plus the variables |
| `tunnel.py` | the model (`steps`, `rings`, `lines`, `picture`, the same arithmetic as the Z80's) and the generator: `tunnel.inc` (the constants, `TN...`), `tunpath.inc` (the path, a byte across and a byte down per ring), and the line-drawing code (`table`, `code`) |
| `path.py` | the path read from the recording (left out, see `MISSING.md`) |
| `tools/test_tunnel.py` | runs `build/part1.xpr` in konCePCja over the whole flight and compares every 13th frame with `tunnel.py`'s picture, pixel by pixel |
| `poc/picture/picture.asm` | `tunlines` unpacks the line code into the RAM under the lower ROM (during the curves' word); `tunnels` copies the three pieces into place and jumps to 0x8000 |

The build (`tools/build_part1.sh`, lines 106 to 118) runs `tunnel.py OUT page30.bin end1.bin`, which writes the two include
files and packs the line code. It then assembles `tunnel.asm` to `tunnel.raw` and runs `tunnel.py OUT code tunnel.raw end1.bin`,
which puts the first 0x1870 bytes of the raw file into the cart page. The `ds` at the end of each piece pads it to its exact
size, so those 0x1870 bytes are the three pieces back to back: 0x900 + 0x670 + 0x900, the lengths `tunnels` copies.

## Memory while the scene runs

Both ROMs are off (`TNNOROM`, Gate Array 0x8D); RMR2 has RAM at 0x4000 (`P_RAM`). The ASIC page is mapped in only inside
the interrupt.

| Address | What |
|---|---|
| 0x0038 | `JP tnirq`, written by `tunnel` (the RAM's own interrupt vector) |
| 0x0100 to below 0x2800 | the generated line code (`tunnel.py`'s `CODE`; it asserts the end is at most 0x2800) |
| 0x2800 to 0x30FF | piece 3: `tnlines`, `tnpath` (the path), `tnhalve`, `tncut` |
| 0x3700 to 0x3EFF | the line code's entry table: 8 pages of 256 bytes (`ENTRY`, see "The generated line code") |
| 0x4000 to 0x7FFF | screen buffer 0 |
| 0x8000 to 0x88FF | piece 1: the entry, set-up, main loop, ring arithmetic, projection, erase, draw |
| 0x9000 to 0x91FF | `TNLO`: the screen address of each of the 224 lines, low bytes at 0x9000, high bytes at 0x9100 (buffer 0's; buffer 1 ORs in 0x80) |
| 0x9200 | `TNPLACE`: every ring's middle, 4 bytes each (x word, y word; 1024 = half the tunnel's width) |
| 0x9500, downwards | `TNRING`: the rings of the next picture, 18 bytes each (below) |
| 0x9514 to below 0x9590 | the variables (`tnvars` to `tnvend`) |
| 0x9590 to 0x9BFF | piece 2: the line preparation (`tnx0` to `tny3`), the bars, the interrupt |
| 0x9C00 to 0xA3FF | list 1 (`TNLIST1`, grows down from 0xA400): the addresses written into buffer 1 |
| 0xA400 to 0xBBFF | list 0 (`TNLIST0`, grows down from 0xBC00): the addresses written into buffer 0 |
| 0xC000 to 0xFFFF | screen buffer 1 |

The window is 72 bytes by 224 lines in mode 1 (288 x 224 pixels). The CRTC registers that `tunnel` sets from `tncrtc`
are R1 = 36 (72 bytes a line), R6 = 28 + TNTOP / 8 (rows shown), and R13/R12. With these the picture starts at the memory's
end, so its first three character rows are not part of the buffer. Pens 1 to 3 are black there; the interrupt above the
window gives them their colours.

Each list has a fixed room: list 1 has 0x800 bytes (1024 addresses), list 0 has 0x1800 bytes. No `assert` guards either
of them. The pixel test over the whole flight is what shows the lists fit.

## Data structures

**A ring record** (`TNRING - 18 * j`, j = 0, 1, 2, ...; built by `tnrings`, read by `tndraw`):

| Offset | What |
|---|---|
| +0, +2, +4, +6 | x - h, x + h, x - s, x + s (words, screen pixels) |
| +8, +10, +12, +14 | y - h, y + h, y - s, y + s |
| +16 | the pen, 1 to 3 |
| +17 | 1: the ring has its four bars; 0: it has none |

s is the ring's size (half its width on screen) and h = s / 2. The bars run along x ± h at y ± s, and along y ± h at x ± s.
Record 0 is used only when the near plane cuts the tunnel between two rings (`tnclose`). Records 1 on are the rings from
near to far.

**A line's shared ends** (`TNX0` to `TNX3`, 7 bytes; `TNY0` to `TNY3`, 11 bytes). Each of the eight lines between two
rings uses one x pair and one y pair, and each pair serves two lines, so each pair is prepared once:

| x record | | y record | |
|---|---|---|---|
| `TX_D` (word) | how far the line goes across | `TY_D` (word) | how far it goes down |
| `TX_L` | how far it may go before the screen's side, 255 at most | `TY_L` | how far before the top or bottom |
| `TX_K` | the far end's column in its byte, x 2, + 0x80 if the line goes left; 1 = the far end is off the screen | `TY_R` | the far end's line in its character, x 8, + 0x40 if the line goes up; 1 = off the screen |
| `TX_B` | the far end's byte in the line | `TY_A` (word) | the far end's line address (buffer bit included) |
| `TX_K2`, `TX_B2` | the same from the next even column (flat lines set even columns only) | `TY_S` (word) | a line on: 0x0800 down or 0xF800 up |
| | | `TY_R2`, `TY_A2` | the same from the next even line (steep lines set even lines only) |

`TX_K | TY_R` is the index into a page of the entry table, and bit 0 of it set means "skip this line".

**The lists.** Everything a picture writes is pushed: its address goes on the list of the buffer it was drawn in, and
`tnlow` (one word per buffer) holds where the list ended. Before the buffer is drawn again, `tnerase` pops that list and
writes 0 to each address. Flat lines push a byte's address once, when they leave the byte; steep lines and the upright bars
push every pixel's address. The across bars push every byte's address.

## One picture

The loop (`tnloop`) makes one picture per step; a step is two ticks of the tune, so 25 pictures a second:

1. **Read the pad** (`pad_new`; the tests' key presses). Bit 0 goes back to the zoom, bit 1 goes on to the discs. In the
   final cart nothing is read.
2. **Decide the step.** The next step's tick is `TNZERO + 2 x (tnn + 1)`. If the tune's `tick` has already passed it,
   `tnstep` is called without drawing and the loop starts again (the picture for that step is skipped). Past `TNEND` the
   scene ends (`tnaway`).
3. **The arithmetic that needs no buffer**: `tnstep` (the step, the camera), then `tnrings` (the rings' sizes and places
   into the ring records).
4. **Wait** until the interrupt has shown the last picture (`tnready` back to 0). Each pass of that wait adds 1 to
   `tnidle`; the test reads it (22 µs a pass) to measure the time left over.
5. **Draw**: `tnt` = the step's tick, `tnerase`, `tndraw`, then `tnready = 1`, `tnmade + 1`.

Step 3 happens before the wait, so a picture that finishes early gives its spare time to the next one.

The interrupt does the rest. Once `tick + 1` reaches `tnt` (the picture's tick), it writes R12 so that the CRTC shows the new
buffer from the next frame. It then flips `tnk` (the buffer to draw next) and clears `tnready`.

## The routines

### Piece 1 (0x8000)

| Routine | In | Out / effect | Notes |
|---|---|---|---|
| (0x8000) | | `JP tunnel` | the entry `tunnels` jumps to |
| `tnendf` (0x8003) | HL = the last byte | `PUSH HL`, then falls into `tnends` | where a flat line's generated code ends; the address is fixed (`assert tnendf == TNENDF`) because `tunnel.py` writes it into the code |
| `tnends` (0x8004) | IY = where to go on | `JP (IY)` | where a steep line, or any bar, ends |
| `tunnel` | | the scene's set-up, then into `tnloop` | ASIC: pens dark, no split, no soft scroll, raster interrupt at line 250. Mode 1; clears the variables; puts the vector at 0x38; wipes both buffers (`tnwipe`); builds `TNLO` (224 lines, 0x800 a line, 72 bytes on at a character's end); switches the lower ROM off; builds `TNPLACE` (`tnnext`); sets the camera to (−100, −19460), `tnn` = −1, the first ring 21 away; sets both list ends and the CRTC (`tncrtc`); `tnlive = 1` |
| `tnloop` | | one picture a pass | see "One picture" |
| `tnaway`, `tnback` | | to the discs; back to the zoom (section 3) | both through `tnleave` |
| `tnleave` | | the screen back as the next scene expects | Mode 1 with the ROM; pens dark; raster interrupt at line 250; `tnlive = 0`; R13 = 0 |
| `tnwipe` | HL = the end of 16 KB | 0 in the 16 KB below HL (HL = 0 clears 0xC000 to 0xFFFF) | 256 pieces of 32 `PUSH DE`, interrupts off within each piece. With SP in 0x4000 to 0x7FFF an interrupt would push into the ASIC page, which the interrupt maps there, so interrupts are allowed only between pieces |
| `tnnext` | HL = a ring's place, DE = the path; carry = there are steps left | that place = the last + 8 x the step's byte (signed), HL and DE on | called twice per ring (x, then y); after the path's last step it repeats the last place |
| `tnstep` | | `tnn + 1`; the first ring before the eye (`tnz0` its distance, `tnfront` its number) 7 nearer; the camera an eighth of the way to ring `tnfront + 1` (at least `TNFIRST`) | from step `TNSINK` on, the camera's y goes 82 down each step instead (it sinks). `tunnel.py`'s `steps` is the same |
| `tneighth` | BC = the word to move, HL = the target word | `(BC) += ((HL) − (BC)) / 8`, arithmetic shift; BC and HL a word on | |
| `tnwhere` | A = a ring | HL = its place in `TNPLACE` | |
| `tnrings` | `tnz0`, `tnfront`, the camera | the ring records; `tnfrom` (the first record with lines from it), `tnto` (how many records) | Skips rings before `TNFIRST`. If the first ring is within `TNNEAR` (31) it starts from the next. If that ring is after `TNFIRST` and not after `TNLAST`, `tnclose` fills record 0. The last ring is `TNRINGS` (4) beyond the first and has no bars. `tunnel.py`'s `rings` is the same |
| `tnpen` | A = a ring | (IX+16) = its pen | the first two rings pen 2 (near), the next two pen 1 (middle), then pen 3 (far) |
| `tnclose` | `tni` = the first ring past the near plane, `tnz` its distance | record 0: where the near plane cuts the lines from that ring to the one before | the part of the way, q = (distance − 31) x 41 / 8, at most 255; the place = the ring's − its step x q / 32 (`tnpart`); size `TNSCALE / TNNEAR`; no bars |
| `tnpart` | HL = the ring's word, BC = the camera's, DE = the path's byte, `tnq` | BC = (HL) − BC − byte x q / 32, rounded towards 0; HL, DE on | 8 x 8 multiply, shift and add |
| `tnproj` | HL = the distance; `tndx`, `tndy` = the ring from the camera | falls into `tnsized` with A = `TNSCALE / distance` | a shift-and-subtract division: 8 quotient bits if the distance is under 256, 5 if not |
| `tnsized` | A = the size; IX = the record | the record's eight coordinates | Self-modifies `ps_1` (the size) and `tnmul` (`tm_b`, `tm_j`: the multiply starts after the size's leading zero bits). Middle = (144 + dx x s / 1024, 112 + dy x s / 1024). With SP = IX + 16 it pushes y ± s, y ± h, x ± s, x ± h into the record. An interrupt then pushes below the record, into the next record, which is not written yet |
| `tnmul` | HL = signed; the size in `tm_b` | HL = HL x size / 1024, rounded, signed | 24-bit product in A:HL, + 512, then shifted; the sign is kept in `tm_s`. `tunnel.py`'s `signed(a, b, 512, 10)` |
| `tnerase` | `tnk`, `tnlow` | every address on the buffer's list set to 0 | the count is (list start − list end) / 2. The first count mod 8 entries are done one by one, the rest 8 at a time (POP HL, LD (HL),E) |
| `tndraw` | the ring records, `tnk` | the picture in buffer `tnk`, its list end in `tnlow` | Sets the buffer bit (0 or 0x80) into `ac_b`, `up_b` and `tnyb0` to `tnyb3`. SP = the list. First the bars of every record with (+17) = 1 (`tnbars`), then the lines between the rings, segment by segment through `tnsegs` (`tnseg0` to `tnseg5`). While SP is the list, `CALL` and `RET` work as usual: what a call pushes is popped again |
| `tnseg0` to `tnseg5` | j = 0 to 5 | the eight lines from record j + 1 (farther) to record j | `TNSEG`: the entry pages for the near ring's pen into `tnpg` (steep low, flat low, steep high, flat high). Then the eight shared ends (`tnx0` to `tnx3` for x ∓ h and x ∓ s, `tny0` to `tny3` for y), then `JP tnlines`. Back at `tnseged`, the next segment |
| `tnink` | | pens 1 to 3 their colours | The interrupt above the window (line `TNPENS`): raster interrupt back to line 250, waits `TNWAIT` x 4 µs until the line's picture is over, writes the three pens. Uses only AF, BC, HL |

### Piece 2 (0x9590)

| Routine | In | Out / effect | Notes |
|---|---|---|---|
| `tnx0` to `tnx3` (`TNXREC`) | HL = the far end's x, DE = the near end's | the x record | Off the screen (x < 0 or x ≥ 288): `TX_K = 1`, nothing else. Otherwise the distance, the room to the side, the column and byte, and the next even column's |
| `tny0` to `tny3` (`TNYREC`) | HL = the far end's y, DE = the near end's | the y record | Off the screen: `TY_R = 1`. `tnyb0` to `tnyb3` hold the buffer bit (self-modified by `tndraw`), ORed into the addresses from `TNLO` |
| `tnbars` | IX = the record | its four bars | The pen as a pattern of every second pixel (pen 1: 0xA0, pen 2: 0x0A, pen 3: 0xAA) and as one pixel (0x80, 0x08, 0x88), into `ac_c` and `up_c`. Then two across bars (`tnacross`) and two upright bars (`tnup`), each coming back through IY. The last one goes back to `tnbarred` |
| `tnup` | HL, DE = the first and last line; BC = the column | the upright bar, every second line, each address pushed | Clipped to the window; starts on an even line. Enters the unrolled `up_0` to `up_6` at the line's place in its character; from a character's first line `up_q` does four at a time without counting |
| `tnacross` | HL, DE = the first and last column; BC = the line | the across bar, each byte's address pushed | Clipped to 0 to 287. End masks for the first and last byte (0xFF/0x77/0x33/0x11 and 0x88/0xCC/0xEE/0xFF) ANDed with the pen's pattern; the bytes between written whole. The bars are drawn before any line, so nothing is there yet to keep |
| `tnirq` | | the interrupt | At line 250 (`tntop = 0`) it maps the ASIC. If the window is live, it sets the next interrupt at line `TNPENS` and pens 1 to 3 black (for the three rows above the window). It shows a ready picture once its tick has come (R12 = 0x13 for buffer 0, 0x33 for buffer 1; flips `tnk`). Then the tune, the pad every second tick, and back to the RAM page and the Gate Array as they were. At line `TNPENS` (`tntop = 1`) it goes to `tnink` instead |

### Piece 3 (0x2800, under the lower ROM)

| Routine | In | Out / effect | Notes |
|---|---|---|---|
| `tnlines` | the shared ends, `tnpg` | the eight lines of a segment, then `JP tnseged` | `TNLINE` eight times: (x−h, y−s), (x+h, y−s), (x−h, y+s), (x+h, y+s), (x−s, y−h), (x−s, y+h), (x+s, y−h), (x+s, y+h), the order of `tunnel.py`'s `lines` |
| `TNLINE` (each) | an x and a y record | one line, from its far end | Skipped if either end record says "off". IY = the return. Distances over 255 are halved (`tnhalve`). Flat if across ≥ down: the steps are limited by the room to the side, and by `tncut` if it may leave at the top or bottom. Steep the other way round. Then `TNGO` |
| `TNGO` (each) | D = the steps, L = the larger and E = the smaller distance, C's bit = the far end is at an odd place | the generated code's entry pushed, HL = the first byte, A' = the error, B = the pixels to set, IXH = L, C = the error's step | B = every second pixel. The error starts at L / 2, less E from an odd place (not below 0). "Low" if 2E < L (C = 2E), else "high" (C = 2E − L); that picks the page. The entry = (page, `TX_K` or `TX_K2` OR `TY_R` or `TY_R2`). After the macro: DE = a line on (twice for steep), `EX AF,AF'`, `RET` into the generated code |
| `tnpath` | | the path: a byte across and a byte down per ring (`tunpath.inc`) | read by `tnnext` at the start and by `tnclose`. It is under the ROM, so it can be read only with the ROM off |
| `tnhalve` | HL, DE | both halved until both fit in a byte; B = 255 | |
| `tncut` | H = the room, L = the larger, E = the smaller distance, D = the steps | D = at most (H x L + L / 2) / E | the steps before the line has gone H to the side. 8 x 8 multiply, 16 / 8 divide. Nothing changes if E = 0 or the quotient is 256 or more |

## The generated line code

`tunnel.py`'s `table` writes a small state machine for each kind of line, into 0x0100 to below 0x2800. A state is the place of
the next pixel to set: its column in the byte and its line in the character. The pixel's mask is part of the instruction
itself, so the code does not compute it. There are 32 machines: pen 1 or 2, flat or steep, low or high, left or right, up or
down. Pen 3 is used only by bars.

Registers while one runs: HL = the byte, A = the error, C = its step, IXH = the larger distance, B = the pixels still to
set, DE = a line on (steep: two), SP = the list.

Each state is:

```
        SET n,(HL)             ; the pixel: bit 7 - k for pen 1, 3 - k for pen 2
        [PUSH HL]              ; steep: every pixel's address
        DEC B
        JP Z,tnendf / tnends   ; the last pixel
        ...                    ; the move for "no borrow": a line on (ADD HL,DE, or SET/RES 3/4,H inside a character),
                               ; and for flat lines a byte aside, with PUSH HL, when the column leaves the byte
        SUB C
        JR C,borrow            ; else straight on into the next state
```

The borrow side does `ADD A,IXH`, its own move (one further to the side), and `JP` to the state it leads to. Two pixels on,
a low line has gone 0 or 1 to the side and a high one 1 or 2. States that follow each other without a borrow are laid out one
after the other, so the common case falls straight through. Half of a chain's borrow sides are placed before the chain and
half after it, so that every `JR` reaches its target (asserted).

The entry table at 0x3700 has a page for each of `pen − 1 + 2 x flat + 4 x high`, which is what `tnpg` holds. A state's
address is at `left x 128 + up x 64 + line x 8 + column x 2` in its page. That is the same index as `TX_K | TY_R`.

`tunnel.py OUT ...` packs the code (`zxpack`) into the cart; `tunlines` unpacks it into the buffer nobody sees and copies
it under the ROM.

## Self-modifying code

| Label | Written by | Holds |
|---|---|---|
| `ps_1+1` | `tnsized` | the size |
| `ps_2+1` | `tnsized` | IX + 16, the SP that fills the record |
| `tm_b+1`, `tm_j+1` | `tnsized` | the size shifted past its leading zeros; where the multiply starts |
| `tm_s+1` | `tnmul` | the sign |
| `ac_b+1`, `up_b+1`, `tnyb0+1` to `tnyb3+1` | `tndraw` | the buffer's bit (0 or 0x80) |
| `ac_c+1`, `up_c+1` | `tnbars` | the pen's pattern and pixel |
| `ac_l+1`, `ac_r+1` | `tnacross` | the end masks |
| `up_m+1` | `tnup` | the pixel's mask |

## Time

Measured, not estimated: the listing cannot be assembled here, so there are no cycle counts per routine.

- A picture needs about 34 ms of its 40 on average, the tune included, and none is late (konCePCja, `tools/test_tunnel.py`,
  which prints the average and the worst from `tnidle`; `README.md`).
- 5 rings ahead took 46 ms a picture; 4 were chosen on the GX4000 (HW-97, `docs/HWTESTS.md`).
- The wait loop's pass is 22 µs (the comment at `tnidle`; the test's factor 0.022 ms).

## Checks

`tools/test_tunnel.py` (`[tunnel]` in `check.sh`) runs the flight in konCePCja. It fails if any frame loses a tick or the
pictures do not come every 2 ticks. It compares every 13th frame with the model's picture for that step or up to three
steps before, and fails if anything other than one fixed delay is seen. It also checks that the scene ends on the discs'
screen.

## Notes for a reader

- **The step check in `tnloop`.** The comment says "two ticks late or more: one step further". As written, the second
  comparison always borrows (a simulation of the two `SBC`/`ADD` pairs gives "skip" for 1, 2 and 3 ticks late, and "on"
  only when not late). So a step is skipped as soon as the tick is past the step's tick, and the path to `1:` with
  HL = target − 1 is never taken. The test sees no late picture, so the path is not reached in the flight. This has not
  been checked on hardware.
- **The lists' room** is fixed by the addresses alone (see "Memory"); a busier picture than the flight's would overwrite
  piece 2 from list 1.
