; FINDINGS K6: which row and raster line does a line show under the ASIC's vertical soft scroll, with and without a split?
; Mode 0, R1 = 40, 25 rows of 8 lines from 0xC000 (MA 0x3000).  Every line's 80 bytes say where they are: the left pixel of
; each byte pen RA + 8 (row >= 16), the right one pen row & 15 (16 distinct colours).  -DSPL=n -DV2=v: the split's case (the
; scroll written at line SPL is taken from the next line, the split's first: its raster line (SPL + 1) & 7 plus V2 past 7 or not).  Raster interrupts (IM 1), in turn:
;   line V1L: the vertical scroll V1 (no split)       line SPL: the scroll V2 (the split, SPLT = SPL, to row SROW)
;   line 210: the scroll 0 again, for the next frame's top
; tools/test_vscroll.py reads each screen line's (row, RA) from konCePCja's and AceDL's screenshots.
        ifndef V1L
V1L     equ 63
        endif
        ifndef V1
V1      equ 3
        endif
        ifndef SPL
SPL     equ 127
        endif
SROW    equ 4
        ifndef V2
V2      equ 5
        endif
STATE   equ 0xBF00                      ; the next interrupt: 0 V1L's, 1 SPL's, 2 line 210's
        org 0x0000
        di
        ld sp,0xBF00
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
        ld bc,0x7F00
        ld a,0x88                       ; mode 0, lower ROM on, upper off
        out (c),a
        ld a,0x10                       ; the border black
        out (c),a
        ld a,0x54
        out (c),a
        ld hl,0xC000                    ; line ra of row r at 0xC000 + 0x800 ra + 80 r
        ld d,0                          ; ra
fra:    push hl
        ld e,0                          ; r
frow:   ld a,e                          ; left pen ra + 8 (r >= 16)
        and 16
        rrca
        or d
        call penl
        ld c,a
        ld a,e
        and 15
        call penl
        rrca                            ; (the right pixel's bits)
        or c
        ld b,80
1:      ld (hl),a
        inc hl
        djnz 1B
        inc e
        ld a,e
        cp 25
        jr nz,frow
        pop hl
        ld a,h
        add a,8
        ld h,a
        inc d
        ld a,d
        cp 8
        jr nz,fra
        ld bc,0xBC00                    ; the ASIC
        ld hl,knock
        ld e,17
unl:    ld a,(hl)
        out (c),a
        inc hl
        dec e
        jr nz,unl
        ld bc,0x7F00
        ld a,0xB8                       ; its page in
        out (c),a
        ld hl,pens
        ld de,0x6400
        ld bc,32
        ldir
        xor a
        ld (0x6804),a
        ld (STATE),a
        ld a,SPL
        ld (0x6801),a                   ; the split: its line, its address (MA 0x3000 + 40 SROW, the high byte first)
        ld hl,((0x3000+40*SROW)>>8)|(((0x3000+40*SROW)&255)<<8)
        ld (0x6802),hl
        ld a,V1L
        ld (0x6800),a
        ei
stop:   jr stop

; A = pen 0..15 -> its bits where mode 0's left pixel has them (7, 3, 5, 1)
penl:   push bc
        ld c,0
        bit 0,a
        jr z,$+4
        set 7,c
        bit 1,a
        jr z,$+4
        set 3,c
        bit 2,a
        jr z,$+4
        set 5,c
        bit 3,a
        jr z,$+4
        set 1,c
        ld a,c
        pop bc
        ret

isr:    push af
        ld a,(STATE)
        or a
        jr nz,2F
        ld a,V1<<4                      ; line V1L: V1; next the split's line
        ld (0x6804),a
        ld a,SPL
        ld (0x6800),a
        ld a,1
        jr 9F
2:      dec a
        jr nz,3F
        ld a,V2<<4                      ; line SPL: V2; next line 210
        ld (0x6804),a
        ld a,210
        ld (0x6800),a
        ld a,2
        jr 9F
3:      xor a                           ; line 210: none; next V1L
        ld (0x6804),a
        ld a,V1L
        ld (0x6800),a
        xor a
9:      ld (STATE),a
        pop af
        ei
        ret

crtc:   defb 63,40,46,0x8E,38,0,25,30,0,7,0,0,0x30,0
knock:  defb 0xFF,0x00,0xFF,0x77,0xB3,0x51,0xA8,0xD4,0x62,0x39,0x9C,0x46,0x2B,0x15,0x8A,0xCD,0xEE
pens:   dup 16, i                       ; distinct colours: G = i, R = 15 - i, B = 7 i & 15 (the ASIC's G << 8 | R << 4 | B)
        defw (i << 8) | ((15 - i) << 4) | ((7 * i) & 15)
        edup
