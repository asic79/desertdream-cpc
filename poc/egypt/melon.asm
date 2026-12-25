; The melon's four views, tick MELONS on (melon.py): the pictures behind are page MELCODE's
; (flight.asm with MELON); here the cuts, the flash, the white at the end, and the melon itself:
; hardware sprites whose changes come as a stream from pages MELPAGE on, a piece for each tick.
; The interrupt writes it in the time between the window's end and its next begin.
; (shown): the view on the screen, from 1; 0 = the scenes before.

; ---- from the interrupt, once a frame, before its colours: white from FLASH on until the second
; view is there -> (flash)
        ifndef ENDING                   ; (the last part, poc/ending, has its own)
flashes: ld hl,flash
        ld (hl),0
        ld a,(shown)
        dec a
        ret nz
        ld de,(tick)
        ld a,e
        sub FLASH-1&255                ; (it is for the frame that begins)
        ld a,d
        sbc a,FLASH-1>>8
        ret c
        inc (hl)
        ret
        endif
; and after them: the next piece, the places
melframe: ld a,(shown)
        or a
        ret z
        ld a,(flash)
        or a
        jp nz,meloff
        ld a,(m_busy)
        or a
        ret nz
        push ix
        ld a,(m_mpage)
        ld b,UROM_PORT/256
        out (c),a
        ld a,GA_MODE1_LOUP
        ld b,0x7F
        out (c),a
        ld b,3                          ; behind: up to three at once
1:      push bc
        call melnext
        pop bc
        jr c,2F
        djnz 1B
