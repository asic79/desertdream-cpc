; math.inc - 16-bit fixed point for the vector engine.  World and view space
; are 1/8 metre, screen x 1/8 pixel (0 = the window's left), screen y whole
; lines, angles 65536 a turn.

; DE * BC -> DEHL, unsigned; BC is lost.  Two 8 x 16 steps: the multiplier
; leaves A at the top as the product's third byte enters at the bottom.
umul:   ld hl,0
        ld a,d
        or a
        jr z,2F
        dup 8
        add hl,hl
        adc a,a
        jr nc,1F
        add hl,bc
        adc a,0
1:
        edup
2:      ld d,a
        ld a,e
        push hl
        ld hl,0
        dup 8
        add hl,hl
        adc a,a
        jr nc,1F
        add hl,bc
        adc a,0
1:
        edup
        pop bc
        ld e,a
        ld a,h
        add a,c
        ld h,a
        ld a,e
        adc a,b
        ld e,a
        ret nc
        inc d
        ret

; DE (signed) * BC (signed, 1.15) -> DE
smq15:  ld a,d
        xor b
        push af
        bit 7,d
        call nz,negde
        bit 7,b
        call nz,negbc
        call umul
        add hl,hl
        rl e
        rl d
        ld a,h                  ; round
        rlca
        jr nc,1F
        inc de
1:      pop af
        ret p
negde:  xor a
        sub e
        ld e,a
        sbc a,a
        sub d
        ld d,a
        ret
negbc:  xor a
        sub c
        ld c,a
        sbc a,a
        sub b
        ld b,a
        ret

        ifndef NOSINES
; A:L = the angle (HL) -> BC = sin, 1.15 (4096 steps a turn)
cosbc:  ld a,h
        add a,0x40
        ld h,a
sinbc:  ld a,h
        ex af,af'               ; bits 7, 6: the quadrant
        dup 3                   ; HL = 13-bit table offset: angle >> 4 << 1
        srl h
        rr l
        edup
        res 0,l
        ld a,h
        and 0x07
        ld h,a                  ; 0..2046: the place in the quadrant, x 2
        ex af,af'
        bit 6,a
        jr z,1F
        ex de,hl                ; 2nd and 4th: mirrored
        ld hl,2048
        or a
        sbc hl,de
1:      ld de,SINTAB
        add hl,de
        ld c,(hl)
        inc hl
        ld b,(hl)
        rlca
        ret nc
        jr negbc

        endif
; the reciprocal of DE = view z (128..32767): prR = 2000 * 2^18 / m, prK = k,
; with m = z << k in 0x4000..0x7FFF
recip:  ld c,0
1:      bit 6,d
        jr nz,2F
        sla e
        rl d
        inc c
        jr 1B
2:      ld a,c
        ld (prK),a
        ld a,e
        and 0xE0
        ld l,a
        ld a,d
        and 0x3F
        ld h,a
        dup 4
        srl h
        rr l
        edup
        ld de,RECTAB
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        ld (prR),de
        ret

; DE (signed, 1/8 m) over the current z, times the focal length -> DE, signed
; 1/8 pixel, held within +-16383
persp:  ld a,d
        or a
        push af
        bit 7,d
        call nz,negde
        ld bc,(prR)
        call umul
        ld a,(prK)
        sub 2
        jr c,4F
        jr z,5F
        ld b,a
1:      add hl,hl
        rl e
        rl d
        jp m,6F
        djnz 1B
        jr 5F
4:      srl d                   ; k = 0 or 1
        rr e
        inc a
        jr nz,4B
5:      ld a,d
        cp 0x40
        jr c,7F
6:      ld de,0x3FFF
7:      pop af
        ret p
        jp negde
