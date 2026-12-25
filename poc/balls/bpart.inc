; The balls' part in welcome.xpr: block 2's page BPAGE (welcome.asm: balls16.bin, org 0xC000), the upper ROM.  From bgo (b0.inc).
        include "btext.inc"

; ---- the text: into the screen the stars' last picture is not in (picture m is in screen m & 1: 0 A, 1 B), ready for frame
; BTIN + 2
        if ((BTXT-T0)/2)&1
bentry: ld hl,btxa
        ld de,SMAA
        else
bentry: ld hl,btxb
        ld de,SMAB
        endif
        ld (bscr),de
        call bruns
        ld a,1
        ld (bscrok),a
        jp bmain                        ; (b0.inc: the balls, page 0)

; HL = runs: the screen address, the length (0: the end), the source (0: zeros)
bruns:  ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld c,(hl)
        inc hl
        ld b,(hl)
        inc hl
        ld a,b
        or c
        ret z
        ld a,(hl)
        inc hl
        push hl
        ld h,(hl)
        ld l,a
        or h
        jr z,2F
        call bldi
        jr 3F
2:      ex de,hl
        add hl,bc
        call bzr
3:      pop hl
        inc hl
        jr bruns

; HL -> DE, BC bytes
bldi:   ld a,c
        and 15
        jr z,2F
        push bc
        ld c,a
        ld b,0
        ldir
        pop bc
        ld a,c
        and 0xF0
        ld c,a
2:      ld a,b
        or c
        ret z
1:      dup 16
        ldi
        edup
        jp pe,1B
        ret

; HL = the end, BC = the length (even): zeros, pushed with the interrupts off (bzmax) words at a time: 32 (~140 us) while the
; cube's raster interrupts run (to BTAKE: every 6 lines, each setting the next, none may be held past the next one's line), then
; BZN (bslate sets it)
BZN     equ 128
bzr:    ld a,b
        or c
        ret z
        ld a,(bzmax)
        ld e,a
        ld a,b
        or a
        jr nz,0F
        ld a,c
        srl a
        cp e
        jr c,1F
0:      ld a,e
1:      ld (bzn),a
        push bc
        push hl
        ld c,a
        ld ix,bzch+BZN
        ld a,ixl
        sub c
        ld ixl,a
        ld a,ixh
        sbc a,0
        ld ixh,a
        ld de,0
        di
        ld (bzsp),sp
        ld sp,hl
        jp (ix)
bzch:   dup BZN
        push de
        edup
        ld sp,(bzsp)
        ei
        pop hl
        pop bc
        ld a,(bzn)
        ld e,a
        ld d,0
        ex de,hl
        add hl,hl
        ex de,hl
        or a
        sbc hl,de
        push hl
        ld h,b
        ld l,c
        or a
        sbc hl,de
        ld b,h
        ld c,l
        pop hl
        jp bzr

; ---- the balls' share of this page (b0.inc calls it with the page up)
; A = the screen (bxor): all 256 lines zero
bclr:   ld (bxor),a
        xor a
        ld (bline),a
1:      ld bc,88*256+0
        call bz16
        ld hl,bline
        inc (hl)
        jr nz,1B
        ret

; A = a line: HL = its column 0 in the screen (bxor).  (C lost)
blad16: ld c,a
        and 0xF8
        rrca
        rrca
        add a,brow16&255
        ld l,a
        ld h,brow16/256
        ld a,(hl)
        inc l
        ld h,(hl)
        ld l,a
        ld a,c
        and 7
        add a,a
        add a,a
        add a,a
        add a,h
        ld h,a
        ld a,(bxor)
        xor h
        ld h,a
        ret

; C = the first column, B = the end: zeros on the line (bline)
bz16:   ld a,b
        sub c
        ret z
        ret c
        ld a,(bline)
        and 0xF8
        cp 184
        jr nz,2F
        ld a,c                          ; row 23: from column 24 in the next bank (+ 0x4000 - 0x800)
        cp 24
        jr nc,3F
        ld a,b
        cp 25
        jr c,2F
        push bc
        ld b,24
        call 2F
        pop bc
        ld c,24
3:      ld a,0x38
        jr 4F
2:      xor a
4:      ld (btmp),a
        push bc
        ld a,(bline)
        call blad16
        pop bc
        ld a,(btmp)
        add a,h
        ld h,a
        ld a,l
        add a,c
        ld l,a
        jr nc,5F
        inc h
5:      ld a,b
        sub c
        add a,a
        cpl
        ld c,a
        ld b,0xFF
        inc bc
        push hl
        ld hl,bzcend
        add hl,bc
        ex (sp),hl
        ld e,0
        ret
        dup 88
        ld (hl),e
        inc hl
        edup
bzcend: ret

        align 64
brow16: BROWTAB
        assert $ <= 0xFFFF