2:      ld a,(uppage)                   ; (the main program's)
        ld b,UROM_PORT/256
        out (c),a
        ld a,(garom)
        ld b,0x7F
        out (c),a
        call melplace
        pop ix
        ret

; the next piece of the stream if its tick has come, and its view: carry if not
melnext: ld hl,(tick)
        ld de,(m_tick)
        or a
        sbc hl,de
        ret c
meldue: ld hl,(m_ptr_)                   ; (from the main program)
        ld a,(hl)
        cp 128
        jr c,2F
        jr z,1F
        scf                             ; there are no more
        ret
1:      ld a,(m_mpage)
        inc a
        ld (m_mpage),a
        ld b,UROM_PORT/256
        out (c),a
        ld a,(m_busy)
        or a
        jr z,1F
        ld a,(m_mpage)
        ld (uppage),a
1:      ld hl,0xC000
        ld (m_ptr_),hl
        ld a,(hl)
2:      ld c,a
        and 7
        ld b,a
        ld a,(m_view)                   ; a view not shown yet: hold
        cp b
        ret c
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld (m_x),de
        ld a,(hl)
        inc hl
        ld (m_y),a
        bit 3,c
        jr z,3F
        ld e,(hl)                       ; another layout
        inc hl
        push hl
        ld d,0
        ld hl,layouts
        add hl,de
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        ld (m_lay),de
        pop hl
3:      bit 4,c
        jr z,4F
        ld e,(hl)                       ; the far ship's place
        inc hl
        ld d,(hl)
        inc hl
        ld (m_x2),de
        ld a,(hl)
        inc hl
        ld (m_y2),a
4:      ld a,(hl)                       ; a sprite's page
        inc hl
        or a
        jr z,7F
        ld d,a
        ld a,(hl)                       ; its runs
        inc hl
        ld ixl,a
        ex de,hl
5:      ld a,(de)
        ld l,a
        inc de
        ld a,(de)
        inc de
        ld c,a                          ; (only the low four bits are kept)
        rrca
        rrca
        rrca
        rrca
        and 15
        inc a
        ld b,a
6:      ld (hl),c
        inc l
        djnz 6B
        dec ixl
        jr nz,5B
        ex de,hl
        jr 4B
7:      ld (m_ptr_),hl
        ld hl,(m_tick)
        inc hl
        ld (m_tick),hl
        or a
        ret

; every sprite of the layout at its place
melplace: ld de,(m_lay)
        ld a,d
        or e
        ret z
        ld hl,(m_last)
        sbc hl,de
        jr nz,2F
        ifdef ENDING
        jr 1F
        endif
        ld a,(shown)                    ; on the ship it moves as that does: with a new picture
        dec a
        jr nz,1F
        ld a,(nowr12)
        ld hl,m_r12
        cp (hl)
        ret z
        ld (hl),a
        jr 1F
2:      ld (m_last),de
        call meloff_
1:      ld a,(de)
        inc de
        ld b,a
        ld a,(de)
        inc de
        push af
        ld ix,(m_x)
        ld a,(m_y)
        ld c,a
        ld h,ASIC_SPR/256
        call melput
        pop af
        ld b,a
        ld ix,(m_x2)
        ld a,(m_y2)
        ld c,a
melput: ld a,b
        or a
        ret z
1:      ld a,(de)
        ld l,a
        inc de
        ld a,(de)
        add a,ixl
        ld (hl),a
        inc l
        inc de
        ld a,(de)
        adc a,ixh
        ld (hl),a
        inc l
        inc de
        ld a,(de)
        add a,c
        ld (hl),a
        inc l
        ld (hl),0
        inc l
        inc de
        ld a,(de)
        ld (hl),a
        inc de
        djnz 1B
        ret
meloff: ld hl,0
        ld (m_last),hl
meloff_: ld hl,ASIC_SPR+4
        ld bc,16*256+8
        xor a
1:      ld (hl),a
        ld a,l
        add a,c
        ld l,a
        ld a,0
        djnz 1B
        ret

; ---- (f_tick) -> (coming): its view, 0 = none of these; a new view's first picture is for its first tick
whichview: ld hl,cuts
        ld c,0
1:      ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        push hl
        ld hl,(f_tick)
        or a
        sbc hl,de
        pop hl
        jr c,2F
        inc c
        inc hl
        inc hl
        inc hl
        inc hl
        jr 1B
2:      ld a,c
        ld (coming),a
        or a
        ret z
        ld a,(shown)
        cp c
        ret z
        dec hl
        dec hl
        dec hl                          ; its first tick, at the end of the entry before
        ld d,(hl)
        dec hl
        ld e,(hl)
        ld (v_from),de
        dec hl
        ld b,(hl)
        dec hl
        ld c,(hl)
        ld (v_cut),bc
        ld hl,(f_tick)
        or a
        sbc hl,de
        ret nc
        ld (f_tick),de
        ret

; ---- the first picture of another view is ready: its sprites, then its moment
newview: ld a,(shown)
        inc a
        ld hl,coming
        cp (hl)
        ld a,0
        jr nz,1F                        ; not the one after that: the stream from its start
        ld a,(hl)
        dec a
        jr z,1F
        ifdef ENDING
        jr 3F
1:      ld hl,0x4000
        ld bc,0x0FFF
        call melclear
        call melasic
        call meloff
        else
        cp 1                            ; the second's are written now too, behind the flash; the
        jr nz,3F                        ; others' by the interrupt beforehand
        call mwait
        jr 2F
1:      ld hl,0x4600                    ; (the far ship has the first six still)
        ld bc,0x09FF
        call melclear
        call mwait
        call farship                    ; which ends
        call melasic
        call meloff
        ld hl,0x4000
        ld bc,0x05FF
        call melclear_
        endif
        call sprpens
        ld hl,0xC000
        ld (m_ptr_),hl
        ld hl,MELONS
        ld (m_tick),hl
        ld a,0x80+MELPAGE
        ld (m_mpage),a
2:      ld a,1
        ld (m_busy),a
        call melasic
        ld a,(m_mpage)
        ld (uppage),a
        ld b,UROM_PORT/256
        out (c),a
        ld a,GA_MODE1_LOUP
        call farrom_
        ld a,(coming)
        ld (m_view),a
1:      ld hl,(tick)                    ; up to now, but its first tick at least
        ld de,(v_from)
        or a
        sbc hl,de
        add hl,de
        jr nc,2F
        ex de,hl
2:      ld de,(m_tick)
        or a
        sbc hl,de
        jr c,4F
        call meldue
        jr nc,1B
4:      ld a,GA_MODE1_LO
        call farrom_
        xor a
        ld (m_busy),a
        call melpage0
3:      ld de,(v_from)
        jr mwait_
mwait:  ld de,(v_cut)
mwait_: ld hl,(tick)
        or a
        sbc hl,de
        jr c,mwait_
        ret
melclear: push bc
        call melasic
        pop bc
        call melclear_
melpage0: ld a,RMR2_P0
        jr 1F
melasic: ld a,RMR2_P0_ASIC
1:      ld (rompage),a
        jp rm_set
melclear_: ld d,h
        ld e,l
        inc e
        ld (hl),0
        ldir
        ret

; ---- the pens of the pictures, as white as (white) says -> (pensto), those not seen
viewpens: ld hl,(vinks)
        ld de,pens
        or a
        sbc hl,de
        jr nz,2F
        ld de,pens+6
2:      ld (pensto),de
        ld a,(coming)
        or a
        ld hl,flyinks
        ld bc,6
        jr z,1F
        dec a                           ; x 6
        add a,a
        ld c,a
        add a,a
        add a,c
        ld c,a
        ld hl,melinks
        add hl,bc
        ld b,3
pens_:  push de
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ex (sp),hl
        call colour
        pop de
        ex de,hl
        djnz pens_
        ret
1:      ldir
        ret
; the sprites' too, into the ASIC, which is there
sprpens: ld hl,sprinks
        ld de,ASIC_SPRPAL
        ld b,15
        jr pens_
; (white) has changed while a view is shown: with the new list of colours
whiter: ld a,(shown)
        or a
        ret z
        ld hl,(pensto)
        ld (vinks),hl
        call melasic
        call sprpens
        jp melpage0
; a new begin: none of it is there
nomelon: xor a
        ld (m_done),a
        ld (shown),a
        ld (m_busy),a
        ld (flash),a
        ld h,a
        ld l,a
        ld (m_lay),hl
        call melasic
        call meloff
        jp melpage0
