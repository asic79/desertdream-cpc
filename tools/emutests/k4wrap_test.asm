; konCePCja's fast tier against its faithful one (FINDINGS K4): a still mode 1 Plus screen of 44 words a row from MA 0x3C00, so
; character row 23 crosses the CRTC's address wrap (0x3FFF to 0x0000); every byte is a pattern of its column; a raster
; interrupt on a line of that row (RLINE) whose handler writes an unchanged ink (some ASIC activity mid-line).  Both tiers
; should draw the same picture (tools: screenshot each, compare).
RLINE   equ 188
        org 0x0000
        di
        ld sp,0x8000
        jp start
        ds 0x38-$,0
        jp isr
start:  im 1
        ld hl,crtc
        ld e,0
crl:    ld bc,0xBC00
        out (c),e
        ld a,(hl)
        inc b
        out (c),a
        inc hl
        inc e
        ld a,e
        cp 14
        jr nz,crl
        ld bc,0x7F00+0x89               ; mode 1, lower ROM on
        out (c),c
        ld hl,0xC000                    ; MA 0x3C00..: bank 3 (0xC000) then wraps to bank 0 (0x0000): fill both
        call fill
        ld hl,0x0000
        call fill
        ld bc,0xBC00
        ld hl,knock
        ld e,17
unl:    ld a,(hl)
        out (c),a
        inc hl
        dec e
        jr nz,unl
        ld bc,0x7F00+0xB8
        out (c),c
        ld hl,0x0000                    ; pens: black, red, green, white
        ld (0x6400),hl
        ld hl,0x00F0
        ld (0x6402),hl
        ld hl,0x0F00
        ld (0x6404),hl
        ld hl,0x0FFF
        ld (0x6406),hl
        ld a,RLINE
        ld (0x6800),a
        ei
stop:   jr stop
isr:    push hl
        ld hl,0x00F0
        ld (0x6402),hl                  ; the same red
        pop hl
        ei
        ret
fill:   ld d,8                          ; 8 blocks of 0x800: each byte = its column's pattern
fb:     push hl
        ld bc,0x800
fl:     ld a,l
        and 0x0F
        or 0x40
        rlca
        rlca
        xor l
        ld (hl),a
        inc hl
        dec bc
        ld a,b
        or c
        jr nz,fl
        pop hl
        ld a,h
        add a,8
        ld h,a
        dec d
        jr nz,fb
        ret
crtc:   defb 63,44,46,0x8E,38,0,32,34,0,7,0,0,0x3C,0x00
knock:  defb 0xFF,0x00,0xFF,0x77,0xB3,0x51,0xA8,0xD4,0x62,0x39,0x9C,0x46,0x2B,0x15,0x8A,0xCD,0xEE
        assert $ <= 0x4000
