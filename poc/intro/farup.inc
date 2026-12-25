; A = 0x80 + a scene's setup page (ship.asm's, flight.asm's second), DE = its code's address in it (0xC100, or where the
; single cart put it: flight.asm's SETORG): from the upper ROM, page 0 the lower ROM all along (so no lower-ROM slot for it: single cart).  The upper ROM's page and its on/off as they were after; the
; interrupt's music reads its own pages through it and puts back uppage and garom, so these go first.  The interrupts as they
; were: on or off (a seek's, with them off)
FU_PG   equ 0x8FDB                      ; (above flight.asm's UNIRAM: intro.asm's assert)
FU_AT   equ 0x8FDC
farup:  ld (FU_PG),a
        ld (FU_AT),de
        ld a,i                          ; P/V: the interrupts on (read again if off: an interrupt taken
        jp pe,2F                        ; during the first read clears it)
        ld a,i
2:      push af
        ld a,(uppage)
        ld h,a
        ld a,(garom)
        ld l,a
        pop af
        push hl
        push af
        di
        ld a,(FU_PG)
        ld (uppage),a
        ld b,UROM_PORT/256
        out (c),a
        ld a,(garom)
        and 0xF7                        ; (the upper ROM in)
        ld (garom),a
        ld b,0x7F
        out (c),a
        pop af
        push af
        jp po,1F
        ei
1:      call fu_go
        pop af                          ; (the interrupts' state)
        pop hl                          ; H: the upper ROM's page, L: the mode as it was (its bit 3; the rest the interrupt's)
        di
        push af
        ld a,(garom)
        xor l
        and 0xF7
        xor l
        ld (garom),a
        ld b,0x7F
        out (c),a
        ld a,h
        ld (uppage),a
        ld b,UROM_PORT/256
        out (c),a
        pop af
        ret po
        ei
        ret
fu_go:  ld hl,(FU_AT)
        jp (hl)
