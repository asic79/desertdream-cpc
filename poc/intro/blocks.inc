; blocks.inc - from one 512 KB block of the .xpr to another (docs/CPC-PLUS-NOTES.md): a read of
; page 0's 0x3FFF - n puts block n in the slot, then its page 0 starts.  The RAM stays as it is.
; HL = 0x3FFF - n, A = the section of the tune (in I, for a block that starts it
; afresh; with bit 7, as I is 0 after a reset)
        if GBPLAIN
goblock: di
        or 0x80
        ld i,a
        ld (STUB+1),hl
        ld a,0x3A                       ; LD A,(nn): JP 0
        ld (STUB),a
        ld a,0xC3
        ld (STUB+3),a
        ld hl,0
        ld (STUB+4),hl
        jp STUB
        else                            ; (the single cart: poc/cart/pmap.py's pmap.inc; its block, its page 0 there)
goblock: di
        or 0x80
        ld i,a
        ld a,l                          ; 0xFF - n
        cpl
        add a,a
        ld hl,gbtab
        add a,l
        ld l,a
        ld e,(hl)
        inc hl
        ld d,(hl)
        push de
        ld hl,gbstub
        ld de,STUB
        ld bc,gbend-gbstub
        ldir
        pop de
        ld a,e
        ld (STUB+6),a
        ld a,d
        ld (STUB+9),a
        jp STUB
        if ($ & 0xFF) > 0xFA              ; (the table in one 256-byte page: the code adds to its low byte)
        ds 0x100-($ & 0xFF)
        endif
gbtab:  defb 0xFF-PBLK0,0xA0+PG0_0,0xFF-PBLK1,0xA0+PG1_0,0xFF-PBLK2,0xA0+PG2_0
        assert high gbtab = high $
gbstub: ld bc,0x7F00+0xA0               ; the cart's page 0 at 0x0000: the PicoGX's read is of it
        out (c),c
        ld a,(0x3FFF)                   ; (STUB + 6: its low byte, 0xFF - the block)
        ld bc,0x7F00+0xA0               ; (STUB + 9: its page 0, the lower ROM's)
        out (c),c
        jp 0
gbend:
        endif
STUB    equ 0xBF00                      ; (between the two stacks)
