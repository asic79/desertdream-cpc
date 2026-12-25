; Disk 2's opening (gen.py): disk 1's last picture, the disk's new label and open shutter, the grey rectangle out of its window, the
; screen white, grey, purple, still by "WELCOME" (tick 54).  The cart alone: from gen.py's START, then purple with the tune to OHOLD,
; then again.  Build: tools/build_opening.sh
; Mode 1, the welcome screen's shape.  Each frame gen.py's octrl: a record a tick (IX this frame's, IY the next tick's, whose writes
; are made during this frame).
; - the disk's frames: the raster interrupt at line ODY-2, then in step with the beam each line's three pens from the table, and in
;   the loop's last lines a record each line (5 bytes to what the beam has passed); after it the pens black, the next frame's R12,
;   the next tick's writes (B: the sprites' places and inks; A: the rest), the clock and the tune;
; - the rectangle's frames (bank 1, empty): pen 0 its colour from its first line, the next tick's writes A, the clock and the tune,
;   pen 0 black from the line after its last; after line 255 the next frame's pen 0 and writes B.
        include "plus.inc"
GA_MODE0_LO equ 0x88                    ; (kernel.inc's start: mode 0, the lower ROM on)
        ifndef ENINSTEP
ENINSTEP equ 10                         ; us from the interrupt's return to the table's first pop
        endif
        ifndef SINSTEP
SINSTEP equ 8                           ; us from the interrupt's return (PRI two lines before) to pen 0's write
        endif
OHOLD   equ 300                         ; (the cart alone: purple and the tune to this tick, then again)
        include "kernel.inc"
        include "opening.inc"

CRTCTAB defb 63,45,48,0x8E,38,0,32,34,0,7,0,0,0x30,0     ; (welcome.asm's shape; bank 3, empty, until the first picture)

d2scene:
        include "oscene.inc"
        include "plus_lib.inc"
        include "music.inc"
        include "mtables.inc"
        assert $ <= 0x3FFB              ; (0x3FFB: the block's number, 0 here)
        ds 0x4000-$

        org VARS
        D2VARS
otabp:  defw 0
        assert $ <= STACK-0x500
