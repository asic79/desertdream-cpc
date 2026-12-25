; A whole text over a moving picture: its bytes as code (flight.py), a piece in a page of its own or at the end of
; another (PORG, up to PEND: flight.py's TSLOTS).
; Into the buffer (buf), from the row on that the line (top) is in: those above are there still
        include "flysym.inc"
        include TABLE
        if PORG == 0x100                ; a page of its own: the interrupt's head as in page 0
        org 0x0000
        incbin "block1_0.bin",0,frame+5         ; (to the frame part's switch of the lower ROM: kernel.inc's LOWRAM)
        ds 0x100-$
        else                            ; the end of another page (the build puts it there)
        org PORG
        endif
        ld a,(buf)
        and 0x80
        ld c,a
        ld hl,rows
1:      ld a,(hl)
        inc a
        ret z                           ; none in this page
        ld a,(top)
        cp (hl)
        inc hl
        jr c,2F
        inc hl
        inc hl
        jr 1B
2:      ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        REGS
        jp (hl)
rows:   ROWS
code:   incbin LETTERS
        assert $ <= PEND
        if PORG == 0x100
        ds 0x4000-$
        endif
