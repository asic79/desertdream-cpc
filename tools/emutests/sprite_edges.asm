; Do hardware sprites stay visible when they begin left of, above or far below the screen?
; A red block in the middle (the control), a green one half off the left edge (X = -32), a yellow one half off the top edge (Y = -32), a white one
; from line 258 on, near the bottom edge (the Y register has 9 bits: 258 may also be -254).  The halves that must not be seen are magenta.
; The screen is 40 x 34 characters, so that line 258 exists; paper black, border blue.
        org 0x0000
        di
        ld sp,0xB000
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
        ld bc,0x7F89                    ; mode 1
        out (c),c
        ld hl,0x4000                    ; 32 K of paper: 0x4000 is only cleared, the screen is 0xC000
2:      ld (hl),0
        inc hl
        bit 7,h
        jr z,2B
        ld hl,0xC000
3:      ld (hl),0
        inc l
        jr nz,3B
        inc h
        jr nz,3B
        ld hl,knock
        ld bc,0xBC00
        ld e,17
4:      ld a,(hl)
        out (c),a
        inc hl
        dec e
        jr nz,4B
        ld bc,0x7FB8                    ; the ASIC at 0x4000
        out (c),c
        xor a
        ld (0x6800),a
        ld (0x6801),a
        ld (0x6804),a
        ld (0x6C0F),a
        ld hl,0
        ld (0x6400),hl                  ; paper
        ld hl,0x000F
        ld (0x6420),hl                  ; border
        ld hl,inks
        ld de,0x6422
        ld bc,10
        ldir
; the dots: sprite 0 red; 1: the left half magenta, the right green; 2: the upper half magenta, the lower yellow; 3 white
        ld hl,0x4000
5:      ld (hl),1
        inc l
        jr nz,5B
        inc h
6:      ld a,l
        and 8
        ld a,5
        jr z,$+4
        ld a,2
        ld (hl),a
        inc l
        jr nz,6B
        inc h
7:      bit 7,l
        ld a,5
        jr z,$+4
        ld a,3
        ld (hl),a
        inc l
        jr nz,7B
        inc h
8:      ld (hl),4
        inc l
        jr nz,8B
        ld hl,attrs                     ; (only the five registers: see asic_read.asm)
        ld de,0x6000
        ld a,4
9:      ld bc,5
        ldir
        inc hl
        inc e
        inc e
        inc e
        dec a
        jr nz,9B
stop:   jr stop
; X, Y, zoom (x4 across, x4 down: 64 x 64; the white one x4, x1)
attrs:  defw 288, 100, 0x0F
        defw -32&0x3FF, 100, 0x0F
        defw 288, -32&0x1FF, 0x0F
        defw 288, 258, 0x0D
inks:   defw 0x00F0, 0x0F00, 0x0FF0, 0x0FFF, 0x00FF
crtc:   defb 63,40,46,0x8E,38,0,34,35,0,7,0,0,0x30,0x00
knock:  defb 0xFF,0x00,0xFF,0x77,0xB3,0x51,0xA8,0xD4,0x62,0x39,0x9C,0x46,0x2B,0x15,0x8A,0xCD,0xEE
