# Part 2's eighth scene: the wire tunnel

Tick 6520 to 7760 of part 2's tune.  `tunnel.py` is the model, to the bit, and makes the data; `path.py` the way, read from the recording; `tunnel.asm` the Z80's side;
`tools/test_tunnel.py` checks every pixel against the model.

- Read from the recording: rings 50 apart, 7 nearer each picture; the camera goes an eighth of the way to the next ring's middle; no rotation; near the end (step 578)
  it sinks.  Three shades by the ring's place, every second pixel set.
- All live, no tables of pictures or sines: 25 pictures a second, none late (34 ms of 40 on average, the tune included).  4 rings ahead, not the original's 5: chosen on the
  GX4000 (HW-97); 5 were 46 ms.
- What made it fast: what two lines share is worked out once; a line goes two pixels at a time (code for the RAM under the lower ROM, written by `tunnel.py code`); what
  is drawn is kept as a list of addresses for wiping; the rings of the next picture are worked out before the last one is seen, so the time one picture leaves
  over helps the next.
- The code lies in three pieces (0x8000, behind the rings' places, under the lower ROM behind the lines' code), copied by `tunnels` in `poc/picture`; the lines' code is
  unpacked during the curves' word (`tunlines`).  What lies under the lower ROM can be read only once that is off.
