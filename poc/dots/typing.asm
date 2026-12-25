; A text typed into the sprites, for the dots and the curves: from DTTYPE on a letter each second tick, DTOFF: away.  DTACROSS
; sprites side by side, at DTTEXTX, DTTEXTY, DTTEXTH lines; the cursor is the 16th.  `dttext`: x, y, which letter; `dtfont`: 10 rows each.
; the text: a letter each second frame, half of it at a time
dttype: ld hl,(tick)
        ld de,-DTOFF
        add hl,de
        jr c,dtgone
        ld de,DTOFF-DTTYPE
        add hl,de
        ret nc
        ld a,h
        or a
        ret nz
        srl l
        push af                         ; carry: the second half
        ld a,l
        cp DTLEN
        jr nc,4F
        ld e,l                          ; its entry: x, y, which
        ld d,0
        add hl,de
        add hl,de
        ld de,dttext
        add hl,de
        ld d,(hl)
        inc hl
        ld e,(hl)
        inc hl
        ld a,(hl)
        cp 254
        jr nc,3F
        push hl
        ld l,a                          ; 10 rows
        ld h,0
        add hl,hl
        ld b,h
        ld c,l
        add hl,hl
        add hl,hl
        add hl,bc
        ld bc,dtfont
        add hl,bc
        pop bc
        pop af
        push af
        push bc
        jr nc,1F
        ld bc,5
        add hl,bc
        ld a,e
        add a,5
        ld e,a
1:      ld b,5
2:      ld a,e
        cp DTTEXTH
        jr nc,5F
        ld a,(hl)
        or a
        jr z,6F
        push bc
        push de
        push hl
        ld c,a
        call dtrow
        pop hl
        pop de
        pop bc
6:      inc hl
        inc e
        djnz 2B
5:      pop hl
3:      inc hl                          ; the cursor: where the next one goes
        pop af
        ret nc
        ld a,(hl)
        if DTTEXTX
        push hl
        ld l,a
        ld h,0
        ld de,DTTEXTX
        add hl,de
        add hl,hl
        ld (ASIC_SPR+15*8),hl
        pop hl
        else
        add a,a
        ld (ASIC_SPR+15*8),a
        endif
        inc hl
        ld a,(hl)
        add a,DTTEXTY
        ld (ASIC_SPR+15*8+2),a
        ld a,SPR_X2Y1
        ld (ASIC_SPR+15*8+4),a
        ret
4:      pop af
        ret
dtgone: ld hl,ASIC_SPR+4
        ld de,8
        ld b,16
1:      ld (hl),d
        add hl,de
        djnz 1B
        ret
; a row of a letter, C, to x = D, y = E: the sprite DTACROSS * (E / 16) + D / 16
dtrow:  ld a,e
        and 0xF0
        rrca
        rrca
        ld l,a                          ; x 4 of y / 16
        rrca
        rrca
        add a,l
        if DTACROSS == 6
        srl l
        srl l
        add a,l
        endif
        ld l,a
        ld a,d
        rrca
        rrca
        rrca
        rrca
        and 15
        add a,l
        add a,0x40
        ld h,a
        ld a,e
        rlca
        rlca
        rlca
        rlca
        and 0xF0
        ld l,a
        ld a,d
        and 15
        or l
        ld l,a
        ld a,d
        and 15
        cp 11
        jr nc,1F
        ld a,1                          ; all of it in this sprite
        dup 6
        sla c
        jr nc,$+4
        ld (hl),a
        ret z
        inc l
        edup
1:      sla c
        jr nc,2F
        ld (hl),1
        ret z                           ; (that was the row's last)
2:      inc l
        ld a,l
        and 15
        jr nz,3F
        inc h                           ; into the next sprite
        ld a,l
        sub 16
        ld l,a
3:      jr 1B
