; What do the ASIC's registers read back, and are a sprite's bytes 5-7 copies of its zoom byte (4)?
; Seven lines: the address, W the eight bytes written (-- not written), R the eight read.  The RAM under the page holds EE everywhere.
; Below three blocks.  Red: zoom written to byte 4 only, the control.  Green: zoom to byte 4, then 0 to byte 5: gone if 5 is a copy of 4.
; Yellow: 0 to byte 4, then the zoom to byte 5 only: there if 5 is a copy of 4.
SCR     equ 0xC000
BUF     equ 0xA000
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
        ld hl,0x4000
2:      ld (hl),0xEE
        inc hl
        bit 7,h
        jr z,2B
        ld hl,SCR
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
        xor a                           ; no sprites: nothing is drawn while bytes are tried
        ld hl,0x6004
        ld b,16
5:      ld (hl),a
        ld de,8
        add hl,de
        djnz 5B
; write all, read all (interrupts are off, the DMA channels not enabled)
        ld ix,rows
        ld iy,BUF
6:      ld l,(ix)
        ld h,(ix+1)
        ld a,h
        or a
        jr z,9F
        push hl
        ld b,(ix+2)                     ; how many are written
        push ix
        pop de
        inc de
        inc de
        inc de
7:      ld a,(de)
        ld (hl),a
        inc de
        inc hl
        djnz 7B
        pop hl
        ld b,8
8:      ld a,(hl)
        ld (iy),a
        inc hl
        inc iy
        djnz 8B
        ld de,11
        add ix,de
        jr 6B
9:      xor a
        ld (0x6800),a
        ld (0x6801),a
        ld (0x6804),a
        ld (0x6C0F),a
        ld hl,0                         ; the inks
        ld (0x6400),hl
        ld (0x6420),hl
        ld hl,0x0FFF
        ld (0x6402),hl
        ld hl,0x00F0
        ld (0x6422),hl
        ld hl,0x0F00
        ld (0x6424),hl
        ld hl,0x0FF0
        ld (0x6426),hl
; the table
        ld ix,rows
        ld iy,BUF
        ld de,SCR+80*2
10:     ld a,(ix+1)
        or a
        jr z,blocks
        push de
        call byte
        ld a,(ix)
        call byte
        inc de
        inc de
        ld a,16                         ; W
        call digit
        inc de
        inc de
        ld c,(ix+2)
        push ix
        pop hl
        inc hl
        inc hl
        inc hl
        ld b,8
11:     ld a,c
        or a
        jr z,12F
        dec c
        ld a,(hl)
        call byte
        jr 13F
12:     ld a,18                         ; -
        call digit
        ld a,18
        call digit
13:     inc hl
        inc de
        inc de
        djnz 11B
        pop de
        ld hl,80
        add hl,de
        ex de,hl
        push de
        ld hl,10
        add hl,de
        ex de,hl
        ld a,17                         ; R
        call digit
        inc de
        inc de
        ld b,8
14:     ld a,(iy)
        inc iy
        call byte
        inc de
        inc de
        djnz 14B
        pop de
        ld hl,160
        add hl,de
        ex de,hl
        ld bc,11
        add ix,bc
        jr 10B

blocks: ld hl,0x4000
1:      ld (hl),1
        inc l
        jr nz,1B
        inc h
2:      ld (hl),2
        inc l
        jr nz,2B
        inc h
3:      ld (hl),3
        inc l
        jr nz,3B
        ld hl,100
        ld (0x6000),hl
        ld hl,260
        ld (0x6008),hl
        ld hl,420
        ld (0x6010),hl
        ld hl,176
        ld (0x6002),hl
        ld (0x600A),hl
        ld (0x6012),hl
        ld a,0x0D                       ; x4 across, x1 down
        ld (0x6004),a
        ld (0x600C),a
        ld a,0
        ld (0x600D),a
        ld (0x6014),a
        ld a,0x0D
        ld (0x6015),a
stop:   jr stop

byte:   push af
        rrca
        rrca
        rrca
        rrca
        and 15
        call digit
        pop af
        and 15
digit:  push hl
        push bc
        ld c,a
        add a,a
        add a,a
        add a,c
        ld c,a
        ld b,0
        ld hl,font
        add hl,bc
        push de
        ld b,5
2:      ld a,(hl)                       ; bits 2-0: three points, each two pixels wide, rows 1-5 of the character
        inc hl
        push hl
        ld hl,wide
        add a,a
        add a,l
        ld l,a
        ld a,d                          ; a line down
        add a,8
        ld d,a
        ld a,(hl)
        ld (de),a
        inc hl
        inc de
        ld a,(hl)
        ld (de),a
        dec de
        pop hl
        djnz 2B
        pop de
        pop bc
        pop hl
        inc de
        inc de
        ret
        align 256
wide:   defb 0x00,0x00, 0x00,0xC0, 0x30,0x00, 0x30,0xC0, 0xC0,0x00, 0xC0,0xC0, 0xF0,0x00, 0xF0,0xC0
font:   defb 7,5,5,5,7, 2,6,2,2,7, 7,1,7,4,7, 7,1,3,1,7, 5,5,7,1,1, 7,4,7,1,7, 7,4,7,5,7, 7,1,1,2,2
        defb 7,5,7,5,7, 7,5,7,1,7, 7,5,7,5,5, 6,5,6,5,6, 7,4,4,4,7, 6,5,5,5,6, 7,4,6,4,7, 7,4,6,4,4
        defb 5,5,5,7,5, 6,5,6,5,5, 0,0,7,0,0
; address, how many, the bytes
rows:   defw 0x6000
        defb 5, 0x23,0xFD,0x45,0xFF,0x00, 0,0,0
        defw 0x6008
        defb 4, 0x67,0x02,0x89,0x01, 0,0,0,0
        defw 0x6400
        defb 8, 0xC3,0xF9,0x12,0x34,0x56,0x78,0x9A,0xBC
        defw 0x6800
        defb 6, 0x5A,0x21,0xB0,0x12,0x35,0xF1, 0,0
        defw 0x6808
        defb 8, 0x11,0x22,0x33,0x44,0x55,0x66,0x77,0x88
        defw 0x6C00
        defb 8, 0x10,0x82,0x05,0x99,0x34,0x92,0x07,0x99
        defw 0x6C08
        defb 4, 0x56,0xA2,0x09,0x99, 0,0,0,0
        defw 0
crtc:   defb 63,40,46,0x8E,38,0,25,30,0,7,0,0,0x30,0x00
knock:  defb 0xFF,0x00,0xFF,0x77,0xB3,0x51,0xA8,0xD4,0x62,0x39,0x9C,0x46,0x2B,0x15,0x8A,0xCD,0xEE
