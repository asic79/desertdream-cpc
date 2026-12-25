; What becomes of the AY's levels on the way out (konCePCja pull request #221), 15 s, over
; and over, all on channel A but the sample:
;   1  a 440 Hz tone at volume 15 down to 0, 1/4 s each: steps of about 3 dB on a real AY
;   2  high tones, 4 to 12 kHz, 1/2 s each: clean, no lower tones beside them
;   3  noise, periods 1, 4, 12, 31 at volume 12, 1/2 s each
;   4  two sines in 4 bits (a beat), written to the volume register at 7.8 kHz, 4 s
; The border: white, yellow, red, green in turn.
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
        ld bc,0x7F89
        out (c),c
        ld bc,0xF782
        out (c),c
        ld hl,regs
        ld d,0
1:      ld e,(hl)
        inc hl
        call ay
        inc d
        ld a,d
        cp 11
        jr nz,1B

main:   ld a,0x4B                       ; ---- 1
        call border
        ld de,0x0700+0x3E
        call ay
        ld de,0x0000+142
        call ay
        ld c,15
1:      push bc
        ld d,8
        ld e,c
        call ay
        ld b,15
        call wait
        pop bc
        dec c
        jp p,1B

        ld a,0x4A                       ; ---- 2
        call border
        ld de,0x0800+15
        call ay
        ld hl,tones
        ld c,5
        call each0
        ld a,0x4C                       ; ---- 3
        call border
        ld de,0x0700+0x37
        call ay
        ld de,0x0800+12
        call ay
        ld hl,noises
        ld c,4
1:      push bc
        push hl
        ld e,(hl)
        ld d,6
        call ay
        ld b,30
        call wait
        pop hl
        pop bc
        inc hl
        dec c
        jr nz,1B

        ld a,0x52                       ; ---- 4
        call border
        ld de,0x0700+0x3F
        call ay
        ld b,0xF4                       ; register 8 stays selected
        ld c,8
        out (c),c
        ld bc,0xF6C0
        out (c),c
        ld bc,0xF600
        out (c),c
        ld de,31250                     ; 4 s of 128 us
        ld hl,sines
1:      ld b,0xF4                       ; 2
        ld a,(hl)                       ; 2
        out (c),a                       ; 4
        ld bc,0xF680                    ; 3
        out (c),c                       ; 4
        ld bc,0xF600                    ; 3
        out (c),c                       ; 4
        inc l                           ; 1
        jr nz,2F                        ; 3 / 2
        inc h
        ld a,h
        cp sinend/256
        jr nz,3F
        ld h,sines/256
        jr 3F
2:      nop
        nop
        nop
        nop
        nop
        nop
3:      ld b,20                         ; 2 + 20 x 4 - 1
4:      djnz 4B
        dup 9
        nop
        edup
        dec de                          ; 2
        ld a,d                          ; 1
        or e                            ; 1
        jp nz,1B                        ; 3
        ld de,0x0800
        call ay
        ld b,40
        call wait
        jp main

each0:  push bc
        push hl
        ld e,(hl)
        ld d,0
        call ay
        ld b,30
        call wait
        pop hl
        pop bc
        inc hl
        dec c
        jr nz,each0
        ret
wait:   ld hl,2380                      ; B x 1/60 s
1:      dec hl
        ld a,h
        or l
        jr nz,1B
        djnz wait
        ret
border: ld bc,0x7F10
        out (c),c
        out (c),a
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
tones:  defb 16,12,9,7,5                ; 62500 / n Hz
noises: defb 1,4,12,31
regs:   defb 142,0,142,0,142,0,1,0x3F,0,0,0
crtc:   defb 63,40,46,0x8E,38,0,25,30,0,7,0,0,0x30,0x00
        align 256
; volumes whose level on a real AY is nearest to 0.5 + 0.25 sin + 0.2 sin, 427 and 534 Hz
sines:
        incbin "../../build/ay_output_test.sin"
sinend:
        ds 0x4000-$
