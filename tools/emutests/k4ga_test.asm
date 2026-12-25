; K4 with Gate Array writes: as k4wrap_test.asm, but the raster interrupt comes on every line from RLINE to RLAST, and its
; handler writes the Gate Array's mode and ROM byte (0x89: unchanged) GAD + (line * 5) & 31 us into its line, as disk 2's tune
; and drawing do (FINDINGS K4, 2026-12-19).  Both tiers should draw the same picture.
; (from k4wrap_test.asm:) konCePCja's fast tier against its faithful one (FINDINGS K4): a still mode 1 Plus screen of 44 words a row from MA 0x3C00, so
; character row 23 crosses the CRTC's address wrap (0x3FFF to 0x0000); every byte is a pattern of its column; a raster
; interrupt on a line of that row (RLINE) whose handler writes an unchanged ink (some ASIC activity mid-line).  Both tiers
; should draw the same picture (tools: screenshot each, compare).
RLINE   equ 100
RLAST   equ 220
        ifndef GAD
GAD     equ 2
        endif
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
        ld hl,dlist                     ; the sound DMA's list into the RAM (DMA: a LOAD every line, as the tune's samples)
        ld de,0x9000
        ld bc,dlend-dlist
        ldir
        ld a,RLINE
        ld (0x6800),a
        ei
stop:   jr stop
isr:    push af
        push bc
        push hl
        ld a,(0x6800)                   ; this line's PRI (the ASIC page is in)
        ld l,a
        add a,a                         ; (line * 5) & 31: the delay's steps of 1 us (4 cycles)
        add a,a
        add a,l
        and 31
        add a,GAD
        ld b,a
1:      nop
        djnz 1B                         ; ~4 us a turn (nop 1 + djnz 3)
        ld bc,0x7F00+0x89
        out (c),c                       ; the same mode, ROMs
        ld a,l
        cp RLINE
        jr nz,3F
        ld hl,0x9000                    ; the frame's first: channel 0's list again
        ld (0x6C00),hl
        xor a
        ld (0x6C02),a
        ld a,1
        ld (0x6C0F),a
        ld l,RLINE
3:      ld a,l
        inc a
        cp RLAST+1
        jr c,2F
        ld a,RLINE
2:      ld (0x6800),a
        pop hl
        pop bc
        pop af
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
dlist:  defw 0x2135                     ; REPEAT 309
        defw 0x0807                     ; LOAD R8 = 7
        defw 0x4001                     ; LOOP
        defw 0x4020                     ; STOP
dlend:
