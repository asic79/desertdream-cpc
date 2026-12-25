; Which side each AY channel comes out of (HW-33).  Over and over: channel A
; alone, one beep, the A at the left lit; channel B, two beeps, the B in the middle; channel C,
; three beeps, the C at the right.  On the usual CPC wiring each is heard where its letter is.
        org 0x0000
        di
        ld sp,0xBF00
        ld hl,crtc
        ld e,0
1:      ld bc,0xBC00
        out (c),e
        ld a,(hl)
        inc b
        out (c),a
        inc hl
        inc e
        ld a,e
        cp 14
        jr nz,1B
        ld bc,0x7F89                    ; mode 1, upper ROM off
        out (c),c
        ld bc,0xF782                    ; the PPI: port A out
        out (c),c
        ld hl,0xC000
        ld de,0xC001
        ld bc,0x3FFF
        ld (hl),l
        ldir
        ld bc,0x7F10                    ; border, then pen 0: black
        out (c),c
        ld c,0x54
        out (c),c
        ld bc,0x7F00
        out (c),c
        ld c,0x54
        out (c),c
        ld ix,letters                   ; the three letters, pens 1 to 3
        ld hl,0xC000+80*8+4
        call letter
        ld hl,0xC000+80*8+32
        call letter
        ld hl,0xC000+80*8+60
        call letter
        ld hl,regs
        ld d,0
2:      ld e,(hl)
        inc hl
        call ay
        inc d
        ld a,d
        cp 11
        jr nz,2B

main:   ld ixl,0                        ; IXL = the channel
3:      call inks
        ld a,ixl
        inc a
        ld ixh,a                        ; so many beeps
4:      ld a,ixl
        add a,8
        ld d,a
        ld e,14
        call ay
        ld b,5
        call wait
        ld a,ixl
        add a,8
        ld d,a
        ld e,0
        call ay
        ld b,3
        call wait
        dec ixh
        jr nz,4B
        ld b,10
        call wait
        inc ixl
        ld a,ixl
        cp 3
        jr nz,3B
        ld ixl,3                        ; none lit: the round is over
        call inks
        ld b,20
        call wait
        jr main

inks:   ld e,0                          ; the channel's letter yellow, the others blue
1:      ld a,e
        inc a
        ld b,0x7F
        out (c),a
        ld a,ixl
        cp e
        ld a,0x4A
        jr z,2F
        ld a,0x44
2:      out (c),a
        inc e
        ld a,e
        cp 3
        jr nz,1B
        ret

wait:   ld hl,9500                      ; B x 1/15 s
1:      dec hl
        ld a,h
        or l
        jr nz,1B
        djnz wait
        ret

ay:     ld b,0xF4                       ; register D = E
        out (c),d
        ld bc,0xF6C0
        out (c),c
        ld bc,0xF600
        out (c),c
        ld b,0xF4
        out (c),e
        ld bc,0xF680
        out (c),c
        ld bc,0xF600
        out (c),c
        ret

letter: ld c,(ix+0)                     ; its pen's byte, 8 rows; a dot is 2 bytes x 8 lines
        inc ix
        ld b,8
1:      push bc
        push hl
        ld d,(ix+0)
        inc ix
        ld b,8
2:      rl d
        ld a,0
        jr nc,3F
        ld a,c
3:      push bc
        push hl
        ld b,8
4:      ld (hl),a
        inc hl
        ld (hl),a
        dec hl
        push af
        ld a,h
        add a,8
        ld h,a
        pop af
        djnz 4B
        pop hl
        pop bc
        inc hl
        inc hl
        djnz 2B
        pop hl
        ld bc,80
        add hl,bc
        pop bc
        djnz 1B
        ret
letters: defb 0xF0,0x18,0x3C,0x66,0x66,0x7E,0x66,0x66,0x00
        defb 0x0F,0x7C,0x66,0x66,0x7C,0x66,0x66,0x7C,0x00
        defb 0xFF,0x3C,0x66,0x60,0x60,0x60,0x66,0x3C,0x00
regs:   defb 142,0,142,0,142,0,1,0x38,0,0,0     ; three tones of 440 Hz, the volumes at 0
crtc:   defb 63,40,46,0x8E,38,0,25,30,0,7,0,0,0x30,0x00
        ds 0x4000-$
