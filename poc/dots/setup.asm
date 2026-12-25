; What `dots.asm` needs behind the drums' lists: the text's data, which stay, and the making of the tables, which the lists of dots
; may overwrite afterwards.
        include "dotstab.inc"
        assert $ <= DTTOP0-DTRINGS*DTSTEPS*4-64
; ---- the tables
dtsetup: ld hl,DT_YLO*256               ; lines
1:      ld a,l
        rlca
        rlca
        rlca
        and 0xC0
        ld (hl),a
        ld a,l
        and 7
        rlca
        rlca
        rlca
        ld b,a
        ld a,l
        rlca
        rlca
        rlca
        and 7
        or b
        or 0x40
        inc h
        ld (hl),a
        or 0xC0
        dec h
        dec h
        ld (hl),a
        inc h
        inc l
        jr nz,1B
        ld hl,DT_P1*256                 ; pixels
2:      ld a,l
        rrca
        rrca
        and 0x3F
        ld (hl),a
        ld d,h
        ld h,DT_P2
        ld (hl),a
        ld h,d
        ld a,l
        and 3
        ld b,a
        inc b
        ld de,0x0108                    ; D, E: from the left, from the right, turned into place
3:      ld a,d
        rrca
        ld d,a
        ld a,e
        rlca
        ld e,a
        djnz 3B
        inc h
        ld (hl),d
        inc h
        ld (hl),e
        ld h,DT_P2+1                    ; pen 2: the lower half of the byte
        ld a,d
        rrca
        rrca
        rrca
        rrca
        ld (hl),a
        inc h
        ld a,e
        rrca
        rrca
        rrca
        rrca
        ld (hl),a
        ld h,DT_P1
        inc l
        jr nz,2B
        ld hl,dtsin                     ; the sine: a quarter, the same backwards, the same turned round
        ld de,DT_SIN*256
        ld bc,257
        ldir
        ld hl,DT_SIN*256+255
        ld de,DT_SIN*256+257
        ld b,0
4:      ld a,(hl)
        ld (de),a
        dec l
        inc de
        djnz 4B
        ld hl,DT_SIN*256
        ld de,DT_SIN*256+512
        ld bc,512
5:      ld a,(hl)
        neg
        ld (de),a
        inc hl
        inc de
        dec bc
        ld a,b
        or c
        jr nz,5B
        ld hl,dtcos                     ; the cosines
        ld d,DT_COS
        ld a,DTSTEPS/2
6:      push af
        ld c,(hl)
        inc hl
        ld b,(hl)
        inc hl
        push hl
        call dttable
        pop hl
        pop af
        dec a
        jr nz,6B
        ld d,1                          ; the sizes: 2 x D pixels for 127
7:      ld a,d
        rlca
        rlca
        rlca
        and 7
        ld l,a
        ld h,0
        ld b,0
        ld c,d
        add hl,bc
        add hl,bc
        add hl,bc
        add hl,bc
        ld b,h
        ld c,l
        call dttable
        ld a,d
        cp 64
        jr nz,7B
        ret
; page D: a * BC / 256, a from -128 to 127; D goes on
dttable: ld hl,128
        ld e,0
1:      dup 4
        ld a,h
        ld (de),a
        inc e
        add hl,bc
        edup
        bit 7,e
        jr z,1B
        ld a,h                          ; (256 steps back)
        sub c
        ld h,a
3:      dup 4
        ld a,h
        ld (de),a
        inc e
        add hl,bc
        edup
        ld a,e
        or a
        jr nz,3B
        inc d
        ret
dtsin:
        include "dotsin.inc"
