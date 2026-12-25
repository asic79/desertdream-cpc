; Where does the sound DMA's LOOP go back to: the instruction after REPEAT, or the one after that?
; Once a frame the list REPEAT 9, INT, PAUSE 16, LOOP, STOP; the CPU draws a white stripe at each INT.
; 9 or 10 stripes: LOOP goes back to the INT.  1 stripe: it goes past it.  A GX4000 (and AceDL): 9, so REPEAT n is n passes.  (It flickers: drawn every second frame.)
        org 0x0000
        di
        ld sp,0xD000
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
        ld hl,0x8000                    ; the screen at 0x8000: all pen 0
        ld de,0x8001
        ld bc,0x2FFF
        ld (hl),0
        ldir
        ld hl,list
        ld de,0xC100
        ld bc,listend-list
        ldir
        ld bc,0xF782
        out (c),c
        ld bc,0xBC00
        ld hl,knock
        ld e,17
3:      ld a,(hl)
        out (c),a
        inc hl
        dec e
        jr nz,3B
        ld bc,0x7FB8
        out (c),c
        xor a
        ld (0x6800),a
        ld (0x6801),a
        ld (0x6804),a
        ld (0x6C02),a
        ld hl,0x0005
        call ink
main:   ld b,0xF5
1:      in a,(c)
        rrca
        jr c,1B
2:      in a,(c)
        rrca
        jr nc,2B
        ld de,0x0400                    ; on into the picture (7 ms)
1:      dec de
        ld a,d
        or e
        jr nz,1B
        ld hl,0xC100
        ld (0x6C00),hl
        ld a,0x71
        ld (0x6C0F),a
        ld de,0x0300                    ; looks for its INTs until well after the 10th
1:      ld a,(0x6C0F)
        bit 6,a
        jr z,2F
        ld hl,0x0FFF
        call ink
        ld b,100                        ; 6 lines
        djnz $
        ld hl,0x0005
        call ink
        ld a,0x41                       ; taken; the list goes on
        ld (0x6C0F),a
2:      dec de
        ld a,d
        or e
        jr nz,1B
        ld (0x6C0F),a
        jr main
ink:    ld (0x6400),hl
        ld (0x6420),hl
        ret
list:   defw 0x2009,0x4010,0x1010,0x4001,0x4020
listend:
crtc:   defb 63,40,46,0x8E,38,0,25,30,0,7,0,0,0x20,0x00
knock:  defb 0xFF,0x00,0xFF,0x77,0xB3,0x51,0xA8,0xD4,0x62,0x39,0x9C,0x46,0x2B,0x15,0x8A,0xCD,0xEE
